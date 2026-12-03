#!/usr/bin/env python3
"""
SEED v2 — Confirmatory analysis 2: SABOR (Spanish colonial corridor)
====================================================================

ANALYSIS PLAN (committed before running; do not edit after seeing results)
-------------------------------------------------------------------------
Disclosure
  Per-language counts of borrowed forms were seen during exploration
  (12_internal_networks.py). Borrowing RATES against total word lists, and
  their relation to any historical variable, have not been computed.

Question
  Does externally defined, frozen colonial exposure
  (corridor_criteria/corridor_criteria_americas.yaml) predict how much a
  language borrowed from Spanish?

Unit and outcome  (borrowing data — SABOR forms.csv only)
  One value per recipient language:
  SPR = Spanish borrowing rate = forms with Borrowed == True and
        Donor_Language == Spanish  /  all forms of that language.
  Secondary: SPS = Spanish share among all borrowed forms.

Predictors  (frozen YAML only; rule numbers refer to that file)
  EXP_adj  primary: 2000 - sustained_contact_year, minus autonomy years
           (autonomy_until - sustained_contact_year) where set (R7).
  EXP_raw  secondary: 2000 - sustained_contact_year.
  DIST     secondary: great-circle km from the language point to the seat of
           its governing audiencia (R3, R4). Expected sign: negative.

Samples
  main        : confidence high or medium  (expected n = 6; Wichí excluded)
  sensitivity : all SABOR recipients        (expected n = 7)

Test
  Spearman rho, EXACT permutation test over all n! orderings (no sampling),
  one-sided in the stated direction. With n = 6 the one-sided .05 critical
  value is about rho = 0.83, so only a near-monotone relation can pass;
  this is reported as such, not as weakness of the test.

Decision rule (stated in advance)
  Primary: rho(SPR, EXP_adj) > 0 with exact one-sided p < .05 in the main
  sample. Everything else is secondary and reported regardless of outcome.

Descriptive only (no test)
  Non-Spanish donors per language (e.g. Ch'olan, Quechua, Nahuatl), as the
  corridor-internal flow.
"""

import csv, math, os, sys
from itertools import permutations
from collections import Counter, defaultdict
import yaml

SABOR = sys.argv[1] if len(sys.argv) > 1 else '../sabor/cldf'
CRIT = sys.argv[2] if len(sys.argv) > 2 else 'corridor_criteria/corridor_criteria_americas.yaml'

crit = yaml.safe_load(open(CRIT))
aud = {a['id']: a for a in crit['audiencias']}
hist = {l['id']: l for l in crit['languages']}

def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2 * 6371 * math.asin(math.sqrt(h))

# ---------------- outcome ----------------
total, spanish, borrowed = Counter(), Counter(), Counter()
other_donors = defaultdict(Counter)
for r in csv.DictReader(open(os.path.join(SABOR, 'forms.csv'))):
    lang = r['Language_ID']
    if lang == 'Spanish':
        continue
    total[lang] += 1
    if r['Borrowed'] == 'True':
        borrowed[lang] += 1
        d = r['Donor_Language'].strip()
        if d == 'Spanish':
            spanish[lang] += 1
        elif d:
            other_donors[lang][d] += 1

# ---------------- predictors ----------------
def predictors(l):
    h = hist[l]
    y = h['sustained_contact_year']
    raw = 2000 - y
    adj = raw - (h['autonomy_until'] - y if h.get('autonomy_until') else 0)
    a = aud[h['governing_audiencia']]
    dist = hav(tuple(h['coords']), tuple(a['coords']))
    return {'EXP_adj': adj, 'EXP_raw': raw, 'DIST': dist}

# ---------------- statistics ----------------
def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v); i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[order[j+1]] == v[order[i]]:
            j += 1
        for k in range(i, j+1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r

def pearson(x, y):
    mx, my = sum(x)/len(x), sum(y)/len(y)
    sxy = sum((a-mx)*(b-my) for a, b in zip(x, y))
    sx = math.sqrt(sum((a-mx)**2 for a in x)); sy = math.sqrt(sum((b-my)**2 for b in y))
    return sxy / (sx * sy)

def spearman_exact(x, y, direction):
    rx, ry = ranks(x), ranks(y)
    obs = pearson(rx, ry)
    hits = n = 0
    for p in permutations(ry):
        rho = pearson(rx, list(p)); n += 1
        if (rho >= obs - 1e-12) if direction > 0 else (rho <= obs + 1e-12):
            hits += 1
    return obs, hits / n, n

# ---------------- run ----------------
if __name__ == '__main__':
    recips = sorted(total)
    out = ["SABOR confirmatory analysis (exact permutation)", f"criteria: {CRIT}", ""]
    out.append(f"{'language':20}{'conf':>7}{'forms':>7}{'borr':>6}{'span':>6}"
               f"{'SPR':>8}{'SPS':>8}{'EXP_adj':>9}{'EXP_raw':>9}{'DIST_km':>9}")
    rows = {}
    for l in recips:
        p = predictors(l)
        spr = spanish[l] / total[l]
        sps = spanish[l] / borrowed[l] if borrowed[l] else float('nan')
        rows[l] = dict(SPR=spr, SPS=sps, **p)
        out.append(f"{l:20}{hist[l]['confidence']:>7}{total[l]:>7}{borrowed[l]:>6}{spanish[l]:>6}"
                   f"{spr:>8.3f}{sps:>8.3f}{p['EXP_adj']:>9}{p['EXP_raw']:>9}{p['DIST']:>9.0f}")

    samples = {
        'main': [l for l in recips if hist[l]['confidence'] in ('high', 'medium')],
        'sensitivity_all': recips,
    }
    tests = [('SPR', 'EXP_adj', +1, 'PRIMARY'), ('SPR', 'EXP_raw', +1, ''),
             ('SPR', 'DIST', -1, ''), ('SPS', 'EXP_adj', +1, ''),
             ('SPS', 'EXP_raw', +1, ''), ('SPS', 'DIST', -1, '')]
    for name, ids in samples.items():
        out.append(f"\n=== sample={name} n={len(ids)}: {', '.join(ids)} ===")
        for yv, xv, d, tag in tests:
            rho, p, nperm = spearman_exact([rows[l][xv] for l in ids],
                                           [rows[l][yv] for l in ids], d)
            out.append(f"{yv} ~ {xv:8} expected {'+' if d > 0 else '-'}  rho={rho:+.3f}  "
                       f"exact one-sided p={p:.4f}  (perms={nperm}) {tag}")

    out.append("\n=== descriptive: non-Spanish donors (corridor-internal flow) ===")
    for l in recips:
        top = ', '.join(f"{d} {c}" for d, c in other_donors[l].most_common(4)) or '-'
        out.append(f"{l:20} {top}")

    text = '\n'.join(out)
    print(text)
    open('sabor_confirmatory_results.txt', 'w').write(text + '\n')
