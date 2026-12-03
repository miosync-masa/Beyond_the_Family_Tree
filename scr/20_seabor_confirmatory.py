#!/usr/bin/env python3
"""
SEED v2 — Confirmatory analysis 1: SEABOR (South China imperial frontier)
=========================================================================

ANALYSIS PLAN (written before running; do not edit after seeing results)
------------------------------------------------------------------------
Question
  Does the frozen, externally defined corridor structure predict lateral
  loan sharing among recipient varieties after geography and genealogy are
  controlled?  (JLC-1511 Reviewer 2: undefined corridors, circularity,
  missing geographic baseline, broken genealogical distance.)

Outcome  Y_ij  (borrowing data — the only use of SEABOR borrowings)
  Weighted xenolog-cluster sharing. A cluster attested in n varieties gives
  1/(n-1) to each of its pairs, so every variety receives at most 1 per
  cluster regardless of cluster size (removes the quadratic inflation of the
  exploratory script). Donor forms are absent in SEABOR: Y is lateral
  recipient-recipient sharing, not donor overlap.

Annotation layers (never combined; they annotate largely the same forms)
  main       : expert clusters
  robustness : automatic clusters

Predictors  (none use borrowing data)
  GEO   log(1 + great-circle km) between SEABOR coordinates
  FAM   1 if same language family (Sino-Tibetan / Hmong-Mien / Tai-Kadai),
        else 0. Unrelated families are a category, not a distance
        (answers the "isolates get distance 2" criticism).
  REG   1 if both varieties are in the same frozen region (corridor_criteria
        /corridor_criteria_south_china.yaml), else 0.
  EXP   mean exposure of the pair, exposure = 2000 - direct_rule_year
        (rule S9). Pairs with a missing year drop out of EXP models.

Models
  M1  Y ~ GEO + FAM            (baseline the reviewer asked for)
  M2  Y ~ GEO + FAM + REG
  M3  Y ~ GEO + FAM + REG + EXP

Inference
  MRQAP with node-label permutation of Y (9,999 perms, seed 42);
  p = (1 + #|t_perm| >= |t_obs|) / (1 + perms), two-sided, per coefficient.
  Partial Mantel (Spearman not used; Pearson on standardised matrices) for
  Y ~ REG | GEO, FAM as a simpler companion.

Samples
  main        : varieties whose region confidence is high or medium
  sensitivity : all 48 varieties (REG only; EXP still needs a year)

Decision rule (stated in advance)
  Corridor structure is supported if REG (M2) is positive with p < .05 in
  the main sample with expert annotation. EXP is secondary.
"""

import csv, math, random, sys, os
from collections import defaultdict
import numpy as np
import yaml

SEABOR = sys.argv[1] if len(sys.argv) > 1 else '../seabor/cldf'
CRIT = sys.argv[2] if len(sys.argv) > 2 else 'corridor_criteria/corridor_criteria_south_china.yaml'
NPERM = 9999
SEED = 42

# ---------------- load ----------------
langs = {r['ID']: r for r in csv.DictReader(open(os.path.join(SEABOR, 'languages.csv')))}
form_lang = {r['ID']: r['Language_ID'] for r in csv.DictReader(open(os.path.join(SEABOR, 'forms.csv')))}
crit = yaml.safe_load(open(CRIT))
regions, lang_region = crit['regions'], crit['languages']

def clusters_for(layer):
    cl = defaultdict(set)
    for r in csv.DictReader(open(os.path.join(SEABOR, 'borrowings.csv'))):
        if r['ID'].split('-')[0] != layer:
            continue
        l = form_lang.get(r['Target_Form_ID'])
        if l:
            cl[r['Xenolog_Cluster_ID']].add(l)
    return cl

def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2 * 6371 * math.asin(math.sqrt(h))

def confidence(l):
    return regions[lang_region[l][0]]['confidence']

def exposure(l):
    y = regions[lang_region[l][0]]['direct_rule_year']
    return None if y is None else 2000 - y

# ---------------- matrices ----------------
def build(ids, layer):
    n = len(ids); idx = {l: i for i, l in enumerate(ids)}
    Y = np.zeros((n, n))
    for members in clusters_for(layer).values():
        m = [idx[l] for l in members if l in idx]
        if len(m) < 2:
            continue
        w = 1.0 / (len(m) - 1)
        for a in range(len(m)):
            for b in range(a+1, len(m)):
                Y[m[a], m[b]] += w; Y[m[b], m[a]] += w
    co = {l: (float(langs[l]['Latitude']), float(langs[l]['Longitude'])) for l in ids}
    GEO = np.array([[math.log1p(hav(co[a], co[b])) for b in ids] for a in ids])
    FAM = np.array([[1.0 if langs[a]['Family'] == langs[b]['Family'] else 0.0 for b in ids] for a in ids])
    REG = np.array([[1.0 if lang_region[a][0] == lang_region[b][0] else 0.0 for b in ids] for a in ids])
    E = [exposure(l) for l in ids]
    EXP = np.array([[np.nan if E[i] is None or E[j] is None else (E[i]+E[j])/2
                     for j in range(n)] for i in range(n)])
    return Y, {'GEO': GEO, 'FAM': FAM, 'REG': REG, 'EXP': EXP}

def upper(M):
    i, j = np.triu_indices(M.shape[0], 1)
    return M[i, j]

def zs(v):
    s = v.std()
    return (v - v.mean()) / s if s > 0 else v * 0

def ols_t(y, X):
    X1 = np.column_stack([np.ones(len(y)), X])
    beta, *_ = np.linalg.lstsq(X1, y, rcond=None)
    res = y - X1 @ beta
    dof = len(y) - X1.shape[1]
    s2 = res @ res / dof
    cov = s2 * np.linalg.pinv(X1.T @ X1)
    t = beta / np.sqrt(np.diag(cov))
    r2 = 1 - (res @ res) / ((y - y.mean()) @ (y - y.mean()))
    return beta[1:], t[1:], r2

def mrqap(Y, preds, names, rng):
    """node-label permutation of Y; rows with NaN in any predictor dropped
    (same rows dropped under every permutation, since predictors are fixed)."""
    Xs = np.column_stack([upper(preds[k]) for k in names])
    keep = ~np.isnan(Xs).any(axis=1)
    X = np.column_stack([zs(c[keep]) for c in Xs.T])
    y_obs = upper(Y)[keep]
    b, t, r2 = ols_t(zs(y_obs), X)
    n = Y.shape[0]; exceed = np.zeros(len(names))
    for _ in range(NPERM):
        p = rng.permutation(n)
        yp = upper(Y[np.ix_(p, p)])[keep]
        _, tp, _ = ols_t(zs(yp), X)
        exceed += np.abs(tp) >= np.abs(t)
    pv = (1 + exceed) / (1 + NPERM)
    return b, t, pv, r2, int(keep.sum())

def partial_mantel(Y, target, controls, rng):
    """r(Y, target | controls) on upper triangles; permute Y labels."""
    def resid(v, C):
        C1 = np.column_stack([np.ones(len(v)), C])
        beta, *_ = np.linalg.lstsq(C1, v, rcond=None)
        return v - C1 @ beta
    C = np.column_stack([upper(c) for c in controls])
    xt = resid(upper(target), C)
    def r(Ym):
        yr = resid(upper(Ym), C)
        return np.corrcoef(yr, xt)[0, 1]
    obs = r(Y); n = Y.shape[0]; ge = 0
    for _ in range(NPERM):
        p = rng.permutation(n)
        if abs(r(Y[np.ix_(p, p)])) >= abs(obs):
            ge += 1
    return obs, (1 + ge) / (1 + NPERM)

# ---------------- run ----------------
def run(sample_name, ids, layer, out):
    rng = np.random.default_rng(SEED)
    Y, P = build(ids, layer)
    out.append(f"\n=== sample={sample_name} (n={len(ids)})  annotation={layer} ===")
    out.append(f"pairs={len(upper(Y))}  pairs with any sharing={int((upper(Y)>0).sum())}  "
               f"mean Y={upper(Y).mean():.3f}")
    for model, names in [('M1', ['GEO', 'FAM']), ('M2', ['GEO', 'FAM', 'REG']),
                         ('M3', ['GEO', 'FAM', 'REG', 'EXP'])]:
        b, t, pv, r2, k = mrqap(Y, P, names, rng)
        cells = '  '.join(f"{nm}: b={bb:+.3f} t={tt:+.2f} p={pp:.4f}"
                          for nm, bb, tt, pp in zip(names, b, t, pv))
        out.append(f"{model} R2={r2:.3f} pairs={k} | {cells}")
    r, p = partial_mantel(Y, P['REG'], [P['GEO'], P['FAM']], rng)
    out.append(f"partial Mantel r(Y,REG|GEO,FAM) = {r:+.3f}  p={p:.4f}")
    return Y, P

if __name__ == '__main__':
    all_ids = sorted(lang_region)
    main_ids = [l for l in all_ids if confidence(l) in ('high', 'medium')]
    out = ["SEABOR confirmatory analysis", f"perms={NPERM} seed={SEED}",
           f"criteria file: {CRIT}"]
    for name, ids in [('main', main_ids), ('sensitivity_all', all_ids)]:
        for layer in ('expert', 'auto'):
            run(name, ids, layer, out)
    text = '\n'.join(out)
    print(text)
    open('seabor_confirmatory_results.txt', 'w').write(text + '\n')
