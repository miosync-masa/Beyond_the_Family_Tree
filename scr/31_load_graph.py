#!/usr/bin/env python3
"""
SEED v2 — Load the corridor graph into Neo4j
============================================

Runs graph/load.cypher against a Neo4j database (AuraDB Free is enough) and
checks the resulting node / relationship counts against graph/import/counts.txt.

Why a script and not a paste into a shell
  load.cypher uses `CALL (row) { ... } IN TRANSACTIONS`, which Neo4j only
  accepts in an implicit (auto-commit) transaction. Tools that wrap every
  statement in an explicit transaction reject it. This script sends each
  statement with session.run(), which is auto-commit.

Where the data comes from
  load.cypher reads the CSV files over HTTPS from the public repository
  (graph/import/ on the main branch), so the database server needs internet
  access; the machine running this script only needs to reach the database.
  The CSV files are produced by scr/30_build_graph.py.

Connection (environment variables; nothing is read from the command line)
  NEO4J_URI        required   e.g. neo4j+s://xxxxxxxx.databases.neo4j.io
  NEO4J_PASSWORD   required
  NEO4J_USERNAME   optional   default: neo4j
  NEO4J_DATABASE   optional   default: the user's home database

  The credentials file that Aura offers for download at instance creation
  already has this KEY=VALUE form; export its NEO4J_ lines with:

      export $(grep '^NEO4J_' Neo4j-xxxxxxxx-Created-YYYY-MM-DD.txt | xargs)

  Keep that file out of version control (.gitignore has Neo4j-*.txt).

Usage
  pip install neo4j
  python3 scr/31_load_graph.py            # load into an EMPTY database
  python3 scr/31_load_graph.py --reset    # delete everything first, then load
  python3 scr/31_load_graph.py --check    # only compare counts, write nothing

  Without --reset the script refuses to load into a database that already
  holds data: BORROWED_FROM relationships are CREATEd (one per borrowing
  record), so loading twice would duplicate them.

Exit status
  0  loaded (or checked) and all counts match counts.txt
  1  counts differ, or the database was not empty and --reset was not given
  2  configuration problem (missing variable, missing file, driver not installed)
"""

import argparse
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOAD_CYPHER = ROOT / "graph" / "load.cypher"
COUNTS_TXT = ROOT / "graph" / "import" / "counts.txt"


def fail(message, code=2):
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(code)


def read_statements(path):
    """Split a .cypher file into statements: drop // comment lines, split on ';' at end of line."""
    lines = [l for l in path.read_text(encoding="utf-8").splitlines()
             if not l.lstrip().startswith("//")]
    return [s.strip() for s in re.split(r";[ \t]*\n", "\n".join(lines) + "\n") if s.strip()]


def read_expected_counts(path):
    """counts.txt lines look like 'node:Form<TAB>81384' or 'rel:EXPRESSES (from nodes_Form)<TAB>81384'."""
    nodes, rels = {}, {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        name, _, number = line.rpartition("\t")
        kind, _, label = name.partition(":")
        label = label.split(" (")[0].strip()
        (nodes if kind == "node" else rels)[label] = int(number)
    return nodes, rels


def actual_counts(session):
    nodes = {r["label"]: r["n"] for r in session.run(
        "MATCH (n) UNWIND labels(n) AS label RETURN label, count(*) AS n")}
    rels = {r["type"]: r["n"] for r in session.run(
        "MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS n")}
    return nodes, rels


def compare(expected, actual, kind):
    ok = True
    for name in sorted(set(expected) | set(actual)):
        want, got = expected.get(name, 0), actual.get(name, 0)
        mark = "ok" if want == got else "MISMATCH"
        ok = ok and want == got
        print(f"  {kind:<4} {name:<20} expected {want:>7}  found {got:>7}  {mark}")
    return ok


def main():
    parser = argparse.ArgumentParser(description="Load the SEED v2 corridor graph into Neo4j.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--reset", action="store_true",
                       help="delete ALL nodes and relationships in the target database before loading")
    group.add_argument("--check", action="store_true",
                       help="only compare the database with counts.txt; write nothing")
    args = parser.parse_args()

    try:
        from neo4j import GraphDatabase
    except ImportError:
        fail("the Neo4j Python driver is not installed. Run: pip install neo4j")

    uri = os.environ.get("NEO4J_URI")
    password = os.environ.get("NEO4J_PASSWORD")
    username = os.environ.get("NEO4J_USERNAME", "neo4j")
    database = os.environ.get("NEO4J_DATABASE") or None
    missing = [k for k, v in (("NEO4J_URI", uri), ("NEO4J_PASSWORD", password)) if not v]
    if missing:
        fail("environment variable(s) not set: " + ", ".join(missing) + ". See the docstring of this script.")
    for path in (LOAD_CYPHER, COUNTS_TXT):
        if not path.exists():
            fail(f"{path.relative_to(ROOT)} not found. Run scr/30_build_graph.py first.")

    statements = read_statements(LOAD_CYPHER)
    expected_nodes, expected_rels = read_expected_counts(COUNTS_TXT)

    print("=== SEED v2: load corridor graph ===")
    print(f"target: {uri}  database: {database or '(home database)'}  user: {username}")

    with GraphDatabase.driver(uri, auth=(username, password)) as driver:
        driver.verify_connectivity()
        with driver.session(database=database) as session:
            if not args.check:
                existing = session.run("MATCH (n) RETURN count(n) AS n").single()["n"]
                if existing and not args.reset:
                    fail(f"the database already holds {existing} nodes. Loading again would duplicate "
                         "BORROWED_FROM relationships. Use --reset to delete everything first, "
                         "or --check to only compare counts.", code=1)
                if existing:
                    print(f"[RESET] deleting {existing} nodes and their relationships ...")
                    session.run("MATCH (n) CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS").consume()

                for i, statement in enumerate(statements, 1):
                    started = time.time()
                    counters = session.run(statement).consume().counters
                    head = " ".join(statement.split())
                    target = re.search(r"import/([\w.]+)", head)
                    what = target.group(1) if target else head[:60]
                    print(f"[{i:>2}/{len(statements)}] {time.time() - started:5.1f}s  "
                          f"+{counters.nodes_created:>6} nodes  +{counters.relationships_created:>6} rels  {what}")

            print("\n=== check against graph/import/counts.txt ===")
            found_nodes, found_rels = actual_counts(session)
            ok = compare(expected_nodes, found_nodes, "node")
            ok = compare(expected_rels, found_rels, "rel") and ok

    if not ok:
        fail("counts differ from counts.txt.", code=1)
    print("\nAll counts match.")


if __name__ == "__main__":
    main()
