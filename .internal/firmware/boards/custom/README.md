# Custom Builder configuration overrides

Store optional service/runtime/web selector overrides in this directory and commit the
file to the same branch/ref that you select for a Builder run.

The **Padavan Classic Builder** workflow accepts the repository-relative path
in its optional **Config overrides** input, for example:

`.internal/firmware/boards/custom/my-router.config`

The file contains only allowlisted service/runtime/web selector assignments,
one per line. Component, kernel, hardware, `CONFIG_FIRMWARE_ENABLE_*` and
profile-owned settings (including SQM) are rejected. Values must be `y` or `n`:

```config
# Example: omit the optional iPerf3 package from this build.
CONFIG_FIRMWARE_INCLUDE_IPERF3=n
```

The override is applied to a temporary copy of the selected board/profile
configuration. It never edits the maintained board profile. The file must
exist at the selected commit SHA.

Builder rejects unknown selectors, duplicate or malformed assignments,
selectors without an exact-image gate, board-excluded services, USB-only
services on boards without USB, incompatible dependencies, and attempts to
change board identity, USB hardware or the profile-owned SQM selector. The final image is checked against the
requested selectors and the exact image/service verification gates.

A successful image build does not prove physical-device acceptance.

Only selectors with a maintained final-image verification gate are accepted.
For Shadowsocks, override `CONFIG_FIRMWARE_INCLUDE_SSLOCAL` and/or
`CONFIG_FIRMWARE_INCLUDE_SSREDIR`. The workflow derives the shared
`CONFIG_FIRMWARE_INCLUDE_SHADOWSOCKS` package selector from those two modes;
a direct override of that derived selector is rejected.

Some known Padavan Kconfig options are intentionally unavailable for manual
override until their selected and excluded image states have dedicated checks.
An unsupported selector is rejected before compilation rather than silently
accepted as a config-only change.

The Builder firmware ZIP contains selected images, effective configurations and installation guides. The separate Builder verification artifact contains the manifest, checksums and manual configuration reports.
