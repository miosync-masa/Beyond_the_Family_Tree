#!/usr/bin/env python3
"""Merge round-2 labels into the final Stage A label file.
Agreed labels are kept; disagreements take the human's final_label (blank -> UNCLEAR).
Usage: python3 merge_final_labels.py   (run inside codebook/stageA/round2)"""
import json, csv
L = lambda p: {str(json.loads(l)['concept_id']): json.loads(l)['label'] for l in open(p) if l.strip()}
cl, cx = L('labels_claude_r2.jsonl'), L('labels_codex_r2.jsonl')
adj = {r['concept_id']: (r['final_label'].strip() or 'UNCLEAR') for r in csv.DictReader(open('adjudication_for_human.csv'))}
ok = {'MONO', 'LIVING', 'BODY_NATURE', 'KOTO', 'EMOTION', 'FUNCTION', 'UNCLEAR'}
out = []
for k in cl:
    lab, src = (cl[k], 'both_models') if cl[k] == cx[k] else (adj[k], 'human_adjudication')
    assert lab in ok, (k, lab)
    out.append({'concept_id': k, 'label': lab, 'source': src})
with open('../stageA_final_labels.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['concept_id', 'label', 'source']); w.writeheader(); w.writerows(out)
from collections import Counter
print(len(out), 'labels;', dict(Counter(r['label'] for r in out)))
