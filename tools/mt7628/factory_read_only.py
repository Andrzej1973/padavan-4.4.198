#!/usr/bin/env python3
"""Make the pinned MT7628 driver use the Factory calibration of the unit, or no radio at all.

    factory_read_only.py <.../wireless/mediatek/mt7628/embedded>

Without this the driver answers an invalid or unreadable Factory with its built-in default
calibration, changes a byte of the MAC address and writes the result to the Factory partition.
stage.py does this for every MT7628 board and image.sh checks the finished module.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

CHECK = Path(__file__).resolve().parent / "factory-check"


def replace(old, new):
    return old, old, new


# For each file: first fragment, last fragment, new text. The last fragment stays unless it is the first.
CHANGES = {
    "common/ee_flash.c": [
        # A write changes the copy in RAM only. The flash is never written.
        ("\t\t/*rt_nv_commit();*/\n", "\t}\n\treturn 0;\n}\n", "\t\t/* The Factory partition of the router is read-only. */\n"),
        ("\tif (!pAd->chipCap.ee_inited)\n\t\treturn;\n\tmemcpy(pAd->eebuf, Data, EEPROM_SIZE);\n", "}\n\n\nstatic NDIS_STATUS rtmp_ee_flash_reset",
         '\tMTWF_LOG(DBG_CAT_ALL, DBG_SUBCAT_ALL, DBG_LVL_ERROR, ("The Factory partition is read-only\\n"));\n'),
        ("static NDIS_STATUS rtmp_ee_flash_reset", "#ifdef LINUX\n/* 0 -- Show ee buffer */", ""),
        ("\t\t\tif (pAd->infType == RTMP_DEV_INF_RBUS)\n", "\t\tcase 2:\n",
         '\t\t\tMTWF_LOG(DBG_CAT_ALL, DBG_SUBCAT_ALL, DBG_LVL_ERROR, ("There is no default calibration\\n"));\n\t\t\treturn FALSE;\n'),
        ("\t\tif (rtmp_ee_flash_reset(pAd, start) != NDIS_STATUS_SUCCESS)\n\t\t{\n\t\t\tMTWF_LOG(DBG_CAT_ALL, DBG_SUBCAT_ALL, DBG_LVL_ERROR, (\"rtmp_ee_init()",
         "\t}\n\n\treturn NDIS_STATUS_SUCCESS;\n}\n\n\nNDIS_STATUS rtmp_nv_init",
         '\t\tpAd->chipCap.ee_inited = 0;\n\t\tMTWF_LOG(DBG_CAT_ALL, DBG_SUBCAT_ALL, DBG_LVL_ERROR, ("No valid MT7628 calibration in Factory\\n"));\n\t\treturn NDIS_STATUS_FAILURE;\n'),
        replace("NDIS_STATUS rtmp_nv_init(RTMP_ADAPTER *pAd)\n",
                "extern int mt_mtd_read_nm_wifi(char *name, loff_t from, size_t len, u_char *buf);\n\nNDIS_STATUS rtmp_nv_init(RTMP_ADAPTER *pAd)\n"),
        ("#ifdef MULTIPLE_CARD_SUPPORT\n\tMTWF_LOG(DBG_CAT_ALL, DBG_SUBCAT_ALL, DBG_LVL_OFF, (\"rtmp_nv_init:pAd->MC_RowID", "\treturn rtmp_ee_flash_init(pAd, pAd->eebuf);",
         '#ifdef MULTIPLE_CARD_SUPPORT\n#error "Several cards would start from a built-in calibration"\n#endif\n'
         '\t/* A failed or short read leaves an EEPROM without a chip ID. */\n'
         '\tmemset(pAd->eebuf, 0xff, EEPROM_SIZE);\n'
         '\tif (mt_mtd_read_nm_wifi("Factory", pAd->flash_offset, 0x400, pAd->eebuf) != 0)\n\t{\n'
         '\t\tpAd->chipCap.ee_inited = 0;\n'
         '\t\tMTWF_LOG(DBG_CAT_ALL, DBG_SUBCAT_ALL, DBG_LVL_ERROR, ("The Factory partition is unreadable\\n"));\n'
         '\t\treturn NDIS_STATUS_FAILURE;\n\t}\n\n'),
    ],
    "common/eeprom.c": [
        replace("\t\tpAd->chipOps.eeinit(pAd);\n#endif /* MULTIPLE_CARD_SUPPORT || WCX_SUPPORT */",
                "\t\tif (pAd->e2pCurMode != E2P_FLASH_MODE || pAd->chipOps.eeinit(pAd) != NDIS_STATUS_SUCCESS)\n"
                "\t\t\treturn FALSE;\n#endif /* MULTIPLE_CARD_SUPPORT || WCX_SUPPORT */"),
        # The private command that loads a file, or the built-in calibration when there is no file.
        ("\tUINT bEnable = simple_strtol(arg, 0, 10);\n\tINT result;\n", "}\n\n\nINT Set_EepromBufferWriteBack_Proc",
         '\tMTWF_LOG(DBG_CAT_ALL, DBG_SUBCAT_ALL, DBG_LVL_ERROR, ("Only the Factory calibration is used\\n"));\n\treturn FALSE;\n'),
    ],
    "common/rtmp_init_inf.c": [
        replace("\tNICReadEEPROMParameters(pAd, (RTMP_STRING *)pDefaultMac);\n",
                "\tif (NICReadEEPROMParameters(pAd, (RTMP_STRING *)pDefaultMac) != TRUE)\n\t\tgoto err7;\n"),
    ],
    "os/linux/rt_linux.c": [
        replace('\tflash_write("Factory",p, a, b);\n',
                '\tprintk(KERN_ERR "mt7628: the Factory partition is read-only\\n");\n'),
    ],
}


def apply(base):
    for name, changes in CHANGES.items():
        path = Path(base) / name
        text = path.read_bytes().decode("latin-1")
        for first, last, new in changes:
            if text.count(first) != 1:
                raise SystemExit(f"{name}: expected one {first[:70]!r}, found {text.count(first)}")
            start = text.index(first)
            end = start + len(first)
            if last != first:
                end = text.index(last, end)
            text = text[:start] + new + text[end:]
        path.write_bytes(text.encode("latin-1"))


def check(base):
    """Run the calibration code of this driver on the host with good and bad Factory contents."""
    with tempfile.TemporaryDirectory() as folder:
        # A copy, because the driver has its own rt_config.h.
        source, program = Path(folder) / "ee_flash.c", Path(folder) / "check"
        source.write_bytes((Path(base) / "common/ee_flash.c").read_bytes())
        subprocess.run(["gcc", "-w", "-DRTMP_FLASH_SUPPORT", "-DLINUX", "-DMT7628", f"-I{CHECK}",
                        str(source), str(CHECK / "main.c"), "-o", str(program)], check=True)
        if subprocess.run([str(program)]).returncode:
            raise SystemExit("The MT7628 driver does not keep the Factory partition read-only")


if __name__ == "__main__":
    apply(sys.argv[1])
    check(sys.argv[1])
