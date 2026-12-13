#!/usr/bin/env python3
"""Record close refusals on the isolated WR1200JS driver candidate."""
import hashlib
import json
from pathlib import Path
import sys

source = Path(sys.argv[1])
manifest_path = source.with_suffix(".manifest.json")
manifest = json.loads(manifest_path.read_text())
if manifest.get("production_installed") is not False:
    raise SystemExit("Expected experimental driver manifest")

changes = {}
for name, edits in {
    "include/wr-iot-peer-close-executor.inc": (
        (" if(!accepted)return NDIS_STATUS_FAILURE;\n result=wr_iot_checked_close_body",
         ' if(!accepted){\n  printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE: owner admission refused\\n");\n  return NDIS_STATUS_FAILURE;\n }\n result=wr_iot_checked_close_body'),
    ),
    "common/rtmp_init_inf.c": (
        ("  NdisReleaseSpinLock(&pAd->MacTabLock);return NDIS_STATUS_FAILURE;\n }",
         '  NdisReleaseSpinLock(&pAd->MacTabLock);\n  printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE: legacy close still active\\n");\n  return NDIS_STATUS_FAILURE;\n }'),
        ("   if (!wr_iot_mt_prepare_close_rx(pAd,ticket) ||\n       wr_iot_nettask_data_exit(pAd)!=NDIS_STATUS_SUCCESS)\n    return NDIS_STATUS_FAILURE;",
         '   if (!wr_iot_mt_prepare_close_rx(pAd,ticket)) {\n    printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE: RX preparation refused\\n");\n    return NDIS_STATUS_FAILURE;\n   }\n   if (wr_iot_nettask_data_exit(pAd)!=NDIS_STATUS_SUCCESS) {\n    printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE: data task shutdown refused\\n");\n    return NDIS_STATUS_FAILURE;\n   }'),
    ),
    "hw_ctrl/cmm_asic_mt.c": (
        ("  if (!AsicSetMacTxRx(pAd, ASIC_MAC_RX, FALSE)) return FALSE;",
         '  if (!AsicSetMacTxRx(pAd, ASIC_MAC_RX, FALSE)) {\n   printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE: MAC RX disable failed\\n");\n   return FALSE;\n  }'),
        ("  if (arb == 0xffffffffU || !(arb & MT_ARB_SCR_RXDIS)) return FALSE;",
         '  if (arb == 0xffffffffU || !(arb & MT_ARB_SCR_RXDIS)) {\n   printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE: ARB_SCR RX readback %08x\\n", arb);\n   return FALSE;\n  }'),
        # Only a lost bus read refuses. A set RX_START is recorded with two
        # samples and the close continues on RXDIS plus checked DMA idle.
        ("  if (rqcr == 0xffffffffU) return FALSE;",
         '  if (rqcr == 0xffffffffU) {\n   printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE: ARB_RQCR RX readback lost %08x\\n", rqcr);\n   return FALSE;\n  }\n  if (rqcr & ARB_RQCR_RX_START) {\n   UINT32 dma, delayed_arb, delayed_rqcr, delayed_dma;\n   RTMP_IO_READ32(pAd, MT_WPDMA_GLO_CFG, &dma);\n   RtmpusecDelay(50);\n   RTMP_IO_READ32(pAd, ARB_SCR, &delayed_arb);\n   RTMP_IO_READ32(pAd, ARB_RQCR, &delayed_rqcr);\n   RTMP_IO_READ32(pAd, MT_WPDMA_GLO_CFG, &delayed_dma);\n   printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE: ARB_RQCR RX readback %08x ARB_SCR %08x WPDMA_GLO_CFG %08x; after 50us: RQCR %08x SCR %08x DMA %08x; RX_START kept, continuing on RXDIS and DMA idle\\n", rqcr, arb, dma, delayed_rqcr, delayed_arb, delayed_dma);\n  }'),
    ),
}.items():
    path = source / name
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != manifest["candidate_driver_sha256"][name]:
        raise SystemExit(f"Candidate source drift: {name}")
    text = data.decode()
    if name.endswith("cmm_asic_mt.c"):
        start = text.index("BOOLEAN wr_iot_mt_prepare_close_rx(")
        end = text.index("BOOLEAN wr_iot_mt_radio_off_checked(", start)
    elif name.endswith("rtmp_init_inf.c"):
        start = text.index("wr_iot_checked_close_body(")
        end = len(text)
    else:
        start, end = 0, len(text)
    body = text[start:end]
    for old, new in edits:
        if body.count(old) != 1:
            raise SystemExit(f"Changed diagnostic anchor: {name}: {old}")
        body = body.replace(old, new)
    tail = text[end:]
    if name.endswith("cmm_asic_mt.c"):
        # After the ACK, WF_ARB is a record, not a gate. Always take two
        # samples there so the log shows what the firmware left in WF_ARB.
        stop = tail.index("\n}") + 2
        checked_off = tail[:stop]
        record = r"""  if ((arb & (MT_ARB_SCR_TXDIS | MT_ARB_SCR_RXDIS)) !=
       (MT_ARB_SCR_TXDIS | MT_ARB_SCR_RXDIS) || tqcr0 != 0U)
   printk_ratelimited(KERN_WARNING
    "MT7603 checked CLOSE post-ACK: WF_ARB SCR %08x TQCR0 %08x RQCR %08x recorded; continuing on WPDMA idle\n",
    arb, tqcr0, rqcr);"""
        if checked_off.count(record) != 1:
            raise SystemExit("Changed post-ACK WF_ARB record anchor")
        sampled = r"""  {
   UINT32 dma, delayed_arb, delayed_tqcr0, delayed_rqcr, delayed_dma;
   RTMP_IO_READ32(pAd, MT_WPDMA_GLO_CFG, &dma);
   RtmpusecDelay(50);
   RTMP_IO_READ32(pAd, ARB_SCR, &delayed_arb);
   RTMP_IO_READ32(pAd, ARB_TQCR0, &delayed_tqcr0);
   RTMP_IO_READ32(pAd, ARB_RQCR, &delayed_rqcr);
   RTMP_IO_READ32(pAd, MT_WPDMA_GLO_CFG, &delayed_dma);
   printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE post-ACK: ARB_RQCR RX readback %08x ARB_SCR %08x ARB_TQCR0 %08x WPDMA_GLO_CFG %08x; after 50us: RQCR %08x SCR %08x TQCR0 %08x DMA %08x; WF_ARB recorded, continuing on WPDMA idle\n", rqcr, arb, tqcr0, dma, delayed_rqcr, delayed_arb, delayed_tqcr0, delayed_dma);
  }"""
        checked_off = checked_off.replace(record, sampled, 1)
        command = "  if (RTMP_TEST_FLAG(pAd, fRTMP_ADAPTER_NIC_NOT_EXIST)) return FALSE;\n  if (wr_iot_send_radio_off_checked(pAd,ticket) != NDIS_STATUS_SUCCESS) {"
        if checked_off.count(command) != 1:
            raise SystemExit("Changed checked MCU radio-off anchor")
        command_trace = r"""  UINT32 scr_before, dma_before, scr_after, dma_after;
  unsigned int clock_before = pAd->bPCIclkOff;
  UINT32 hcr_before, hcr_after, irq, rx0, rx1;
  unsigned long started;
  INT32 off_result;

  if (RTMP_TEST_FLAG(pAd, fRTMP_ADAPTER_NIC_NOT_EXIST)) return FALSE;
  RTMP_IO_READ32(pAd, ARB_SCR, &scr_before);
  RTMP_IO_READ32(pAd, MT_WPDMA_GLO_CFG, &dma_before);
  RTMP_IO_READ32(pAd, TOP_HCR, &hcr_before);
  started = jiffies;
  off_result = wr_iot_send_radio_off_checked(pAd,ticket);
  if (!RTMP_TEST_FLAG(pAd, fRTMP_ADAPTER_NIC_NOT_EXIST)) {
   unsigned int clock_after = pAd->bPCIclkOff;

   RTMP_IO_READ32(pAd, ARB_SCR, &scr_after);
   RTMP_IO_READ32(pAd, MT_WPDMA_GLO_CFG, &dma_after);
   RTMP_IO_READ32(pAd, TOP_HCR, &hcr_after);
   RTMP_IO_READ32(pAd, MT_INT_MASK_CSR, &irq);
   RTMP_IO_READ32(pAd, MT_RX_RING_DIDX, &rx0);
   RTMP_IO_READ32(pAd, MT_RX_RING_DIDX + MT_RINGREG_DIFF, &rx1);
   printk_ratelimited(KERN_WARNING
    "MT7603 checked radio-off: result %d SCR %08x->%08x WPDMA %08x->%08x PCI clock off %u->%u transition %u elapsed ticks %lu HCR %08x->%08x IRQ mask %08x RX DIDX %08x/%08x\n",
    off_result, scr_before, scr_after, dma_before, dma_after, clock_before, clock_after,
    (unsigned int)ticket->serial, jiffies - started, hcr_before, hcr_after, irq, rx0, rx1);
  }
  if (off_result != NDIS_STATUS_SUCCESS) {"""
        checked_off = checked_off.replace(command, command_trace, 1)
        mac_stop = "  if (!AsicSetMacTxRx(pAd, ASIC_MAC_TXRX, FALSE)) return FALSE;"
        if checked_off.count(mac_stop) != 1:
            raise SystemExit("Changed post-ACK MAC stop anchor")
        snapshot = r"""  {
   UINT32 before_scr, after_scr;
   BOOLEAN before_clock = pAd->bPCIclkOff, after_clock;

   RTMP_IO_READ32(pAd, ARB_SCR, &before_scr);
   if (!AsicSetMacTxRx(pAd, ASIC_MAC_TXRX, FALSE)) return FALSE;
   after_clock = pAd->bPCIclkOff;
   RTMP_IO_READ32(pAd, ARB_SCR, &after_scr);
   printk_ratelimited(KERN_WARNING
    "MT7603 post-ACK MAC stop: SCR before %08x PCI clock off %u; after %08x PCI clock off %u\n",
    before_scr, (unsigned int)before_clock, after_scr, (unsigned int)after_clock);
  }"""
        checked_off = checked_off.replace(mac_stop, snapshot, 1)
        # Every remaining post-ACK refusal names its register and value.
        for gate, logged in (
            ("        cfg.field.EnableRxDMA)\n     return FALSE;",
             '        cfg.field.EnableRxDMA) {\n     printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE post-ACK: WPDMA_GLO_CFG after disable %08x\\n", cfg.word);\n     return FALSE;\n    }'),
            ("        RTMP_TEST_FLAG(pAd, fRTMP_ADAPTER_NIC_NOT_EXIST))\n     return FALSE;",
             '        RTMP_TEST_FLAG(pAd, fRTMP_ADAPTER_NIC_NOT_EXIST)) {\n     printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE post-ACK: WPDMA busy %08x after %u polls\\n", cfg.word, dma_wait);\n     return FALSE;\n    }'),
        ):
            if checked_off.count(gate) != 1:
                raise SystemExit("Changed post-ACK refusal anchor: " + gate)
            checked_off = checked_off.replace(gate, logged, 1)
        tail = checked_off + tail[stop:]
        write = "\tRTMP_IO_WRITE32(pAd, ARB_RQCR, Value2);"
        if text[:start].count(write) != 1:
            raise SystemExit("Changed vendor ARB_RQCR write anchor")
        witness = r"""	if (TxRx == ASIC_MAC_RX && !Enable && IS_MT7603(pAd)) {
		UINT32 rqcr_readback;
		BOOLEAN clock_off = pAd->bPCIclkOff;

		RTMP_IO_WRITE32(pAd, ARB_RQCR, Value2);
		RTMP_IO_READ32(pAd, ARB_RQCR, &rqcr_readback);
		printk_ratelimited(KERN_WARNING
			"MT7603 MAC RX stop: RQCR write %08x read %08x PCI clock off %u\n",
			Value2, rqcr_readback, (unsigned int)clock_off);
	} else {
		RTMP_IO_WRITE32(pAd, ARB_RQCR, Value2);
	}"""
        changes[name] = (text[:start].replace(write, witness, 1) + body + tail).encode()
    else:
        changes[name] = (text[:start] + body + tail).encode()

# Instrument only the final experimental source, after predecessor checks.
name = "ap/ap_mbss.c"
data = (source / name).read_bytes()
if hashlib.sha256(data).hexdigest() != manifest["candidate_driver_sha256"][name]:
    raise SystemExit("Unexpected CR-disable source digest")
text = data.decode()
signature = "INT mbss_cr_disable(PNET_DEV pDev)"
if text.count(signature) != 1:
    raise SystemExit("Changed CR-disable signature")
start = text.index(signature)
end = text.index("\n}", start) + 2
body = text[start:end]
for before, after in (
    ('        if (Readback & (TBTT0_n_INT_EN | PRE_TBTT0_n_INT_EN)) {\n            RTMP_SEM_UNLOCK(&pAd->BcnRingLock);\n', '        if (Readback & (TBTT0_n_INT_EN | PRE_TBTT0_n_INT_EN)) {\n            RTMP_SEM_UNLOCK(&pAd->BcnRingLock);\n            printk_ratelimited(KERN_WARNING "MT7603 IoT CR_DISABLE: TBTT BSS=%d readback=%08x\\n", BssId, Readback);\n'),
    ('        if (Readback & (0x1U << (BssId + 15))) {\n            RTMP_SEM_UNLOCK(&pAd->BcnRingLock);\n', '        if (Readback & (0x1U << (BssId + 15))) {\n            RTMP_SEM_UNLOCK(&pAd->BcnRingLock);\n            printk_ratelimited(KERN_WARNING "MT7603 IoT CR_DISABLE: ARB_BCNQCR0 BSS=%d readback=%08x\\n", BssId, Readback);\n'),
    ('        BssId >= pAd->ApCfg.BssidNum) {\n        return -1;', '        BssId >= pAd->ApCfg.BssidNum) {\n        printk_ratelimited(KERN_WARNING "MT7603 IoT CR_DISABLE: invalid BSS=%d count=%u\\n",\n                           BssId, (unsigned int)pAd->ApCfg.BssidNum);\n        return -1;'),
):
    if body.count(before) != 1:
        raise SystemExit("Changed CR-disable diagnostic anchor")
    body = body.replace(before, after, 1)
changes[name] = (text[:start] + body + text[end:]).encode()

for name, data in changes.items():
    (source / name).write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    manifest["candidate_driver_sha256"][name] = digest
    if name in manifest.get("merged_driver_sha256", {}):
        manifest["merged_driver_sha256"][name] = digest
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
