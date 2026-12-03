// SEED v2 corridor graph — load into Neo4j (AuraDB Free fits: ~101k nodes, ~211k relationships)
// Recommended: python3 scr/31_load_graph.py  (runs this file and checks the counts).
// By hand: run statements in order. CALL (row) { ... } IN TRANSACTIONS needs an implicit
// (auto-commit) transaction; in Neo4j Browser / Aura Query put ':auto ' in front of it.
// Load into an EMPTY database: BORROWED_FROM is CREATEd, so a second run duplicates it.
// Files are read from the public GitHub repository:
//   https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/

// ---------- 1. constraints ----------
CREATE CONSTRAINT languoid_key IF NOT EXISTS FOR (n:Languoid) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT doculect_key IF NOT EXISTS FOR (n:Doculect) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT concept_key IF NOT EXISTS FOR (n:Concept) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT form_key IF NOT EXISTS FOR (n:Form) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT sourceform_key IF NOT EXISTS FOR (n:SourceForm) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT xenologcluster_key IF NOT EXISTS FOR (n:XenologCluster) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT region_key IF NOT EXISTS FOR (n:Region) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT audiencia_key IF NOT EXISTS FOR (n:Audiencia) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT legacycorridor_key IF NOT EXISTS FOR (n:LegacyCorridor) REQUIRE n.key IS UNIQUE;

// ---------- 2. nodes ----------
LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/nodes_Languoid.csv' AS row
CALL (row) {
    MERGE (n:Languoid {key: row.key})
    SET n += row
    SET n.lat = toFloat(row.lat)
    SET n.lon = toFloat(row.lon)
    SET n.founded = toInteger(row.founded)
    SET n.first_imperial_admin_year = toInteger(row.first_imperial_admin_year)
    SET n.direct_rule_year = toInteger(row.direct_rule_year)
    SET n.sustained_contact_year = toInteger(row.sustained_contact_year)
    SET n.autonomy_until = toInteger(row.autonomy_until)
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/nodes_Doculect.csv' AS row
CALL (row) {
    MERGE (n:Doculect {key: row.key})
    SET n += row
    SET n.lat = toFloat(row.lat)
    SET n.lon = toFloat(row.lon)
    SET n.founded = toInteger(row.founded)
    SET n.first_imperial_admin_year = toInteger(row.first_imperial_admin_year)
    SET n.direct_rule_year = toInteger(row.direct_rule_year)
    SET n.sustained_contact_year = toInteger(row.sustained_contact_year)
    SET n.autonomy_until = toInteger(row.autonomy_until)
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/nodes_Concept.csv' AS row
CALL (row) {
    MERGE (n:Concept {key: row.key})
    SET n += row
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/nodes_Form.csv' AS row
CALL (row) {
    MERGE (n:Form {key: row.key})
    SET n += row
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/nodes_SourceForm.csv' AS row
CALL (row) {
    MERGE (n:SourceForm {key: row.key})
    SET n += row
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/nodes_XenologCluster.csv' AS row
CALL (row) {
    MERGE (n:XenologCluster {key: row.key})
    SET n += row
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/nodes_Region.csv' AS row
CALL (row) {
    MERGE (n:Region {key: row.key})
    SET n += row
    SET n.lat = toFloat(row.lat)
    SET n.lon = toFloat(row.lon)
    SET n.founded = toInteger(row.founded)
    SET n.first_imperial_admin_year = toInteger(row.first_imperial_admin_year)
    SET n.direct_rule_year = toInteger(row.direct_rule_year)
    SET n.sustained_contact_year = toInteger(row.sustained_contact_year)
    SET n.autonomy_until = toInteger(row.autonomy_until)
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/nodes_Audiencia.csv' AS row
CALL (row) {
    MERGE (n:Audiencia {key: row.key})
    SET n += row
    SET n.lat = toFloat(row.lat)
    SET n.lon = toFloat(row.lon)
    SET n.founded = toInteger(row.founded)
    SET n.first_imperial_admin_year = toInteger(row.first_imperial_admin_year)
    SET n.direct_rule_year = toInteger(row.direct_rule_year)
    SET n.sustained_contact_year = toInteger(row.sustained_contact_year)
    SET n.autonomy_until = toInteger(row.autonomy_until)
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/nodes_LegacyCorridor.csv' AS row
CALL (row) {
    MERGE (n:LegacyCorridor {key: row.key})
    SET n += row
} IN TRANSACTIONS OF 5000 ROWS;

// ---------- 3. relationships ----------
// Form -> Doculect and Form -> Concept come from columns of nodes_Form.csv
LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/nodes_Form.csv' AS row
CALL (row) {
    MATCH (f:Form {key: row.key}), (d:Doculect {key: row.doculect})
    MERGE (f)-[:OF_DOCULECT]->(d)
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/nodes_Form.csv' AS row
WITH row WHERE row.concept IS NOT NULL
CALL (row) {
    MATCH (f:Form {key: row.key}), (c:Concept {key: row.concept})
    MERGE (f)-[:EXPRESSES]->(c)
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/rel_CHILD_OF.csv' AS row
CALL (row) {
    MATCH (a:Languoid {key: row.from}), (b:Languoid {key: row.to})
    MERGE (a)-[r:CHILD_OF]->(b)
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/rel_IN_LANGUOID_Doculect.csv' AS row
CALL (row) {
    MATCH (a:Doculect {key: row.from}), (b:Languoid {key: row.to})
    MERGE (a)-[r:IN_LANGUOID]->(b)
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/rel_IN_LANGUOID_SourceForm.csv' AS row
CALL (row) {
    MATCH (a:SourceForm {key: row.from}), (b:Languoid {key: row.to})
    MERGE (a)-[r:IN_LANGUOID]->(b)
} IN TRANSACTIONS OF 5000 ROWS;

// one borrowing record = one relationship (CREATE, not MERGE: a form may list the same source twice with different relations)
LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/rel_BORROWED_FROM.csv' AS row
CALL (row) {
    MATCH (a:Form {key: row.from}), (b:SourceForm {key: row.to})
    CREATE (a)-[r:BORROWED_FROM]->(b)
    SET r.relation = row.relation, r.certain = row.certain,
        r.source_meaning = row.source_meaning, r.dataset = row.dataset
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/rel_SAME_AS.csv' AS row
CALL (row) {
    MATCH (a:SourceForm {key: row.from}), (b:Form {key: row.to})
    MERGE (a)-[r:SAME_AS]->(b)
    SET r.basis = row.basis
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/rel_IN_CLUSTER.csv' AS row
CALL (row) {
    MATCH (a:Form {key: row.from}), (b:XenologCluster {key: row.to})
    MERGE (a)-[r:IN_CLUSTER]->(b)
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/rel_IN_REGION.csv' AS row
CALL (row) {
    MATCH (a:Doculect {key: row.from}), (b:Region {key: row.to})
    MERGE (a)-[r:IN_REGION]->(b)
    SET r.role = row.role
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/rel_GOVERNED_BY.csv' AS row
CALL (row) {
    MATCH (a:Doculect {key: row.from}), (b:Audiencia {key: row.to})
    MERGE (a)-[r:GOVERNED_BY]->(b)
    SET r.from_year = row.from_year
} IN TRANSACTIONS OF 5000 ROWS;

LOAD CSV WITH HEADERS FROM 'https://raw.githubusercontent.com/miosync-masa/Beyond_the_Family_Tree/main/graph/import/rel_IN_LEGACY_CORRIDOR.csv' AS row
CALL (row) {
    MATCH (a:Doculect {key: row.from}), (b:LegacyCorridor {key: row.to})
    MERGE (a)-[r:IN_LEGACY_CORRIDOR]->(b)
} IN TRANSACTIONS OF 5000 ROWS;

// ---------- 4. check counts (compare with graph/import/counts.txt) ----------
MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label;
MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS n ORDER BY type;
