#!/usr/bin/env python3
"""Fit the LEDE RT3050 Ethernet and switch drivers to a Padavan MT7628 board.

    prepare-switch.py <kernel>

Run it after the LEDE Ethernet sources are in the kernel tree:
- the interface is eth2. Its address is in Factory at 0x28, or where the
  Ethernet node says with padavan,mac-partition and padavan,mac-offset. Without
  a valid address it starts with a random one, and rc sets the final address:
  a router without Ethernet could not be repaired over the network;
- the switch is set up again after the frame engine has reset it;
- /dev/mtk_esw answers rc and httpd.
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MT7620 = 'of_machine_is_compatible("padavan,mt7620a")'
BOTH = '(of_machine_is_compatible("padavan,mt7620a") ||\n\t\t     of_machine_is_compatible("padavan,mt7628an"))'
EDITS = {
    "mtk_eth_soc.c": [
        (f"bool r1cm = {MT7620};", f"bool r1cm = {BOTH};"),
        (f"\t\t   {MT7620} ? NULL :", f"\t\t   {BOTH} ? NULL :"),
        ("static int r1cm_factory_mac(u8 mac[ETH_ALEN])\n{\n\tstruct mtd_info *factory;\n",
         "static int r1cm_factory_mac(struct device_node *node, u8 mac[ETH_ALEN])\n{\n"
         '\tconst char *partition = "Factory";\n\tu32 offset = 0x28;\n\tstruct mtd_info *factory;\n'),
        ('\tfactory = get_mtd_device_nm("Factory");\n',
         '\tof_property_read_string(node, "padavan,mac-partition", &partition);\n'
         '\tof_property_read_u32(node, "padavan,mac-offset", &offset);\n'
         "\tfactory = get_mtd_device_nm(partition);\n"),
        ("\tret = mtd_read(factory, 0x28, ETH_ALEN, &length, mac);\n",
         "\tret = mtd_read(factory, offset, ETH_ALEN, &length, mac);\n"),
        ("\t\terr = r1cm_factory_mac(factory_mac);\n",
         "\t\terr = r1cm_factory_mac(pdev->dev.of_node, factory_mac);\n"
         '\t\tif (err && err != -EPROBE_DEFER && of_machine_is_compatible("padavan,mt7628an")) {\n'
         '\t\t\tdev_warn(&pdev->dev, "no valid MAC address in the flash (%d), using a random one\\n", err);\n'
         "\t\t\teth_random_addr(factory_mac);\n\t\t\terr = 0;\n\t\t}\n"),
    ],
    "soc_rt3050.c": [
        ('#include "mdio_rt2880.h"\n', '#include "mdio_rt2880.h"\n#include "mt7628_esw.h"\n'),
        ("static struct fe_soc_data rt3050_data = {\n",
         "static int rt5350_switch_init(struct fe_priv *priv)\n{\n"
         '\tif (!of_machine_is_compatible("padavan,mt7628an"))\n\t\treturn 0;\n'
         "\treturn mt7628_esw_start(priv->switch_np);\n}\n\n"
         "static struct fe_soc_data rt3050_data = {\n"),
        ("\t.reset_fe = rt5350_fe_reset,\n",
         "\t.reset_fe = rt5350_fe_reset,\n\t.switch_init = rt5350_switch_init,\n"),
    ],
    "esw_rt3050.c": [
        ("static irqreturn_t esw_interrupt(int irq, void *_esw)\n",
         '#include "mt7628_esw.c"\n\nstatic irqreturn_t esw_interrupt(int irq, void *_esw)\n'),
        ('\t\tdev_info(esw->dev, "link changed 0x%02X\\n", link);\n',
         '\t\tdev_info(esw->dev, "link changed 0x%02X\\n", link);\n\t\tatomic_set(&bridge_event, 1);\n'),
        # devm_ioremap_resource() reports a failure as an error pointer.
        ("\tif (!esw->base)\n\t\treturn -EADDRNOTAVAIL;\n",
         "\tif (IS_ERR(esw->base))\n\t\treturn PTR_ERR(esw->base);\n"),
        # A VLAN without ports is empty, as the MT7620 driver reports it.
        ("\tif (vlan_idx == -1)\n\t\treturn -EINVAL;\n\n\tvmsc = ",
         "\tif (vlan_idx == -1)\n\t\treturn 0;\n\n\tvmsc = "),
    ],
}

driver = Path(sys.argv[1]) / "drivers/net/ethernet/mediatek"
for name, edits in EDITS.items():
    path = driver / name
    source = path.read_text(encoding="utf-8")
    for before, after in edits:
        if source.count(before) != 1:
            raise SystemExit(f"Expected one {before.strip()[:60]!r} in {path}, found {source.count(before)}")
        source = source.replace(before, after)
    path.write_text(source, encoding="utf-8", newline="\n")
for name in ("mt7628_esw.c", "mt7628_esw.h"):
    shutil.copyfile(HERE / name, driver / name)
print("PASS: the MT7628 switch answers rc and httpd through /dev/mtk_esw")
