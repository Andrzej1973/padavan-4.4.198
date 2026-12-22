#!/usr/bin/env python3
"""Compile and simulate the generated MT7603 RX refusal trace."""
import argparse
import ast
from pathlib import Path
import subprocess
import tempfile

generator = Path(__file__).with_name("prepare-close-refusal-diagnostics.py")
tree = ast.parse(generator.read_bytes())
trace, = (
    node.value for node in ast.walk(tree)
    if isinstance(node, ast.Constant) and isinstance(node.value, str)
    and "MT7603 checked CLOSE: ARB_RQCR RX readback" in node.value
)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--prepared-source", type=Path,
                    help="cmm_asic_mt.c from the isolated CI artifact before or after instrumentation")
args = parser.parse_args()
if args.prepared_source:
    prepared = args.prepared_source.read_text()
    start = prepared.index("BOOLEAN wr_iot_mt_prepare_close_rx(")
    end = prepared.index("BOOLEAN wr_iot_mt_radio_off_checked(", start)
    function = prepared[start:end]
    if function.count(trace) != 1:
        original = "  if (rqcr == 0xffffffffU || (rqcr & ARB_RQCR_RX_START)) return FALSE;"
        if function.count(original) != 1:
            raise SystemExit("Prepared driver RX refusal branch differs from generator")
        function = function.replace(original, trace, 1)
    start = function.index("  RTMP_IO_READ32(pAd, ARB_RQCR, &rqcr);")
    end = function.index("  RTMP_IRQ_LOCK", start)
    trace = function[start:end].replace(
        "  RTMP_IO_READ32(pAd, ARB_RQCR, &rqcr);\n", "", 1
    )

source = r"""
#include <assert.h>
#include <stdio.h>
typedef unsigned int UINT32;
enum { ARB_SCR, ARB_RQCR, MT_WPDMA_GLO_CFG };
#define FALSE 0
#define ARB_RQCR_RX_START 1U
#define KERN_WARNING ""
#define printk_ratelimited printf
static unsigned reads, delays;
#define RTMP_IO_READ32(adapter, reg, out) do { ++reads; *(out)=(adapter)[reg]; } while (0)
static void RtmpusecDelay(unsigned us) { assert(us == 50); ++delays; }
static int prepare_close(unsigned rqcr, unsigned arb, unsigned *pAd)
{
""" + trace + r"""
    return 1;
}
int main(void)
{
    const unsigned rx_disabled = 1U << 9;
    const unsigned dma_busy = 1U << 3;
    unsigned regs[] = {rx_disabled, 0x191, dma_busy};

    assert(!prepare_close(0x191, rx_disabled, regs));
    assert(reads == 4 && delays == 1);
    regs[ARB_RQCR] = 0x190;
    regs[MT_WPDMA_GLO_CFG] = 0;
    assert(!prepare_close(0x191, rx_disabled, regs));
    assert(reads == 8 && delays == 2);
    regs[ARB_SCR] = regs[ARB_RQCR] = regs[MT_WPDMA_GLO_CFG] = ~0U;
    assert(!prepare_close(~0U, rx_disabled, regs));
    assert(reads == 12 && delays == 3);
    assert(prepare_close(0x190, rx_disabled, regs));
    assert(reads == 12 && delays == 3);

    /* Physical WR1200JS #1601: RXDIS set, DMA idle, RX_START still set. */
    regs[ARB_SCR] = 0xb0000201U;
    regs[ARB_RQCR] = 0x00000191U;
    regs[MT_WPDMA_GLO_CFG] = 0x52000875U;
    assert(!prepare_close(regs[ARB_RQCR], regs[ARB_SCR], regs));
    assert(reads == 16 && delays == 4);
    return 0;
}
"""

marker = "MT7603 checked CLOSE: ARB_RQCR"
for stage_marker in (marker, "MT7603 checked CLOSE post-ACK: ARB_RQCR"):
    with tempfile.TemporaryDirectory(prefix="mt7603-close-rx-trace-") as tmp:
        binary = Path(tmp) / "check"
        subprocess.run(
            ["cc", "-std=gnu89", "-Wall", "-Wextra", "-Werror",
             "-fsanitize=address,undefined", "-fno-pie", "-no-pie",
             "-x", "c", "-", "-o", str(binary)],
            input=source.replace(marker, stage_marker), text=True, check=True,
        )
        output = subprocess.check_output([str(binary)], text=True)
        assert output.count(stage_marker) == 4, output
        for expected in (
            "after 50us: RQCR 00000191 SCR 00000200 DMA 00000008",
            "after 50us: RQCR 00000190 SCR 00000200 DMA 00000000",
            "after 50us: RQCR ffffffff SCR ffffffff DMA ffffffff",
            "after 50us: RQCR 00000191 SCR b0000201 DMA 52000875",
        ):
            if expected not in output:
                raise SystemExit("Missing diagnostic sample: " + expected)

print("PASS both log stages: persistent, delayed, invalid and already-clear RX paths")
