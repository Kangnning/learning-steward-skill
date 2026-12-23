# Changelog

## v1.1 (2026-12-23)

**Migration notice: ledgers created by v1.0 are upgraded automatically on first load (schema v2). No manual action needed.**

- Chain points now store full ISO dates (`YYYY-MM-DD:state`); legacy `mm-dd` points are migrated once, anchored on each item's ISO `due` so year boundaries resolve correctly (a December ledger opened in March stays in the past)
- Unfixable legacy points (impossible dates like `02-30`) become `1970-01-01:skipped` with a stderr warning instead of crashing `report`
- Migration is gated by `schema_version` and runs exactly once per ledger
- Item ids switched from crc32 (4-digit, collision-prone) to 8-char uuid hex
- `mark` errors (unknown topic, no pending points) now exit non-zero and print to stderr; success output unchanged on stdout
- Removed a dead self-assignment in `cmd_mark`; `due` is settled on DONE
- Added pytest suite (11 cases incl. cross-year boundary, migration anchor, unfixable dates) and GitHub Actions CI (ruff + pytest)
- Added MIT LICENSE file (README already declared MIT)

## v1.0 (2026-12-17)

- Initial release: 1/3/7 spaced-repetition ledger, idempotent daily-report ingestion, morning briefing, human-graded settlement
