#!/usr/bin/env python3
"""Join the Band Steering code of the MT7628 and MT7610E drivers to the service.

    prepare-steering.py <drivers/net/wireless/mediatek of the kernel> <folder with protocol-layout.h>

stage.py runs it for an MT7628 board with two radios that does not exclude
WR_BAND_STEERING. Both drivers keep their own vendor code:
- MT7628 has the generation of MT7612E: the same 32-byte message and action
  numbers, so the service drives it with the MT76X2 protocol;
- MT7610E has the older one, protocol MT7610.

Added is what tools/band-steering gives the drivers of WR1200JS and the service
relies on: grant queries, a confirmed OFF also before the first start, a
checked copy of the request, and only the main network takes part. The probe
requests of MT7610E are no longer reported: the service has 64 places, and the
neighbours' phones fill them.

Finally steering-check runs both prepared files against the service.
"""
import argparse
import hashlib
import importlib.util
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent / "band-steering"
MT7628 = "mt7628/embedded"
# The files that this script changes or relies on, as reviewed. The MT7610E steering file is
# compared by prepare-mt7610-grant-readback.py.
REVIEWED = {
    f"{MT7628}/ap/ap_band_steering.c": "bca9daedc04603e298206e90fee2d1adf567c316f368cf4f66f5d8b7efe69e74",
    f"{MT7628}/ap/ap_auth.c": "2ce7a0f5c6ed95338a3b5c61faeee16c61a993a5cdaf55e0d6f394a866d7b421",
    f"{MT7628}/include/band_steering.h": "3739237487335cf047dff8a012c49ffed29838d580723a4b9dc237757991f761",
    f"{MT7628}/include/band_steering_def.h": "3adfc744f0db84fa2c77d586f46c3f84e2462447fcff46efb6412bcc46249a9d",
    "mt7610/ap/ap_auth.c": "f43c5d1a9eadbeb807fb278afbb32720458d33576b4eda51009ddc47f63e8c26",
    "mt7610/include/band_steering.h": "c780d0985234bbe8e5c2e7f376a35ef0c9648679b704833107513fd3609c70a9",
    "mt7610/include/band_steering_def.h": "33ff609bf2b173a63822d7df8f8f623eac0c72661416a26647d32fe071e9dcb3",
}
REQUEST = "INT BndStrg_MsgHandle("
# Of the prepared MT7612E driver, whose function this script copies.
REQUEST_PREPARED = ("request.Action != BNDSTRG_ONOFF",
                    "if (copy_from_user(&msg, wrq->u.data.pointer, wrq->u.data.length))")
HANDLER = "static VOID D_MsgHandle("
MESSAGE_CHECK = """/* The service speaks the MT76X2 protocol with this driver. */
typedef char wr_mt7628_message_abi[
	sizeof(BNDSTRG_MSG) == 32 &&
	__builtin_offsetof(BNDSTRG_MSG, ReturnCode) == 1 &&
	__builtin_offsetof(BNDSTRG_MSG, TalbeIndex) == 2 &&
	__builtin_offsetof(BNDSTRG_MSG, OnOff) == 3 &&
	__builtin_offsetof(BNDSTRG_MSG, Band) == 4 &&
	__builtin_offsetof(BNDSTRG_MSG, b2GInfReady) == 5 &&
	__builtin_offsetof(BNDSTRG_MSG, b5GInfReady) == 6 &&
	__builtin_offsetof(BNDSTRG_MSG, Rssi) == 7 &&
	__builtin_offsetof(BNDSTRG_MSG, FrameType) == 12 &&
	__builtin_offsetof(BNDSTRG_MSG, Time) == 16 &&
	__builtin_offsetof(BNDSTRG_MSG, Addr) == 24 ? 1 : -1];

"""
# OFF is answered also when the driver is already off; ON is not repeated.
CONFIRMED_OFF = (("\tBNDSTRG_MSG msg;\n", "\tBNDSTRG_MSG msg = { 0 };\n"),
                 ("\tif (!(table->bEnabled ^ enable))\n", "\tif (!(table->bEnabled ^ enable) && enable)\n"))
AUTH_CALL = "\tBND_STRG_CHECK_CONNECTION_REQ(\tpAd,\n\t\t\t\t\t\t\t\t\t\tNULL, \n"


def fail(message):
    raise SystemExit("MT7628 Band Steering: " + message)


def once(text, old, new):
    if text.count(old) != 1:
        fail(f"expected one {old.strip()[:60]!r}, found {text.count(old)}")
    return text.replace(old, new)


def function(text, declaration):
    """The definition that starts a line with this text."""
    if text.count("\n" + declaration) != 1:
        fail("expected one definition of " + declaration)
    start = text.index("\n" + declaration) + 1
    return text[start:text.index("\n}\n", start) + 3]


def confirmed_off(text, request):
    """The two functions that are the same in both drivers."""
    enable = function(text, "INT BndStrg_Enable(")
    changed = enable
    for old, new in CONFIRMED_OFF:
        changed = once(changed, old, new)
    return once(once(text, enable, changed), function(text, REQUEST), request)


def prepare(wireless):
    texts = {}
    for name, digest in REVIEWED.items():
        raw = (wireless / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            fail(name + " differs from the reviewed source")
        texts[name] = raw.decode("utf-8")
    request = function((wireless / "mt76x2/ap/ap_band_steering.c").read_text(encoding="utf-8"), REQUEST)
    if any(request.count(token) != 1 for token in REQUEST_PREPARED):
        fail("the MT7612E driver does not have the extensions of the service")

    name = f"{MT7628}/ap/ap_band_steering.c"
    text = confirmed_off(texts[name], request)
    spec = importlib.util.spec_from_file_location("grant_readback", SERVICE / "prepare-grant-readback.py")
    grants = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(grants)
    text = once(text, "\t\tcase CLI_ADD:", grants.LEGACY_CASE + "\t\tcase CLI_ADD:")
    texts[name] = once(text, "\n" + HANDLER, "\n" + MESSAGE_CHECK + HANDLER)
    # The call for probe requests keeps NULL, as in the MT7612E driver: only authentication is steered.
    name = f"{MT7628}/include/band_steering.h"
    text = once(texts[name], "{\t\\\n\tCHAR Rssi[3] = {0};\t\\\n",
                "{\t\\\n\tstruct wifi_dev *wr_bss_wdev = (_wdev); \\\n\tCHAR Rssi[3] = {0};\t\\\n")
    texts[name] = once(text, "*_pRet = BndStrg_CheckConnectionReq(",
                       "*_pRet = (!wr_bss_wdev || wr_bss_wdev->func_idx != MAIN_MBSSID) ? TRUE : BndStrg_CheckConnectionReq(")
    name = f"{MT7628}/ap/ap_auth.c"
    texts[name] = once(texts[name], AUTH_CALL, AUTH_CALL.replace("NULL", "wdev"))

    subprocess.run([sys.executable, "-B", str(SERVICE / "prepare-mt7610-grant-readback.py"), str(wireless / "mt7610")],
                   check=True)
    name = "mt7610/ap/ap_band_steering.c"
    texts[name] = confirmed_off((wireless / name).read_text(encoding="utf-8"), request)
    name = "mt7610/include/band_steering.h"
    text = once(texts[name], "{\t\\\n\tCHAR Rssi[3] = {0};\t\\\n",
                "{\t\\\n\tMULTISSID_STRUCT *wr_bss = (_wdev); \\\n\tCHAR Rssi[3] = {0};\t\\\n")
    texts[name] = once(text, "\tBndStrg_CheckConnectionReq( _pAd, \t\t\t\\\n",
                       "\tif (wr_bss == &(_pAd)->ApCfg.MBSSID[MAIN_MBSSID]) \\\n"
                       "\t\tBndStrg_CheckConnectionReq( _pAd, \t\t\t\\\n")
    name = "mt7610/ap/ap_auth.c"
    texts[name] = once(texts[name], AUTH_CALL, AUTH_CALL.replace("NULL", "&pAd->ApCfg.MBSSID[apidx]"))
    for name, text in texts.items():
        (wireless / name).write_text(text, encoding="utf-8", newline="\n")


def check(wireless, layout):
    """Compile both driver files for the host and let the service steer clients through them."""
    source = HERE / "steering-check"
    flags = ["-std=gnu11", "-g", "-O1", "-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
    with tempfile.TemporaryDirectory() as work:
        for name, folder in (("mt7628", wireless / MT7628), ("mt7610", wireless / "mt7610")):
            bands = re.findall(r"^#define (BAND_(?:24G|5G))\s+(\d)\s*$",
                               (folder / "include/rtmp_def.h").read_text(encoding="utf-8", errors="replace"), re.M)
            if len(bands) != 2:
                fail("the band numbers of the driver " + name)
            subprocess.run(["gcc", *flags, "-w", "-Werror=implicit-function-declaration", "-shared", "-fPIC",
                            "-DBAND_STEERING", "-DDOT11_N_SUPPORT", f"-DDRIVER_{name.upper()}",
                            *(f"-D{band}={number}" for band, number in bands),
                            f"-I{source}", f"-I{folder / 'include'}", f'-DSTEERING_SOURCE="{folder / "ap/ap_band_steering.c"}"',
                            str(source / "driver.c"), "-o", f"{work}/{name}.so"], check=True)
        subprocess.run(["gcc", *flags, "-Wall", "-Wextra", "-Werror", f"-I{SERVICE}", f"-I{layout}", str(source / "pair.c"),
                        *(str(SERVICE / f"{name}.c") for name in
                          "protocol events session clients aging policy grants coordinator".split()),
                        "-ldl", "-o", f"{work}/pair"], check=True)
        subprocess.run([f"{work}/pair", f"{work}/mt7628.so", f"{work}/mt7610.so"], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("wireless", type=Path)
    parser.add_argument("layout", type=Path)
    args = parser.parse_args()
    prepare(args.wireless.resolve())
    check(args.wireless.resolve(), args.layout.resolve())
    print("PASS: the MT7628 and MT7610E drivers work with the Band Steering service")
