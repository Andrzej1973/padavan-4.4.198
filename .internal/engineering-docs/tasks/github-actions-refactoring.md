# GitHub Actions refactoring (P2.4)

Goal: shorter workflows with the same commands, messages and exit codes.

## Inventory, 2027-01-02

20 workflows, 6859 lines. Two files hold 64 % of them.

| Workflow | Lines | Steps | Main finding |
| --- | ---: | ---: | --- |
| `band-steering-abi.yml` | 2217 | 115 | One job. A 293-line step and about 45 steps with the same pattern: host build, host run, MIPS build |
| `build-padavan-4.4-wr1200js.yml` | 2197 | 170 | 14 steps hold inline programs, 440 lines in total |

Long steps are almost never copied between workflows. The exceptions are the
checkout of the pinned Padavan source and a few lines that read build records.
Firmware builds already use three reusable workflows, so more reusable
workflows would mostly add indirection. Scripts are the better target.

## Order of work

One block per pull request. Each script belongs to one subject; there is no
common "do everything" script.

1. IoT request mailbox checks: `tools/abi-checks/control-mailbox.sh`.
2. `Prepare pinned RC IoT bridge and owned radio-stop hook` (149 lines).
3. `Check bounded passive connected-device source parser` (117 lines).
4. `Verify current IoT recovery successor on host and MIPS` (77 lines).
5. The repeated host and MIPS module checks of Band Steering.
6. Inline Python of `build-padavan-4.4-wr1200js.yml`: build inputs record, ZIP
   comparison and license notices first, each as its own program.

## Rules for each block

- Scripts that only `band-steering-abi.yml` runs go to `tools/abi-checks/`.
  The build selector ignores this directory, so changes there do not start
  firmware builds. `check-firmware-ci.py` fails if any other file uses
  the directory.
- Before the move, record the commands of the old step with stub tools. The
  script must produce the same commands, files and exit codes.
- Keep a regression test that fails when an error is lost, for example without
  `pipefail`.
- Do not rename steps or artifacts.
- Run the changed workflow on GitHub and compare its artifact with the last
  successful run. Check the other workflows that use the script.
