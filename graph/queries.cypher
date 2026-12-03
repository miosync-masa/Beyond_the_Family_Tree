// SEED v2 corridor graph — query cookbook
// All queries here are EXPLORATORY. Confirmatory tests stay in the frozen
// Python scripts (scr/20_*, scr/21_*). Findings from these queries must be
// labelled exploratory or turned into a new frozen plan before testing.

// ---------------------------------------------------------------
// 0. Look up one word: Japanese kabocha and where it came from
// ---------------------------------------------------------------
MATCH (d:Doculect {key:'wold:Japanese'})<-[:OF_DOCULECT]-(f:Form)-[r:BORROWED_FROM]->(s:SourceForm)
WHERE f.value IN ['kabocha', 'pan']
RETURN f.value AS japanese, r.relation, s.languoid_name AS from_language,
       s.word AS source_word, r.source_meaning AS source_meaning;

// ---------------------------------------------------------------
// 1. Fan-out: one source word that landed in many languages
//    (the "sugar" pattern: a corridor's shared cargo)
// ---------------------------------------------------------------
//    Counted by Glottocode, because WOLD and SABOR both record Yaqui,
//    Otomi, etc. as separate doculects of the same language.
MATCH (s:SourceForm)<-[:BORROWED_FROM]-(f:Form)-[:OF_DOCULECT]->(d:Doculect)
WITH s, count(DISTINCT coalesce(d.glottocode, d.key)) AS n_languages,
     collect(DISTINCT d.name) AS landed_in
WHERE n_languages >= 3
RETURN s.languoid_name AS from_language, s.word, n_languages, landed_in[..12] AS examples
ORDER BY n_languages DESC LIMIT 30;

// ---------------------------------------------------------------
// 2. Stitched journeys (the "ikura" pattern): a borrowed word whose
//    source is itself a recorded word that was borrowed from elsewhere.
//    BORROWED_FROM goes Form -> SourceForm and SAME_AS goes
//    SourceForm -> Form, so any directed path alternates. SAME_AS
//    links are hypotheses (same Glottocode + same written word).
// ---------------------------------------------------------------
MATCH p = (f:Form)-[:BORROWED_FROM|SAME_AS*3..8]->(last:SourceForm)
WHERE NOT (last)-[:SAME_AS]->()
  AND NOT ()-[:SAME_AS]->(f)            // start where the journey starts
RETURN [n IN nodes(p) | coalesce(n.value, n.word) + ' (' +
        coalesce(split(n.doculect, ':')[1], n.languoid_name) + ')'] AS journey,
       length(p) AS hops
ORDER BY hops DESC LIMIT 30;

// ---------------------------------------------------------------
// 3. Doublets (the "karuta / karte" pattern): one language took words
//    that share an EARLIER source through DIFFERENT immediate donors.
//    Only exact written matches of the earlier source are found, so
//    spelling variants (carta / charta) are missed: a lower bound.
// ---------------------------------------------------------------
MATCH (d:Doculect)<-[:OF_DOCULECT]-(f1:Form)-[:BORROWED_FROM {relation:'earlier'}]->(root:SourceForm)
      <-[:BORROWED_FROM {relation:'earlier'}]-(f2:Form)-[:OF_DOCULECT]->(d)
WHERE f1.key < f2.key AND f1.value <> f2.value
MATCH (f1)-[:BORROWED_FROM {relation:'immediate'}]->(s1:SourceForm),
      (f2)-[:BORROWED_FROM {relation:'immediate'}]->(s2:SourceForm)
WHERE s1.languoid_name <> s2.languoid_name
RETURN d.name AS language, root.languoid_name + ' ' + root.word AS shared_root,
       f1.value + ' <- ' + s1.languoid_name AS route_1,
       f2.value + ' <- ' + s2.languoid_name AS route_2
LIMIT 50;

// ---------------------------------------------------------------
// 4. Round trips (the "manga / komikkusu" pattern): a path that ends
//    in the same languoid the borrowing language belongs to.
// ---------------------------------------------------------------
MATCH (f:Form)-[:OF_DOCULECT]->(d:Doculect)-[:IN_LANGUOID]->(l:Languoid)
MATCH p = (f)-[:BORROWED_FROM|SAME_AS*1..8]->(s:SourceForm)-[:IN_LANGUOID]->(l)
RETURN d.name AS language, f.value AS word,
       [n IN nodes(p) | coalesce(n.value, n.word)] AS path
LIMIT 30;

// ---------------------------------------------------------------
// 5. Meaning shift at the border (the "angel / ikura" pattern):
//    the source meaning does not contain the recipient's concept gloss.
//    Crude string test; read the rows, do not count them as results.
// ---------------------------------------------------------------
MATCH (d:Doculect)<-[:OF_DOCULECT]-(f:Form)-[r:BORROWED_FROM {relation:'immediate'}]->(s:SourceForm),
      (f)-[:EXPRESSES]->(c:Concept)
WHERE r.source_meaning IS NOT NULL
  AND NOT toLower(r.source_meaning) CONTAINS toLower(split(c.gloss, ' ')[0])
RETURN d.name AS language, f.value AS word, c.gloss AS meaning_here,
       s.languoid_name AS from_language, s.word AS source_word, r.source_meaning AS meaning_there
LIMIT 50;

// ---------------------------------------------------------------
// 6. Eat / wear / pray / love by legacy corridor (DRAFT mapping)
//    share of forms judged clearly or probably borrowed
// ---------------------------------------------------------------
MATCH (lc:LegacyCorridor)<-[:IN_LEGACY_CORRIDOR]-(d:Doculect)<-[:OF_DOCULECT]-(f:Form)-[:EXPRESSES]->(c:Concept)
WHERE c.activity IS NOT NULL
WITH lc.key AS corridor, c.activity AS activity, count(f) AS forms,
     sum(CASE WHEN f.borrowed STARTS WITH '1.' OR f.borrowed STARTS WITH '2.' THEN 1 ELSE 0 END) AS borrowed
RETURN corridor, activity, forms, borrowed, round(100.0 * borrowed / forms, 1) AS pct
ORDER BY corridor, activity;

// ---------------------------------------------------------------
// 7. Tree and corridor side by side for one language
// ---------------------------------------------------------------
MATCH (d:Doculect {key:'wold:Japanese'})-[:IN_LANGUOID]->(l:Languoid)
OPTIONAL MATCH tree = (l)-[:CHILD_OF*]->(root:Languoid) WHERE NOT (root)-[:CHILD_OF]->()
OPTIONAL MATCH (d)-[:IN_LEGACY_CORRIDOR]->(lc:LegacyCorridor)
RETURN [n IN nodes(tree) | n.name] AS family_tree, collect(lc.key) AS corridors;

// ---------------------------------------------------------------
// 8. SEABOR: expert clusters shared within vs across frozen regions
// ---------------------------------------------------------------
MATCH (r1:Region)<-[:IN_REGION]-(d1:Doculect)<-[:OF_DOCULECT]-(:Form)-[:IN_CLUSTER]->(x:XenologCluster {layer:'expert'})
      <-[:IN_CLUSTER]-(:Form)-[:OF_DOCULECT]->(d2:Doculect)-[:IN_REGION]->(r2:Region)
WHERE d1.key < d2.key
RETURN CASE WHEN r1 = r2 THEN 'same region' ELSE 'different region' END AS pair_type,
       count(DISTINCT [d1.key, d2.key]) AS pairs, count(*) AS shared_cluster_links;
