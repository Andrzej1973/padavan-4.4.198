# WR1200JS 5 GHz 802.11v (BTM) integration — 2026-12-19

The owner asked for 802.11v on the 5 GHz radio in the finished WR1200JS
firmware. The work reuses the MT7612E driver work done for Mi Mini on
`codex/mimini-radio-audit` (CI #64, `c4e793a1`). Both boards build the same
pinned source, `vipshmily/padavan-4.4` `c25283e915a2a00a763774dd255b14aff997285e`.

## Gap in the pinned source

- `mt76x2_ap/Makefile` does not build `common/wnm.o` and does not set
  `DOT11V_WNM_SUPPORT` or `CONFIG_DOT11V_WNM`.
- The MT76x2 driver calls `WNM_ReadParametersFromFile` and registers
  `WNM_Action`, but neither function is defined anywhere in the driver.
- On WR1200JS the full path already exists outside the driver:
  - the Classic 5 GHz page has the `wl_HT_80211KV` selector;
  - httpd applies it with `EVM_RESTART_WIFI5`;
  - the factory default is `0`;
  - RC writes `WNMEnable=<main>;<guest>` for both radios from one generator
    (`is_aband`), with `BssidNum=2`.

## Change

- **`tools/mt7612e-wnm.sh`**, ported from Mi Mini.
  - The build adds `common/wnm.o` with `DOT11V_WNM_SUPPORT` and
    `CONFIG_DOT11V_WNM`.
  - It adds the profile reader and `WNM_Action`.
  - It registers the on-air WNM category (10) and admits only BTM query and
    response frames, and only for an enabled BSS.
  - Before reading variable fields, it checks the frame length.
  - It drops the DMS/TFS code that this SDK cannot build.
- **One difference from Mi Mini:** the reader parses `WNMEnable`, the key RC
  already writes, instead of `BssTransitionEnable`. No component writes
  `BssTransitionEnable`, on either board, so with that key BTM could never be
  enabled.
- **Build workflow:** `build-padavan-4.4-wr1200js.yml` runs the preparation
  after the MT7603 WNM category fix. It applies to all three release profiles.
- **Image gate:** `tools/verify-wifi-5g-wnm-image.py` requires:
  - the WNM object and flags;
  - the `WNMEnable` reader;
  - `WNM_ReadParametersFromFile`, `WNM_Action`, `WNMCtrlInit` and
    `PeerWNMAction` as code symbols in both the built and the shipped
    `mt76x2_ap.ko`;
  - a single `WNMEnable` record in RC;
  - the 5 GHz control, its backend and the factory default 0.

  The report is uploaded as `wr1200js-5g-wnm-image-<profile>`.
- **WebUI:** the 5 GHz page shows the shared 802.11k/v label again. Previously
  it was relabeled to 802.11k only, because 802.11v was missing there.

## Local checks

- **`mt7612e-wnm.sh prepare`** on the pinned MT76x2 tree (Docker,
  `python:3.11`):
  - it changed 11 files and exited 0;
  - a second run was refused;
  - the reader parses `WNMEnable`.
- **No overlap with the other WR1200JS mt76x2 patches.** The file-read, RSSI
  query and Band Steering steps do not use the WNM anchors.
- **`apply-board-capabilities.py`** on the pinned Classic files: prepare and
  `--verify-image` passed, and the old 802.11k-only label was refused.
- **`verify-wifi-5g-wnm-image.py`** on a synthetic tree with the real RC after
  `prepare-wifi-kvr-config.py`:
  - it passed with all symbols present;
  - it failed when `WNM_Action` was missing;
  - it failed when the reader used `BssTransitionEnable`.

## Not yet verified

- **Target compile and module link on WR1200JS:** CI is required. Mi Mini CI
  #64 linked the same code with the Mi Mini kernel configuration.
- **BTM on the router:**
  - capture BSS Transition query and response frames;
  - check main and guest association with 802.11k/v on and off;
  - compare the results with 2.4 GHz.
- **Existing setting:** a router that has `wl_HT_80211KV=1` saved will
  activate 5 GHz BTM after the firmware update.
