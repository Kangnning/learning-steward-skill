#!/usr/bin/env python3
"""study-steward ledger — deterministic 1/3/7 spaced-repetition bookkeeping.
Rules: 2 consecutive correct => done; wrong => remaining points shift one step right;
>=2 wrong => stubborn (appears daily until 2 consecutive correct). Idempotent add.
All judgment inputs come from the user; this tool never guesses correctness.

Chain points store full ISO dates (YYYY-MM-DD:state) since v1.1; ledgers written
by v1.0 (mm-dd:state) are migrated in place on first load."""
import argparse
import datetime
import json
import os
import re
import sys
import uuid

RULE = "1/3/7 spaced review; 2 consecutive correct => done; wrong => push; >=2 wrong => stubborn"
STEPS = [1, 3, 7]

def d(s=None):
    if not s:
        return datetime.date.today()
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        sys.stderr.write(f"bad --date '{s}': expected YYYY-MM-DD\n")
        sys.exit(1)

def key(t):
    # uuid over topic-hash: t.visible topic stability is nice but collisions
    # corrupt items; an 8-hex random id keeps the ledger consistent. `t` kept
    # in the signature for future hash-based opt-in.
    return 's-' + uuid.uuid4().hex[:8]

SCHEMA_VERSION = 2

def load(p):
    if not os.path.exists(p):
        return {"items": [], "rule": RULE, "last_ingest": None, "schema_version": SCHEMA_VERSION}
    with open(p, encoding='utf-8') as f:
        try:
            l = json.load(f)
        except ValueError as e:
            sys.stderr.write(f"ledger file is not valid JSON: {p} ({e})\n")
            sys.exit(1)
    if l.get('schema_version') != SCHEMA_VERSION:
        l = migrate(l)
    return l

def save(p, l):
    tmp = f"{p}.tmp"
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(l, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)  # atomic: an interrupted write can no longer corrupt the ledger

_OLD = re.compile(r'^(\d{2})-(\d{2}):')

def migrate(l):
    """schema 1 ledgers stored chain points as mm-dd:state without a year.
    Anchor the year on the item's ISO `due` (not today!) so a December ledger
    opened in March resolves into the past, not the future. Points whose
    mm-dd is an impossible date become :skipped so report keeps working."""
    today = datetime.date.today()
    n, did = 0, False
    for it in l.get('items', []):
        if it.get('stubborn') is None and 'stubborn' in (it.get('note') or ''):
            it['stubborn'] = True  # backfill explicit flag from legacy note
            did = True
        chain = it.get('chain') or []
        if not any(_OLD.match(c) for c in chain):
            continue
        due = None
        if it.get('due'):
            try:
                due = datetime.date.fromisoformat(it['due'])
            except ValueError:
                due = None
        anchor = due or today
        weak_anchor = due is None  # no reliable year anchor: today may misplace far points
        changed, skipped = False, 0
        fixed = []
        for c in chain:
            m = _OLD.match(c)
            if not m:
                fixed.append(c)
                continue
            mm, dd = int(m.group(1)), int(m.group(2))
            point = None
            for yr in (anchor.year, anchor.year + 1):
                try:
                    cand = datetime.date(yr, mm, dd)
                except ValueError:
                    break  # impossible date -> skipped below
                if datetime.timedelta(days=-14) <= cand - anchor <= datetime.timedelta(days=90):
                    point = cand
                    break
            if point:
                fixed.append(f"{point.isoformat()}:{c.split(':', 1)[1]}")
            else:
                # keep the original mm-dd text for readability; state must leave
                # pending so report/mark never parse the broken date
                fixed.append(f"{c.split(':', 1)[0]}:skipped")
                skipped += 1
            changed = True
        it['chain'] = fixed
        if changed:
            n += 1
            did = True
            it['note'] = (it.get('note') or '') + f' | migrated@{today.isoformat()}'
            if skipped:
                hint = ' — no due anchor, please verify manually' if weak_anchor else ''
                sys.stderr.write(f"'{it['topic']}': {skipped} unfixable chain point(s) -> skipped{hint}\n")
    if did:
        if n:
            sys.stderr.write(f"migrated {n} item(s) to ISO chain dates\n")
        l['last_migration'] = today.isoformat()  # gate report-mode persistence too
        l['_migrated_now'] = True  # transient: persist on this load only, popped before save
    l['schema_version'] = SCHEMA_VERSION
    return l

def find(l, t):
    return next((x for x in l['items'] if x['topic'] == t), None)

def mkpoint(day, state='pending'):
    return f"{day.isoformat()}:{state}"

def cmd_init(a, l):
    print(f"ledger ready at {a.file} (items={len(l['items'])})")

def cmd_add(a, l):
    t0 = d(a.date)
    ex = find(l, a.topic)
    if ex and not ex.get('done'):
        print(f"skip: '{a.topic}' already on ledger (idempotent)")
        return
    if ex and ex.get('done'):
        note = re.sub(r'\s*\|\s*stubborn@\S+', '', ex.get('note') or '')
        ex.update(done=False, chain=[mkpoint(t0 + datetime.timedelta(days=s)) for s in STEPS],
                  fails=0, stubborn=False, note=note + ' | re-added ' + t0.isoformat())
        print(f"re-added (was done): {a.topic}")
        return
    item = {"id": key(a.topic), "topic": a.topic, "prompt": a.prompt or "",
            "source": a.source or "", "due": (t0 + datetime.timedelta(days=1)).isoformat(),
            "chain": [mkpoint(t0 + datetime.timedelta(days=s)) for s in STEPS],
            "done": False, "fails": 0, "stubborn": False, "note": ""}
    l['items'].append(item)
    print(f"added: {a.topic} chain={item['chain']}")

def cmd_mark(a, l):
    it = find(l, a.topic)
    if not it:
        print(f"NOGLOVE: no such topic '{a.topic}'", file=sys.stderr)
        sys.exit(1)
    if it.get('done'):
        print(f"already done: {a.topic}")
        return
    t0 = d(a.date)
    pend = [i for i, c in enumerate(it['chain']) if c.endswith(':pending')]
    if not pend:
        # every scheduled point is spent but the item is not done — the daily
        # stubborn-grading case: append a dated point so the answer still counts
        it['chain'].append(mkpoint(t0))
        pend = [len(it['chain']) - 1]
    i = pend[0]
    it['chain'][i] = f"{t0.isoformat()}:{a.result}"
    if a.result == 'correct':
        answered = [c.split(':', 1)[1] for c in it['chain']
                    if not c.endswith(':pending') and not c.endswith(':skipped')]
        streak = 0
        for s in reversed(answered):  # consecutive = most recent answered points
            if s == 'correct':
                streak += 1
            else:
                break
        if streak >= 2:
            it['done'] = True
            it['stubborn'] = False
            it['chain'] = [c if ':correct' in c else c.split(':', 1)[0] + ':skipped' for c in it['chain']]
            it['due'] = t0.isoformat()
            print(f"DONE: {it['topic']} (2 consecutive correct)")
        else:
            print(f"correct 1/2: {it['topic']}, next point stands")
    else:
        it['fails'] = it.get('fails', 0) + 1
        # shift remaining pending points one step right: +3, +7, +7...
        rem = [j for j in range(i + 1, len(it['chain'])) if it['chain'][j].endswith(':pending')]
        offsets = [3, 7, 7]
        for n, j in enumerate(rem):
            it['chain'][j] = mkpoint(t0 + datetime.timedelta(days=offsets[min(n, 2)]))
        it['due'] = t0.isoformat()
        if it['fails'] >= 2:
            it['stubborn'] = True
            it['note'] = (it.get('note') or '') + f' | stubborn@{t0.isoformat()}'
            print(f"STUBBORN: {it['topic']} (fails={it['fails']}) — daily from now on")
        else:
            it['note'] = (it.get('note') or '') + f' | pushed x1@{t0.isoformat()}'
            print(f"pushed: {it['topic']}, remaining points shifted")
    # keep due = earliest pending date (chain dates are full ISO since v1.1)
    pend_dates = [datetime.date.fromisoformat(c.split(':', 1)[0])
                  for c in it['chain'] if c.endswith(':pending')]
    if pend_dates:
        it['due'] = min(pend_dates).isoformat()

def cmd_report(a, l):
    t0 = d(a.date)
    today_pts, overdue, stubborn, due_soon = [], [], [], []
    for it in l['items']:
        if it.get('done'):
            continue
        if it.get('stubborn') or 'stubborn' in (it.get('note') or ''):
            stubborn.append(it['topic'])
        for c in it['chain']:
            if not c.endswith(':pending'):
                continue
            dt = datetime.date.fromisoformat(c.split(':', 1)[0])
            if dt == t0:
                today_pts.append(it['topic'])
            elif dt < t0:
                overdue.append((it['topic'], dt.isoformat()))
            elif (dt - t0).days <= 2:
                due_soon.append((it['topic'], dt.isoformat()))
    print(f"== 复习晨报 {t0.isoformat()} ==")
    print(f"今日点位({len(today_pts)}): " + ('、'.join(today_pts) or '无'))
    print(f"逾期区({len(overdue)}): " + ('、'.join(f"{t}({dd})" for t, dd in overdue) or '无'))
    print(f"顽固区({len(stubborn)}): " + ('、'.join(stubborn) or '无'))
    print(f"两天内到点({len(due_soon)}): " + ('、'.join(f"{t}({dd})" for t, dd in due_soon) or '无'))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['init', 'add', 'mark', 'report'])
    ap.add_argument('--file', default='study_ledger.json')
    ap.add_argument('--topic'); ap.add_argument('--prompt'); ap.add_argument('--source')
    ap.add_argument('--result', choices=['correct', 'wrong'])
    ap.add_argument('--date')
    a = ap.parse_args()
    if a.cmd in ('add', 'mark') and not a.topic:
        sys.stderr.write(f"--topic is required for '{a.cmd}'\n")
        sys.exit(1)
    l = load(a.file)
    {'init': cmd_init, 'add': cmd_add, 'mark': cmd_mark, 'report': cmd_report}[a.cmd](a, l)
    migrated_now = l.pop('_migrated_now', False)  # never serialized
    if a.cmd != 'report':
        l['last_ingest'] = datetime.datetime.now().isoformat(timespec='seconds')
        save(a.file, l)
    elif migrated_now:
        save(a.file, l)  # read-only command writes once: only the load that migrated

if __name__ == '__main__':
    main()
