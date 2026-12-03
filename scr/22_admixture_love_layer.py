#!/usr/bin/env python3
"""
SEED v2 — Confirmatory analysis 3: genetic admixture and the "love" layer
========================================================================

ANALYSIS PLAN (committed before running; do not edit after seeing results)
-------------------------------------------------------------------------
Hypothesis
  When the speakers of a recipient language mixed genetically with another
  population, words borrowed from that population's languages reach the
  intimate layer of the lexicon (kinship, emotions) more often than words
  borrowed from other donors of the same recipient.

Prior work this builds on
  Graff et al. (2025, Science Advances) showed that genetic admixture predicts
  shared GRAMMATICAL features. This test asks the lexical, semantic-layer
  version of the question. Their admixture pairs are used unchanged as the
  external definition of contact (data/external/graff2025_admixture_pairs.csv,
  CC-BY 4.0).

Disclosure (what the authors have already seen)
  - The admixture pairs and the admixture clades below were computed BEFORE
    this plan was written. They use genetic data only.
  - WOLD borrowing records were explored before (graph queries: fan-out,
    stitched journeys, doublets), and the JLC-1511 manuscript reported
    semantic-domain enrichment by corridor, which included some of these
    recipients. No count of borrowings by donor clade x semantic field for
    these recipients has been computed.

Recipients (strata)
  WOLD doculects whose language-level Glottocode is an admixture TARGET in
  the Graff et al. pairs. Expected from the predictor-side check:
  Kanuri, Ket, Sakha, Oroqen, Japanese, Malagasy, Yaqui (n = 7).

Admixture clade of a recipient
  The lowest common ancestor in Glottolog of all source languages paired with
  that recipient. Expected: Kanuri = Northern Lwoo, Ket = Kamas-Selkup,
  Sakha = Slavic, Oroqen = Mongolian, Japanese = Hokkaido Ainu,
  Malagasy = Northeast Coastal Bantu, Yaqui = Romance.

Unit: one borrowed form
  WOLD form of a recipient with Borrowed starting "1." (clearly) or "2."
  (probably), and at least one IMMEDIATE donor with a Glottocode.

Exposure (per immediate donor, then per form)
  linked     donor Glottocode is the clade or inside it
  unlinked   donor lineage and clade lineage do not touch
  ambiguous  donor is an ANCESTOR of the clade (e.g. a donor recorded only
             as "Ainu" or "Indo-European"); cannot be assigned
  A form is linked / unlinked only if all its immediate donors agree;
  forms with any ambiguous donor or with disagreeing donors are excluded.

Outcome
  love = 1 if the form's WOLD Semantic_field is "Kinship" or
  "Emotions and values", else 0.

Primary test
  Stratified permutation test. Statistic T = number of linked forms with
  love = 1, summed over recipients. Null: within each recipient, linked /
  unlinked labels are exchangeable among its included forms. 99,999
  permutations, seed 42. One-sided p = (1 + #{T_perm >= T_obs}) / (1 + N).
  Effect size: Mantel-Haenszel common odds ratio (0.5 added to every cell of
  a stratum that has a zero cell).

Decision rule (stated in advance)
  Supported if one-sided p < .05.
  INCONCLUSIVE, whatever the p value, if fewer than 10 included forms are
  linked in total, or fewer than 10 included forms have love = 1 in total:
  the design then cannot detect a difference, and that is reported as such.

Secondary (reported regardless; none decides the outcome)
  S1  same test with outcome = material layer (Food and drink; Clothing and
      grooming; The house), two-sided. No direction predicted.
  S2  leave-one-recipient-out: primary test repeated 7 times.
  S3  primary test with "3. perhaps borrowed" also included.
"""

import csv, os, sys, random, math, json
from collections import defaultdict, Counter

WOLD = sys.argv[1] if len(sys.argv) > 1 else '../wold/cldf'
GLOT = sys.argv[2] if len(sys.argv) > 2 else '../glottolog-cldf/cldf'
PAIRS = sys.argv[3] if len(sys.argv) > 3 else 'data/external/graff2025_admixture_pairs.csv'
NPERM, SEED = 99999, 42
LOVE = {'Kinship', 'Emotions and values'}
MATERIAL = {'Food and drink', 'Clothing and grooming', 'The house'}

rd = lambda d, f: csv.DictReader(open(os.path.join(d, f), encoding='utf-8'))

# ---------------- Glottolog ----------------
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

# ---------------- statistics ----------------
def stratified_perm(strata, rng, nperm, two_sided=False):
    """strata: list of (exposure list 0/1, outcome list 0/1)."""
    def stat(st):
        return sum(sum(e * o for e, o in zip(E, O)) for E, O in st)
    obs = stat(strata)
    # expected value under the null, for the two-sided version
    exp = sum(sum(E) * sum(O) / len(E) for E, O in strata if len(E))
    hits = 0
    for _ in range(nperm):
        perm = []
        for E, O in strata:
            E2 = E[:]; rng.shuffle(E2); perm.append((E2, O))
        t = stat(perm)
        if two_sided:
            hits += abs(t - exp) >= abs(obs - exp) - 1e-12
        else:
            hits += t >= obs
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
def build(include_perhaps=False):
    path, glang = load_glottolog()
    lineage, lang_level, lca, classify = make_helpers(path, glang)
    sources = defaultdict(set)
    for r in csv.DictReader(open(PAIRS)):
        sources[lang_level(r['target_glottocode'])].add(r['source_glottocode'])
    field = {r['ID']: r['Semantic_field'] for r in rd(WOLD, 'parameters.csv')}
    langs = {r['ID']: r for r in rd(WOLD, 'languages.csv')}
    recips = {}
    for lid, r in langs.items():
        g = lang_level(r['Glottocode'])
        if g in sources:
            recips[lid] = lca(sorted(sources[g]))
    donors = defaultdict(list)
    for r in rd(WOLD, 'borrowings.csv'):
        if r['Source_relation'] == 'immediate':
            donors[r['Target_Form_ID']].append(r['Source_languoid_glottocode'])
    ok = ('1.', '2.', '3.') if include_perhaps else ('1.', '2.')
    rows = []
    for f in rd(WOLD, 'forms.csv'):
        lid = f['Language_ID']
        if lid not in recips or not f['Borrowed'].startswith(ok):
            continue
        ds = [d for d in donors.get(f['ID'], []) if d]
        if not ds:
            continue
        cls = {classify(d, recips[lid]) for d in ds}
        if 'ambiguous' in cls or len(cls) != 1:
            continue
        fld = field.get(f['Parameter_ID'], '')
        rows.append({'recipient': lid, 'linked': int('linked' in cls),
                     'love': int(fld in LOVE), 'material': int(fld in MATERIAL)})
    names = {lid: glang.get(c, {}).get('Name', c) for lid, c in recips.items()}
    return rows, names

def strata_of(rows, outcome, drop=None):
    by = defaultdict(lambda: ([], []))
    for r in rows:
        if r['recipient'] == drop:
            continue
        by[r['recipient']][0].append(r['linked']); by[r['recipient']][1].append(r[outcome])
    return dict(by)

if __name__ == '__main__':
    out = ['Admixture x love-layer confirmatory test', f'perms={NPERM} seed={SEED}', '']
    rows, clades = build()
    out.append('recipient      admixture clade             forms  linked  love  linked&love')
    for lid in sorted(clades):
        R = [r for r in rows if r['recipient'] == lid]
        out.append(f"{lid:14} {clades[lid]:26} {len(R):6} {sum(r['linked'] for r in R):7} "
                   f"{sum(r['love'] for r in R):5} {sum(r['linked'] and r['love'] for r in R):12}")
    n_linked = sum(r['linked'] for r in rows); n_love = sum(r['love'] for r in rows)
    st = strata_of(rows, 'love')
    T, ET, p = stratified_perm(list(st.values()), random.Random(SEED), NPERM)
    verdict = ('INCONCLUSIVE (too few forms)' if n_linked < 10 or n_love < 10
               else ('SUPPORTED' if p < .05 else 'NOT SUPPORTED'))
    out.append(f"\nPRIMARY  linked&love observed T={T}  expected={ET:.2f}  one-sided p={p:.5f}  "
               f"MH OR={mh_or(list(st.values())):.2f}  (linked total={n_linked}, love total={n_love})")
    out.append(f"DECISION {verdict}")

    sm = strata_of(rows, 'material')
    T1, E1, p1 = stratified_perm(list(sm.values()), random.Random(SEED), NPERM, two_sided=True)
    out.append(f"\nS1 material layer  T={T1}  expected={E1:.2f}  two-sided p={p1:.5f}  MH OR={mh_or(list(sm.values())):.2f}")
    out.append("\nS2 leave-one-recipient-out (primary)")
    for lid in sorted(clades):
        s2 = strata_of(rows, 'love', drop=lid)
        t, e, pp = stratified_perm(list(s2.values()), random.Random(SEED), NPERM)
        out.append(f"   without {lid:12} T={t}  expected={e:.2f}  p={pp:.5f}")
    rows3, _ = build(include_perhaps=True)
    s3 = strata_of(rows3, 'love')
    T3, E3, p3 = stratified_perm(list(s3.values()), random.Random(SEED), NPERM)
    out.append(f"\nS3 incl. 'perhaps borrowed'  T={T3}  expected={E3:.2f}  one-sided p={p3:.5f}  MH OR={mh_or(list(s3.values())):.2f}")
    text = '\n'.join(out)
    print(text)
    open('admixture_love_results.txt', 'w').write(text + '\n')
