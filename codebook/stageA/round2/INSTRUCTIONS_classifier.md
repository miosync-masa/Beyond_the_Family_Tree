# Stage A classifier instructions — ROUND 2 (give this file unchanged to each model and to the human)

You are classifying concepts. Work ONLY from the file `concepts_input.jsonl`.
Do not open, search or read any other file or dataset in this repository
(in particular nothing under wold/, Result/, graph/, data/, corridor_criteria/,
and nothing under codebook/stageA/round1/). Do not use the web.

For every line of `concepts_input.jsonl`, choose exactly one label using only
the fields gloss, definition and category.

## Labels

| Label | What goes here | Examples |
|---|---|---|
| MONO | Things made or prepared by people: artefacts, tools, buildings and their parts, clothing, food and drink, materials | pot, cheese, paper, door, wine, iron |
| LIVING | Any animal or plant, wild or domestic, and its fruit or seed when named as the organism or crop | horse, grasshopper, grass, wheat, maize |
| BODY_NATURE | Body parts and bodily substances; natural objects and phenomena; bodily actions and processes (voluntary or not); everyday physical actions on objects; basic physical and perceptual properties | nail, rain, sit, chew, snore, grow, cut, pour, push, red, big, hot |
| KOTO | What exists only through people living together: social relations, kinship, roles and offices, institutions, law, religion and ritual, exchange and economy, events, time reckoning, learned crafts and techniques, communication acts | marry, king, mother, law, pray, market, week, borrow, weave, plough, cook, promise |
| EMOTION | Emotions, feelings, moods and mental acts or states | anger, fear, love, think, know, hope |
| FUNCTION | Numbers, pronouns, demonstratives, interrogatives, prepositions, conjunctions, particles and other grammatical words | eight, who, beside, and |
| UNCLEAR | The definition does not decide it | — |

## Rules for borderline cases (follow exactly)

1. A food named as something eaten -> MONO; the same item named as a plant or animal -> LIVING.
   (meat, flour, bread -> MONO; cow, rice plant -> LIVING; if the definition calls it a grain/plant -> LIVING)
2. Learned craft or technique (weave, forge, plough, tan, cook, bake, sow) -> KOTO.
   Everyday physical action anyone does without being taught (cut, pour, push, wash, carry) -> BODY_NATURE.
3. Perception (see, hear, smell) -> BODY_NATURE. Thinking, knowing, remembering, believing, wanting -> EMOTION.
4. Colours, size, shape, temperature, texture, weight, speed -> BODY_NATURE.
   Evaluative or moral properties (good, bad, guilty, holy, rich, poor, lazy, clever) -> KOTO
   unless the definition describes a feeling (-> EMOTION).
5. Persons named by age or sex (man, woman, child, old man) -> BODY_NATURE.
   Persons named by a social role, office, occupation or kinship -> KOTO.
6. Spatial words naming a place or direction as a thing (left, north, side, top) -> BODY_NATURE.
   The same idea used as a preposition or adverb -> FUNCTION.
7. Units of time and calendar terms (day, week, Sunday, season, today) -> KOTO.

## Output

Write one JSON object per line to `labels_<rater>_r2.jsonl`
(`<rater>` = claude, codex):

{"concept_id": "...", "label": "MONO|LIVING|BODY_NATURE|KOTO|EMOTION|FUNCTION|UNCLEAR", "reason": "one sentence"}

Process all 1,458 lines. Do not change any label after writing the file.
Do not read any other rater's output. Report the total per label and your exact model name and version.

The human rater labels `gold_sample_round2_for_human.csv` (column `label`) using the same table and rules,
before seeing any model output.
