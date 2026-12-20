#!/usr/bin/env python3
"""Mi Mini rt2860v2: keep Tx/Rx rings while RBUS DMA may still use them.

    prepare-rbus-checked-stop.py <reconstructed rt2860v2 candidate>

On RBUS, close stops DMA in APShutdown -> MlmeRadioOff -> the RBUS branch
of RT28xxPciMlmeRadioOFF. That branch waits up to 1 s for TxDMABusy and
RxDMABusy to clear, then continues without reporting a timeout, and
RTMPDrvClose later resets the rings (RESOURCE_PRE_ALLOC frees their skbs).
If DMA were still busy, the hardware could write into freed memory.

This change:
- records whether the RBUS stop reached DMA idle (mi_mini_rbus_dma_idle);
- clears that record when close starts, so an earlier radio-off cannot
  vouch for this close;
- before the ring reset in RTMPDrvClose, disables DMA again and polls up
  to 100 ms when idle was not confirmed;
- if DMA is still busy, keeps the rings (no reset, and no free at
  detach), logs the error and refuses later opens until reboot
  (mi_mini_rbus_rings_retained), instead of freeing live DMA memory.
A timeout never leads to freeing memory; the cost is a leak until reboot.
"""

import argparse
from pathlib import Path

HEADER = """#ifndef MI_MINI_RBUS_STOP_H
#define MI_MINI_RBUS_STOP_H
/* Mi Mini: RBUS DMA stop outcome. See prepare-rbus-checked-stop.py. */
extern BOOLEAN mi_mini_rbus_dma_idle;
extern BOOLEAN mi_mini_rbus_rings_retained;
#endif
"""

DMA_WAIT_END = """			RTMPusecDelay(1000);
		}while (i++ < 1000);

		/* MAC_SYS_CTRL => value = 0x0 => 40mA*/"""

CLOSE_RESET = """	/* Free Ring or USB buffers*/
#ifdef RESOURCE_PRE_ALLOC
	RTMPResetTxRxRingMemory(pAd);
#else
	/* Free Ring or USB buffers*/
	RTMPFreeTxRxRingMemory(pAd);
#endif /* RESOURCE_PRE_ALLOC */

	RTMP_CLEAR_FLAG(pAd, fRTMP_ADAPTER_HALT_IN_PROGRESS);"""

CLOSE_CHECK = """#ifdef RTMP_RBUS_SUPPORT
	/* Mi Mini: never reset or free rings that DMA may still access. */
	if (pAd->infType == RTMP_DEV_INF_RBUS && !mi_mini_rbus_dma_idle)
	{
		WPDMA_GLO_CFG_STRUC GloCfg;
		int wait;

		RTMP_IO_READ32(pAd, WPDMA_GLO_CFG, &GloCfg.word);
		GloCfg.field.EnableTxDMA = 0;
		GloCfg.field.EnableRxDMA = 0;
		RTMP_IO_WRITE32(pAd, WPDMA_GLO_CFG, GloCfg.word);
		for (wait = 0; wait < 100; wait++)
		{
			RTMP_IO_READ32(pAd, WPDMA_GLO_CFG, &GloCfg.word);
			if ((GloCfg.field.TxDMABusy == 0) && (GloCfg.field.RxDMABusy == 0))
				break;
			RTMPusecDelay(1000);
		}
		mi_mini_rbus_dma_idle = (GloCfg.field.TxDMABusy == 0) && (GloCfg.field.RxDMABusy == 0);
		if (!mi_mini_rbus_dma_idle)
		{
			mi_mini_rbus_rings_retained = TRUE;
			DBGPRINT(RT_DEBUG_ERROR, ("%s: RBUS DMA still busy; keeping Tx/Rx rings until reboot\\n", __FUNCTION__));
		}
	}
	if (!mi_mini_rbus_rings_retained)
#endif /* RTMP_RBUS_SUPPORT */
	{
"""


def edit(path, old, new, count=1):
    text = path.read_text()
    if text.count(old) != count:
        raise SystemExit(f"Unexpected source in {path.name}: {old.splitlines()[0]!r}")
    path.write_text(text.replace(old, new))


def prepare(candidate):
    include = candidate / "include/mi_mini_rbus_stop.h"
    if include.exists():
        raise SystemExit("RBUS checked stop already applied")
    include.write_text(HEADER)

    mac = candidate / "common/cmm_mac_pci.c"
    edit(mac, '#include\t"rt_config.h"\n',
         '#include\t"rt_config.h"\n#include\t"mi_mini_rbus_stop.h"\n\n'
         'BOOLEAN mi_mini_rbus_dma_idle = FALSE;\nBOOLEAN mi_mini_rbus_rings_retained = FALSE;\n')
    edit(mac, DMA_WAIT_END, DMA_WAIT_END.replace(
        "\n\n\t\t/* MAC_SYS_CTRL",
        "\n\n\t\t/* Mi Mini: RTMPDrvClose keeps the rings unless DMA reached idle. */\n"
        "\t\tmi_mini_rbus_dma_idle = (GloCfg.field.TxDMABusy == 0) && (GloCfg.field.RxDMABusy == 0);\n"
        "\n\t\t/* MAC_SYS_CTRL"))

    init_inf = candidate / "common/rtmp_init_inf.c"
    edit(init_inf, '#include\t"rt_config.h"\n', '#include\t"rt_config.h"\n#include\t"mi_mini_rbus_stop.h"\n')
    edit(init_inf, "\tRTMP_SET_FLAG(pAd, fRTMP_ADAPTER_HALT_IN_PROGRESS);\n",
         "\tRTMP_SET_FLAG(pAd, fRTMP_ADAPTER_HALT_IN_PROGRESS);\n"
         "\t/* Mi Mini: only this close's RBUS stop may confirm DMA idle. */\n"
         "\tmi_mini_rbus_dma_idle = FALSE;\n")
    edit(init_inf, CLOSE_RESET, CLOSE_CHECK + CLOSE_RESET.replace(
        "\n\n\tRTMP_CLEAR_FLAG(pAd, fRTMP_ADAPTER_HALT_IN_PROGRESS);",
        "\n\t}\n\n\tRTMP_CLEAR_FLAG(pAd, fRTMP_ADAPTER_HALT_IN_PROGRESS);"))
    edit(init_inf, "\tif (pAd == NULL)\n\t\treturn FALSE;\n",
         "\tif (pAd == NULL)\n\t\treturn FALSE;\n\n"
         "\t/* Mi Mini: rings kept after a failed RBUS DMA stop cannot be reused. */\n"
         "\tif (mi_mini_rbus_rings_retained)\n\t{\n"
         "\t\tDBGPRINT(RT_DEBUG_ERROR, (\"rt28xx_init: Tx/Rx rings kept after a failed DMA stop; reboot required\\n\"));\n"
         "\t\treturn FALSE;\n\t}\n")

    init = candidate / "common/rtmp_init.c"
    edit(init, '#include\t"rt_config.h"\n', '#include\t"rt_config.h"\n#include\t"mi_mini_rbus_stop.h"\n')
    edit(init, "#ifdef RESOURCE_PRE_ALLOC\n\tRTMPFreeTxRxRingMemory(pAd);\n#endif /* RESOURCE_PRE_ALLOC */\n",
         "#ifdef RESOURCE_PRE_ALLOC\n"
         "\t/* Mi Mini: rings DMA may still use are leaked, not freed. */\n"
         "\tif (!mi_mini_rbus_rings_retained)\n"
         "\t\tRTMPFreeTxRxRingMemory(pAd);\n"
         "#endif /* RESOURCE_PRE_ALLOC */\n")
    print("RBUS checked stop applied: DMA idle recorded, rings kept and reopen refused on a failed stop")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("candidate", type=Path)
    prepare(parser.parse_args().candidate)
