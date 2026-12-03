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
// 3a. Doublets, filtered: query 3 with two extra conditions.
//    SUPERSEDED by 3b (principled rule, no depth cut); kept for the record.
//    (1) Drop the pair when the two immediate donors sit on the same
//        Glottolog branch. Branch test: take the closest common
//        ancestor of the two donor languoids (CHILD_OF*0..) and its
//        depth (number of CHILD_OF steps up to the family root, so
//        the root is depth 0). The pair is dropped when that depth
//        is >= 1, i.e. as soon as the donors share any node below
//        the family root. Donors in different families (no common
//        ancestor) are kept. Depth 1 is the deepest cut that still
//        removes Sundanese / Javanese (their closest common ancestor,
//        Malayo-Polynesian, is at depth 1); it also removes pairs
//        such as Dutch / French (Classical Indo-European, depth 1).
//        Glottolog depth is not comparable across families.
//        To try another cut, change the 1 in 'lca[0].depth < 1'.
//    (2) Drop a word that has two or more immediate donor candidates.
//    Both donors must resolve to a Languoid; unresolved donors drop out.
//    No LIMIT, fixed order. Adds the closest common ancestor as columns.
// ---------------------------------------------------------------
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
ORDER BY language, shared_root, route_1, route_2;

// ---------------------------------------------------------------
// 3b. Doublets, principled filter: query 3 with two extra conditions.
//    Replaces the depth cut of 3a; no depth threshold is used.
//    (1) Drop the pair when the two immediate donor languoids are
//        (a) ancestor and descendant (one reaches the other by
//            CHILD_OF*1..), or
//        (b) siblings (both point to the same node by one CHILD_OF).
//        If either donor has no Languoid, the pair is NOT dropped.
//    (2) Drop a word that has two or more immediate donor candidates
//        (same as 3a).
//    No LIMIT, fixed order. Adds the donors' Glottolog names as columns.
// ---------------------------------------------------------------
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
ORDER BY language, shared_root, route_1, route_2;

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
