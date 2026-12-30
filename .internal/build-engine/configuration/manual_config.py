#!/usr/bin/env python3
"""Resolve safe, commit-pinned firmware service-selector overrides for Builder."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath

REGISTRY_PATH = ".internal/firmware/boards/boards.json"
CUSTOM_CONFIG_ROOT = ".internal/firmware/boards/custom"
MAX_OVERRIDE_BYTES = 32768

SELECTOR = re.compile(r"^(CONFIG_FIRMWARE_(?:INCLUDE|ENABLE)_[A-Z0-9_]+)=(y|n)$")
ACTIVE_SELECTOR = re.compile(r"^(CONFIG_FIRMWARE_(?:INCLUDE|ENABLE)_[A-Z0-9_]+)=(y|n)$")
DISABLED_SELECTOR = re.compile(r"^# (CONFIG_FIRMWARE_(?:INCLUDE|ENABLE)_[A-Z0-9_]+) is not set$")
COMMENTED_SELECTOR = re.compile(r"^#\s*(CONFIG_FIRMWARE_(?:INCLUDE|ENABLE)_[A-Z0-9_]+)=(?:y|n)$")
PRODUCT_ID = re.compile(r'^CONFIG_FIRMWARE_PRODUCT_ID="([^"]+)"$')

RESERVED_SELECTORS = {
    "CONFIG_FIRMWARE_ENABLE_USB",
    "CONFIG_FIRMWARE_INCLUDE_SQM",
}

SUPPORTED_MANUAL_SELECTORS = frozenset({
    "CONFIG_FIRMWARE_ENABLE_DNSMASQ_REGEX",
    "CONFIG_FIRMWARE_ENABLE_EXFAT",
    "CONFIG_FIRMWARE_ENABLE_EXT2",
    "CONFIG_FIRMWARE_ENABLE_EXT3",
    "CONFIG_FIRMWARE_ENABLE_EXT4",
    "CONFIG_FIRMWARE_ENABLE_FAT",
    "CONFIG_FIRMWARE_ENABLE_FUSE",
    "CONFIG_FIRMWARE_ENABLE_IPV6",
    "CONFIG_FIRMWARE_ENABLE_SWAP",
    "CONFIG_FIRMWARE_INCLUDE_AMNEZIAWG",
    "CONFIG_FIRMWARE_INCLUDE_AUDIO",
    "CONFIG_FIRMWARE_INCLUDE_CURL",
    "CONFIG_FIRMWARE_INCLUDE_DDNS_SSL",
    "CONFIG_FIRMWARE_INCLUDE_DOH",
    "CONFIG_FIRMWARE_INCLUDE_DROPBEAR",
    "CONFIG_FIRMWARE_INCLUDE_DROPBEAR_FAST_CODE",
    "CONFIG_FIRMWARE_INCLUDE_EAP_PEAP",
    "CONFIG_FIRMWARE_INCLUDE_EOIP",
    "CONFIG_FIRMWARE_INCLUDE_FS_TOOLS",
    "CONFIG_FIRMWARE_INCLUDE_HID",
    "CONFIG_FIRMWARE_INCLUDE_HTTPS",
    "CONFIG_FIRMWARE_INCLUDE_IFB",
    "CONFIG_FIRMWARE_INCLUDE_IMQ",
    "CONFIG_FIRMWARE_INCLUDE_IPERF3",
    "CONFIG_FIRMWARE_INCLUDE_IPSET",
    "CONFIG_FIRMWARE_INCLUDE_LANG_RU",
    "CONFIG_FIRMWARE_INCLUDE_LANG_UK",
    "CONFIG_FIRMWARE_INCLUDE_LUA",
    "CONFIG_FIRMWARE_INCLUDE_NDISC6_RDISC6",
    "CONFIG_FIRMWARE_INCLUDE_NTFS_3G",
    "CONFIG_FIRMWARE_INCLUDE_OPENSSL_35",
    "CONFIG_FIRMWARE_INCLUDE_OPENSSL_EC",
    "CONFIG_FIRMWARE_INCLUDE_OPENSSL_EXE",
    "CONFIG_FIRMWARE_INCLUDE_PRIVOXY",
    "CONFIG_FIRMWARE_INCLUDE_QOS",
    "CONFIG_FIRMWARE_INCLUDE_QRENCODE",
    "CONFIG_FIRMWARE_INCLUDE_QUIC",
    "CONFIG_FIRMWARE_INCLUDE_SFE",
    "CONFIG_FIRMWARE_INCLUDE_SHADOWSOCKS",
    "CONFIG_FIRMWARE_INCLUDE_SOCAT",
    "CONFIG_FIRMWARE_INCLUDE_SQM",
    "CONFIG_FIRMWARE_INCLUDE_SSLOCAL",
    "CONFIG_FIRMWARE_INCLUDE_SSREDIR",
    "CONFIG_FIRMWARE_INCLUDE_SSSERVER",
    "CONFIG_FIRMWARE_INCLUDE_STUBBY",
    "CONFIG_FIRMWARE_INCLUDE_TCPDUMP",
    "CONFIG_FIRMWARE_INCLUDE_TPROXY",
    "CONFIG_FIRMWARE_INCLUDE_TTYD",
    "CONFIG_FIRMWARE_INCLUDE_U2EC",
    "CONFIG_FIRMWARE_INCLUDE_USBIP",
    "CONFIG_FIRMWARE_INCLUDE_UVC",
    "CONFIG_FIRMWARE_INCLUDE_VENDOR_LOGO",
    "CONFIG_FIRMWARE_INCLUDE_VLMCSD",
    "CONFIG_FIRMWARE_INCLUDE_WIREGUARD",
    "CONFIG_FIRMWARE_INCLUDE_WPAD",
    "CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING",
    "CONFIG_FIRMWARE_INCLUDE_XFRM",
    "CONFIG_FIRMWARE_INCLUDE_ZAPRET2",
    "CONFIG_FIRMWARE_INCLUDE_ZEROTIER",
    "CONFIG_FIRMWARE_INCLUDE_ZRAM",
})

USB_REQUIRED_SELECTORS = {
    "CONFIG_FIRMWARE_INCLUDE_AUDIO",
    "CONFIG_FIRMWARE_INCLUDE_HID",
    "CONFIG_FIRMWARE_INCLUDE_LPRD",
    "CONFIG_FIRMWARE_INCLUDE_NTFS_3G",
    "CONFIG_FIRMWARE_INCLUDE_U2EC",
    "CONFIG_FIRMWARE_INCLUDE_USBIP",
    "CONFIG_FIRMWARE_INCLUDE_UVC",
}

# These relationships are explicit in the maintained firmware recipes/configs.
# More complex package/link closure is checked against the compiled image by CI.
DEPENDENCIES = {
    "CONFIG_FIRMWARE_INCLUDE_AMNEZIAWG": ("CONFIG_FIRMWARE_INCLUDE_WIREGUARD",),
    "CONFIG_FIRMWARE_INCLUDE_DDNS_SSL": (
        "CONFIG_FIRMWARE_INCLUDE_CURL",
        "CONFIG_FIRMWARE_INCLUDE_OPENSSL_35",
    ),
    "CONFIG_FIRMWARE_INCLUDE_DOH": ("CONFIG_FIRMWARE_INCLUDE_OPENSSL_35",),
    "CONFIG_FIRMWARE_INCLUDE_DROPBEAR_FAST_CODE": ("CONFIG_FIRMWARE_INCLUDE_DROPBEAR",),
    "CONFIG_FIRMWARE_INCLUDE_NTFS_3G": ("CONFIG_FIRMWARE_ENABLE_FUSE",),
    "CONFIG_FIRMWARE_INCLUDE_NDISC6_RDISC6": ("CONFIG_FIRMWARE_ENABLE_IPV6",),
    "CONFIG_FIRMWARE_INCLUDE_QUIC": (
        "CONFIG_FIRMWARE_INCLUDE_CURL",
        "CONFIG_FIRMWARE_INCLUDE_OPENSSL_35",
    ),
    "CONFIG_FIRMWARE_INCLUDE_QUIC_NGTCP2": ("CONFIG_FIRMWARE_INCLUDE_QUIC",),
    "CONFIG_FIRMWARE_INCLUDE_SQM": ("CONFIG_FIRMWARE_INCLUDE_QOS",),
    "CONFIG_FIRMWARE_INCLUDE_STUBBY": ("CONFIG_FIRMWARE_INCLUDE_OPENSSL_35",),
    "CONFIG_FIRMWARE_INCLUDE_ZAPRET2": (
        "CONFIG_FIRMWARE_INCLUDE_LUA",
        "CONFIG_FIRMWARE_INCLUDE_TPROXY",
    ),
    "CONFIG_FIRMWARE_INCLUDE_QOS": (
        "CONFIG_FIRMWARE_INCLUDE_IFB",
        "CONFIG_FIRMWARE_INCLUDE_IMQ",
    ),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_registry(root: Path) -> dict:
    try:
        return json.loads((root / REGISTRY_PATH).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Cannot read the canonical board registry: {error}") from error


def board_entry(root: Path, board_id: str) -> dict:
    registry = read_registry(root)
    matches = [
        item for item in registry.get("boards", [])
        if item.get("id") == board_id and item.get("build_enabled") is True
    ]
    if len(matches) != 1:
        raise ValueError(f"Unknown or non-buildable Builder board ID: {board_id}")
    item = dict(matches[0])
    item.update(item.get("hardware", {}))
    item["product"] = matches[0]["product"]
    item["excluded"] = list(matches[0].get("excluded", []))
    return item


def _config_paths(root: Path, registry: dict) -> list[Path]:
    paths = []
    for item in registry.get("boards", []):
        candidates = [item.get("config"), *item.get("profile_configs", {}).values()]
        for value in candidates:
            if not value:
                continue
            relative = PurePosixPath(value)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError(f"Unsafe board config path in registry: {value}")
            path = root.joinpath(*relative.parts)
            if path.is_file() and not path.is_symlink() and path not in paths:
                paths.append(path)
    return paths


def known_selectors(root: Path) -> set[str]:
    """Selectors already represented by maintained Builder board/profile configs."""
    registry = read_registry(root)
    known = set()
    for path in _config_paths(root, registry):
        for line in path.read_text(encoding="utf-8").splitlines():
            match = ACTIVE_SELECTOR.fullmatch(line) or DISABLED_SELECTOR.fullmatch(line) or COMMENTED_SELECTOR.fullmatch(line)
            if match:
                known.add(match.group(1))
    return known


def effective_selectors(text: str, source: str) -> dict[str, str]:
    """Read active assignments and Kconfig 'not set' records, rejecting duplicates."""
    result = {}
    for number, line in enumerate(text.splitlines(), 1):
        active = ACTIVE_SELECTOR.fullmatch(line)
        disabled = DISABLED_SELECTOR.fullmatch(line)
        match = active or disabled
        if not match:
            if line.startswith(("CONFIG_FIRMWARE_INCLUDE_", "CONFIG_FIRMWARE_ENABLE_")):
                key = line.split("=", 1)[0]
                raise ValueError(f"{source}:{number}: {key} requires exactly y or n")
            continue
        key = match.group(1)
        if key in result:
            raise ValueError(f"{source}:{number}: duplicate selector {key}")
        result[key] = active.group(2) if active else "n"
    return result


def selector_line_key(line: str) -> str | None:
    for pattern in (ACTIVE_SELECTOR, DISABLED_SELECTOR, COMMENTED_SELECTOR):
        match = pattern.fullmatch(line)
        if match:
            return match.group(1)
    return None


def load_overrides(root: Path, override_path: str | None) -> tuple[dict[str, str], dict | None]:
    if not override_path:
        return {}, None
    if "\n" in override_path or "\r" in override_path or "\\" in override_path:
        raise ValueError("Config override path must be a single repository-relative POSIX path")

    relative = PurePosixPath(override_path)
    custom_root = PurePosixPath(CUSTOM_CONFIG_ROOT)
    if (relative.is_absolute() or ".." in relative.parts or
            relative.parts[:len(custom_root.parts)] != custom_root.parts or
            len(relative.parts) <= len(custom_root.parts) or
            relative.suffix != ".config"):
        raise ValueError(
            f"Config overrides must be a .config file below {CUSTOM_CONFIG_ROOT}/"
        )

    custom_directory = root / CUSTOM_CONFIG_ROOT
    candidate = root.joinpath(*relative.parts)
    try:
        root_real = root.resolve(strict=True)
        custom_real = custom_directory.resolve(strict=True)
        candidate_real = candidate.resolve(strict=True)
    except OSError as error:
        raise ValueError(f"Config override file does not exist in this commit: {override_path}") from error
    if not custom_real.is_relative_to(root_real) or not candidate_real.is_relative_to(custom_real):
        raise ValueError("Config override path escapes the dedicated custom-config directory")
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("Config override path must not contain symlinks")
    if not candidate.is_file():
        raise ValueError(f"Config override path is not a regular file: {override_path}")
    raw = candidate.read_bytes()
    if len(raw) > MAX_OVERRIDE_BYTES:
        raise ValueError(f"Config override file exceeds {MAX_OVERRIDE_BYTES} bytes")
    try:
        source = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("Config override file must be UTF-8 text") from error

    known = known_selectors(root)
    overrides = {}
    for number, raw_line in enumerate(source.splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = SELECTOR.fullmatch(line)
        if not match:
            raise ValueError(
                f"{override_path}:{number}: use one CONFIG_FIRMWARE_INCLUDE_*/ENABLE_*=y|n assignment"
            )
        key, value = match.groups()
        if key not in known:
            raise ValueError(f"{override_path}:{number}: unknown Builder selector {key}")
        if key not in SUPPORTED_MANUAL_SELECTORS:
            raise ValueError(f"{override_path}:{number}: {key} has no verified manual Builder image gate yet")
        if key in RESERVED_SELECTORS:
            raise ValueError(f"{override_path}:{number}: {key} is controlled by hardware/profile and cannot be overridden")
        if key in overrides:
            raise ValueError(f"{override_path}:{number}: duplicate override for {key}")
        overrides[key] = value

    return overrides, {
        "path": relative.as_posix(),
        "sha256": sha256(raw),
        "bytes": len(raw),
    }


def _product_identity(text: str, product: str, source: str) -> None:
    matches = [PRODUCT_ID.fullmatch(line) for line in text.splitlines()
               if line.startswith("CONFIG_FIRMWARE_PRODUCT_ID=")]
    if len(matches) != 1 or matches[0] is None or matches[0].group(1) != product:
        raise ValueError(f"{source}: exactly one CONFIG_FIRMWARE_PRODUCT_ID={product!r} is required")


def _merge_selectors(base_text: str, values: dict[str, str]) -> str:
    lines = []
    replace_keys = set(values)
    for line in base_text.splitlines():
        key = selector_line_key(line)
        if key not in replace_keys:
            lines.append(line)
    if values:
        if lines and lines[-1].strip():
            lines.append("")
        lines.append("# Resolved Builder service selections")
        lines.extend(f"{key}={value}" for key, value in sorted(values.items()))
    return "\n".join(lines).rstrip() + "\n"


def _validate_hardware_and_dependencies(target: dict, profile: str,
                                        values: dict[str, str], overrides: dict[str, str]) -> dict:
    product = target["product"]
    if profile not in target.get("profiles", []):
        raise ValueError(f"{product} does not support profile {profile}")

    usb = "y" if int(target.get("usb_ports", 0)) > 0 else "n"
    if values.get("CONFIG_FIRMWARE_ENABLE_USB") != usb:
        raise ValueError(f"{product}: CONFIG_FIRMWARE_ENABLE_USB must be {usb} for this board")

    if usb == "n":
        unsupported = sorted(key for key, value in overrides.items()
                              if value == "y" and key in USB_REQUIRED_SELECTORS)
        if unsupported:
            raise ValueError(f"{product}: no USB port; cannot enable {', '.join(unsupported)}")

    excluded = set(target.get("excluded", []))
    enabled_excluded = sorted(
        key for key, value in overrides.items()
        if value == "y" and key.startswith("CONFIG_FIRMWARE_INCLUDE_")
        and key.removeprefix("CONFIG_FIRMWARE_INCLUDE_") in excluded
    )
    if enabled_excluded:
        raise ValueError(f"{product}: cannot enable board-excluded selector(s): {', '.join(enabled_excluded)}")

    if target.get("radio_5g") == "none" and overrides.get("CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING") == "y":
        raise ValueError(f"{product}: Band Steering requires a supported second radio")

    # Profile selection owns the SQM selector. Do not allow arbitrary profiles to
    # inherit a stale setting from another saved configuration.
    expected_sqm = "y" if profile == "SQM" else "n"
    if values.get("CONFIG_FIRMWARE_INCLUDE_SQM") != expected_sqm:
        raise ValueError(f"{product}: profile {profile} requires CONFIG_FIRMWARE_INCLUDE_SQM={expected_sqm}")

    unmet = []
    for selector, dependencies in DEPENDENCIES.items():
        if values.get(selector, "n") != "y":
            continue
        missing = [dependency for dependency in dependencies if values.get(dependency, "n") != "y"]
        if missing:
            unmet.append(f"{selector} requires {', '.join(missing)}")
    if unmet:
        raise ValueError(f"{product}: incompatible service selection: " + "; ".join(unmet))

    return {
        "product_id": product,
        "usb_ports": int(target.get("usb_ports", 0)),
        "sqm_selector": expected_sqm,
        "excluded_services_checked": True,
        "dependencies_checked": sorted(DEPENDENCIES),
    }


def resolve_config(root: Path, target: dict, profile: str, base_config: Path,
                   override_path: str | None = None) -> tuple[str, dict]:
    """Merge a commit-local custom override without mutating the canonical base file."""
    root = root.resolve()
    try:
        base_bytes = base_config.read_bytes()
    except OSError as error:
        raise ValueError(f"Cannot read selected base config {base_config}: {error}") from error
    try:
        base_text = base_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"Base config is not UTF-8: {base_config}") from error

    _product_identity(base_text, target["product"], str(base_config))
    base_values = effective_selectors(base_text, str(base_config))
    if "CONFIG_FIRMWARE_ENABLE_USB" not in base_values:
        raise ValueError(f"{base_config}: USB hardware selector is missing")
    if "CONFIG_FIRMWARE_INCLUDE_SQM" not in base_values:
        raise ValueError(f"{base_config}: SQM profile selector is missing")

    overrides, override_record = load_overrides(root, override_path)
    if profile not in target.get("profiles", []):
        raise ValueError(f"{target['product']} does not support profile {profile}")

    resolved_values = dict(overrides)
    resolved_values["CONFIG_FIRMWARE_INCLUDE_SQM"] = "y" if profile == "SQM" else "n"
    merged = _merge_selectors(base_text, resolved_values)
    values = effective_selectors(merged, str(base_config) + " (resolved)")
    _product_identity(merged, target["product"], str(base_config) + " (resolved)")
    hardware = _validate_hardware_and_dependencies(target, profile, values, overrides)

    report = {
        "schema": 1,
        "status": "validated",
        "board_id": target.get("id"),
        "product": target["product"],
        "model": target.get("model"),
        "profile": profile,
        "source_sha": None,
        "base_config": str(base_config.resolve().relative_to(root)),
        "base_config_sha256": sha256(base_bytes),
        "override_file": override_record,
        "overrides": [{"selector": key, "value": value}
                      for key, value in sorted(overrides.items())],
        "requested_config_sha256": sha256(merged.encode("utf-8")),
        "hardware_and_profile_invariants": hardware,
        "dependencies": {
            selector: list(dependencies) for selector, dependencies in sorted(DEPENDENCIES.items())
        },
        "image_validation": {
            "required": True,
            "note": "The compiled-image gate verifies selected services and exact config propagation; physical-device acceptance is separate.",
        },
    }
    return merged, report


def write_resolution(root: Path, target: dict, profile: str, base_config: Path,
                     override_path: str | None, output_config: Path,
                     requested_config: Path, report_path: Path,
                     source_sha: str | None = None) -> dict:
    resolved, report = resolve_config(root, target, profile, base_config, override_path)
    report["source_sha"] = source_sha
    output_config.parent.mkdir(parents=True, exist_ok=True)
    requested_config.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    output_config.write_text(resolved, encoding="utf-8", newline="\n")
    requested_config.write_text(resolved, encoding="utf-8", newline="\n")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def verify_override_propagation(report_path: Path, requested_config: Path,
                                effective_config: Path, product: str) -> dict:
    """Check that every explicitly requested selector survived Kconfig normalization."""
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        requested_text = requested_config.read_text(encoding="utf-8")
        effective_text = effective_config.read_text(encoding="utf-8")
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Cannot verify the manual-config evidence: {error}") from error

    if report.get("product") != product or report.get("status") != "validated":
        raise ValueError("Manual-config report belongs to another board or is not validated")
    if report.get("requested_config_sha256") != sha256(requested_text.encode("utf-8")):
        raise ValueError("Manual-config report does not match firmware-requested.config")
    _product_identity(effective_text, product, str(effective_config))
    requested_values = effective_selectors(requested_text, str(requested_config))
    effective_values = effective_selectors(effective_text, str(effective_config))
    checks = {}
    for entry in report.get("overrides", []):
        key, wanted = entry["selector"], entry["value"]
        actual = effective_values.get(key, "n")
        checks[key] = {"requested": wanted, "effective": actual, "passed": actual == wanted}
    failed = [key for key, value in checks.items() if not value["passed"]]
    if failed:
        detail = ", ".join(f"{key}={checks[key]['effective']} (requested {checks[key]['requested']})"
                           for key in failed)
        raise ValueError("Kconfig changed a manual Builder selection: " + detail)

    return {
        "product": product,
        "requested_config_sha256": report["requested_config_sha256"],
        "effective_config_sha256": sha256(effective_text.encode("utf-8")),
        "overrides": checks,
        "passed": True,
    }
