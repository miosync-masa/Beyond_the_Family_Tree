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
  *dár̃màa*) each return one identical row twice. `BORROWED_FROM` keeps one
  relationship per borrowing record, so two records for the same form and
  source give two paths.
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

## Connection

Connection settings were read from the environment variables `NEO4J_URI`,
`NEO4J_USERNAME`, `NEO4J_PASSWORD`, `NEO4J_DATABASE`, as in
`scr/31_load_graph.py`. No connection detail is stored in this directory.
