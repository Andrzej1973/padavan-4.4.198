# Board admission registry

The canonical board admission manifest is `boards.json` in this directory.

It controls which models are admitted to firmware builds, their build recipes,
configuration paths, hardware metadata and package workflow inputs. The
Builder CLI and existing recipe adapters derive their inputs from this file. There is no separate per-board recipe metadata object. Update it through
the documented board-admission process and run the repository catalog checks.

- Build profiles: [`profiles/`](profiles/)
- Schema: `../../../builder/schemas/board-registry-v2.schema.json`
- Builder CLI: `../../../builder/cli/catalog.py`
- Board/profile guide: `../../../docs/BOARD-PROFILE-ARCHITECTURE.md`
- New-board procedure: `../../../builder/docs/adding-a-board.md`
