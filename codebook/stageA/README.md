# Stage A: MONO / KOTO labels for WOLD concepts

Order (do not change):

1. Commit this folder and `../borrowing_types_codebook_DRAFT.md` BEFORE any labelling.
2. Two models label `concepts_input.jsonl` independently, each given only
   `INSTRUCTIONS_classifier.md`:
   - Claude Code  -> `labels_claude.jsonl`
   - Codex        -> `labels_codex.jsonl`
3. A human labels `gold_sample_for_human.csv` (150 concepts) WITHOUT seeing
   either model's labels.
4. Agreement (Cohen's kappa) of each model with the human set; threshold 0.80.
   Model disagreements are resolved by the human; unresolved = UNCLEAR.
5. Final labels are committed and tagged before they are joined with any
   borrowing data.

Inputs: 1,458 Concepticon concepts linked from WOLD meanings that have a
Concepticon definition (Concepticon fields only; no borrowing information).
Gold sample: stratified by Concepticon ONTOLOGICAL_CATEGORY, proportional,
random seed 42.

Data versions used to build the inputs: WOLD v4.2 (lexibank/wold 1df62b9),
concepticon-data 83c7da0.

## Round results

| Round | Claude x human | Codex x human | Claude x Codex | Outcome |
|---|---|---|---|---|
| 1 (2026-12-05) | 0.794 | 0.699 | 0.866 | below 0.80; label definitions revised (see codebook 6b) |
| 2 (2026-12-05) | 0.897 | 0.939 | 0.937 | passed; 70 model disagreements adjudicated by the human |

Final labels: `stageA_final_labels.csv`, produced by `round2/merge_final_labels.py`
(agreed labels kept; disagreements = human's final_label; blank = UNCLEAR).

Note on the tag: `stageA-labels-v1` was first placed on commit 02279dd, which
did not contain `stageA_final_labels.csv` or `round2/` (files had been unpacked
into a nested folder). The label file itself was produced on 2026-12-05 before
any join with borrowing data; the tag was moved to the commit that contains it.
No label was changed.
