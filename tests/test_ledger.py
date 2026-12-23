"""Black-box tests for ledger.py — run via pytest from the pkg directory."""
import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / 'scripts' / 'ledger.py'


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          check=False, capture_output=True, text=True)


def add(tmp_path, topic='t1', date='2026-12-20'):
    return run('add', '--file', str(tmp_path / 'l.json'), '--topic', topic, '--date', date)


def ledger(tmp_path):
    with open(tmp_path / 'l.json', encoding='utf-8') as f:
        return json.load(f)


def mark(tmp_path, topic, result, date):
    return run('mark', '--file', str(tmp_path / 'l.json'),
               '--topic', topic, '--result', result, '--date', date)


def chain_dates(tmp_path, topic='t1'):
    it = next(x for x in ledger(tmp_path)['items'] if x['topic'] == topic)
    return [c.split(':', 1)[0] for c in it['chain']]


def test_idempotent_add(tmp_path):
    add(tmp_path)
    r = add(tmp_path)
    assert 'skip' in r.stdout
    assert len(ledger(tmp_path)['items']) == 1


def test_id_is_uuid8(tmp_path):
    add(tmp_path)
    it = ledger(tmp_path)['items'][0]
    assert it['id'].startswith('s-') and len(it['id']) == 10
    assert all(c in '0123456789abcdef' for c in it['id'][2:])


def test_two_consecutive_correct_done(tmp_path):
    add(tmp_path)
    mark(tmp_path, 't1', 'correct', '2026-12-21')
    r = mark(tmp_path, 't1', 'correct', '2026-12-24')
    assert 'DONE' in r.stdout
    assert ledger(tmp_path)['items'][0]['done'] is True


def test_wrong_pushes_remaining(tmp_path):
    add(tmp_path)
    mark(tmp_path, 't1', 'wrong', '2026-12-21')
    it = ledger(tmp_path)['items'][0]
    assert it['fails'] == 1 and it['done'] is False
    assert chain_dates(tmp_path) == ['2026-12-21', '2026-12-24', '2026-12-28']


def test_two_wrong_stubborn(tmp_path):
    add(tmp_path)
    mark(tmp_path, 't1', 'wrong', '2026-12-21')
    mark(tmp_path, 't1', 'wrong', '2026-12-24')
    it = ledger(tmp_path)['items'][0]
    assert it['fails'] == 2 and 'stubborn' in it['note']
    assert it['stubborn'] is True


def test_cross_year_chain_and_report(tmp_path):
    """The old mm-dd + date.replace() design broke exactly here."""
    add(tmp_path, date='2026-12-30')
    assert chain_dates(tmp_path) == ['2026-12-31', '2027-01-02', '2027-01-06']
    mark(tmp_path, 't1', 'wrong', '2026-12-31')  # push remaining into 2027
    assert chain_dates(tmp_path) == ['2026-12-31', '2027-01-03', '2027-01-07']
    it = ledger(tmp_path)['items'][0]
    assert it['due'] == '2027-01-03'  # old code computed 2026-01-03 here
    r = run('report', '--file', str(tmp_path / 'l.json'), '--date', '2027-01-03')
    assert 't1' in r.stdout.split('今日点位')[1].split('逾期区')[0]


def test_migration_from_v1_mmdd(tmp_path):
    p = tmp_path / 'l.json'
    with open(p, 'w', encoding='utf-8') as f:
        json.dump({"items": [{"id": "s-0001", "topic": "old", "prompt": "", "source": "",
                              "due": "2026-12-21", "chain": ["12-21:pending", "12-23:pending",
                                                             "12-27:pending"],
                              "done": False, "fails": 0, "note": ""}],
                   "rule": "x", "last_ingest": None}, f)
    r = run('report', '--file', str(p), '--date', '2026-12-21')
    assert 'migrated' in r.stderr
    assert chain_dates(tmp_path, 'old') == ['2026-12-21', '2026-12-23', '2026-12-27']


def test_readd_after_done(tmp_path):
    add(tmp_path)
    mark(tmp_path, 't1', 'correct', '2026-12-21')
    mark(tmp_path, 't1', 'correct', '2026-12-24')
    r = add(tmp_path)
    assert 're-added' in r.stdout
    it = ledger(tmp_path)['items'][0]
    assert it['done'] is False and len(it['chain']) == 3


def test_readd_clears_legacy_stubborn(tmp_path):
    add(tmp_path)
    mark(tmp_path, 't1', 'wrong', '2026-12-21')
    mark(tmp_path, 't1', 'wrong', '2026-12-24')   # stubborn
    mark(tmp_path, 't1', 'correct', '2026-12-25')  # stubborn clears on daily passes
    mark(tmp_path, 't1', 'correct', '2026-12-26')  # done -> stubborn False
    it = ledger(tmp_path)['items'][0]
    assert it['done'] is True and it['stubborn'] is False
    add(tmp_path)                                   # re-add
    it = ledger(tmp_path)['items'][0]
    assert it['stubborn'] is False and 'stubborn' not in it['note']
    r = run('report', '--file', str(tmp_path / 'l.json'), '--date', '2026-12-27')
    assert 't1' not in r.stdout.split('顽固区')[1].split('两天内')[0]


def test_corrupt_ledger_nonzero_exit(tmp_path):
    p = tmp_path / 'l.json'
    p.write_text('{not json', encoding='utf-8')
    r = run('report', '--file', str(p))
    assert r.returncode == 1 and 'not valid JSON' in r.stderr


def test_bad_date_nonzero_exit(tmp_path):
    r = run('add', '--file', str(tmp_path / 'l.json'), '--topic', 't', '--date', 'soon')
    assert r.returncode == 1 and 'bad --date' in r.stderr


def test_missing_topic_nonzero_exit(tmp_path):
    add(tmp_path)
    r = run('mark', '--file', str(tmp_path / 'l.json'), '--result', 'correct')
    assert r.returncode == 1 and '--topic is required' in r.stderr


def test_noglove_nonzero_exit(tmp_path):
    add(tmp_path)
    r = mark(tmp_path, 'ghost', 'correct', '2026-12-21')
    assert r.returncode == 1 and 'NOGLOVE' in r.stderr


def test_migration_anchor_uses_due_not_today(tmp_path):
    """December ledger opened months later must resolve into the past."""
    p = tmp_path / 'l.json'
    with open(p, 'w', encoding='utf-8') as f:
        json.dump({"items": [{"id": "s-0002", "topic": "old", "prompt": "", "source": "",
                              "due": "2025-12-21", "chain": ["12-21:pending", "12-24:pending"],
                              "done": False, "fails": 0, "note": ""}],
                   "rule": "x", "last_ingest": None}, f)
    run('report', '--file', str(p), '--date', '2026-06-01')
    assert chain_dates(tmp_path, 'old') == ['2025-12-21', '2025-12-24']


def test_report_writes_only_on_migration_load(tmp_path):
    p = tmp_path / 'l.json'
    with open(p, 'w', encoding='utf-8') as f:
        json.dump({"items": [{"id": "s-0005", "topic": "old", "prompt": "", "source": "",
                              "due": "2026-12-21", "chain": ["12-21:pending"],
                              "done": False, "fails": 0, "note": ""}],
                   "rule": "x", "last_ingest": None}, f)
    run('report', '--file', str(p), '--date', '2026-12-21')   # migrating load -> persists
    assert b'schema_version' in p.read_bytes()
    st = p.stat()
    os.utime(p, (st.st_atime, st.st_mtime - 100000))
    m0 = p.stat().st_mtime
    run('report', '--file', str(p), '--date', '2026-12-21')   # plain read -> no rewrite (mtime probe)
    assert p.stat().st_mtime == m0, 'report rewrote the ledger file'


def test_migration_accepts_points_before_due(tmp_path):
    p = tmp_path / 'l.json'
    with open(p, 'w', encoding='utf-8') as f:
        json.dump({"items": [{"id": "s-0006", "topic": "pushed", "prompt": "", "source": "",
                              "due": "2026-12-21", "chain": ["12-11:pending", "12-24:pending"],
                              "done": False, "fails": 0, "note": ""}],
                   "rule": "x", "last_ingest": None}, f)
    run('report', '--file', str(p), '--date', '2026-12-21')
    it = next(x for x in ledger(tmp_path)['items'] if x['topic'] == 'pushed')
    assert it['chain'] == ['2026-12-11:pending', '2026-12-24:pending']  # -10d resolves, not skipped


def test_migration_backfills_stubborn_flag(tmp_path):
    p = tmp_path / 'l.json'
    with open(p, 'w', encoding='utf-8') as f:
        json.dump({"items": [{"id": "s-0004", "topic": "legacy", "prompt": "", "source": "",
                              "due": "2026-12-21",
                              "chain": ["2026-12-21:pending", "2026-12-23:pending"],
                              "done": False, "fails": 2,
                              "note": " | stubborn@2026-12-21"}],
                   "rule": "x", "last_ingest": None}, f)  # no schema_version -> migration runs
    run('report', '--file', str(p), '--date', '2026-12-21')
    it = next(x for x in ledger(tmp_path)['items'] if x['topic'] == 'legacy')
    assert it['stubborn'] is True


def test_unfixable_point_skipped_and_migration_runs_once(tmp_path):
    p = tmp_path / 'l.json'
    with open(p, 'w', encoding='utf-8') as f:
        json.dump({"items": [{"id": "s-0003", "topic": "bad", "prompt": "", "source": "",
                              "due": "2026-12-21", "chain": ["12-21:pending", "02-30:pending"],
                              "done": False, "fails": 0, "note": ""}],
                   "rule": "x", "last_ingest": None}, f)
    r = run('report', '--file', str(p), '--date', '2026-12-21')  # old code: ValueError crash
    assert r.returncode == 0 and 'skipped' in r.stderr
    it = ledger(tmp_path)['bad'] if False else next(x for x in ledger(tmp_path)['items'] if x['topic'] == 'bad')
    assert it['chain'][1] == '02-30:skipped'
    note_after_first = it['note']
    run('report', '--file', str(p), '--date', '2026-12-21')  # schema gate: no second migration
    assert it['note'] == note_after_first and 'migrated@' in it['note']
