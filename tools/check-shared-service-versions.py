#!/usr/bin/env python3
"""Test the profile-ROMFS service version gate and profile-disabled packages."""
import importlib.util
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("service_versions", ROOT / "tools/verify-shared-service-versions.py")
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


def put(root, relative, contents):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(contents)


with tempfile.TemporaryDirectory(prefix="service-version-check-") as temporary:
    root = Path(temporary)
    config = root / "effective.config"
    config.write_text(
        "CONFIG_FIRMWARE_INCLUDE_OPENSSL_35=y\n"
        "CONFIG_FIRMWARE_INCLUDE_CURL=y\n"
        "CONFIG_FIRMWARE_INCLUDE_DROPBEAR=y\n"
        "CONFIG_FIRMWARE_INCLUDE_TCPDUMP=y\n"
        "CONFIG_FIRMWARE_INCLUDE_QUIC=y\n"
        "CONFIG_FIRMWARE_INCLUDE_DOH=y\n"
        "CONFIG_FIRMWARE_ENABLE_USB=y\n"
        "CONFIG_FIRMWARE_ENABLE_FUSE=y\n"
        "CONFIG_FIRMWARE_INCLUDE_NTFS_3G=y\n"
        "CONFIG_FIRMWARE_ENABLE_DNSMASQ_REGEX=y\n"
        "CONFIG_FIRMWARE_INCLUDE_PRIVOXY=y\n"
    )
    put(root, "romfs/bin/inadyn", b"In-a-dyn version 2.13.0\n")
    put(root, "romfs/usr/bin/curl", b"curl/8.24.0 MIPS build\n")
    put(root, "romfs/usr/bin/dropbearmulti", b"SSH-2.0-dropbear_2026.95\n")
    put(root, "romfs/usr/sbin/tcpdump", b"%s version 4.99.7\n\0")
    put(root, "romfs/usr/bin/miniupnpd", b"2.3.14\0")
    put(root, "romfs/lib/libcares.so.2", b"1.34.9\0")
    put(root, "romfs/sbin/ntfs-3g", b"ntfs-3g 2026.12.17\0")
    put(root, "romfs/lib/libssl.so.3", b"OpenSSL 3.5.10")
    put(root, "romfs/lib/libcrypto.so.3", b"OpenSSL 3.5.10")
    put(root, "romfs/lib/libcurl.so.4", b"libcurl/8.24.0 HTTP3 nghttp2 nghttp3 ngtcp2")
    put(root, "romfs/lib/libpcre2-8.so.0", b"PCRE2_10.50 10.50 2026-12-14")
    report = module.inspect(root / "romfs", config)
    assert report["success"] is True, report
    assert report["features"]["dnsmasq_regex"] is True, report
    assert report["features"]["pcre2_10_50_verified"] is True, report

    put(root, "romfs/lib/libcares.so.2", b"1.32.3\0")
    report = module.inspect(root / "romfs", config)
    assert report["success"] is False and "c-ares" in report["errors"][0], report
    put(root, "romfs/lib/libcares.so.2", b"1.34.9\0")

    (root / "romfs/lib/libpcre2-8.so.0").unlink()
    report = module.inspect(root / "romfs", config)
    assert report["success"] is False and report["features"]["pcre2_10_50_verified"] is False, report
    assert any("PCRE2" in error for error in report["errors"]), report
    put(root, "romfs/lib/libpcre2-8.so.0", b"PCRE2 10.49")
    report = module.inspect(root / "romfs", config)
    assert report["success"] is False and report["features"]["pcre2_10_50_verified"] is False, report
    assert any("PCRE2" in error for error in report["errors"]), report

    # Without Privoxy there is no PCRE2, and DNSMasq needs its own PCRE.
    selected = config.read_text()
    config.write_text(selected.replace("CONFIG_FIRMWARE_INCLUDE_PRIVOXY=y\n", ""))
    report = module.inspect(root / "romfs", config)
    assert report["success"] is False and any("PCRE:" in error for error in report["errors"]), report
    put(root, "romfs/lib/libpcre.so.1", b"8.45 2021-06-15\0")
    report = module.inspect(root / "romfs", config)
    assert report["success"] is True and report["features"]["pcre2"] is False, report
    assert "pcre2" not in report["services"], report
    config.write_text(selected)

    put(root, "romfs/bin/inadyn", b"In-a-dyn version 2.12.0\n")
    report = module.inspect(root / "romfs", config)
    assert report["success"] is False and "inadyn" in report["errors"][0]

    config.write_text(
        "CONFIG_FIRMWARE_INCLUDE_OPENSSL_35=y\n"
        "CONFIG_FIRMWARE_INCLUDE_CURL=y\n"
        "CONFIG_FIRMWARE_INCLUDE_DROPBEAR=y\n"
        "# CONFIG_FIRMWARE_INCLUDE_QUIC is not set\n"
        "# CONFIG_FIRMWARE_ENABLE_DNSMASQ_REGEX is not set\n"
        "# CONFIG_FIRMWARE_INCLUDE_TCPDUMP is not set\n"
    )
    put(root, "romfs/bin/inadyn", b"In-a-dyn version 2.13.0\n")
    (root / "romfs/usr/sbin/tcpdump").unlink()
    report = module.inspect(root / "romfs", config)
    assert report["success"] is True and report["services"]["tcpdump"]["enabled"] is False

print("PASS pinned Inadyn, curl, Dropbear, tcpdump, MiniUPnPd, c-ares, NTFS-3G and OpenSSL ROMFS version gates")
