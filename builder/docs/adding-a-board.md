# Adding a router board

Start with a record in `development_boards` in the root
[board catalog](../../boards.json). Replace the example values with the
verified board name, SoC, target kernel and a repository-relative port report.
Use a unique, lowercase, hyphen-separated ID.

```json
{
  "id": "vendor-model",
  "name": "Vendor Model",
  "soc": "Exact SoC model",
  "kernel": "4.4.302",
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
recipe and bundle metadata. For recipient recipes, register the
board-specific inputs in [the recipient registry](../../tools/recipient/boards.json).
Regenerate both listings and verify the admitted model and each allowed
profile through `builder/cli/catalog.py validate`. Run the repository
catalog checks and verify the first full ZIP as an Actions artifact.
