# Changelog

## v1.2.1 (2026-12-23)

- `report` is write-once again: it persists a migration only on the load that performed it, instead of rewriting the file on every run
- Migration window widened: pending points up to 14 days **before** `due` now resolve instead of being skipped (a pushed-forward due no longer strands them)
- In-code note: "deterministic" refers to grading/search behaviour — item ids stay random uuid by design

## v1.2 (2026-12-23)

**Migration notice: ledgers created by v1.0 are upgraded automatically on first load (schema v2). No manual action needed.**

- Explicit `stubborn` boolean on items: set on the 2nd fail, reset on re-add and on DONE; legacy ledgers backfill it from `note` during migration; `report` keeps the note fallback for hand-edited ledgers
- **Bug fix — streak counting**: the two-consecutive-correct rule is now counted over answered points in answer order; it was counted from the head of the chain, so a wrong-wrong-correct-correct run never cleared
- **Bug fix — daily stubborn grading**: `mark` on a fully-spent open item appends a dated point instead of exiting with an error, so stubborn items can actually clear their two daily corrects
- Re-add strips legacy `stubborn@` notes so a cleared item does not haunt the morning briefing again
- CLI robustness: corrupt ledger JSON, invalid `--date`, missing `--topic` → readable stderr message + exit 1 (previously a raw traceback)
- Atomic ledger writes (temp file + rename): an interrupted run can no longer corrupt the file
- Docs aligned with schema v2: rules.md/use-cases.md now show full ISO chain dates and uuid ids (the `slot` field never existed in code and is removed from docs)
- `assets/ledger.empty.json` now carries `schema_version: 2`
- Item ids switched from crc32 (4-digit, collision-prone) to 8-char uuid hex
- CI: pytest matrix 3.10 / 3.11 / 3.12 (floor raised from 3.9 — honest tested floor); dev extras declared in `pyproject.toml`
- Added MIT LICENSE file (README already declared MIT); added `.gitignore`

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
