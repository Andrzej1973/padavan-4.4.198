# Historical WR1200JS release profiles — superseded 2026-11-24

The matrix below is retained as history. Its IoT-required policy and default
SQM inclusion were superseded by the [current WR1200JS release baseline](WR1200JS-RELEASE-BASELINE.md).

This page replaces the withdrawn Modern/Classic and four-variant matrices.
Classic remains in both release profiles. Hybrid Modern and Classic-free
images are not in the active firmware scope.

| Profile | Firmware WebUI | CAKE/SQM | IoT |
| --- | --- | --- | --- |
| 1 | Classic | Included, factory OFF | Required |
| 2 | Classic | Omitted | Required |

Verify each profile independently by exact revision, toolchain, configuration,
TRX size and SHA256, ROMFS contents, feature gates and supported Classic
controls. Preserve saved settings. Firmware inclusion is not runtime or
physical acceptance. Device changes require separate owner authorization.

See [project delivery scope](PROJECT-DELIVERY-SCOPE.md) for the governing
requirements and [historical project status](https://github.com/Andrzej1973/padavan-4.4.198/blob/440ae60aa598799dc93bdfab1b200180f50e24f9/PROJECT_STATUS.md) for current evidence.
