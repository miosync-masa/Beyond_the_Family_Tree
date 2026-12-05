# Confirmatory analysis plan: KOTO replacement under dominance (v1)

Written and committed before the Stage B codes exist and before any Stage A
label has been joined with WOLD borrowing data. To be frozen with tag
`plan-koto-replacement-v1`. Script: `scr/40_koto_replacement_confirmatory.py`.

## Question

Is a loanword more likely to overwrite an existing word when the concept is a
KOTO (communal or relational practice) than when it is a MONO (made thing), and
is this difference larger under political dominance than without it?

## Data seen before this plan (disclosure)

- Marginal counts in WOLD v4.2: 11,388 forms have an `effect` value, 11,067 of
  them also have a `contact_situation`. `effect` counts: Insertion 5,838,
  Coexistence 3,169, Replacement 2,381.
- Stage A label counts (1,458 concepts) and Stage B situation texts.
- A dry run of the script (`--dry-run`, row counts only, no outcomes) on the
  real data gave: borrowed 1–2 = 15,213 forms; of these with Coexistence or
  Replacement = 4,932; of these with a MONO, KOTO or EMOTION concept = 2,445.
  The script itself was tested on a copy of WOLD with the `effect` column
  shuffled and random Stage B codes.
- No cross-tabulation of label, effect and contact situation has been made.
  Earlier analyses of this project (SEABOR, SABOR, admixture) used WOLD/SABOR
  borrowing data, but not the `effect` x concept-label table.

## Unit and inclusion

A WOLD form is included if all hold:
1. `Borrowed` is "1. clearly borrowed" or "2. probably borrowed";
2. `effect` is Coexistence or Replacement (see Outcome);
3. its concept (via `parameters.csv` Concepticon_ID) has Stage A label MONO or KOTO;
4. its `contact_situation` maps to one Stage B situation whose final
   `dominance` code is YES or NO.

## Outcome

Replacement = 1, Coexistence = 0. Insertion is excluded because the question is
"an existing word was there, and it was overwritten": both Coexistence and
Replacement presuppose an existing word, Insertion does not.

## Test

Strata: recipient language x Stage B `duration_class` (UNCLEAR kept as its own
level), so that each comparison is within one language and one length of
contact.

Statistic: T = log OR_MH(Replacement ~ dominance | KOTO) − log OR_MH(Replacement ~ dominance | MONO),
each a Mantel–Haenszel odds ratio over the strata, with 0.5 added to every
cell of a stratum that has a zero cell.

Null distribution: dominance codes are permuted among the situations of the
same recipient language (situation-level permutation; all words of a situation
move together), 10,000 permutations, seed 20261205. One-sided p =
(1 + #{T_perm >= T_obs}) / (1 + 10,000).

Hypothesis H1: T > 0. Decision: supported if p < 0.05.

Informative data: only languages with at least one YES and one NO situation
among included forms contribute. If fewer than 5 such languages remain, the
result is reported as underpowered and the test is described as inconclusive,
whatever p is.

## Reported alongside (not part of the decision)

- The two MH odds ratios separately (dominance effect within KOTO, within MONO).
- The same test with Replacement vs (Insertion + Coexistence).
- The same test with strata = language only.
- EMOTION concepts' replacement rates, descriptively.
- Leave-one-language-out values of T (the earlier admixture tests were driven
  by one language, Sakha, so this is shown for every language).

## What is not changed after the join

Inclusion rules, outcome coding, strata, statistic, permutation scheme, seed,
threshold, and the 5-language rule. Any later analysis is labelled exploratory.
