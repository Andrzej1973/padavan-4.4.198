# Review of the older Classic bundle draft

[PR #58](https://github.com/Andrzej1973/padavan-4.4.198/pull/58) was reviewed
against main revision `617a4e3808e5496a90ec25eac04c5c73704d0713`.

- The current recipient packager uses the WR1200JS ZIP writer and verifies
  shared-service reports. The older dedicated Mi Mini and Mi Router 4
  packagers in the draft are no longer in the active tree.
- The current recipient build verifies assembled ROMFS and the final board
  image before upload. Its service report is included in the board ZIP.
- The draft also proposed reopening each TRX inside the ZIP at aggregation
  time to compare service files with its effective configuration. The
  current aggregator records outer file hashes and build provenance. It
  does not repeat that inner check, including for reused artifacts.

Keep the draft as a reference. Port any remaining check against the
current board catalogue and package layout, with fixtures for fresh and
reused artifacts. The draft's old packaging entry points would conflict
with the current build path.
