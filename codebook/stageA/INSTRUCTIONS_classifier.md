# Stage A classifier instructions (give this file unchanged to each model)

You are classifying concepts. Work ONLY from the file `concepts_input.jsonl`.
Do not open, search or read any other file or dataset in this repository
(in particular nothing under wold/, Result/, graph/, data/, corridor_criteria/).
Do not use the web.

For every line of `concepts_input.jsonl`, choose exactly one label using only
the fields gloss, definition and category:

- MONO = a concrete, touchable thing: artefact, food, material, plant or animal,
  part of a building or tool
- KOTO = practice, institution, social relation, event, unit of time, belief,
  emotion, attitude, action, abstract property
- BODY_NATURE = body part, natural object or natural phenomenon
  (something contact could not bring in)
- UNCLEAR = the definition does not decide it

Write one JSON object per line to `labels_<model>.jsonl`
(`<model>` = claude or codex):

{"concept_id": "...", "label": "MONO|KOTO|BODY_NATURE|UNCLEAR", "reason": "one sentence"}

Process all 1,458 lines. Do not change any label after writing the file.
Do not read the other model's output file.
Report: the total per label, and the exact model name and version you are.
