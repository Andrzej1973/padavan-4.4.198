# Historical pre-build and post-build scripts

These files preserve the original root-level shell scripts byte for byte.
Their only checked-in workflow callers are the archived YAML files under
[`docs/archive/legacy-3.4/`](../../../../../docs/archive/legacy-3.4/).
Those YAML files and scripts retain their original working-directory
assumptions for historical reference. Active firmware uses the Linux 4.4
recipes under `.github/workflows/`.
