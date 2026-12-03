# Exploratory graph queries: doublets, round trips, stitched journeys

**探索的分析。確認的検定ではない。**
**Exploratory analysis. Not a confirmatory test.**

Nothing here was pre-registered. The rows are for reading, not for counting as
results. Confirmatory tests stay in the frozen scripts (`scr/20_*`, `scr/21_*`).
Any pattern noticed here must be labelled exploratory or turned into a new
frozen plan before it is tested.

## Run

| | |
|---|---|
| Executed | 2026-12-03 03:56:26–03:56:31 UTC (12:56 JST) |
| Database | Neo4j AuraDB, kernel 5.27-aura, loaded with `scr/31_load_graph.py` |
| Graph state | all node / relationship counts equal to `graph/import/counts.txt` |
| Repository commit at run time | `e11183f` |
| Query source | `graph/queries.cypher`, sections 3, 4, 2 (run in that order) |
| Cypher changes | **none** — all three ran as written; no timeout, so the `*3..8` → `*3..6` fallback for query 2 was not used |

## Results

| Query | File | Rows returned | `LIMIT` in query | Rows without `LIMIT` | Time |
|---|---|---|---|---|---|
| 3. Doublets | `q3_doublets.csv` | 19 | 50 | 19 | 1.2 s |
| 4. Round trips | `q4_round_trips.csv` | 6 | 30 | 6 | 0.5 s |
| 2. Stitched journeys | `q2_stitched_journeys.csv` | 30 | 30 | 1,256 | 0.4 s |

"Rows without `LIMIT`" comes from supplementary read-only runs of the same
queries with the `LIMIT` line removed (queries 3 and 4) or reduced to a count
per path length (query 2). Those runs are not saved as CSV. For queries 3 and 4
the `LIMIT` did not cut anything: the CSV holds every row.

Query 2 without `LIMIT`, by path length:

| hops | journeys |
|---|---|
| 7 | 1 |
| 5 | 72 |
| 3 | 1,183 |

The CSV holds the single 7-hop journey and 29 of the 72 five-hop journeys.
Which 29 is arbitrary: the query orders by `hops` only, so ties are returned in
no defined order and may differ between runs.

## Reading notes

- **List columns** (`journey` in query 2, `path` in query 4) are written to CSV
  joined with ` → `.
- **Query 4, trailing `None`.** The path variable `p` in query 4 includes the
  final `-[:IN_LANGUOID]->(l)` step, so the last element of every `path` is the
  `Languoid` node, which has neither `value` nor `word`. `None` is that node,
  not a missing word. The word that closes the round trip is the element before
  it.
- **Query 4, short paths.** Two of the six rows are one-step paths, not round
  trips through another language: Mandarin Chinese *la3ba* has an `earlier`
  source *luobei* recorded under the languoid "Chinese", and Malagasy
  *tilikàmbo* has an `immediate` source recorded as Malagasy itself. The other
  four are Hausa ↔ Kanuri.
- **Repeated rows.** Query 3 (Gurindji *mum* / *mumpung*) and query 4 (Hausa
  *dár̃màa*) each return one identical row twice. In both cases the same
  written word is recorded as two `Form` nodes under two concepts (Gurindji
  *mum*: DARKNESS and DARK; Hausa *dár̃màa*: LEAD and TIN OR TINPLATE), so
  there are two paths that print the same. The queries show `value`, not the
  concept. *(Corrected 2026-12-03: an earlier version of this note attributed
  the repeats to duplicate borrowing records, which was not checked.)*
- **Query 3, mirrored pairs.** Some doublets appear once per donor combination
  (e.g. Selice Romani *pepšo* / *paprika* with Slovak and with Hungarian as the
  second donor), because a form may list several immediate donor candidates.
- **Japanese.** No row of query 3 or query 4 involves Japanese, with or without
  `LIMIT`. Query 3 only finds exact written matches of the earlier source, so
  this is a lower bound (see the comment in `graph/queries.cypher`).
- **Stitched links are hypotheses.** `SAME_AS` joins a source form to a recorded
  form when both share the Glottocode and the lower-cased written word.

## Cypher as executed

### 3. Doublets — unchanged

```cypher
MATCH (d:Doculect)<-[:OF_DOCULECT]-(f1:Form)-[:BORROWED_FROM {relation:'earlier'}]->(root:SourceForm)
      <-[:BORROWED_FROM {relation:'earlier'}]-(f2:Form)-[:OF_DOCULECT]->(d)
WHERE f1.key < f2.key AND f1.value <> f2.value
MATCH (f1)-[:BORROWED_FROM {relation:'immediate'}]->(s1:SourceForm),
      (f2)-[:BORROWED_FROM {relation:'immediate'}]->(s2:SourceForm)
WHERE s1.languoid_name <> s2.languoid_name
RETURN d.name AS language, root.languoid_name + ' ' + root.word AS shared_root,
       f1.value + ' <- ' + s1.languoid_name AS route_1,
       f2.value + ' <- ' + s2.languoid_name AS route_2
LIMIT 50
```

### 4. Round trips — unchanged

```cypher
MATCH (f:Form)-[:OF_DOCULECT]->(d:Doculect)-[:IN_LANGUOID]->(l:Languoid)
MATCH p = (f)-[:BORROWED_FROM|SAME_AS*1..8]->(s:SourceForm)-[:IN_LANGUOID]->(l)
RETURN d.name AS language, f.value AS word,
       [n IN nodes(p) | coalesce(n.value, n.word)] AS path
LIMIT 30
```

### 2. Stitched journeys — unchanged

```cypher
MATCH p = (f:Form)-[:BORROWED_FROM|SAME_AS*3..8]->(last:SourceForm)
WHERE NOT (last)-[:SAME_AS]->()
  AND NOT ()-[:SAME_AS]->(f)            // start where the journey starts
RETURN [n IN nodes(p) | coalesce(n.value, n.word) + ' (' +
        coalesce(split(n.doculect, ':')[1], n.languoid_name) + ')'] AS journey,
       length(p) AS hops
ORDER BY hops DESC LIMIT 30
```

### Supplementary count for query 2 (not saved as CSV)

```cypher
MATCH p = (f:Form)-[:BORROWED_FROM|SAME_AS*3..8]->(last:SourceForm)
WHERE NOT (last)-[:SAME_AS]->()
  AND NOT ()-[:SAME_AS]->(f)
RETURN length(p) AS hops, count(*) AS journeys ORDER BY hops DESC
```

## Addendum: query 3a, doublets filtered

> **Superseded.** The depth rule of 3a is replaced by the principled rule of 3b
> (next addendum). 3a is kept for the record.

**探索的分析。確認的検定ではない。 / Exploratory analysis. Not a confirmatory test.**
The filter below, including its depth cut, was chosen after the 19 rows of
query 3 had been read.

| | |
|---|---|
| Executed | 2026-12-03 04:08:30 UTC (13:08 JST) |
| Query source | `graph/queries.cypher`, section 3a (added after query 3; query 3 itself unchanged) |
| File | `q3a_doublets_filtered.csv` — every remaining row, no `LIMIT` |
| Repository commit at run time | `b0ff20d` plus the uncommitted section 3a |

### Two added conditions

1. **Same-branch donors are dropped.** For the two immediate donors, take their
   Glottolog languoids (`SourceForm -[:IN_LANGUOID]-> Languoid`) and the closest
   common ancestor along `CHILD_OF*0..`. Its depth is the number of `CHILD_OF`
   steps from that ancestor up to the family root (root = depth 0). **Cut used:
   the pair is dropped when the closest common ancestor has depth ≥ 1**, that
   is, when the donors share any node below the family root. Donors with no
   common ancestor (different families) are kept.
2. **Words with several immediate donor candidates are dropped**: a form is
   used only if it has exactly one distinct immediate `SourceForm`.

Both donors must resolve to a `Languoid`, and to two different ones. In this
data that requirement removes nothing: with both added conditions switched off
the query returns the same 19 rows as query 3.

### Why depth 1, and what it costs

The two examples given for condition 1 sit at very different depths:

| Donor pair | Closest common ancestor | Depth |
|---|---|---|
| French / Old French | Oil | 12 |
| Sundanese / Javanese | Malayo-Polynesian | 1 |
| Dutch / French, French / German, Serbian / Albanian | Classical Indo-European | 1 |

Depth 1 is the deepest cut that still removes Sundanese / Javanese. At that cut
Dutch / French (English *clock* / *cloak*) and French / German (Romanian
*palmier* / *palm*) are removed too, because they sit at the same depth. No
single depth removes Sundanese / Javanese and keeps Dutch / French: Glottolog
depth is not comparable across families. With this cut, condition 1 amounts to
"the donors belong to different families" (plus pairs that share only the
family root).

### Counts

| | Rows |
|---|---|
| Query 3 (original) | 19 |
| Condition 1 only (depth ≥ 1) | 6 |
| Condition 2 only | 11 |
| **Query 3a (both)** | **3** |

The 3 remaining rows are all Gurindji, and two of them print identically
(*mum* is two `Form` nodes, DARKNESS and DARK; see "Repeated rows" above), so
there are 2 distinct doublets:

| language | shared_root | route_1 | route_2 | donor common ancestor |
|---|---|---|---|---|
| Gurindji | Jaminjung lurlu | lurlu karri- <- Miriwung | lurluwaji <- Jaminjung | none (different families) |
| Gurindji | Jingulu muwum | mum <- Ngaliwurru | mumpung <- Mudburra | none (different families) |
| Gurindji | Jingulu muwum | mum <- Ngaliwurru | mumpung <- Mudburra | none (different families) |

What removed each of the other 16 rows of query 3:

| Rows | Language | Doublet | Donors | Closest common ancestor (depth) | Removed by |
|---|---|---|---|---|---|
| 4 | English | supper / soup, flour / flower, defend / defendant, defendant / fence | French, Old French | Oil (12) | 1 |
| 1 | English | necklace / lasso | Anglo-Norman, Spanish | Shifted Western Romance (9) | 1 |
| 1 | English | clock / cloak | Dutch, French | Classical Indo-European (1) | 1 |
| 1 | Romanian | palmier / palm | French, German | Classical Indo-European (1) | 1 |
| 1 | Romanian | goarnă / horn | Russian, Ukrainian | East Slavic (4) | 1 |
| 2 | Romanian | grădină / gard | Serbian or Bulgarian, Albanian | Classical Indo-European (1) | 1 and 2 (*grădină*: 2 candidates) |
| 2 | Indonesian | panci / panci (goréng) | Sundanese, Javanese | Malayo-Polynesian (1) | 1 and 2 (both words: 2 candidates) |
| 1 | Selice Romani | pepšo / paprika | Czech, Slovak | Czech-Slovak (5) | 1 and 2 (*paprika*: 3 candidates) |
| 1 | Selice Romani | pepšo / paprika | Czech, Hungarian | none | 2 (*paprika*: 3 candidates) |
| 2 | Selice Romani | lampa / lampáši | Czech or Slovak, Hungarian | none | 2 (*lampa*: 3 candidates) |

### Sensitivity to the depth cut

Same query with only the number in `lca[0].depth < 1` changed (read-only runs,
not saved as CSV). "Drop when depth ≥ k":

| k | Both conditions | Condition 1 only |
|---|---|---|
| **1 (used)** | **3** | 6 |
| 2 | 5 | 12 |
| 5 | 6 | 13 |
| 6 | 6 | 14 |
| 10 | 7 | 15 |
| 13 | 11 | 19 |
| no cut | 11 | 19 |

The result depends strongly on the cut, and three rows from one language are
not a pattern. Treat 3a as a reading aid.

### Cypher as executed (3a)

```cypher
MATCH (d:Doculect)<-[:OF_DOCULECT]-(f1:Form)-[:BORROWED_FROM {relation:'earlier'}]->(root:SourceForm)
      <-[:BORROWED_FROM {relation:'earlier'}]-(f2:Form)-[:OF_DOCULECT]->(d)
WHERE f1.key < f2.key AND f1.value <> f2.value
  AND COUNT { MATCH (f1)-[:BORROWED_FROM {relation:'immediate'}]->(x:SourceForm) RETURN DISTINCT x } = 1
  AND COUNT { MATCH (f2)-[:BORROWED_FROM {relation:'immediate'}]->(x:SourceForm) RETURN DISTINCT x } = 1
MATCH (f1)-[:BORROWED_FROM {relation:'immediate'}]->(s1:SourceForm)-[:IN_LANGUOID]->(l1:Languoid),
      (f2)-[:BORROWED_FROM {relation:'immediate'}]->(s2:SourceForm)-[:IN_LANGUOID]->(l2:Languoid)
WHERE s1.languoid_name <> s2.languoid_name AND l1 <> l2
WITH d, root, f1, f2, s1, s2,
     COLLECT { MATCH (l1)-[:CHILD_OF*0..]->(a:Languoid)<-[:CHILD_OF*0..]-(l2)
               WITH a, COUNT { (a)-[:CHILD_OF*1..]->(:Languoid) } AS depth
               RETURN {name: a.name, depth: depth} ORDER BY depth DESC LIMIT 1 } AS lca
WHERE size(lca) = 0 OR lca[0].depth < 1
RETURN d.name AS language, root.languoid_name + ' ' + root.word AS shared_root,
       f1.value + ' <- ' + s1.languoid_name AS route_1,
       f2.value + ' <- ' + s2.languoid_name AS route_2,
       CASE WHEN size(lca) = 0 THEN 'none (different families)' ELSE lca[0].name END AS donor_common_ancestor,
       CASE WHEN size(lca) = 0 THEN null ELSE lca[0].depth END AS donor_common_ancestor_depth
ORDER BY language, shared_root, route_1, route_2
```

Differences from query 3: the two `COUNT { … } = 1` lines (condition 2); the
`IN_LANGUOID` hops and `l1 <> l2`; the `WITH … COLLECT { … }` block and the
`WHERE size(lca) = 0 OR lca[0].depth < 1` line (condition 1); two extra output
columns; `ORDER BY` in place of `LIMIT 50`.

## Addendum: query 3b, doublets with a principled filter

**探索的分析。確認的検定ではない。 / Exploratory analysis. Not a confirmatory test.**

| | |
|---|---|
| Executed | 2026-12-03 04:12:52 UTC (13:12 JST) |
| Query source | `graph/queries.cypher`, section 3b (added after 3a; queries 3 and 3a unchanged apart from a "superseded" comment on 3a) |
| File | `q3b_doublets_principled.csv` — every remaining row, no `LIMIT` |
| Repository commit at run time | `b0ff20d` plus the uncommitted sections 3a and 3b |

### The rule

Condition 1 of 3a is replaced. No depth threshold is used.

1. **Drop the pair when the two immediate donor languoids are**
   **(a)** ancestor and descendant (one reaches the other by `CHILD_OF*1..`), or
   **(b)** siblings (both point to the same node by a single `CHILD_OF`).
   If either donor has no `Languoid`, the pair is not dropped.
2. Same as 3a: a word with two or more immediate donor candidates is dropped.

**この基準は、3b の結果を見る前に原理として決めた。**
**The rule was fixed as a principle before 3b was run, and it was not changed
after the 3b results were seen.** For the record, the timing was: the rule was
written down after the rows of query 3 and of 3a had been read, and before any
run of 3b.

### Counts

| | Rows |
|---|---|
| Query 3 (original) | 19 |
| New condition 1 only | 18 |
| Condition 2 only | 11 |
| **Query 3b (both)** | **11** |
| Query 3a (depth rule, superseded) | 3 |

New condition 1 removes one of the 19 rows: Selice Romani *pepšo* / *paprika*
with donors Czech and Slovak, which are siblings under Czech-Slovak. That row
is also removed by condition 2 (*paprika* has 3 candidates), so **3b returns
exactly the rows that condition 2 alone returns.** No pair is in an
ancestor–descendant relation, and no donor lacks a `Languoid`.

### All 11 rows

| language | shared_root | route_1 | route_2 | donor languoids (Glottolog) |
|---|---|---|---|---|
| English | Germanic *supian | supper <- Old French | soup <- French | Old French (842-ca. 1400), French |
| English | Late Latin clocca | clock <- Dutch | cloak <- French | Dutch, French |
| English | Latin dēfendere | defend <- French | defendant <- Old French | French, Old French (842-ca. 1400) |
| English | Latin dēfendere | defendant <- Old French | fence <- French | Old French (842-ca. 1400), French |
| English | Latin flō-s, -rem | flour <- French | flower <- Old French | French, Old French (842-ca. 1400) |
| English | Latin laqueus | necklace <- French (Anglo-Norman) | lasso <- Spanish | Anglo-Norman, Spanish |
| Gurindji | Jaminjung lurlu | lurlu karri- <- Miriwung | lurluwaji <- Jaminjung | Miriwung, Jaminjung-Ngaliwurru |
| Gurindji | Jingulu muwum | mum <- Ngaliwurru | mumpung <- Mudburra | Ngaliwurru, Mudburra |
| Gurindji | Jingulu muwum | mum <- Ngaliwurru | mumpung <- Mudburra | Ngaliwurru, Mudburra |
| Romanian | German Horn | goarnă <- Russian | horn <- Ukrainian | Russian, Ukrainian |
| Romanian | Latin palma | palmier <- French | palm <- German | French, German |

The two Gurindji *mum* / *mumpung* rows print identically (two `Form` nodes for
*mum*; see "Repeated rows" above), so there are 10 distinct doublets.

### Difference from 3a

All 3 rows of 3a (Gurindji) are in 3b. 3b additionally keeps 8 rows that the
depth rule of 3a had removed:

| Rows | Language | Doublet | Donors | Their parents in the graph | Why 3b keeps it |
|---|---|---|---|---|---|
| 4 | English | supper / soup, flour / flower, defend / defendant, defendant / fence | French, Old French | Global French, Oil | neither is an ancestor of the other; different parents |
| 1 | English | necklace / lasso | Anglo-Norman, Spanish | Normand, Castilic | different parents |
| 1 | English | clock / cloak | Dutch, French | Global Dutch, Global French | different parents |
| 1 | Romanian | palmier / palm | French, German | Global French, Global German | different parents |
| 1 | Romanian | goarnă / horn | Russian, Ukrainian | East Slavic, Ukrainian-Rusyn | different parents |

### What the rule does not catch

Two donor pairs that motivated a same-branch filter are **not** removed by
rule (a)/(b), because of how the tree is drawn:

- **French / Old French.** Old French is not an ancestor of French in
  Glottolog. Old French hangs directly under *Oil*; French hangs under
  *Global French*, three levels further down the same *Oil* branch. They are
  neither ancestor–descendant nor siblings, so the four English rows stay.
- **Sundanese / Javanese.** Sundanese hangs directly under *Malayo-Polynesian*;
  Javanese hangs under *Global Javanese*, three levels below
  *Malayo-Polynesian*. Not siblings. (These rows are still absent from 3b,
  removed by condition 2.)

Rule (b) depends on how many intermediate nodes Glottolog places above each
language, so it catches Czech / Slovak but not Russian / Ukrainian (Ukrainian
sits one level deeper, under *Ukrainian-Rusyn*). This is reported as a property
of the pre-stated rule; the rule was not adjusted.

### Cypher as executed (3b)

```cypher
MATCH (d:Doculect)<-[:OF_DOCULECT]-(f1:Form)-[:BORROWED_FROM {relation:'earlier'}]->(root:SourceForm)
      <-[:BORROWED_FROM {relation:'earlier'}]-(f2:Form)-[:OF_DOCULECT]->(d)
WHERE f1.key < f2.key AND f1.value <> f2.value
  AND COUNT { MATCH (f1)-[:BORROWED_FROM {relation:'immediate'}]->(x:SourceForm) RETURN DISTINCT x } = 1
  AND COUNT { MATCH (f2)-[:BORROWED_FROM {relation:'immediate'}]->(x:SourceForm) RETURN DISTINCT x } = 1
MATCH (f1)-[:BORROWED_FROM {relation:'immediate'}]->(s1:SourceForm),
      (f2)-[:BORROWED_FROM {relation:'immediate'}]->(s2:SourceForm)
WHERE s1.languoid_name <> s2.languoid_name
OPTIONAL MATCH (s1)-[:IN_LANGUOID]->(l1:Languoid)
OPTIONAL MATCH (s2)-[:IN_LANGUOID]->(l2:Languoid)
WITH d, root, f1, f2, s1, s2, l1, l2
WHERE l1 IS NULL OR l2 IS NULL
   OR NOT ( EXISTS { (l1)-[:CHILD_OF*1..]->(l2) }
         OR EXISTS { (l2)-[:CHILD_OF*1..]->(l1) }
         OR EXISTS { (l1)-[:CHILD_OF]->(:Languoid)<-[:CHILD_OF]-(l2) } )
RETURN d.name AS language, root.languoid_name + ' ' + root.word AS shared_root,
       f1.value + ' <- ' + s1.languoid_name AS route_1,
       f2.value + ' <- ' + s2.languoid_name AS route_2,
       l1.name AS donor_languoid_1, l2.name AS donor_languoid_2
ORDER BY language, shared_root, route_1, route_2
```

Differences from 3a: the `COLLECT { … }` block and the
`lca[0].depth < 1` line are gone; the donor languoids are matched with
`OPTIONAL MATCH` (a missing languoid no longer drops the pair) and `l1 <> l2`
is not required; the three `EXISTS { … }` tests implement (a) and (b); the two
extra output columns are the donors' Glottolog names.

## Connection

Connection settings were read from the environment variables `NEO4J_URI`,
`NEO4J_USERNAME`, `NEO4J_PASSWORD`, `NEO4J_DATABASE`, as in
`scr/31_load_graph.py`. No connection detail is stored in this directory.
