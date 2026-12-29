# Pinned dependency sources

The canonical source provenance manifest is `sources.lock.json` in this
directory. It records source revisions, origins, repository archives,
checksums and license evidence. The review disposition and scope for every
source are recorded in [the dependency license audit](../../../docs/DEPENDENCY-LICENSE-AUDIT.md).

The preserved source archives remain under `sources/archives/`.
Do not edit an archive record without verifying the bytes, SHA-256, consumers
and relevant license notices.

See `../../../docs/BUILD-SYSTEM.md` for the build and offline-source contract.
