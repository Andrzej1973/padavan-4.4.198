#!/usr/bin/env python3
"""Verify pinned shared service versions in a completed profile ROMFS."""
import argparse
import hashlib
import json
from pathlib import Path
import re

EXPECTED = {
    "inadyn": ("2.13.0", ("bin/inadyn",), (b"In-a-dyn version 2.13.0",)),
    "curl": ("8.24.0", ("usr/bin/curl",), (b"curl/8.24.0", b"curl 8.24.0")),
    "dropbear": ("2026.95", ("usr/bin/dropbearmulti", "usr/sbin/dropbear"),
                 (b"SSH-2.0-dropbear_2026.95", b"2026.95")),
    "tcpdump": ("4.99.7", ("usr/sbin/tcpdump",), (b"version 4.99.7",)),
    "miniupnpd": ("2.3.14", ("usr/bin/miniupnpd",), (b"2.3.14",)),
    "c-ares": ("1.34.9", ("lib/libcares.so.2",), (b"1.34.9",)),
    "ntfs-3g": ("2026.12.17", ("sbin/ntfs-3g",), (b"2026.12.17",)),
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def config_values(path):
    values = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        # Firmware package selectors use both INCLUDE_* and ENABLE_* names.
        # DNSMasq regex is ENABLE_DNSMASQ_REGEX, so dropping ENABLE_* here
        # would silently skip the required PCRE2 runtime check.
        match = re.fullmatch(r"(CONFIG_FIRMWARE_(?:INCLUDE|ENABLE)_[A-Z0-9_]+)=(.*)", line)
        if match:
            values[match.group(1)] = match.group(2)
    return values


def choose_file(root, paths, name):
    for relative in paths:
        path = root / relative
        if path.is_file():
            return path
    raise ValueError(f"ROMFS is missing the {name} executable")


def inspect(root, config):
    root = Path(root)
    values = config_values(config)
    report = {"schema": 1, "success": False, "services": {}, "errors": []}

    def verify_binary(name, enabled=True):
        version, paths, markers = EXPECTED[name]
        if not enabled:
            report["services"][name] = {"enabled": False, "expected_version": version}
            return
        try:
            path = choose_file(root, paths, name)
            data = path.read_bytes()
            if not any(marker in data for marker in markers):
                raise ValueError(f"expected version marker {version} is absent")
            report["services"][name] = {
                "enabled": True,
                "expected_version": version,
                "path": path.relative_to(root).as_posix(),
                "bytes": len(data),
                "sha256": sha256(data),
            }
        except (OSError, ValueError) as error:
            report["services"][name] = {"enabled": True, "expected_version": version, "error": str(error)}
            report["errors"].append(f"{name}: {error}")

    verify_binary("inadyn")
    verify_binary("miniupnpd")
    for name in ("curl", "dropbear", "tcpdump"):
        selector = "CONFIG_FIRMWARE_INCLUDE_" + name.upper()
        verify_binary(name, values.get(selector) == "y")
    verify_binary("c-ares", values.get("CONFIG_FIRMWARE_INCLUDE_DOH") == "y")
    verify_binary("ntfs-3g", all(values.get("CONFIG_FIRMWARE_" + name) == "y"
                                 for name in ("ENABLE_USB", "ENABLE_FUSE", "INCLUDE_NTFS_3G")))

    quic = (values.get("CONFIG_FIRMWARE_INCLUDE_QUIC") == "y"
            or values.get("CONFIG_FIRMWARE_INCLUDE_QUIC_NGTCP2") == "y")
    report["features"] = {"curl_quic": quic}
    if quic:
        try:
            curl = choose_file(root, ("usr/bin/curl",), "curl")
            curl_library = choose_file(root, ("lib/libcurl.so.4", "usr/lib/libcurl.so.4"), "libcurl")
            if b"HTTP3" not in curl.read_bytes() + curl_library.read_bytes():
                raise ValueError("HTTP/3 support marker is absent from the packaged curl")
            report["features"]["curl_quic_verified"] = True
        except (OSError, ValueError) as error:
            report["errors"].append(f"curl QUIC: {error}")
            report["features"]["curl_quic_verified"] = False
    else:
        report["features"]["curl_quic_verified"] = False

    regex = values.get("CONFIG_FIRMWARE_ENABLE_DNSMASQ_REGEX") == "y"
    report["features"]["dnsmasq_regex"] = regex
    # DNSMasq uses PCRE; PCRE2 is a library of Privoxy, which small boards leave out.
    pcre2 = regex and values.get("CONFIG_FIRMWARE_INCLUDE_PRIVOXY") == "y"
    report["features"]["pcre2"] = pcre2
    if regex and not pcre2:
        library = next((path for path in sorted((root / "lib").glob("libpcre.so.*")) if path.is_file()), None)
        if library is None or b"8.45" not in library.read_bytes():
            report["errors"].append("PCRE: DNSMasq regex is enabled without the 8.45 runtime")
    if pcre2:
        candidates = sorted((root / "lib").glob("libpcre2-8.so.*"))
        library = next((path for path in candidates if path.is_file()), None)
        if library is None or b"10.50" not in library.read_bytes():
            report["errors"].append("PCRE2: DNSMasq regex is enabled without the pinned 10.50 runtime")
            report["features"]["pcre2_10_50_verified"] = False
        else:
            report["features"]["pcre2_10_50_verified"] = True
            report["services"]["pcre2"] = {
                "enabled": True,
                "expected_version": "10.50",
                "path": library.relative_to(root).as_posix(),
                "sha256": sha256(library.read_bytes()),
            }
    else:
        report["features"]["pcre2_10_50_verified"] = False

    if values.get("CONFIG_FIRMWARE_INCLUDE_OPENSSL_35") == "y":
        ssl = root / "lib/libssl.so.3"
        crypto = root / "lib/libcrypto.so.3"
        if not ssl.is_file() or not crypto.is_file():
            report["errors"].append("openssl: OpenSSL 3 shared runtime is missing")
            report["services"]["openssl"] = {"enabled": True, "expected_version": "3.5.10", "error": "OpenSSL 3 shared runtime is missing"}
        else:
            data = ssl.read_bytes() + crypto.read_bytes()
            marker = b"OpenSSL 3.5.10"
            if marker not in data:
                report["errors"].append("openssl: OpenSSL 3.5.10 version marker is absent")
                report["services"]["openssl"] = {"enabled": True, "expected_version": "3.5.10", "error": "version marker is absent"}
            else:
                report["services"]["openssl"] = {
                    "enabled": True,
                    "expected_version": "3.5.10",
                    "ssl_sha256": sha256(ssl.read_bytes()),
                    "crypto_sha256": sha256(crypto.read_bytes()),
                }
    else:
        report["services"]["openssl"] = {"enabled": False, "expected_version": "3.5.10"}

    report["success"] = not report["errors"]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("romfs", type=Path)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--board", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = inspect(args.romfs, args.config)
    report["board"] = args.board
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if report["success"]:
        print(f"PASS {args.board}: shared package versions match the release pins")
        return 0
    print("FAIL " + args.board + ": " + "; ".join(report["errors"]))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
