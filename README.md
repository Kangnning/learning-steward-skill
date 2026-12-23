# Study Steward — AI Learning Steward (QwenPaw Skill)

Turn "what I learned today" into a self-rolling review ledger: **automatic 1/3/7 scheduling, two consecutive correct answers to clear an item, wrong answers push the schedule, two total misses escalate to a "stubborn" item, and a morning briefing that reminds but never quizzes.**

## What it does

- **Evening · Daily-report ingestion** — paste your study daily report; the agent parses knowledge points into the ledger (+1/+3/+7 review points) and settles results from your feedback (clear / push / stubborn flag), replying with a diff you can verify item by item
- **Morning · Review briefing** — a cron pushes three sections: today's due points / overdue / stubborn. It only reminds; it never generates questions
- **Human judges** — correctness comes from the learner; the agent never self-grades or guesses results (no hallucinated settlement, by design)
- **Idempotent ingestion** — pasting the same daily report twice never creates duplicate entries; the ledger is a single JSON that stays on your machine

## Quick start

```bash
python3 scripts/ledger.py init   --file study_ledger.json
python3 scripts/ledger.py add    --file study_ledger.json --topic "quadratic inequality" --prompt "solve x²-3x+2<0" --date 2026-12-18
python3 scripts/ledger.py report --file study_ledger.json --date 2026-12-19
python3 scripts/ledger.py mark   --file study_ledger.json --topic "quadratic inequality" --result correct --date 2026-12-19
```

Install into QwenPaw:

```bash
qwenpaw skills install https://www.modelscope.cn/skills/adrianwangk/learning-steward-skill
```

Then just talk to the agent: *"Create a review ledger for Alice: today I learned X, Y, Z."* Optional cron templates live in `SKILL.md` (enabled only after user review — never auto-registered).

## Rules at a glance

1. Every new knowledge point gets review points at **+1 / +3 / +7** days
2. Two **consecutive** correct marks clear an item (`done`); remaining points are voided
3. A wrong answer shifts remaining points one step right (`push`)
4. Two total misses escalate to **stubborn** — surfaced daily until two consecutive corrects
5. Idempotent `add`: re-adding an open topic is a no-op
6. Grading belongs to the human, always

## Docs

- [`references/rules.md`](references/rules.md) — ledger schema & full rules
- [`references/use-cases.md`](references/use-cases.md) — three reproducible use cases (official format: task / input / steps / expected / actual)
- [`README_CN.md`](README_CN.md) — 中文说明

## Development

```bash
pip install pytest ruff
ruff check scripts/ tests/
pytest -q
```

[![CI](https://github.com/Kangnning/learning-steward-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/Kangnning/learning-steward-skill/actions/workflows/ci.yml)

## Changelog

See [CHANGELOG.md](CHANGELOG.md) — v1.2 adds an explicit `stubborn` flag; v1.1 migrates legacy `mm-dd` chain points to full ISO dates (schema v2, runs once automatically).

## Contest

Entry for the **2026 QwenPaw Plugin & Agent Card Challenge** (Agent Card track, custom topic). All demo data is fictional (student Alice) — zero real user data.

License: MIT
