#!/usr/bin/env python3
"""Confirmatory test: KOTO vs MONO replacement under dominance.
Plan: codebook/analysis_plan_koto_replacement_v1.md (tag plan-koto-replacement-v1).

Usage:
  python3 scr/40_koto_replacement_confirmatory.py --wold PATH/TO/wold \
      --stageA codebook/stageA/stageA_final_labels.csv \
      --stageB codebook/stageB/stageB_final_codes.csv [--dry-run]

--dry-run prints only row counts after each inclusion step (no outcomes).
"""
import argparse, csv, json, math, random, re
from collections import defaultdict
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--wold', required=True, type=Path)
ap.add_argument('--stageA', required=True, type=Path)
ap.add_argument('--stageB', required=True, type=Path)
ap.add_argument('--out', type=Path, default=Path('Result/koto_replacement_results.txt'))
ap.add_argument('--dry-run', action='store_true')
a = ap.parse_args()

N_PERM, SEED, ALPHA, MIN_LANG = 10_000, 20261205, 0.05, 5
OK_BORROWED = {'1. clearly borrowed', '2. probably borrowed'}

csv.field_size_limit(10**9)
label = {r['concept_id']: r['label'] for r in csv.DictReader(open(a.stageA))}
param2conc = {r['ID']: r['Concepticon_ID'] for r in csv.DictReader(open(a.wold / 'cldf/parameters.csv'))}
codes = {r['situation_id']: r for r in csv.DictReader(open(a.stageB))}
name2sit = {}
for r in csv.DictReader(open(a.wold / 'raw/db/unitdomainelement.csv')):
    if r['unitparameter_pk'] == '1':
        name2sit[r['name']] = r['id']

def load(outcome_mode):
    """outcome_mode: 'coex' (Replacement vs Coexistence) or 'all' (vs Insertion+Coexistence)."""
    keep_eff = {'Coexistence', 'Replacement'} if outcome_mode == 'coex' else {'Insertion', 'Coexistence', 'Replacement'}
    steps, rows = defaultdict(int), []
    for f in csv.DictReader(open(a.wold / 'cldf/forms.csv')):
        steps['0 all forms'] += 1
        if f['Borrowed'] not in OK_BORROWED: continue
        steps['1 borrowed 1-2'] += 1
        if f['effect'] not in keep_eff: continue
        steps['2 effect kept'] += 1
        lab = label.get(param2conc.get(f['Parameter_ID'], ''))
        if lab not in ('MONO', 'KOTO', 'EMOTION'): continue
        steps['3 label MONO/KOTO/EMOTION'] += 1
        sit = name2sit.get(f['contact_situation'])
        c = codes.get(sit)
        if not c or c['dominance'] not in ('YES', 'NO'): continue
        steps['4 dominance YES/NO'] += 1
        rows.append({'lang': f['Language_ID'], 'sit': sit, 'label': lab,
                     'dur': c['duration_class'] or 'UNCLEAR',
                     'y': int(f['effect'] == 'Replacement')})
    return rows, steps

def mh_logor(rows, lab, dom, stratum):
    num = den = 0.0
    S = defaultdict(lambda: [0, 0, 0, 0])  # a=dom&y, b=dom&!y, c=!dom&y, d=!dom&!y
    for r in rows:
        if r['label'] != lab: continue
        t = S[stratum(r)]; d = dom[r['sit']]
        t[(0 if d else 2) + (0 if r['y'] else 1)] += 1
    for A, B, C, D in S.values():
        if (A + B) == 0 or (C + D) == 0: continue
        if 0 in (A, B, C, D): A, B, C, D = A + .5, B + .5, C + .5, D + .5
        n = A + B + C + D; num += A * D / n; den += B * C / n
    return math.log(num / den) if num > 0 and den > 0 else float('nan')

def T(rows, dom, stratum):
    return mh_logor(rows, 'KOTO', dom, stratum) - mh_logor(rows, 'MONO', dom, stratum)

def run(rows, stratum, tag, out):
    dom0 = {}
    for r in rows: dom0[r['sit']] = codes[r['sit']]['dominance'] == 'YES'
    bylang = defaultdict(set)
    for r in rows:
        if r['label'] in ('KOTO', 'MONO'): bylang[r['lang']].add(r['sit'])
    informative = [l for l, s in bylang.items() if len({dom0[x] for x in s}) == 2]
    rows = [r for r in rows if r['lang'] in informative]
    t_obs = T(rows, dom0, stratum)
    rng = random.Random(SEED); ge = 0
    sits = defaultdict(list)
    for l in informative: sits[l] = sorted(bylang[l])
    for _ in range(N_PERM):
        dom = {}
        for l, s in sits.items():
            v = [dom0[x] for x in s]; rng.shuffle(v); dom.update(zip(s, v))
        if T(rows, dom, stratum) >= t_obs: ge += 1
    p = (1 + ge) / (1 + N_PERM)
    out.append(f'[{tag}] informative languages={len(informative)} ({", ".join(sorted(informative))})')
    out.append(f'  n forms KOTO={sum(r["label"]=="KOTO" for r in rows)} MONO={sum(r["label"]=="MONO" for r in rows)}')
    out.append(f'  logOR_MH dominance|KOTO={mh_logor(rows,"KOTO",dom0,stratum):.3f}  |MONO={mh_logor(rows,"MONO",dom0,stratum):.3f}')
    out.append(f'  T={t_obs:.3f}  one-sided p={p:.4f}')
    return rows, dom0, informative, t_obs, p

lang_dur = lambda r: (r['lang'], r['dur'])
lang_only = lambda r: r['lang']
out = []
rows, steps = load('coex')
if a.dry_run:
    for k in sorted(steps): print(k, steps[k])
    raise SystemExit
out.append('PRIMARY (Replacement vs Coexistence; strata language x duration_class)')
r1, dom0, inf, t_obs, p = run(rows, lang_dur, 'primary', out)
verdict = ('UNDERPOWERED (fewer than 5 informative languages): inconclusive' if len(inf) < MIN_LANG
           else ('SUPPORTED' if p < ALPHA else 'NOT SUPPORTED'))
out.append(f'  DECISION: {verdict}')
out.append('\nREPORTED, NOT DECISIVE')
run(load('all')[0], lang_dur, 'Replacement vs Insertion+Coexistence', out)
run(rows, lang_only, 'strata language only', out)
out.append('[leave-one-language-out T, primary]')
for l in sorted(inf):
    sub = [r for r in r1 if r['lang'] != l]
    out.append(f'  without {l}: T={T(sub, dom0, lang_dur):.3f}')
emo = [r for r in rows if r['label'] == 'EMOTION']
for d in (True, False):
    s = [r['y'] for r in emo if (codes[r['sit']]['dominance'] == 'YES') == d]
    out.append(f'[EMOTION descriptive] dominance={"YES" if d else "NO"}: n={len(s)} replacement rate={sum(s)/len(s) if s else float("nan"):.3f}')
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text('\n'.join(out) + '\n')
print('\n'.join(out))
