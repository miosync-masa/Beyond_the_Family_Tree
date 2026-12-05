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
