# Branch and history inventory (P2.7)

State of GitHub on 2027-01-02, compared with `main` at `2963eceb`.
The owner approved the deletion of the first two groups. Their 151 and 42
branches were deleted on 2027-01-02, after each tip was checked again. Four
branches of the third group followed; the table marks them. No other branch
changed. The rest is a proposal and needs a direct decision of the owner.

## Result

238 branches besides `main` before the deletion:

| Group | Count | Meaning |
| --- | ---: | --- |
| [Deleted](#deleted) | 151 | Every commit is in `main` |
| [Deleted, kept by a pull request](#deleted-kept-by-a-pull-request) | 42 | Merged by squash or rebase. The original commits stay in `refs/pull/N/head` |
| [Decide one by one](#decide-one-by-one) | 16 | No merged pull request covers the branch tip |
| [Keep](#keep) | 29 | Open pull request, archive, cited evidence or a name used in files |

Age was not a reason for any group. The repository does not delete branches
after a merge, which is why so many had collected.

## How the groups were made

- "In `main`" means that the branch tip is an ancestor of `main`.
- "Kept by a pull request" means that GitHub's `refs/pull/N/head` has exactly
  the same SHA as the branch tip.
- Commit SHAs cited in tracked files were resolved. Of 714 cited values, 24 are
  commits outside `main`. Every branch that holds one of them is kept.
- A branch whose name occurs in a tracked file is kept.
- Names used only in issues, comments or outside the repository were not checked.

## Keep

| Branch | Reason |
| --- | --- |
| `archive/kolosok-ev-wr840n-mtk-openwrt-20270101` | Archive of reference sources |
| `archive/wr840n-v4-reference-materials` | Archive of reference sources |
| `codex/mi-4-port` | Named in `docs/MI-4-PORT-PLAN.md` |
| `codex/mi-r3gv2-firmware` | Evidence cites its commits, which are not in `main`: `19d9c9d1` |
| `codex/mi4-band-steering-repair` | Evidence cites its commits, which are not in `main`: `92335f4a`, `9fe92364`, `d10ca484` |
| `codex/mimini-radio-audit` | Named in `docs/MI-MINI-HANDOFF-DARIA.md` and 2 more files |
| `codex/snr-me1-port` | Named in `docs/SNR-ME1-PORT.md` |
| `codex/wr1200js-iot-wg2-test` | Named in `docs/iot/WR1200JS-IOT-PAGE-APPLY-COMMIT.md` and 4 more files |
| `codex/wr1200js-release-audit` | Named in `docs/iot/WR1200JS-MAIN-RECOVERY-ESCAPE.md` |
| `codex/wr1200js-service-webui` | Named in `docs/IOT-WIFI-IMPLEMENTATION-CONTRACT.md` and 10 more files |
| `codex/wr1200js-three-image-bundle` | Named in `.github/workflows/build-wr1200js-three-images.yml` and 1 more files |
| `codex/wr1200js-wg2-audit` | Evidence cites its commits, which are not in `main`: `80004316`, `87956990`, `9b56a2ff` |
| `config/archer-c20-v4-openssl` | Open PR #272 |
| `docs/builder-profile-build-commands` | Open PR #254 |
| `docs/runtime-radio-provenance` | Open PR #245 |
| `docs/ssp-toolchain-license-audit` | Open PR #275 |
| `experimental/Padavan-4.4.198` | Named in `.internal/firmware/dependencies/sources.lock.json` and 2 more files |
| `feat/archer-c20-v4-band-steering` | Evidence cites its commits, which are not in `main`: `d7d8200e` |
| `feat/archer-c20-v4-mt7628-linux-44302` | Evidence cites its commits, which are not in `main`: `31fbee80`, `39f478ab`, `4504bab8`… |
| `feat/mi-4c-breed-board` | Open PR #270 |
| `feat/mi-4c-breed-layout` | Evidence cites its commits, which are not in `main`: `31fbee80`, `39f478ab`, `4504bab8`… |
| `feat/mi-4c-mt7628-linux-44302` | Evidence cites its commits, which are not in `main`: `31fbee80`, `39f478ab`, `4504bab8`… |
| `feat/tl-wr840n-v4-board` | Open PR #273 |
| `feat/usb-modem-modeswitch` | Named in `docs/RT-N56U-A1-ASSESSMENT.md` |
| `fix/mt7628-ethernet-mac` | Open PR #271 |
| `fix/mt7628-factory-read-only` | Open PR #268 |
| `fix/mt7628-unlisted-flash` | Open PR #269 |
| `port/tl-wr840n-v4-readonly-probe` | Open PR #259 |
| `test/rt-n56u-compact-performance` | Evidence cites its commits, which are not in `main`: `581e7748` |

Cited commits should not depend on working branches for ever. Before such a
branch goes, put a tag on the cited commit.

## Decide one by one

| Branch | Tip | Content | Proposal |
| --- | --- | --- | --- |
| `codex/consistent-release-zips` | `77a260ee4d5550a1ba5475e132d9875ba6306956` | Closed PR #58, three commits not merged. GitHub keeps them as `refs/pull/58/head`. | **Deleted 2027-01-02** |
| `codex/mi-r3gv2-linux44` | `26e95510f669d7eb1d8c2175a10a5949bcfdd693` | First stage of the Mi Router 3G v2 port. The port is in `main` through PR #55. | Probably superseded; no PR keeps it |
| `codex/readme-r4-index` | `6e32f9ba90e148a3c2007914812bee87d6690f3f` | Closed PR #59, one README line. GitHub keeps it as `refs/pull/59/head`. | **Deleted 2027-01-02** |
| `codex/wr1200js-legacy-capture` | `4f301dd9275668a612989f81178dc2025d399b8c` | Four commits with diagnostics for legacy radio modules, no PR. | Owner decides; no PR keeps it |
| `docs/dependency-output-audit` | `4c21036732eb1fa87666567d01f0a562378ac8e3` | One commit added after PR #244 was merged. | Keep until PR #245, which contains the same commit, is closed |
| `docs/mi-4c-r4cm-breed-r1338-evidence` | `bde10f0eac6b9a708f4830a7feea618998d3fb3e` | Closed PR #248: record of a tested Breed loader. | Keep until the evidence is merged or rejected |
| `docs/wr1200js-56-vpn-acceptance` | `a552083c72d62580d217070762cb17db014b91e1` | Router test results for WR1200JS build 56: two evidence files are not in `main`. | Keep; merge the evidence |
| `feat/chatgpt-build-manager-mcp` | `dd929738068d8979f0d757f61f99a44ea55cb1cf` | Closed PR #230, not merged. GitHub keeps it as `refs/pull/230/head`. | **Deleted 2027-01-02** |
| `feat/phicomm-k2p-port` | `8efef02322aa2f9d5fdfa6578ff1d37efdb82e3d` | Unfinished Phicomm K2P port, 30 unique commits, no PR. | Keep; open a draft PR |
| `feat/rt-n56u-ipset-https` | `4d1103578628351fb619e523a4ac2de41341b144` | One commit that returns curl and OpenSSL to RT-N56U A1. | Owner decides; no PR keeps it |
| `fix-busybox-command-v` | `ced598c2dd0eb70753d53bb2dd47acb373858228` | Two commits by another author. `main` has a similar fix, but not the two test scripts. | Keep; ask the author |
| `fix/wr1200js-iot-off-password-diagnostics` | `3df7e6d4471d10234f1d6552bcc87d4ec7394c27` | One commit added after PR #10 was merged. PR #11 fixed the same problem in another way. | Probably superseded; no PR keeps it |
| `port/asus-rt-n14u-preparation` | `80525b9b7de8fc963112e114d48ebf38e257d4a7` | ASUS RT-N14U research, no PR. | Keep; open a draft PR |
| `test/builder-mi-mini-without-iperf3` | `a18f5d4baf8295242588807074e051dca2d024dc` | Builder test with one changed option. | Can go if the test result is not needed |
| `test/builder-wr1200js-without-iperf3` | `1b68056c7a55e7120ef3be66a286d759129088cb` | Builder test with one changed option. | Can go if the test result is not needed |
| `test/mi-4c-recipient-config` | `35e017bd182c3e44373ee73b0a02b3de7a8e3c73` | No PR. Two automatic merges of commits that are all in `main`. | **Deleted 2027-01-02** |

## Duplicate files

`main` has 461 file contents that occur more than once, 934 extra copies and
17.3 MB in total. Git stores each content once, so removing copies would not
make the history smaller.

| Place | Extra copies | Size | Decision |
| --- | ---: | ---: | --- |
| `.internal/firmware/reference/boards/` | 893 | 7.4 MB | Keep. The paths belong to different upstream snapshots and boards |
| `docs/design/` and `docs/modern-design/` | 6 | 9.8 MB | The same six pictures in two documents. One copy could serve both after the links are changed |
| `docs/evidence/` | 11 | 0.1 MB | Keep. Equal results of different builds are separate evidence |
| `tools/iot/` | 10 | under 0.1 MB | Keep. Symbolic links and frozen candidates |
| Board overlay and reference, licenses, empty files | 14 | under 0.1 MB | Keep |

## How to delete and restore

Before a deletion, check that the branch tip is still the SHA listed here:

```sh
git push --force-with-lease=refs/heads/NAME:SHA origin :refs/heads/NAME
```

GitHub refuses the command if the branch has moved. To restore a branch:

```sh
git push origin SHA:refs/heads/NAME
```

For the second group, fetch `refs/pull/N/head` first if the commit is not local.

## Deleted

Every commit is in `main`. The table keeps the tips for a restore.

| Branch | Tip | Last commit | Pull request |
| --- | --- | --- | --- |
| `audit/active-ssp-kernel-license-20261229` | `70d72ca701ec530f4c939e719343be584c08de87` | 2026-12-30 | #206 |
| `build/catalog-build-number-floor` | `881fe115d9e62df5f357407f67f6b29c5db2a7ca` | 2026-12-28 | #167 |
| `build/resolve-recipient-profile-config` | `b67f3585279d4f1626e99b35e61091b06254cfc8` | 2026-12-29 | #189 |
| `chore/centralize-agent-skills` | `d9d7ad37dc11abed7ff0b5bf86e1137e51a8065f` | 2026-12-29 | #193 |
| `ci/draft-fast-checks-main-cache` | `d2a782735ece326e93cecb9246e05b02d85eb7f6` | 2027-01-02 | #274 |
| `ci/dynamic-recipient-board-matrix-20261229` | `416779a8ddeb0e3a0a466573b0470e5c3950bf68` | 2026-12-29 | #200 |
| `ci/fix-selected-board-manifest` | `5d4583c5c61d1886f2fa51fa461e4a9f48372463` | 2027-01-02 | #263 |
| `ci/ignore-router-reference-archives` | `a83c1560aa027f088769bd333f053a768681d6ea` | 2026-12-31 | #250 |
| `ci/iot-control-mailbox-script` | `efbfc01be51883943aac190a0aefeae5f35ac686` | 2027-01-02 | #276 |
| `ci/isblank-negative-check` | `e5231de3dcc8973d11c7df89fa8b764d5ae6654c` | 2026-12-26 | #85 |
| `ci/main-required-check` | `e3744ad14dfbd09a0028c14c774ee25e8805b22c` | 2026-12-26 | #89 |
| `ci/manual-driver-abi-iot` | `588c23213ec0a8a0304fdb4a26fada68c0b2312a` | 2027-01-01 | #261 |
| `ci/miniupnpd-bundle-provenance` | `743bcf3b72ee3e8f4e940a36291f668069df7520` | 2026-12-26 | #86 |
| `ci/require-negative-check-regression` | `fbce5990370be6e2b6f6a9224ec00ab05f2ee7a2` | 2026-12-27 | #108 |
| `ci/required-changed-platform-builds` | `556b2a0f776b5ffc476a53fc90b19bff5a474d70` | 2027-01-02 | #266 |
| `ci/skip-abi-for-markdown` | `e379e3ac5f87eaaba7652a461298a10631a0030a` | 2026-12-27 | #110 |
| `ci/wr1200js-three-images-on-main` | `6d17dc5daf7ccb4d42ca0c280cd20273162d544d` | 2026-12-20 | #41 |
| `codex/asus-release-index` | `3b7177608d59aefa2eb3f0805bd79407f0d2bd9d` | 2026-12-21 | #46 |
| `codex/asus-wan-parity` | `c7fcff3a21610162355689698a45e32649834d4b` | 2026-12-22 | #52 |
| `codex/board-build-numbering` | `1698887daf0b50170c50bdf19437878c1493e4e5` | 2026-12-22 | #53 |
| `codex/bundle-regression-fixes` | `f2cd42a44b59a52a1fea9d9eebff3ed5e1264796` | 2026-12-22 | #56 |
| `codex/december-release-index` | `7273aa74f364b7ca012125eb3d29f5d126d1c479` | 2026-12-22 | #57 |
| `codex/main-only-releases` | `f7aa438fe855a77943bbb7dd461264d6b2a992fa` | 2026-12-21 | #50 |
| `codex/prune-obsolete-evidence` | `3048bd61486120456a4306e35c679c49a38ee6f4` | 2026-12-21 | #48 |
| `codex/public-docs-no-local-paths` | `0defbac5355f98747903cd09e34e971f645385d5` | 2026-12-24 | #74 |
| `codex/rt-ac1200gu-port` | `fd425d07226817ec24bc42d63cd469866e0d5b08` | 2026-12-20 | #45 |
| `codex/vipshmily-board-reference` | `37e97234e1669fa33c6e4b893dec8327a376aac5` | 2026-12-22 | #54 |
| `codex/wr1200js-1621-iot-readback` | `43dc1082d7ede3070d03307a9a2f3f022fbed276` | 2026-12-05 | — |
| `codex/wr1200js-audit` | `e3bf3a91f68ab629f67518feb903eedf0d2acf69` | 2026-11-28 | — |
| `codex/wr1200js-post-1679` | `f9ecebededad8577a8fceb437c5eb5c329dbc02e` | 2026-12-12 | — |
| `codex/wr1200js-upstream-updates` | `e588469ce74224b2c98bfae12ed8def87f020d5f` | 2026-12-21 | #49, #47 |
| `config/archer-c20-v4-rt-n56ub1` | `5da106661e92e1805c4d7312e1e3fb7178ffb0ad` | 2026-12-29 | #184 |
| `deps/nilabsent-45-shared-libraries` | `415a9caea53e44526c331baeddcefd31e70f55e7` | 2027-01-02 | #262 |
| `docs/activate-wr840n-v4-development` | `32b4e7b25f5fd8628fdbf896fd0bcedb2d4d346e` | 2026-12-31 | #239 |
| `docs/align-mi-4c-acceptance-status-20261229` | `cb78ca86aabd847383c87e85f01df71137558920` | 2026-12-29 | #198 |
| `docs/archer-c20-v4-16mib-references` | `38ff68b0e01619c17153b7e61da07a2ab0ea2428` | 2026-12-30 | #210 |
| `docs/archive-legacy-root-build-hooks` | `8c364ef6f957ca253a053e2926576396a51dd8b7` | 2026-12-27 | #129 |
| `docs/asus-rt-n56u-donor-profiles` | `9d5e7a6a6704acb1d2c4e45313fca732603968f7` | 2026-12-27 | #112 |
| `docs/builder-17-board-verification` | `53d68d0ea734b66759b061e4b4dacc94e11cb73b` | 2026-12-31 | #220 |
| `docs/builder-active-kernel-evidence` | `02e83ce9fe53d6a0c2358fb19612d5783b8cbd4e` | 2026-12-28 | #141 |
| `docs/builder-governance-audit` | `b7916150962949f6e46cd4570cf991ede886db47` | 2026-12-28 | #143 |
| `docs/builder-local-repackage` | `26c08ded43e1a5742e536d0d594f29e3e81dd52f` | 2026-12-28 | #135 |
| `docs/builder-product-readme` | `17ba2a2a80ccb1c2186b57d360af1966f2088df5` | 2026-12-27 | #123 |
| `docs/builder-rules-audit` | `531d96d5c159cc3765f93ee64e75d61794f64055` | 2026-12-27 | #128 |
| `docs/bundle-48-evidence` | `f103debed25fbbb0de148a824ba3a606cc6293f1` | 2026-12-30 | #203 |
| `docs/bundle-53-results` | `7d2e6c169457f048518483cc75bbdffa89a89bcb` | 2026-12-31 | #237 |
| `docs/bundle-pr-audit` | `a9b8126377859d4ed2b852d80b8c1d9d1109155a` | 2026-12-26 | #96 |
| `docs/bundle54-verification` | `b27dcb1411b01c79467ecd3f51dfebf9cf6358cc` | 2026-12-31 | #242 |
| `docs/ci54-wr840n-driver-gates` | `ccabeb283ee8800337f29979d6ef74085887f912` | 2026-12-31 | #241 |
| `docs/current-builder-repository-map` | `810fd56386d7247fcae3e9e6559351e6aa62d203` | 2026-12-28 | #168 |
| `docs/firmware-release-whitelist-wr1200js-mi-mini` | `8232eed1fcb37a72e818c91ebc3eae39b4080cba` | 2026-12-30 | #215 |
| `docs/k2p-uboot-main-build-evidence` | `32756a36778d2e8dbc33bf799c69f40bb6d537b4` | 2026-12-31 | #236 |
| `docs/linux-44302-board-evidence` | `946cee99ed55132c90542190ac4c4d246af1ec57` | 2026-12-26 | #93 |
| `docs/linux-44302-transition` | `1786c66de5a1b8fcb9987bcbf84b51fcf29e8986` | 2026-12-26 | #90 |
| `docs/mi-4c-breed-178` | `e0354de37d099fc2443886b5d5fac49bc426a5e4` | 2027-01-01 | #252 |
| `docs/mi-4c-breed-identity` | `8a8fa80fcebc1cd2bc1b9c562b9cf928c75147dd` | 2026-12-30 | #212 |
| `docs/mi-4c-first-install` | `6ee0331c6183f97c7d5eecb6c7d65e260703f037` | 2026-12-31 | #226 |
| `docs/releases-55-100-miniupnpd` | `169f600bfdaae7ce085f495e4faa69f132272333` | 2026-12-25 | #81 |
| `docs/releases-56-101-linux-4.4.302` | `e1e9bf640fb3b66346a6316d27d992fa84d2db5f` | 2026-12-25 | #83 |
| `docs/remove-local-build-from-readme` | `34c128b760470112acfd8d6d8672d2139f66cd0d` | 2026-12-28 | #138 |
| `docs/router-reference-inventory` | `b8f8d9f1d16e74db3d91287feda1b3b7a4f476e2` | 2026-12-30 | #211 |
| `docs/rt-n56u-a1-assessment` | `6473280bdb3aa843d4537df4ae0325a72b499607` | 2026-12-27 | #114 |
| `docs/rt-n56u-a1-no-sqm` | `3cd9126c61a80fc62d8826f4bc97d74dc027328e` | 2026-12-27 | #115 |
| `docs/shorten-root-readme` | `4e839edf9bc2bc1cc99a3980054909b4efcf67bb` | 2026-12-28 | #137 |
| `docs/snr-linux-44302-evidence` | `230b518949308ae3e3013ff4f72dd091c1069dfa` | 2026-12-28 | #98 |
| `docs/sync-current-board-documentation-20261229` | `43480226ca21a439099daf848523ed74dadd0ad2` | 2026-12-29 | #199 |
| `docs/uboot-community-references` | `0d7f9c8a07f27d102bb048eba7ce2ff25ec2def6` | 2027-01-01 | #253 |
| `docs/vipshmily-all-board-queue` | `9eeb15d7e8ad96d79e282526c53db9c26bb56eec` | 2026-12-28 | #139 |
| `docs/wr1200js-44302-runtime-acceptance` | `27b7e8074a050396806c643ab81c23bda9d78f3b` | 2026-12-27 | #84 |
| `docs/wr1200js-build60` | `ad9d461b0f2c79fc17bc4906010b3894f18c6452` | 2026-12-28 | #109 |
| `docs/wr1200js-runtime-snapshot-2027-01-02` | `363f68aea6c63b329d9d18f7290a05216d589aad` | 2027-01-02 | #264 |
| `docs/wr1200js-station-counts` | `76dccd006044f29609d5a6be2746d78f68942373` | 2026-12-27 | #107 |
| `docs/wr1200js-wifi-runtime-dec27` | `1da940a564b6964a5ee120412f1899ccbd3ccea9` | 2026-12-27 | #106 |
| `docs/wr840n-v4-historical-first-install` | `f7422dc2904a5c11f10a5fb551e4bf6fe095879a` | 2026-12-31 | #232 |
| `docs/wr840n-v4-image-boundaries` | `32927c048529bcc3c671dc5d4ae3831ffb83657f` | 2026-12-31 | #234 |
| `docs/wr840n-v4-stock-payload-proof` | `1c5fd963bfabe4e6afa7b0757bd87036da77b8d8` | 2026-12-31 | #240 |
| `feat/archer-c20-v4-builder-admission` | `cf4f2ef52f885c305b86dc7d421afd85158ea007` | 2026-12-30 | #213 |
| `feat/builder-board-catalog` | `163861ad7609edb41699365265131c1bb46ab29e` | 2026-12-27 | #127 |
| `feat/builder-board-image-contract` | `671873408ff2d89c804c19225b848559d34a211c` | 2026-12-28 | #146 |
| `feat/builder-manual-config-overrides` | `297612b4873dafa9e19b6f00b45d0e4463cd1fb5` | 2026-12-30 | #217 |
| `feat/builder-package-engine` | `6acee9d856b417481c523672ded2c93df3717bef` | 2026-12-27 | #122 |
| `feat/bundle-build-numbers` | `99dbd237abc05a58630657208211fbb381f82a21` | 2026-12-20 | #43 |
| `feat/classic-builder-inventory` | `c59e2ce035ae9e0ccbd7b5cb4eae61bfab0470c7` | 2026-12-27 | #120 |
| `feat/manual-uboot-builder` | `c8a0e1117f12a7edb2017d14974b7794a9ff240a` | 2026-12-30 | #223 |
| `feat/mi3-spi-linux-44302` | `59ba82aefc35f8b25f6ab101098d429b820c5d6b` | 2026-12-28 | #99 |
| `feat/mimini-auto-uplink` | `85c116a3eb0c998af24a11c09117b13e8937361e` | 2026-12-19 | #35 |
| `feat/mimini-band-steering` | `919c6902bdaaf677561a99fa64786fdb7f0d5ee7` | 2026-12-20 | #40 |
| `feat/mimini-bundle-regressions` | `6c13c18fe0264d6127d3eb6fb35d61ae9db61a1c` | 2026-12-24 | #69 |
| `feat/mimini-into-main` | `5eb4917f45586848fc709ee78f47f10f8591a6e0` | 2026-12-19 | #33 |
| `feat/mimini-mi3-nand-linux-44302` | `45e0aa1ac39201935a1110be12f7ede758553c81` | 2026-12-28 | #97 |
| `feat/mimini-newifi-mini-linux-44302` | `c9ea83ca773c7d57c44ea240a1fa077d72d19aa8` | 2026-12-28 | #134 |
| `feat/mimini-printing` | `ce47cc826034f12bf8bd25f7cfa9fe66897456dc` | 2026-12-19 | #37 |
| `feat/mimini-rbus-stop` | `55e6d80d83b6012690c0a48fb4a38e4aa6fbd20d` | 2026-12-20 | #39 |
| `feat/mimini-usbip` | `371228f226da42b0797a69b63fa28e1f26f47eab` | 2026-12-20 | #38 |
| `feat/mimini-vpn` | `b93361756bf6bbb42840e89d97ea3da1d1e81ad5` | 2026-12-19 | #36 |
| `feat/mt7621-a3004ns-linux-44302` | `a606f4fb16bf83732ec430ed2a7b21309e602091` | 2026-12-28 | #133 |
| `feat/mt7621-asus-linux-44302` | `a9076fb80d0c3a10a7846a9fa158290e5301174c` | 2026-12-26 | #91 |
| `feat/mt7621-builder-prepare-engine` | `9f9f8561da0e8d5781f511de5a7732d3cdcb61ea` | 2026-12-28 | #142 |
| `feat/mt7621-builder-toolchain-stage` | `22f4839b4cfc94f789d519c5f3520ba47bedd3db` | 2026-12-28 | #144 |
| `feat/mt7621-mi-r3g-linux-44302` | `52758d6a70f882cc458e4ad1b86a0ac3cb656e64` | 2026-12-26 | #92 |
| `feat/mt7621-mi-r3gv2-linux-44302` | `d03e181bf52d2003b36e73af9e5af7eba5a4aad6` | 2026-12-26 | #94 |
| `feat/mt7621-mi-r3gv2-restore-three-profiles` | `f972899dfd7d05e2cff53ba9dde7f78f631baf1c` | 2026-12-31 | #235 |
| `feat/mt7621-mi4-linux-44302` | `7f56b077d52435633a021bf8b2212fc143129b78` | 2026-12-28 | #118 |
| `feat/mt7621-miniupnpd` | `28777476e1c26298af5d4831b11ac751a237c1db` | 2026-12-25 | #79 |
| `feat/mt7621-newifi-d1-linux-44302` | `4b35aae09e2663e8458a402c8bf5fc51e5aef1bb` | 2026-12-28 | #116 |
| `feat/mt7621-newifi-d2-linux-44302` | `d3c4cd4c5374b08a5fee01a20dca43707659dd3f` | 2026-12-28 | #117 |
| `feat/mt7621-rt-n56ub1` | `81f9d77abd9e637d35c05936bf01ce585b8c6741` | 2026-12-28 | #119 |
| `feat/mt7621-snr-linux-44302` | `333ef5440adb8e544c8b3426f705fc461f03a37c` | 2026-12-26 | #95 |
| `feat/pppoe-usb-failback` | `dff0cdeb5c8e7d3ea4aa6af1d0b8b1f7ceade604` | 2026-12-27 | #111 |
| `feat/rt3883-rt-n56u-a1` | `053edd3b753b982dc632c5a75e024234092fa424` | 2026-12-27 | #124 |
| `feat/usb-camera-audio` | `c0dd3d00a0660af2498adb996c662a8c336e6de9` | 2026-12-28 | #104 |
| `feat/wr1200js-linux-4.4.302` | `3ff3eacfa589d6b2faecdc0ed3d113aed3a8c7cc` | 2026-12-25 | #82 |
| `feat/wr840n-v4-uboot-recipe` | `ad0846d8ae1ea5082fb170a9a12e7a62428387d6` | 2027-01-02 | #267 |
| `fix/archer-c20-v4-tplink-parser` | `f834193ee5246f775624c0adca9a2501bb3dc88a` | 2026-12-31 | #238 |
| `fix/builder-canonical-repository` | `f2ed8e7d3277e3356187160918ea42520cab5386` | 2026-12-27 | #121 |
| `fix/builder-clean-download` | `9caa544f07f6de889d9eb5468d00d63900aa4ff0` | 2026-12-31 | #222 |
| `fix/builder-flash-types` | `ba751735a5d47ad6977f4fd28da933ac4dd67b19` | 2026-12-28 | #131 |
| `fix/builder-package-required-payload` | `ea460dde3043e1be4230f1cf7777c503af7a11f0` | 2026-12-28 | #145 |
| `fix/builder-receipt-board-binding` | `cf58043a59e96819ca72197716be9463ebed4855` | 2026-12-28 | #136 |
| `fix/builder-single-profile` | `b5e6a36aaff6e76f1713b3cd8d2699afa85a1f6d` | 2026-12-27 | #125 |
| `fix/bundle-profile-fs-ddns-validation` | `bc9f38bdf1c961793b36687e6e29a6fb493895e0` | 2026-12-31 | #233 |
| `fix/bundle-release-workflow-ref` | `d8f69e419954312dba955d2d0a5fcb585e8d1f57` | 2026-12-20 | #42 |
| `fix/bundle-usb-storage-validation` | `9709d675a6ac07d4a7f1d1de0cc2310fa6f47442` | 2026-12-31 | #229 |
| `fix/mi-4c-image-format` | `9622e1b97ac54815b7caee31f74ed897f330d896` | 2026-12-30 | #224 |
| `fix/recipient-ci-replay` | `a3acce33ab29247d32d6fe0a46d10f2c66d21f03` | 2026-12-27 | #100 |
| `fix/recipient-dependency-notices` | `fa9af64c11172731b5f972a0ae828282b9fdb470` | 2026-12-28 | #102 |
| `fix/recipient-iperf3-config-evidence` | `881a222c5dffe978e54be4328d989d004a5568ef` | 2026-12-31 | #225 |
| `fix/relocated-netfilter-verifier` | `effe806b4e9671214637cc70bde3bd340b5a17da` | 2026-12-29 | #191 |
| `fix/remove-local-skills-directory-20261229` | `98fc40f51b822cab6b178e0cc3f6aaa2e8a90788` | 2026-12-29 | #194 |
| `fix/strict-firmware-feature-checks` | `ea118c951421c51ac1dd3adae6d7f9a71a214a27` | 2026-12-27 | #101 |
| `fix/switch-stage-test-race` | `f8d54c2e27977504e71121ca8fe92691dbcda20c` | 2026-12-29 | #209 |
| `fix/uboot-gnu-inline` | `ae3f8cb44dfb45333801ad13a3124c09980e787e` | 2026-12-31 | #228 |
| `fix/usb-hid-kernel` | `9d0714afa8ab30b351779d852b91baf5663611b6` | 2026-12-28 | #103 |
| `fix/wg2-firewall-dns` | `252f926ebc0a14c9c974c0cf75fd8bbeb604fdb4` | 2026-12-26 | #88 |
| `fix/wg2-webui-firewall-refresh` | `e6576c9d582e9a45712eb3bb61d7c8df352ec0bb` | 2027-01-01 | #255 |
| `fix/wr1200js-manual-config-packager-fixture` | `5ad9b1d4ce924fe319e2b4c2197d6b662da0f1da` | 2026-12-31 | #221 |
| `fix/wr1200js-single-profile-artifact` | `c8181bef7edd00b4420fa0e2760b69b9d821ba33` | 2026-12-27 | #126 |
| `fix/wr1200js-wg1-export-stubby` | `84e1ad8f9f2dab6181cca6e8293e6cebaa7f15c4` | 2026-12-27 | #87 |
| `integration/older-pull-requests` | `b06269e9e4ed3b1f06f4a9b41a5ab4e36714e6dc` | 2026-12-28 | #169 |
| `policy/internal-use-proprietary-components-no-image-distribution-20270101` | `44531d9eb42122bfc1f79a5a7f7c8c467603b084` | 2027-01-01 | #258 |
| `port/tl-wr840n-v4-hardware-contract` | `632efa8dbbf6341d282463129e4d5cc672217750` | 2026-12-31 | #218 |
| `port/tl-wr840n-v4-profile-candidate` | `3bb3dc2593b9a93303face51c4b1a5be0fac064e` | 2026-12-30 | #214 |
| `refactor/builder-bundle-engine` | `40e9cac3c94643010ed14f6f6aa2afaba79f650e` | 2026-12-27 | #130 |
| `refactor/builder-bundle-selection` | `9a93c7040644156f0494455b2ce990ae525395a1` | 2026-12-27 | #132 |
| `refactor/canonical-board-description-20261229` | `5966ec8766753bbe03aa3ac0d4cd6686b2fcb360` | 2026-12-30 | #208 |
| `refactor/iot-tools-layout-20261229` | `b7e25f30a8939ab00f3f453869aa8b2b51b68678` | 2026-12-29 | #207 |
| `refactor/recipient-compile-engine` | `f0c9f02e8a4da0b635eb0370b52d676dffbf853e` | 2026-12-28 | #140 |
| `refactor/wr1200js-workflow-scripts` | `a8d757f8915a606606197688df56e90cce5297e2` | 2027-01-02 | #265 |
| `repo/organize-pbr-m1-bootloader` | `87500bca0db8f53f130da23db111bff6705a58f1` | 2026-12-28 | #164 |
| `test/archer-c20-v4-light-performance` | `f34b8763b727ed169e7cbff7c139131a1a130696` | 2027-01-01 | #260 |
| `test/r3gv2-no-usb` | `22753c3a04e3daa60175c07865571910a1ca201d` | 2026-12-31 | #243 |

## Deleted, kept by a pull request

The pull requests and their commits stay on GitHub.

| Branch | Tip | Last commit | Pull request |
| --- | --- | --- | --- |
| `audit/dependency-licenses-20261229` | `f34120a6ecaeab17f0c72e384b395af5b33dc7f2` | 2026-12-29 | #201 |
| `build/canonical-recipient-config` | `8a2a5dd0c489dba05b81487a91a2afb824809ce9` | 2026-12-28 | #162 |
| `build/checksum-all-wr1200js-package-files` | `6346ae9a2dcab1400f33daec5a77e2358cbbc47a` | 2026-12-28 | #172 |
| `build/focus-builder-download-on-installation` | `85e4f78ceca841caae313a77a58b660870baad99` | 2026-12-28 | #175 |
| `build/match-recipient-zip-profile-layout` | `ca032c69f6c9d2cd13684b1159de663835c1a308` | 2026-12-28 | #171 |
| `build/share-recipient-registry-reader` | `a27d2a698e0b201262aff24f73ba6107e6537af3` | 2026-12-28 | #173 |
| `build/validate-recipient-catalog-links` | `26e1ab278a91eb549efe73f28136caafaec8f5cd` | 2026-12-28 | #163 |
| `build/verify-bundle-profile-deliverables` | `6b8dbd67d99d6e2f04efd20ced99676fbe0d2337` | 2026-12-28 | #170 |
| `build/verify-bundle-receipts` | `4f9fc11719020097f50d41753e8731f83563f325` | 2026-12-29 | #181 |
| `chore/minimal-root-tree` | `105ae71d90b8db84044d213f3a88c00b7d2162cd` | 2026-12-29 | #190 |
| `ci/skip-abi-for-repository-validation` | `50cd200f69b6ea35734074b3beaf5350c8cbb6fb` | 2026-12-28 | #166 |
| `codex/bundle-43-image-gates` | `481b3f3ff1e4d52c1f61c271c6d23871ada551b0` | 2026-12-24 | #68 |
| `codex/stubby-resolver-catalog` | `7678a2126bec316e3d1f3291c0a3fa237574d953` | 2026-12-28 | #150 |
| `codex/zapret2-nilabsent-parity` | `425b33de5dc000471ac98163e08f536ef6c5c04a` | 2026-12-28 | #149 |
| `docs/agents-component-porting-policy` | `97bb71496ff216133d0260ca61d66624d4f63865` | 2026-12-30 | #219 |
| `docs/board-catalog-source-boundary` | `c93349f64931decd0cf7cdf6d25cb47d342d79af` | 2026-12-28 | #156 |
| `docs/board-registry-schema` | `3364162406900bc211bdaa8f14bdf21ea3676388` | 2026-12-28 | #158 |
| `docs/builder-image-verification` | `eded6190ea7783dec396eb3d2262c7f718ea31f3` | 2026-12-29 | #180 |
| `docs/builder-source-archive-evidence` | `d1634bbac33136950630efdff50e1e689884de34` | 2026-12-28 | #147 |
| `docs/builder-verification-checkpoint` | `22ae24f3eeb227dabad99347aa90c04c935d2e00` | 2026-12-28 | #174 |
| `docs/bundle-reuse-evidence` | `5dcdad4cc819e214849cfd850ff10951a714e182` | 2026-12-29 | #196 |
| `docs/catalog-migration-note` | `7a235b421470ef93f379ad0810a5fccd3c59537e` | 2026-12-28 | #159 |
| `docs/catalog-regeneration-wrapper-test` | `c2b0f3868e9432a65e50ee261c11afffcd252975` | 2026-12-28 | #155 |
| `docs/current-firmware-delivery-status` | `eed0e3b2adfe9648c7e2cd7f5b553840c16b9785` | 2026-12-28 | #165 |
| `docs/dropbear-permitlisten-audit` | `5f940dd5568d6459076fb029ce60048d35666f05` | 2026-12-28 | #157 |
| `docs/link-router-profiles` | `926b5a4a583d9aaded73cae11849f0f315eaa9a9` | 2026-12-29 | #186 |
| `docs/manual-profile-config-contract` | `4f153a298c888b6a4ee5a54258ab940aa191471b` | 2026-12-29 | #188 |
| `docs/mi-4c-breed` | `3caf5d2570a1288edc74299d1fc8c80f4431aad1` | 2026-12-28 | #160 |
| `docs/modernize-agents-md` | `197d4436de405345ae2010acfc476913c8e7e9a3` | 2026-12-28 | #148 |
| `docs/public-doc-path-gate` | `79c07ef6a2c286158111b0b468292277341bba41` | 2026-12-28 | #161 |
| `docs/queue-archer-c20-v4` | `570a889d23b610a322c51c02f700c3f9078f0c37` | 2026-12-28 | #151 |
| `docs/readme-router-table-spoiler` | `909dc8ead9d2e39986418d855cc73a3a0f536594` | 2026-12-28 | #153 |
| `docs/record-bundle-verification` | `c7975979c5bded1d2c516ea46f742874716d1b76` | 2026-12-29 | #187 |
| `docs/repository-governance-checkpoint` | `6d6b7eb2c65ab0f1b1259f05756db69ffd3c5943` | 2026-12-28 | #154 |
| `docs/single-radio-band-steering` | `de1f3cab364f910709a2a715e9301e26c0e1034c` | 2026-12-29 | #183 |
| `docs/wr1200js-all-builder-verification` | `f6b5bb7c4b72b1482a672e4626a972aaf337b0cd` | 2026-12-29 | #182 |
| `feat/chatgpt-github-actions-comment-control` | `2af59c17f87b5e4d29fe366a568862cf44f5134f` | 2026-12-31 | #231 |
| `feat/mi-4c-stock-bootloader-note` | `c431b4e8b5c797e89e6ab990e7fb8763d9a7ecfd` | 2026-12-29 | #197 |
| `fix/classify-usb-media-in-setup-guide` | `068623c20e44393ad983190e4291c354a0bdabb9` | 2026-12-28 | #179 |
| `fix/classify-usb-media-selectors` | `c8644b7d3376ccb6624d6f018509e566ad41b5b9` | 2026-12-28 | #176 |
| `fix/relocated-overlay-runtime-paths` | `e40b112d4b051beeb06a3c383ee51c0c8705e59a` | 2026-12-29 | #192 |
| `fix/toolchain-policy-recipient-matrix` | `69391e00d44e57d582f1d4a09d2a871c334c60b7` | 2026-12-29 | #205 |
