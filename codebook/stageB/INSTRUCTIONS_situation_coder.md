# Stage B: coding WOLD contact situations

You will code each line of `situations_input.jsonl`. Each line is one contact
situation from the World Loanword Database (WOLD): the recipient language, the
situation's name, and the description written by the WOLD contributor for
that language.

Use ONLY the name and the description given. Do not use outside knowledge of
the languages' history, and do not look up which words belong to a situation.
If the text does not settle a variable, code it UNCLEAR. UNCLEAR is a correct
answer, not a failure.

The "source" below means the language (or languages) named in the situation,
and its speakers or the state or institution that used it. The "recipient"
means the community speaking the recipient language.

## Variable 1: dominance

Did the source side hold political or administrative power over the recipient
community during this contact?

- `YES`: the text states or directly describes conquest, colonial rule,
  annexation, incorporation into a state run in the source language, tribute
  or taxation, forced resettlement, or official imposition (e.g. "imposed by
  the government", "colonization", "Russification policy").
- `NO`: the text describes contact without such power: trade, neighbours,
  intermarriage, a lingua franca between equals, missionaries without state
  power, or a prestige or literary language known through texts only.
- `UNCLEAR`: the text does not say, or describes both without saying which
  applies to this situation.

Prestige alone is not dominance. "Cultural model", "religious language" or
"language of learning" is NO unless political control is also described.

Rules for dominance (ROUND 2; apply in this order):

D1. Direction. Only power held BY the source side OVER the recipient
    community counts. If the recipient side ruled the source side (for
    example, the recipient's state annexed or settled the source speakers'
    land), code NO.
D2. Several layers. If the description covers several periods or channels
    for this situation and ANY of them states political or administrative
    control by the source side over the recipient, code YES.
D3. Absence. If the text describes how contact happened (trade, merchants,
    sailors, mission, schooling, media, neighbours, intermarriage, slaves,
    workers, goods, writing) and says nothing about political control by the
    source side, code NO. This also applies to a situation name without a
    description when the name itself states such a channel (e.g. "Contact
    with Indian merchants").
D4. Social, demographic or economic dominance ("dominant society",
    "majority", "upper hand" in a patron-client relationship) without
    political or administrative control is NO.
D5. Intermediaries. Dominance concerns the source named in the situation. If
    the named source is described only as an intermediary and political
    control was held by another party, code NO.
D6. UNCLEAR is used only when the text gives no account of the contact at all
    (a bare name such as "Spanish contact" or "Greek contact", "No
    information", "Not applicable"), or when it explicitly says the nature of
    the contact is unknown.

## Variable 2: mode (pick the single main channel of contact described)

- `CONQUEST_COLONIAL`: conquest, colonial rule, state administration, settlement by a ruling group.
- `TRADE`: commerce, traders, markets, trade goods.
- `RELIGION_LITERARY`: religion, scripture, missionaries, classical or literary language, learned writing.
- `COHABITATION`: living side by side, intermarriage, widespread everyday bilingualism, neighbouring communities, substrate.
- `EDUCATION_MEDIA`: schooling, modern media, language planning or lexicon committees.
- `OTHER`: a clear channel that fits none of the above (state it in `reason`).
- `UNCLEAR`: no channel is described.

If several channels are described, pick the one the text presents as the main
one. If none is presented as main, pick UNCLEAR.

## Variable 3: channel

- `SPOKEN`: through speaking (bilingual speakers, oral contact).
- `WRITTEN`: through texts or writing only (scripture, literature, "via writing").
- `BOTH`: the text states both.
- `UNCLEAR`: not stated.

## Variable 4: duration_class

How long did this contact last, according to the text?

- `SHORT`: under 100 years.
- `MEDIUM`: 100 to 300 years.
- `LONG`: over 300 years.
- `UNCLEAR`: the text gives no dates, centuries or periods from which the length follows.

Where the text gives dates or centuries, also give `start_year` and `end_year`
(integers; negative for BCE; "until today" or "ongoing" = 2009, the year of
WOLD). A century given as the whole period ("in the 19th century") spans the
full century (1800 to 1900); a century given as a start or end point ("since
the 16th century", "until the 12th century") is its midpoint (1550, 1150)
unless the text says "beginning" or "end". If the
text does not give them, use null. Do not estimate dates the text does not give.

## Output

One JSON object per line, in the input order, with exactly these keys:

```json
{"situation_id": "...", "dominance": "YES|NO|UNCLEAR", "mode": "...", "channel": "...", "duration_class": "...", "start_year": null, "end_year": null, "reason": "one sentence quoting or citing the text"}
```

Files (round 2): Claude Code writes `labels_claude_B_r2.jsonl`; Codex writes `labels_codex_B_r2.jsonl`.
