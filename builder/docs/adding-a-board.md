# Adding a router board

Start with a record in `development_boards` in the root
[canonical board catalog](../../.internal/firmware/boards/boards.json). Replace the example values with the
verified board name, SoC, target kernel and a repository-relative port report.
Use a unique, lowercase, hyphen-separated ID.

```json
{
  "id": "vendor-model",
  "name": "Vendor Model",
  "product": "VENDOR-MODEL",
  "platform": "MT7621",
  "linux": "4.4.302",
  "config": ".internal/firmware/boards/profiles/vendor-model.config",
  "macro": "BOARD_VENDOR_MODEL",
  "profiles": ["Standard", "SQM"],
  "hardware": {
    "soc": "Exact SoC model",
    "dts": "vendor-model",
    "flash_type": "spi-nor",
    "flash_capacity_bytes": 16777216,
    "firmware_limit": "0xf70000",
    "usb_ports": 1,
    "radio_2g": "Exact radio",
    "radio_5g": null,
    "model": "Exact DTS model string",
    "source": "overlay",
    "evidence": "docs/VENDOR-MODEL-PORT.md"
  },
  "documentation": "docs/VENDOR-MODEL-PORT.md"
}
```

In the port report, record each hardware parameter with its source and
verification level. Use this checklist for the board definition.

| Area | Evidence to record |
| --- | --- |
| Platform | SoC, hardware revision, RAM, bus and driver compatibility |
| Board | DTS, Ethernet and switch ports, radios, USB, GPIO, LEDs and Reset |
| Flash | Type, capacity, partition map, Factory calibration and MAC offsets |
| Image | Bootloader, image format and size limit, recovery and image checks |
| Profiles | Capabilities, services, Classic WebUI, effective configs and test evidence |

Reusable drivers and build procedures belong to the platform. Pin source
revisions and checksums, and preserve the applicable license notices.
Keep board wiring in its DTS or board definition and feature selection in
the applicable firmware profile.

Generate and verify both README listings from the repository root.

```sh
python3 -B builder/cli/catalog.py update-readme
python3 -B builder/cli/catalog.py check-readme
```

The development record is documentation-only. Use the existing platform
probes or a specialized workflow to verify the kernel, DTB and drivers.
Record exact revisions and separate build, image and physical evidence.

Before normal admission, verify the full image and the applicable
profiles, including driver and service integration, ROMFS, Classic WebUI,
bootloader and flash layout, manifest and checksums. Then remove the
development record and add the board to `boards` with its config,
recipe and bundle metadata. Keep firmware product identity, recipe selection and allowed profiles at the board record root. Put silicon, radios, flash/partition, DTS and physical wiring facts in the shared `hardware` object. Do not create a nested `recipient` record.
Regenerate both listings and verify the admitted model and each allowed
profile through `builder/cli/catalog.py validate`. Validate the registry against `builder/schemas/board-registry-v2.schema.json`. Run the repository
catalog checks and verify the first full ZIP as an Actions artifact.
