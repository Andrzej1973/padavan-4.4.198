#!/usr/bin/env python3
"""Show that no known firmware write of the TL-WR840N v4 reaches data of the unit.

The stock loader keeps its TFTP recovery as one command string. This check
takes the string from the archived loader, runs it on a model of the 8 MiB
flash and compares every partition of the probe device tree before and after.
It covers the erase and copy addresses, not the execution on a router.
"""
import functools
import hashlib
import re
import sys
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tplink_image

DTS = ROOT / "tools/mt7628/dts/mt7628an-tl-wr840n-v4-probe.dts"
MATERIALS = ROOT / ".internal/firmware/reference/router-archives/WR840N-reference-materials"
STOCK_UPDATE = MATERIALS / "TP-Link/TL-WR840N-V4/firmware/stock/TL-WR840Nv4_RU_0.9.1_3.16_up_boot_170407_rel44306.bin"
STOCK_LOADER_SHA256 = "bbe40804086a54b03f906f13a394cef4615de046d34e2d9933e1eeb5a48b5af1"
FOREIGN_LOADERS = MATERIALS / "TP-Link/TL-WR840N-V4/bootloaders/uboot/modified-v4-v5"
RECOVERY = "openwrt-ramips-mt76x8-tl-wr840n-v4-squashfs-tftp-recovery.bin"
RECOVERY_SHA256 = "ba721ff951ef6bd5df2c9b88f5a5514b0d3f3a72b66c1517c026a96fdba3e540"

FLASH = 0x800000
SECTOR = 0x10000
# Padavan keeps its settings in the last 256 KiB of the stock firmware area.
STORAGE = range(0x780000, 0x7c0000)
LAYOUT = {
    "Bootloader": (0x000000, 0x020000), "firmware": (0x020000, 0x7a0000), "Config": (0x7c0000, 0x010000),
    "Romfile": (0x7d0000, 0x010000), "Rom": (0x7e0000, 0x010000), "Factory": (0x7f0000, 0x010000),
}
MAC = range(0x7df100, 0x7df106)
EEPROM = range(0x7f0000, 0x7f0400)
NUMBER = rb"(0x[0-9a-f]+)"
COMMAND = re.compile(rb"tftp " + NUMBER + rb" tp_recovery\.bin;erase tplink " + NUMBER + b" " + NUMBER
                     + rb";cp\.b " + NUMBER + b" " + NUMBER + b" " + NUMBER + rb"\0")
# The candidate values of a WR840N v4 recipe. The catalog has none while the port is a probe.
CANDIDATE = {
    "image_format": "tplink-v3", "limit": STORAGE.start - 0x20000,
    "tplink": {"hw_id": "0x08400004", "hw_rev": "0x1", "hw_ver_add": "0x4", "flash_offset": "0x20000",
               "fw_length": "0x7a0000", "protected_from": "0x7c0000", "recovery_prefix_byte": "0x0"},
}


class Unsafe(Exception):
    pass


def partitions(text):
    """The flash map of the device tree, which has to cover the flash without a gap."""
    found = {label: (int(start, 16), int(size, 16)) for label, start, size in re.findall(
        r'partition@[0-9a-f]+ \{\s*label = "(\w+)";\s*reg = <(0x[0-9a-f]+) (0x[0-9a-f]+)>;\s*read-only;', text)}
    if found != LAYOUT or len(re.findall(r"partition@", text)) != len(LAYOUT):
        raise Unsafe("the partitions of the device tree differ from the retail map")
    end = 0
    for start, size in found.values():
        if start != end or start % SECTOR or size % SECTOR:
            raise Unsafe("the partitions have a gap or split an erase block")
        end = start + size
    if end != FLASH:
        raise Unsafe("the partitions do not cover the flash")
    return found


def recovery_command(loader):
    found = COMMAND.findall(loader)
    if len(found) != 1:
        raise Unsafe("the loader has no single recovery command")
    return [int(value, 16) for value in found[0]]


def sectors(start, size):
    return range(start // SECTOR * SECTOR, -(-(start + size) // SECTOR) * SECTOR)


def recover(flash, command, image):
    """Erase whole sectors, then program them from the received file. NOR programming only clears bits."""
    ram, erase, erase_size, source, target, size = command
    allowed = range(LAYOUT["firmware"][0], sum(LAYOUT["firmware"]))
    for area in (sectors(erase, erase_size), range(target, target + size)):
        if area.start < allowed.start or area.stop > allowed.stop:
            raise Unsafe(f"write of [{area.start:#x}, {area.stop:#x}) leaves the firmware partition")
    # cp.b has a fixed length. Behind a short file it would program whatever the RAM holds.
    if source < ram or len(image) != source - ram + size:
        raise Unsafe("the file does not fill the area that the loader programs")
    area = sectors(erase, erase_size)
    flash[area.start:area.stop] = b"\xff" * len(area)
    data = image[source - ram:]
    old = int.from_bytes(flash[target:target + size], "big")
    flash[target:target + size] = (old & int.from_bytes(data, "big")).to_bytes(size, "big")


@functools.lru_cache(maxsize=None)
def unit():
    """A flash in which every block is different, as a stand-in for the data of one router."""
    return b"".join(hashlib.sha256(b"WR840N%d" % i).digest() for i in range(FLASH // 32))


def check_recovery(command, image):
    before, after = unit(), bytearray(unit())
    recover(after, command, image)
    for name, (start, size) in LAYOUT.items():
        if name != "firmware" and after[start:start + size] != before[start:start + size]:
            raise Unsafe(f"recovery changed {name}")
    for area in (MAC, EEPROM):
        if after[area.start:area.stop] != before[area.start:area.stop]:
            raise Unsafe("recovery changed the MAC address or the calibration")
    start, size = LAYOUT["firmware"]
    if after[start:start + size] != image[start:]:
        raise Unsafe("the firmware partition differs from the recovery file")
    return after


def refuse(what, reason, function, *arguments):
    try:
        function(*arguments)
    except (Unsafe, SystemExit) as error:
        if reason in str(error):
            return
        raise SystemExit(f"WR840N write boundaries: refused {what} for another reason: {error}")
    raise SystemExit("WR840N write boundaries: accepted " + what)


def verified(data, digest, what):
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit("WR840N write boundaries: unexpected " + what)
    return data


def main():
    text = DTS.read_text(encoding="utf-8")
    partitions(text)
    loader = verified(STOCK_UPDATE.read_bytes()[0x200:0x20200], STOCK_LOADER_SHA256, "stock loader")
    command = recovery_command(loader)
    with zipfile.ZipFile(MATERIALS / "mtk_openwrt.zip") as source:
        historical = verified(source.read(RECOVERY), RECOVERY_SHA256, "historical recovery file")
    check_recovery(command, historical)

    # The recovery file that the Builder would write for the largest image it admits.
    with mock.patch.object(tplink_image, "board", lambda product: CANDIDATE):
        largest = bytes(range(1, 256)) * (CANDIDATE["limit"] // 255 + 1)
        update = largest[:CANDIDATE["limit"]]
        candidate = tplink_image.recovery(update, "TL_WR840N-V4")
    flash = check_recovery(command, candidate)
    # Recovery clears the Padavan settings. An update from the web page has to end before them.
    if flash[STORAGE.start:STORAGE.stop] != b"\xff" * len(STORAGE):
        raise SystemExit("WR840N write boundaries: recovery does not clear the Padavan settings")
    if LAYOUT["firmware"][0] + len(update) != STORAGE.start:
        raise SystemExit("WR840N write boundaries: the largest update does not end at the settings")

    refuse("a writable Factory partition", "differ from the retail map", partitions, re.sub(
        r'(label = "Factory";\s*reg = <[^>]+>;)\s*read-only;', r"\1", text))
    refuse("a firmware partition that covers Config", "differ from the retail map", partitions,
           text.replace("0x020000 0x7a0000", "0x020000 0x7b0000"))
    # These loaders are for a larger flash or for the v5 layout. Their recovery erases Config or Factory of a v4.
    for name in ("uboot_840v4_16mb.bin", "uboot_840v5_8mb.bin", "uboot_840v5_16mb.bin"):
        foreign = recovery_command((FOREIGN_LOADERS / name).read_bytes())
        start = LAYOUT["firmware"][0]
        refuse("the recovery of " + name, "leaves the firmware partition", check_recovery, foreign,
               historical[:start] + historical[start:].ljust(foreign[5], b"\xff"))
    refuse("an update renamed to a recovery file", "does not fill the area", check_recovery, command, update)
    refuse("a cut recovery file", "does not fill the area", check_recovery, command, historical[:-1])
    refuse("an erase length that rounds up into Config", "leaves the firmware partition", check_recovery,
           [*command[:2], command[2] + 1, *command[3:]], historical)
    facts = {**CANDIDATE, "tplink": {**CANDIDATE["tplink"], "fw_length": "0x7b0000"}}
    with mock.patch.object(tplink_image, "board", lambda product: facts):
        refuse("a recipe that reaches Config", "reaches the settings or the calibration",
               tplink_image.layout, "TL_WR840N-V4")
    print("PASS: TL-WR840N v4 recovery writes stay in the firmware partition; "
          "Bootloader, Config, Romfile, Rom and Factory are unchanged")


if __name__ == "__main__":
    main()
