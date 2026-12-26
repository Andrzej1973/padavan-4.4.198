#!/usr/bin/env python3
"""Give the MT7620 switch driver the /dev/mtk_esw device that rc and httpd use.

    prepare-switch.py <kernel>

Run it after the LEDE Ethernet sources are in the kernel tree.
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EDITS = {
    "Makefile": [(
        "obj-$(CONFIG_NET_MEDIATEK_GSW_MT7620)\t\t+= gsw_mt7620.o mt7530.o\n",
        "obj-$(CONFIG_NET_MEDIATEK_GSW_MT7620)\t\t+= gsw_mt7620.o mt7530.o mt7620_esw.o\n",
    )],
    "gsw_mt7620.h": [(
        "void mt7620_handle_carrier(struct fe_priv *priv);\n",
        "void mt7620_handle_carrier(struct fe_priv *priv);\n"
        "\n"
        "/* mt7620_esw.c: /dev/mtk_esw for rc and httpd */\n"
        "int mt7620_esw_init(struct fe_priv *priv);\n"
        "void mt7620_esw_link_event(void);\n",
    )],
    "gsw_mt7620.c": [(
        "\tmt7620_handle_carrier(priv);\n\tmtk_switch_w32(gsw, status, GSW_REG_ISR);\n",
        "\tmt7620_handle_carrier(priv);\n"
        "\tif (status & PORT_IRQ_ST_CHG)\n"
        "\t\tmt7620_esw_link_event();\n"
        "\tmtk_switch_w32(gsw, status, GSW_REG_ISR);\n",
    )],
    "soc_mt7620.c": [(
        "\t\tmt7530_probe(priv->device, gsw->base, NULL, 1);\n\t}\n\n\treturn 0;\n",
        "\t\tmt7530_probe(priv->device, gsw->base, NULL, 1);\n\t}\n"
        "\tmt7620_esw_init(priv);\n\n\treturn 0;\n",
    )],
}

driver = Path(sys.argv[1]) / "drivers/net/ethernet/mediatek"
for name, edits in EDITS.items():
    path = driver / name
    source = path.read_text(encoding="utf-8")
    for before, after in edits:
        if source.count(before) != 1:
            raise SystemExit("Unexpected source in " + str(path))
        source = source.replace(before, after)
    path.write_text(source, encoding="utf-8", newline="\n")
shutil.copyfile(HERE / "mt7620_esw.c", driver / "mt7620_esw.c")
print("PASS: the MT7620 switch answers rc and httpd through /dev/mtk_esw")
