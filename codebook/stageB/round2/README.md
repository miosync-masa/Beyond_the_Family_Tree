# Stage B: contact-situation coding (WOLD `contact_situation`)

Purpose: give each WOLD contact situation the history variables (dominance,
mode, channel, duration) that are later overlaid on the Stage A labels to ask
whether KOTO replacement is more frequent under some kinds of contact than
MONO replacement is.

Order (do not change):

1. Commit this folder BEFORE any coding.
2. A human codes `gold_sample_for_human.csv` (60 situations) WITHOUT seeing any
   model output.
3. Two models code `situations_input.jsonl` independently, each given only
   `INSTRUCTIONS_situation_coder.md`:
   - Claude Code -> `labels_claude_B.jsonl`
   - Codex       -> `labels_codex_B.jsonl`
4. Agreement (Cohen's kappa) of each model with the human set, per variable
   (dominance, mode, channel, duration_class); threshold 0.80 on dominance,
   which is the variable the test depends on. The others are reported.
5. Model disagreements are resolved by the human; unresolved = UNCLEAR.
6. Final codes are committed and tagged (`stageB-codes-v1`) before they are
   joined with any word-level data.

Blindness: the inputs contain only the situation name, recipient language and
the WOLD contributor's description. No coder (human or model) sees which words
belong to a situation, their Stage A labels, or their `effect` values.

Inputs: 308 situations (`unitparameter` "Contact Situation" in the WOLD
database export), 234 with a contributor description and 74 with a name only.
Gold sample: 48 with a description and 12 without, random seed 42.

Data version: WOLD v4.2 (lexibank/wold 1df62b9), files
`raw/db/unitdomainelement.csv` and `cldf/contributions.csv`.

Known limits, stated before coding:
- Situation names without a description can rarely be coded beyond UNCLEAR.
- Several situations of one language share a description; they are coded
  separately, and identical answers are expected.
- Durations come only from the description text; they are not checked
  against outside sources at this stage.

## Round results

| Round | variable | Claude x human | Codex x human | Claude x Codex (308) | Outcome |
|---|---|---|---|---|---|
| 1 (2026-12-05) | dominance | 0.604 | 0.693 | 0.813 | below 0.80 |
| 1 | mode | 0.674 | 0.664 | 0.795 | reported |
| 1 | channel | 0.477 | 0.533 | 0.818 | reported |
| 1 | duration_class | 0.702 | 0.457 | 0.681 | reported |
| 2 (2026-12-05) | dominance | 0.942 | 0.970 | 0.919 | passed |
| 2 | mode | 0.777 | 0.822 | 0.816 | reported |
| 2 | channel | 0.756 | 0.899 | 0.895 | reported |
| 2 | duration_class | 0.921 | 0.787 | 0.749 | reported; adjudicated (used as a stratum) |

Round 1 diagnosis: the instructions left four dominance cases undecided
(direction of rule; no mention of rule; several layers in one description;
social rather than political dominance). The human decided them
(2026-12-05), and they were written as rules D1-D6 in
`INSTRUCTIONS_situation_coder.md` (round 2), together with one clarification
of how a century is converted into years. Round 1 files are in `round1/`.

## Round 2 procedure

- New gold sample `round2/gold_sample_round2_for_human.csv`: 60 situations not in the
  round 1 gold sample (50 with a description, 10 without), random seed 4242.
  The human codes it without seeing any model output.
- Both models recode all 308 situations with the round 2 instructions:
  `labels_claude_B_r2.jsonl`, `labels_codex_B_r2.jsonl`.
- Same threshold (0.80 on dominance) and the same adjudication rule.


Final codes: `stageB_final_codes.csv`, produced by `round2/merge_final_codes.py`.
dominance and duration_class (both used by the test) take the agreed value,
or the human's adjudication where the models disagree (blank = UNCLEAR).
mode and channel are not used by the test; disagreements there are set to
UNCLEAR. The Claude coder's own report on undecided points is kept as
`round2/claude_coder_report_r2.txt`.
