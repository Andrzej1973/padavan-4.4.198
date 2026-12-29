# IoT tooling layout

This directory contains host-side tooling and source fragments for the WR1200JS IoT work. Files are grouped by responsibility where the call graph has a stable boundary:

- `ci/` — workflow-level shell entrypoints. Run them from the repository root; their arguments and outputs remain unchanged.
- `audit/` — read-only source, candidate and concurrency audits. These scripts inspect inputs and emit evidence; they do not prepare or install a candidate.
- `candidates/` — pinned experimental candidate source snapshots.
- `fixtures/` — small test fixtures.

## Transitional root-level tools

The flat root is retained for the tightly coupled legacy families:

- `check-*` — host checks, source-contract tests and C fixtures;
- `prepare-*` — source extractors, candidate transformers and preparation generators;
- `*.c`, `*.h`, `*.inc` — staged runtime fragments and shared interfaces;
- other build/package helpers that share those scripts' relative-file contracts.

These families are intentionally not moved in this pass. Many tests and generators resolve sibling files relative to their own path, compiler commands use `-Itools/iot`, and evidence documents pin historical paths or hashes. Moving them as a blind filename operation would change behavior or invalidate evidence.

The original root paths for the moved `ci-*` and `audit-*` commands are kept as relative symlinks for compatibility. New workflow code should use the canonical paths under `ci/` and `audit/`. When migrating another family, update its callers, path resolution, workflow commands and regression tests in the same change.
