#!/usr/bin/env python3
"""Merge Stage B round-2 codes into stageB_final_codes.csv.
dominance, duration_class: agreed values kept; disagreements take the human's
final_* from adjudication_for_human.csv (blank -> UNCLEAR).
mode, channel: agreed values kept; disagreements -> UNCLEAR (reported only, not used in the test).
Run inside codebook/stageB/round2."""
import json, csv
from collections import Counter
L = lambda p: {json.loads(l)['situation_id']: json.loads(l) for l in open(p) if l.strip()}
cl, cx = L('labels_claude_B_r2.jsonl'), L('labels_codex_B_r2.jsonl')
adj = {r['situation_id']: r for r in csv.DictReader(open('adjudication_for_human.csv'))}
OK = {'dominance': {'YES', 'NO', 'UNCLEAR'}, 'duration_class': {'SHORT', 'MEDIUM', 'LONG', 'UNCLEAR'}}
out = []
for k in cl:
    a, b = cl[k], cx[k]
    rec = {'situation_id': k}
    for v in ('dominance', 'duration_class'):
        if a[v] == b[v]:
            rec[v], rec[v + '_source'] = a[v], 'both_models'
        else:
            val = adj[k]['final_' + v].strip() or 'UNCLEAR'
            assert val in OK[v], (k, v, val)
            rec[v], rec[v + '_source'] = val, 'human_adjudication'
    for v in ('mode', 'channel'):
        rec[v] = a[v] if a[v] == b[v] else 'UNCLEAR'
    out.append(rec)
cols = ['situation_id', 'dominance', 'dominance_source', 'duration_class', 'duration_class_source', 'mode', 'channel']
with open('../stageB_final_codes.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(out)
print(len(out), 'situations;', 'dominance', dict(Counter(r['dominance'] for r in out)), 'duration', dict(Counter(r['duration_class'] for r in out)))
