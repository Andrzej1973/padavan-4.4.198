#!/usr/bin/env python3
"""Run fault injection against the exact checked-off C body generated for v40."""

import argparse
import ast
import importlib.util
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]
GENERATOR = Path(__file__).with_name("prepare-mt7603-checked-off-candidate.py")
OUTPUT = ROOT / ".iot-local-check" / "mt7603-checked-off-host.exe"

spec = importlib.util.spec_from_file_location("mt7603_checked_off", GENERATOR)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

PREFIX = r'''
#include <stdio.h>
#include <stdlib.h>
typedef unsigned int UINT32;
typedef unsigned long ULONG;
typedef int INT32;
typedef int BOOLEAN;
#define TRUE 1
#define FALSE 0
#define HIF_MT 1
#define WR_RADIO_CLOSE 2
#define ASIC_MAC_RX 2
#define ASIC_MAC_TXRX 3
#define PDMA_TX_RX 4
#define WIFI_RADIO_OFF 5
#define NDIS_STATUS_SUCCESS 0
#define NDIS_STATUS_FAILURE -1
#define NDIS_STATUS_RESOURCES -2
#define ARB_SCR 0x10
#define ARB_TQCR0 0x11
#define ARB_RQCR 0x12
#define MT_WPDMA_GLO_CFG 0x20
#define ARB_RQCR_RX_START 1U
#define MT_ARB_SCR_RXDIS (1U << 9)
#define MT_ARB_SCR_TXDIS (1U << 8)
#define TX_DMA_BUSY 4U
#define RX_DMA_BUSY 8U
#define fRTMP_ADAPTER_NIC_NOT_EXIST 1U
#define fRTMP_ADAPTER_DISABLE_DEQUEUEPACKET 2U
#define fRTMP_ADAPTER_RADIO_OFF 4U
#define fRTMP_ADAPTER_INTERRUPT_ACTIVE 8U
typedef union {
 UINT32 word;
 struct { UINT32 EnableTxDMA:1; UINT32 EnableRxDMA:1; UINT32 rest:30; } field;
} WPDMA_GLO_CFG_STRUC;
struct wr_iot_radio_ticket { int operation; unsigned int serial; };
struct transition { int busy; unsigned int serial; unsigned int mt_radio_off_stage; };
typedef struct adapter {
 void *net_dev;
 struct { int hif_type; } chipCap;
 int mt7603, iwpriv_command, wr_iot_transition_lock;
 unsigned int flags, arb, rqcr, tqcr0, dma;
 struct transition wr_iot_transition;
 int queue_calls, mac_calls, poll_calls, cmd_calls, pdma_calls, irq_calls;
 int fail_mac, fail_mac_write_silent, fail_poll, fail_cmd, fail_pdma;
 int fail_arb_read, fail_rqcr_read, fail_tqcr0_read, fail_dma_read;
 int drop_rx_rqcr_write, drop_tx_rqcr_write, drop_tx_tqcr0_write;
 /* The firmware may gate the WF MAC after the radio-off ACK: WF_ARB reads
  * return wf_value and WF_ARB writes are lost. */
 int gate_wf_on_ack, wf_gated; unsigned int wf_value, records;
 unsigned int busy_after_pdma, busy_left, dma_reads, delays;
} RTMP_ADAPTER;
static UINT32 mock_dma_read(RTMP_ADAPTER *p) {
 p->dma_reads++;
 if (p->fail_dma_read) return 0xffffffffU;
 if (p->busy_left) { p->busy_left--; return p->dma | RX_DMA_BUSY; }
 return p->dma;
}
#define IS_MT7603(p) ((p)->mt7603)
#define RTMP_TEST_FLAG(p,f) (((p)->flags & (f)) != 0)
#define RTMP_SET_FLAG(p,f) ((p)->flags |= (f))
#define RTMP_IRQ_LOCK(lock, flags) ((void)(lock), (void)(flags))
#define RTMP_IRQ_UNLOCK(lock, flags) ((void)(lock), (void)(flags))
#define RTMP_OS_NETDEV_STOP_QUEUE(dev) (active->queue_calls++)
#define RTMP_ASIC_INTERRUPT_DISABLE(p) ((p)->irq_calls++)
#define KERN_WARNING ""
#define printk_ratelimited(...) (active->records++)
#define RTMP_IO_READ32(p, reg, dst) do { \
 *(dst) = (p)->wf_gated && ((reg) == ARB_SCR || (reg) == ARB_RQCR || \
                            (reg) == ARB_TQCR0) ? (p)->wf_value : \
   (reg) == ARB_SCR ? ((p)->fail_arb_read ? 0xffffffffU : (p)->arb) : \
   (reg) == ARB_RQCR ? ((p)->fail_rqcr_read ? 0xffffffffU : (p)->rqcr) : \
   (reg) == ARB_TQCR0 ? ((p)->fail_tqcr0_read ? 0xffffffffU : (p)->tqcr0) : \
   mock_dma_read(p); \
} while (0)
static RTMP_ADAPTER *active;
#define RtmpusecDelay(us) (active->delays += (us))
static INT32 AsicSetMacTxRx(RTMP_ADAPTER *p, int path, BOOLEAN enable) {
 (void)enable; p->mac_calls++;
 if (p->fail_mac) return FALSE;
 if (p->fail_mac_write_silent || p->wf_gated) return TRUE;
 p->arb |= path == ASIC_MAC_TXRX ?
     MT_ARB_SCR_TXDIS | MT_ARB_SCR_RXDIS : MT_ARB_SCR_RXDIS;
 if (path == ASIC_MAC_TXRX) {
  if (!p->drop_tx_tqcr0_write) p->tqcr0 = 0;
  if (!p->drop_tx_rqcr_write) p->rqcr &= ~ARB_RQCR_RX_START;
 } else if (!p->drop_rx_rqcr_write) {
  p->rqcr &= ~ARB_RQCR_RX_START;
 }
 return TRUE;
}
static BOOLEAN wr_iot_mt_poll_txrx_empty(RTMP_ADAPTER *p) {
 p->poll_calls++; return !p->fail_poll;
}
static INT32 wr_iot_send_radio_off_checked(RTMP_ADAPTER *p) {
 p->cmd_calls++;
 if (p->fail_cmd) return NDIS_STATUS_FAILURE;
 if (p->gate_wf_on_ack) p->wf_gated = 1;
 return NDIS_STATUS_SUCCESS;
}
static INT32 AsicSetWPDMA(RTMP_ADAPTER *p, int path, BOOLEAN enable) {
 (void)path; (void)enable; p->pdma_calls++;
 if (p->fail_pdma) return FALSE;
 p->dma = 0; p->busy_left = p->busy_after_pdma; return TRUE;
}
'''

SUFFIX = r'''
static void require(int condition, const char *message) {
 if (!condition) { fprintf(stderr, "FAIL: %s\n", message); exit(1); }
}
static RTMP_ADAPTER fresh(void) {
 RTMP_ADAPTER p = {0};
 p.net_dev = (void *)1; p.chipCap.hif_type = HIF_MT; p.mt7603 = 1;
 p.wr_iot_transition.busy = WR_RADIO_CLOSE;
 p.wr_iot_transition.serial = 42;
 p.flags = fRTMP_ADAPTER_INTERRUPT_ACTIVE;
 p.rqcr = ARB_RQCR_RX_START; p.tqcr0 = 0x55U;
 p.dma = 3;
 return p;
}
int main(void) {
#ifdef LOAD_FW_ONE_TIME
 struct wr_iot_radio_ticket ticket = {WR_RADIO_CLOSE, 42};
 RTMP_ADAPTER p = fresh(); active = &p;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket),
         "LOAD_FW_ONE_TIME must retain fail-closed refusal");
 require(!p.queue_calls && !p.mac_calls && !p.cmd_calls && !p.pdma_calls,
         "LOAD_FW_ONE_TIME refusal mutated device state");
 puts("PASS LOAD_FW_ONE_TIME checked close remains fail-closed before mutation");
 return 0;
#else
 struct wr_iot_radio_ticket ticket = {WR_RADIO_CLOSE, 42};
 struct wr_iot_radio_ticket wrong = {WR_RADIO_CLOSE, 41};
 RTMP_ADAPTER p = fresh(); active = &p;
 require(!wr_iot_mt_radio_off_checked(&p, &wrong), "wrong ticket accepted");
 require(p.cmd_calls == 0, "wrong ticket issued MCU command");
 p = fresh(); active = &p; p.chipCap.hif_type = 0;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket), "unsupported HIF accepted");
 require(!p.queue_calls && !p.mac_calls && !p.cmd_calls,
         "unsupported HIF mutated close state");
 p = fresh(); active = &p;
 require(wr_iot_mt_radio_off_checked(&p, &ticket), "normal close failed");
 require(p.wr_iot_transition.mt_radio_off_stage == 4 && p.cmd_calls == 1 &&
         p.pdma_calls == 1 && p.mac_calls == 2 &&
         p.queue_calls == 1 && p.irq_calls == 1 && !p.records,
         "normal close milestone/call count");

 /* After the radio-off ACK the firmware owns the WF MAC. MediaTek
  * MTPciMlmeRadioOff touches only WPDMA there; WF_ARB is a record. */
 p = fresh(); active = &p; p.gate_wf_on_ack = 1; p.wf_value = 0;
 require(wr_iot_mt_radio_off_checked(&p, &ticket),
         "WF MAC gated after ACK blocked WPDMA stop");
 require(p.wr_iot_transition.mt_radio_off_stage == 4 && p.cmd_calls == 1 &&
         p.pdma_calls == 1 && p.irq_calls == 1 && p.records == 1 &&
         (p.flags & fRTMP_ADAPTER_RADIO_OFF),
         "gated WF close milestone/call count/record");
 p = fresh(); active = &p; p.gate_wf_on_ack = 1; p.wf_value = 0xffffffffU;
 require(wr_iot_mt_radio_off_checked(&p, &ticket),
         "all-ones WF_ARB after ACK blocked WPDMA stop");
 require(p.wr_iot_transition.mt_radio_off_stage == 4 && p.cmd_calls == 1 &&
         p.pdma_calls == 1 && p.records == 1,
         "all-ones WF_ARB close milestone/call count/record");
 p = fresh(); active = &p; p.gate_wf_on_ack = 1;
 p.wf_value = 0; p.busy_after_pdma = 100000;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket),
         "gated WF with busy WPDMA accepted");
 require(p.wr_iot_transition.mt_radio_off_stage == 3 && p.cmd_calls == 1 &&
         !(p.flags & fRTMP_ADAPTER_RADIO_OFF),
         "gated WF with busy WPDMA advanced");
 p.busy_after_pdma = 0;
 require(wr_iot_mt_radio_off_checked(&p, &ticket) && p.cmd_calls == 1,
         "gated WF WPDMA retry failed or replayed MCU");
 p = fresh(); active = &p; p.gate_wf_on_ack = 1; p.fail_dma_read = 1;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket),
         "gated WF with lost WPDMA read accepted");
 require(p.wr_iot_transition.mt_radio_off_stage == 3 && p.cmd_calls == 1,
         "gated WF with lost WPDMA read advanced");
 p = fresh(); active = &p; p.wr_iot_transition.mt_radio_off_stage = 3;
 p.arb = MT_ARB_SCR_RXDIS; p.fail_mac = 1;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket),
         "post-ACK MAC stop request failure accepted");
 require(p.pdma_calls == 0 && p.wr_iot_transition.mt_radio_off_stage == 3,
         "post-ACK MAC stop request failure advanced to PDMA");

 p = fresh(); active = &p; p.fail_mac_write_silent = 1;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket),
         "silent MAC write failure accepted");
 require(p.wr_iot_transition.mt_radio_off_stage == 0 && p.cmd_calls == 0,
         "silent RX write failure advanced to MCU");
 p.fail_mac_write_silent = 0;
 require(wr_iot_mt_radio_off_checked(&p, &ticket),
         "MAC write retry failed");

 /* MT7603 #1601: RQCR read 0x191 after the vendor RX_START clear while
  * ARB_SCR.RXDIS read back set. RX_START is not the stop receipt. */
 p = fresh(); active = &p; p.drop_rx_rqcr_write = 1; p.drop_tx_rqcr_write = 1;
 require(wr_iot_mt_radio_off_checked(&p, &ticket),
         "sticky RX_START blocked close after RXDIS readback and DMA idle");
 require((p.rqcr & ARB_RQCR_RX_START) && p.cmd_calls == 1 &&
         p.pdma_calls == 1 && p.wr_iot_transition.mt_radio_off_stage == 4,
         "sticky RX_START close milestone/call count");

 p = fresh(); active = &p; p.drop_rx_rqcr_write = 1; p.fail_poll = 1;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket),
         "sticky RX_START with busy RX DMA accepted");
 require(p.cmd_calls == 0 && p.wr_iot_transition.mt_radio_off_stage == 1,
         "busy RX DMA after sticky RX_START advanced to MCU");

 p = fresh(); active = &p; p.drop_rx_rqcr_write = 1;
 p.fail_mac_write_silent = 1;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket),
         "sticky RX_START without RXDIS readback accepted");
 require(p.cmd_calls == 0 && p.wr_iot_transition.mt_radio_off_stage == 0,
         "missing RXDIS with sticky RX_START advanced to MCU");

 p = fresh(); active = &p; p.fail_rqcr_read = 1;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket),
         "invalid RX request register readback accepted");
 require(p.cmd_calls == 0 && p.wr_iot_transition.mt_radio_off_stage == 0,
         "invalid RX request readback advanced to MCU");

 p = fresh(); active = &p; p.wr_iot_transition.mt_radio_off_stage = 3;
 p.arb = MT_ARB_SCR_RXDIS; p.fail_mac_write_silent = 1;
 require(wr_iot_mt_radio_off_checked(&p, &ticket),
         "lost post-ACK MAC TX write blocked WPDMA stop");
 require(p.pdma_calls == 1 && p.wr_iot_transition.mt_radio_off_stage == 4 &&
         p.records == 1, "lost post-ACK MAC TX write not recorded");

 p = fresh(); active = &p; p.wr_iot_transition.mt_radio_off_stage = 3;
 p.arb = MT_ARB_SCR_RXDIS; p.rqcr = 0; p.tqcr0 = 0x55U;
 p.drop_tx_tqcr0_write = 1;
 require(wr_iot_mt_radio_off_checked(&p, &ticket),
         "sticky TX queue start blocked WPDMA stop");
 require(p.pdma_calls == 1 && p.wr_iot_transition.mt_radio_off_stage == 4 &&
         p.records == 1, "sticky TX queue start not recorded");

 p = fresh(); active = &p; p.wr_iot_transition.mt_radio_off_stage = 3;
 p.arb = MT_ARB_SCR_RXDIS; p.rqcr = 0; p.tqcr0 = 0;
 p.fail_tqcr0_read = 1;
 require(wr_iot_mt_radio_off_checked(&p, &ticket),
         "all-ones TX queue start after ACK blocked WPDMA stop");
 require(p.pdma_calls == 1 && p.wr_iot_transition.mt_radio_off_stage == 4,
         "all-ones TX queue start did not reach WPDMA stop");

 p = fresh(); active = &p; p.wr_iot_transition.mt_radio_off_stage = 3;
 p.arb = MT_ARB_SCR_RXDIS; p.rqcr = ARB_RQCR_RX_START; p.tqcr0 = 0;
 p.drop_tx_rqcr_write = 1;
 require(wr_iot_mt_radio_off_checked(&p, &ticket),
         "post-ACK sticky RX_START blocked PDMA stop");
 require(p.pdma_calls == 1 && p.wr_iot_transition.mt_radio_off_stage == 4,
         "post-ACK sticky RX_START did not reach checked PDMA stop");

 p = fresh(); active = &p; p.wr_iot_transition.mt_radio_off_stage = 3;
 p.arb = MT_ARB_SCR_RXDIS; p.rqcr = 0; p.tqcr0 = 0;
 p.fail_rqcr_read = 1;
 require(wr_iot_mt_radio_off_checked(&p, &ticket),
         "all-ones post-ACK RX request blocked WPDMA stop");
 require(p.pdma_calls == 1 && p.wr_iot_transition.mt_radio_off_stage == 4,
         "all-ones post-ACK RX request did not reach WPDMA stop");

 p = fresh(); active = &p; p.wr_iot_transition.mt_radio_off_stage = 3;
 p.arb = MT_ARB_SCR_RXDIS; p.fail_arb_read = 1;
 require(wr_iot_mt_radio_off_checked(&p, &ticket),
         "all-ones post-ACK ARB_SCR blocked WPDMA stop");
 require(p.pdma_calls == 1 && p.wr_iot_transition.mt_radio_off_stage == 4,
         "all-ones post-ACK ARB_SCR did not reach WPDMA stop");

 p = fresh(); active = &p; p.fail_poll = 1;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket), "poll failure accepted");
 require(p.wr_iot_transition.mt_radio_off_stage == 1 && p.cmd_calls == 0,
         "poll failure advanced to MCU");
 p.fail_poll = 0;
 require(wr_iot_mt_radio_off_checked(&p, &ticket), "poll retry failed");
 require(p.queue_calls == 1 && p.cmd_calls == 1,
         "poll retry restarted queue or duplicated MCU command");

 p = fresh(); active = &p; p.fail_cmd = 1;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket), "MCU failure accepted");
 require(p.wr_iot_transition.mt_radio_off_stage == 5 && p.cmd_calls == 1,
         "uncertain MCU outcome not retained");
 p.fail_cmd = 0;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket), "uncertain MCU retry accepted");
 require(p.cmd_calls == 1 && p.pdma_calls == 0, "MCU command replayed");

 p = fresh(); active = &p; p.fail_pdma = 1;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket), "PDMA failure accepted");
 require(p.wr_iot_transition.mt_radio_off_stage == 3 && p.cmd_calls == 1,
         "PDMA failure lost MCU progress");
 p.fail_pdma = 0;
 require(wr_iot_mt_radio_off_checked(&p, &ticket), "PDMA retry failed");
 require(p.cmd_calls == 1 && p.pdma_calls == 2, "PDMA retry replayed MCU");

 /* A descriptor finishing after the enables clear keeps busy briefly. */
 p = fresh(); active = &p; p.busy_after_pdma = 5;
 require(wr_iot_mt_radio_off_checked(&p, &ticket),
         "brief WPDMA busy after disable refused close");
 require(p.wr_iot_transition.mt_radio_off_stage == 4 && p.delays == 5 &&
         p.pdma_calls == 1 && p.cmd_calls == 1,
         "brief WPDMA busy wait milestone/call count");

 p = fresh(); active = &p; p.busy_after_pdma = 100000;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket),
         "persistent WPDMA busy accepted");
 require(p.wr_iot_transition.mt_radio_off_stage == 3 && p.cmd_calls == 1 &&
         p.delays == 1000 && !(p.flags & fRTMP_ADAPTER_RADIO_OFF),
         "persistent WPDMA busy was not bounded or advanced");
 p.busy_after_pdma = 0;
 require(wr_iot_mt_radio_off_checked(&p, &ticket),
         "WPDMA busy retry failed");
 require(p.cmd_calls == 1 && p.pdma_calls == 2, "WPDMA busy retry replayed MCU");

 p = fresh(); active = &p; p.fail_arb_read = 1;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket), "invalid ARB read accepted");
 require(p.cmd_calls == 0, "invalid ARB read advanced to MCU");
 p = fresh(); active = &p; p.fail_dma_read = 1;
 require(!wr_iot_mt_radio_off_checked(&p, &ticket), "invalid PDMA read accepted");
 require(p.wr_iot_transition.mt_radio_off_stage == 3 && p.cmd_calls == 1,
         "invalid PDMA read lost command result");
 p.fail_dma_read = 0;
 require(wr_iot_mt_radio_off_checked(&p, &ticket), "PDMA readback retry failed");
 require(p.cmd_calls == 1, "PDMA readback retry replayed MCU");

 puts("PASS checked MT7603 stop: RX readback, post-ACK WPDMA receipt, ordered milestones, fault retention, no MCU replay");
 return 0;
#endif
}
'''


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared-source", type=Path,
                        help="cmm_asic_mt.c from the CI prepared-source artifact")
    args = parser.parse_args()
    prefix = PREFIX
    body = module.CHECKED_OFF
    if args.prepared_source:
        prepared = args.prepared_source.read_text()
        start = prepared.index("BOOLEAN wr_iot_mt_prepare_close_rx(")
        stop = prepared.index("BOOLEAN wr_iot_mt_radio_off_checked(", start)
        end = prepared.index("\n}", stop) + 2
        body = prepared[start:end]
        diagnostics = Path(__file__).with_name("prepare-close-refusal-diagnostics.py")
        edits = next(
            ast.literal_eval(node)["hw_ctrl/cmm_asic_mt.c"]
            for node in ast.walk(ast.parse(diagnostics.read_bytes()))
            if isinstance(node, ast.Dict) and any(
                isinstance(key, ast.Constant) and key.value == "hw_ctrl/cmm_asic_mt.c"
                for key in node.keys
            )
        )
        old, trace = edits[-1]
        if body.count(old) != 2:
            raise SystemExit("Expected one RX refusal before and one after MCU acknowledgement")
        early, late = prepared[start:stop], prepared[stop:end]
        if early.count(old) != 1 or late.count(old) != 1:
            raise SystemExit("RX refusal gates were not in the expected functions")
        post_ack = trace.replace("checked CLOSE: ARB_RQCR", "checked CLOSE post-ACK: ARB_RQCR", 1)
        body = early.replace(old, trace, 1) + late.replace(old, post_ack, 1)
        prefix = prefix.replace(
            "wr_iot_send_radio_off_checked(RTMP_ADAPTER *p) {",
            "wr_iot_send_radio_off_checked(RTMP_ADAPTER *p, "
            "const struct wr_iot_radio_ticket *ticket) {\n (void)ticket;",
            1,
        )
    source = prefix + body + SUFFIX
    with tempfile.TemporaryDirectory(prefix="wr-iot-checked-off-") as directory:
        normal = Path(directory) / "normal"
        load_once = Path(directory) / "load-once"
        for output, flags in ((normal, []), (load_once, ["-DLOAD_FW_ONE_TIME=1"])):
            subprocess.run(
                ["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", *flags,
                 "-x", "c", "-", "-o", str(output)],
                input=source, text=True, check=True,
            )
            result = subprocess.check_output([str(output)], text=True)
            if args.prepared_source and not flags:
                for marker in ("checked CLOSE: ARB_RQCR", "checked CLOSE post-ACK: ARB_RQCR"):
                    if not any(marker in line and "after 50us:" in line
                               for line in result.splitlines()):
                        raise SystemExit("Missing two-sample diagnostic: " + marker)
            print(result, end="")


if __name__ == "__main__":
    main()
