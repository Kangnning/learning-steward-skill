# Changelog

## v1.2 (2026-12-23)

- `items` gain an explicit `stubborn` boolean (set on 2nd fail, reset on re-add); legacy ledgers backfill it from `note` during migration; `report` keeps the note fallback for hand-edited ledgers
- Docs aligned with schema v2: rules.md/use-cases.md now show full ISO chain dates and uuid ids (the `slot` field never existed in code and is removed from docs)
- `assets/ledger.empty.json` now carries `schema_version: 2`
- Added `.gitignore` (caches, local ledger files) and `[project]` metadata in `pyproject.toml`

## v1.1 (2026-12-23)

**Migration notice: ledgers created by v1.0 are upgraded automatically on first load (schema v2). No manual action needed.**

- Chain points now store full ISO dates (`YYYY-MM-DD:state`); legacy `mm-dd` points are migrated once, anchored on each item's ISO `due` so year boundaries resolve correctly (a December ledger opened in March stays in the past)
- Unfixable legacy points (impossible dates like `02-30`) become `1970-01-01:skipped` with a stderr warning instead of crashing `report`
- Migration is gated by `schema_version` and runs exactly once per ledger
- Item ids switched from crc32 (4-digit, collision-prone) to 8-char uuid hex
- `mark` errors (unknown topic, no pending points) now exit non-zero and print to stderr; success output unchanged on stdout
- Removed a dead self-assignment in `cmd_mark`; `due` is settled on DONE
- Added pytest suite (11 cases incl. cross-year boundary, migration anchor, unfixable dates) and GitHub Actions CI (ruff + pytest)
- `mark` on a fully-spent open item (the daily stubborn-grading case) appends a dated point instead of exiting with an error, so stubborn items can actually clear
- Added MIT LICENSE file (README already declared MIT)

## v1.0 (2026-12-17)

- Initial release: 1/3/7 spaced-repetition ledger, idempotent daily-report ingestion, morning briefing, human-graded settlement
