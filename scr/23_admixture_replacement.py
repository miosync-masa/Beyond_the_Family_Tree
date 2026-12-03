#!/usr/bin/env python3
"""
SEED v2 — Confirmatory analysis 4: genetic admixture and REPLACEMENT
====================================================================

ANALYSIS PLAN (committed before running; do not edit after seeing results)
-------------------------------------------------------------------------
Hypothesis
  For concepts the recipient already had before contact, a loan from the
  population its speakers mixed with genetically more often REPLACES the
  native word (rather than coexisting with it) than a loan from any other
  donor of the same recipient.
  ("They already had a word for it, and still switched.")

Why this follows analysis 3
  Analysis 3 (scr/22, committed 0898457, result: not supported) used semantic
  field as the depth measure. Its secondary result (material layer, MH OR
  3.29) suggests that admixture partners mainly brought NEW things, whose
  names are inserted because no native word existed. Insertion says little
  about how closely people lived together. This plan removes new concepts and
  asks about replacement instead, using WOLD's own per-word coding.

Disclosure (what the authors have already seen)
  - Full output of analysis 3, incl. per-recipient counts of borrowed,
    admixture-linked and kinship/emotion forms.
  - The LABEL SETS of WOLD's `effect` (Insertion / Coexistence / Replacement)
    and `salience` fields. No counts of these fields, overall or by donor,
    have been computed.

Recipients, admixture clades, donor classification
  Identical to scr/22: the 7 WOLD admixture targets (Kanuri, Ket, Sakha,
  Oroqen, Japanese, Malagasy, Yaqui), clade = Glottolog LCA of the genetic
  source languages, donor linked / unlinked / ambiguous, a form kept only if
  all immediate donors agree and none is ambiguous.

Unit: one borrowed form
  Borrowed starts with "1." or "2.";
  salience == "present in pre-contact environment" (the concept existed);
  effect in {"Replacement", "Coexistence"} (Insertion and missing excluded).

Outcome
  replaced = 1 if effect == "Replacement", 0 if "Coexistence".

Primary test
  Stratified permutation, as in scr/22: T = number of linked AND replaced
  forms summed over recipients; linked labels shuffled within recipient;
  99,999 permutations, seed 42, one-sided p. Effect size: Mantel-Haenszel
  common odds ratio (0.5 added to cells of strata with a zero cell).

Decision rule (stated in advance)
  Supported if one-sided p < .05.
  INCONCLUSIVE, whatever the p value, if ANY of:
    - fewer than 10 included linked forms in total;
    - fewer than 10 included replaced forms in total;
    - fewer than 2 recipients have both linked and unlinked included forms
      (only such recipients carry information under within-recipient
      shuffling).
  Expected limitation, stated now: Yaqui (all loans from the admixture
  clade) and Kanuri / Japanese (almost none) carry no information, so the
  result may rest on Sakha, as analysis 3 did. Per-recipient tables are
  reported so that this is visible.

Secondary (reported regardless; none decides the outcome)
  S1  salience "no information" also included.
  S2  leave-one-recipient-out.
  S3  "3. perhaps borrowed" also included.
  S4  descriptive only: share of Replacement among all included loans of
      each recipient, regardless of donor (e.g. how often Japanese keeps
      its own word beside a loan).
"""

import csv, os, sys, random
from collections import defaultdict

WOLD = sys.argv[1] if len(sys.argv) > 1 else '../wold/cldf'
GLOT = sys.argv[2] if len(sys.argv) > 2 else '../glottolog-cldf/cldf'
PAIRS = sys.argv[3] if len(sys.argv) > 3 else 'data/external/graff2025_admixture_pairs.csv'
NPERM, SEED = 99999, 42
rd = lambda d, f: csv.DictReader(open(os.path.join(d, f), encoding='utf-8'))

# ---------------- shared definitions (same as scr/22) ----------------
def load_glottolog():
    path = {r['Language_ID']: [x for x in r['Value'].split('/') if x]
            for r in rd(GLOT, 'values.csv') if r['Parameter_ID'] == 'classification'}
    glang = {r['ID']: r for r in rd(GLOT, 'languages.csv')}
    return path, glang

def make_helpers(path, glang):
    def lineage(g):
        return path.get(g, []) + [g]
    def lang_level(g):
        if glang.get(g, {}).get('Level') == 'dialect':
            for a in reversed(path.get(g, [])):
                if glang.get(a, {}).get('Level') == 'language':
                    return a
        return g
    def lca(gs):
        out = []
        for xs in zip(*[lineage(g) for g in gs]):
            if len(set(xs)) == 1:
                out.append(xs[0])
            else:
                break
        return out[-1] if out else None
    def classify(donor, clade):
        if donor == clade or clade in lineage(donor):
            return 'linked'
        if donor in lineage(clade):
            return 'ambiguous'
        return 'unlinked'
    return lineage, lang_level, lca, classify

def stratified_perm(strata, rng, nperm):
    def stat(st):
        return sum(sum(e * o for e, o in zip(E, O)) for E, O in st)
    obs = stat(strata)
    exp = sum(sum(E) * sum(O) / len(E) for E, O in strata if len(E))
    hits = 0
    for _ in range(nperm):
        perm = []
        for E, O in strata:
            E2 = E[:]; rng.shuffle(E2); perm.append((E2, O))
        hits += stat(perm) >= obs
    return obs, exp, (1 + hits) / (1 + nperm)

def mh_or(strata):
    num = den = 0.0
    for E, O in strata:
        a = sum(1 for e, o in zip(E, O) if e and o); b = sum(1 for e, o in zip(E, O) if e and not o)
        c = sum(1 for e, o in zip(E, O) if not e and o); d = sum(1 for e, o in zip(E, O) if not e and not o)
        if 0 in (a, b, c, d):
            a, b, c, d = a + .5, b + .5, c + .5, d + .5
        n = a + b + c + d
        num += a * d / n; den += b * c / n
    return num / den if den else float('nan')

# ---------------- data ----------------
SALIENT = {'present in pre-contact environment'}
def build(include_perhaps=False, include_noinfo=False):
    path, glang = load_glottolog()
    lineage, lang_level, lca, classify = make_helpers(path, glang)
    sources = defaultdict(set)
    for r in csv.DictReader(open(PAIRS)):
        sources[lang_level(r['target_glottocode'])].add(r['source_glottocode'])
    recips = {}
    for r in rd(WOLD, 'languages.csv'):
        g = lang_level(r['Glottocode'])
        if g in sources:
            recips[r['ID']] = lca(sorted(sources[g]))
    donors = defaultdict(list)
    for r in rd(WOLD, 'borrowings.csv'):
        if r['Source_relation'] == 'immediate':
            donors[r['Target_Form_ID']].append(r['Source_languoid_glottocode'])
    ok = ('1.', '2.', '3.') if include_perhaps else ('1.', '2.')
    sal = SALIENT | ({'no information'} if include_noinfo else set())
    rows, all_loans = [], defaultdict(lambda: [0, 0])
    for f in rd(WOLD, 'forms.csv'):
        lid = f['Language_ID']
        if lid not in recips or not f['Borrowed'].startswith(ok):
            continue
        if f['salience'] not in sal or f['effect'] not in ('Replacement', 'Coexistence'):
            continue
        rep = int(f['effect'] == 'Replacement')
        all_loans[lid][0] += rep; all_loans[lid][1] += 1
        ds = [d for d in donors.get(f['ID'], []) if d]
        if not ds:
            continue
        cls = {classify(d, recips[lid]) for d in ds}
        if 'ambiguous' in cls or len(cls) != 1:
            continue
        rows.append({'recipient': lid, 'linked': int('linked' in cls), 'replaced': rep})
    names = {lid: glang.get(c, {}).get('Name', c) for lid, c in recips.items()}
    return rows, names, all_loans

def strata_of(rows, drop=None):
    by = defaultdict(lambda: ([], []))
    for r in rows:
        if r['recipient'] != drop:
            by[r['recipient']][0].append(r['linked']); by[r['recipient']][1].append(r['replaced'])
    return dict(by)

def run(rows, label, out, drop=None):
    st = strata_of(rows, drop)
    T, E, p = stratified_perm(list(st.values()), random.Random(SEED), NPERM)
    out.append(f"{label}  T={T}  expected={E:.2f}  one-sided p={p:.5f}  MH OR={mh_or(list(st.values())):.2f}")
    return T, E, p, st

if __name__ == '__main__':
    out = ['Admixture x replacement confirmatory test', f'perms={NPERM} seed={SEED}', '']
    rows, clades, all_loans = build()
    out.append('recipient      admixture clade             included  linked  replaced  linked&replaced')
    for lid in sorted(clades):
        R = [r for r in rows if r['recipient'] == lid]
        out.append(f"{lid:14} {clades[lid]:26} {len(R):9} {sum(r['linked'] for r in R):7} "
                   f"{sum(r['replaced'] for r in R):9} {sum(r['linked'] and r['replaced'] for r in R):16}")
    T, E, p, st = run(rows, '\nPRIMARY', out)
    n_linked = sum(r['linked'] for r in rows); n_rep = sum(r['replaced'] for r in rows)
    informative = [k for k, (Ev, _) in st.items() if 0 < sum(Ev) < len(Ev)]
    reasons = []
    if n_linked < 10: reasons.append(f'linked={n_linked}<10')
    if n_rep < 10: reasons.append(f'replaced={n_rep}<10')
    if len(informative) < 2: reasons.append(f'informative recipients={len(informative)}<2')
    verdict = ('INCONCLUSIVE (' + ', '.join(reasons) + ')' if reasons
               else ('SUPPORTED' if p < .05 else 'NOT SUPPORTED'))
    out.append(f"informative recipients (both linked and unlinked): {', '.join(sorted(informative)) or '-'}")
    out.append(f"DECISION {verdict}")

    out.append('')
    r1, _, _ = build(include_noinfo=True); run(r1, 'S1 incl. salience "no information"', out)
    out.append('S2 leave-one-recipient-out')
    for lid in sorted(clades):
        run(rows, f'   without {lid:12}', out, drop=lid)
    r3, _, _ = build(include_perhaps=True); run(r3, 'S3 incl. "perhaps borrowed"', out)
    out.append('\nS4 descriptive: replacement share among all included loans (any donor)')
    for lid in sorted(all_loans):
        rep, n = all_loans[lid]
        out.append(f"   {lid:12} {rep:4}/{n:4} = {rep / n:.2f}" if n else f"   {lid:12} none")
    text = '\n'.join(out)
    print(text)
    open('admixture_replacement_results.txt', 'w').write(text + '\n')
