#!/usr/bin/env python3
"""
SEED v2 — Build the corridor graph (Neo4j import files)
=======================================================

Three layers on one graph:
  TREE      Glottolog classification            (:Languoid)-[:CHILD_OF]->(:Languoid)
  CORRIDOR  frozen corridor criteria (YAML)     (:Doculect)-[:IN_REGION]->(:Region)
                                                (:Doculect)-[:GOVERNED_BY]->(:Audiencia)
            legacy manual corridors (JLC-1511)  (:Doculect)-[:IN_LEGACY_CORRIDOR]->(:LegacyCorridor)
  JOURNEY   borrowing records                   (:Form)-[:BORROWED_FROM]->(:SourceForm)
                                                (:SourceForm)-[:SAME_AS]->(:Form)   (stitched)
                                                (:Form)-[:IN_CLUSTER]->(:XenologCluster)

What WOLD records (and what it does not)
  Per borrowed form: one or more IMMEDIATE donor candidates and zero or more
  EARLIER sources. Earlier sources are not ordered and are not tied to a
  particular immediate donor. Longer journeys are therefore not read off the
  data; they are reconstructed by STITCHING: a SourceForm is linked SAME_AS to
  a Form of a recorded doculect when both share the Glottocode and the
  lower-cased written word. Stitched links are hypotheses, flagged as such.

Activity layer (DRAFT, not frozen; exploratory only)
  WOLD semantic fields mapped to the paper's activities:
    eat  = Food and drink      wear = Clothing and grooming
    pray = Religion and belief love = Kinship; Emotions and values
    dwell = The house
  Concepts are unified across WOLD / SEABOR / SABOR by Concepticon ID.

Usage
  python3 30_build_graph.py WOLD_CLDF SEABOR_CLDF SABOR_CLDF GLOTTOLOG_CLDF CRITERIA_DIR OUT_DIR
Output: CSV files for LOAD CSV, one per node label and relationship type.
"""

import csv, os, sys, unicodedata
from collections import defaultdict, Counter
import yaml

WOLD, SEABOR, SABOR, GLOT, CRIT, OUT = sys.argv[1:7]
os.makedirs(OUT, exist_ok=True)
rd = lambda d, f: csv.DictReader(open(os.path.join(d, f), encoding='utf-8'))

def norm(w):
    return unicodedata.normalize('NFC', (w or '').strip().lower())

ACTIVITY = {'Food and drink': 'eat', 'Clothing and grooming': 'wear',
            'Religion and belief': 'pray', 'Kinship': 'love',
            'Emotions and values': 'love', 'The house': 'dwell'}

LEGACY = {  # JLC-1511 manual corridors (NOT externally defined; kept for comparison)
    'Indian Ocean': ['Swahili', 'Malagasy', 'Indonesian', 'SeychellesCreole'],
    'Saharan Trade': ['Hausa', 'Kanuri', 'TarifiytBerber', 'Swahili'],
    'Islamic Law Sphere': ['Swahili', 'Hausa', 'Kanuri', 'TarifiytBerber', 'Indonesian', 'Bezhta', 'Archi', 'Malagasy'],
    'Mesoamerican Colonial': ['Yaqui', 'Otomi', 'ZinacantanTzotzil', 'Qeqchi', 'ImbaburaQuechua'],
    'Sinosphere': ['Japanese', 'Vietnamese', 'WhiteHmong', 'MandarinChinese', 'Thai'],
    'European Core': ['English', 'Dutch', 'Romanian', 'LowerSorbian', 'SeliceRomani'],
    'Caucasus Local': ['Bezhta', 'Archi'],
    'Port City Chain (SE Asia)': ['Indonesian', 'CeqWong', 'Thai', 'Vietnamese'],
}

nodes = defaultdict(dict)          # label -> key -> props
rels = defaultdict(list)           # type -> rows

def node(label, key, **props):
    d = nodes[label].setdefault(key, {})
    for k, v in props.items():
        if v not in (None, '') and k not in d:
            d[k] = v
    return key

# ---------------- concepts ----------------
concept_of = {}   # (dataset, param_id) -> concept key
for ds, path in (('wold', WOLD), ('seabor', SEABOR), ('sabor', SABOR)):
    for r in rd(path, 'parameters.csv'):
        key = f"cid:{r['Concepticon_ID']}" if r.get('Concepticon_ID') else f"{ds}:{r['ID']}"
        field = r.get('Semantic_field', '')
        node('Concept', key, gloss=r.get('Concepticon_Gloss') or r['Name'],
             wold_field=field, activity=ACTIVITY.get(field, ''))
        concept_of[(ds, r['ID'])] = key

# ---------------- doculects ----------------
need_glotto = set()
def add_doculects(ds, path):
    for r in rd(path, 'languages.csv'):
        key = f"{ds}:{r['ID']}"
        node('Doculect', key, dataset=ds, name=r['Name'], local_id=r['ID'],
             glottocode=r.get('Glottocode', ''), family=r.get('Family', ''),
             lat=r.get('Latitude', ''), lon=r.get('Longitude', ''))
        if r.get('Glottocode'):
            rels['IN_LANGUOID'].append({'from_label': 'Doculect', 'from': key, 'to': r['Glottocode']})
            need_glotto.add(r['Glottocode'])
for ds, path in (('wold', WOLD), ('seabor', SEABOR), ('sabor', SABOR)):
    add_doculects(ds, path)

# ---------------- forms ----------------
form_index = defaultdict(list)   # (glottocode, norm word) -> form keys (for stitching)
doc_glotto = {k: v.get('glottocode', '') for k, v in nodes['Doculect'].items()}
def add_forms(ds, path, keep=None):
    for r in rd(path, 'forms.csv'):
        if keep is not None and r['ID'] not in keep:
            continue
        key = f"{ds}:{r['ID']}"
        doc = f"{ds}:{r['Language_ID']}"
        node('Form', key, dataset=ds, value=r.get('Value') or r.get('Form'),
             doculect=doc, concept=concept_of.get((ds, r['Parameter_ID']), ''),
             borrowed=r.get('Borrowed', ''), age=r.get('Age', ''))
        g = doc_glotto.get(doc, '')
        for w in {norm(r.get('Value')), norm(r.get('Form'))} - {''}:
            form_index[(g, w)].append(key)

add_forms('wold', WOLD)
add_forms('sabor', SABOR)
seabor_borrow = list(rd(SEABOR, 'borrowings.csv'))
add_forms('seabor', SEABOR, keep={r['Target_Form_ID'] for r in seabor_borrow})

# ---------------- borrowing edges ----------------
name2glotto = {}
wold_borrow = list(rd(WOLD, 'borrowings.csv'))
for r in wold_borrow:
    if r['Source_languoid_glottocode']:
        name2glotto.setdefault(r['Source_languoid'], r['Source_languoid_glottocode'])

def source_node(lang_name, glotto, word, meaning=''):
    key = f"src:{glotto or lang_name}:{norm(word)}"
    node('SourceForm', key, languoid_name=lang_name, glottocode=glotto, word=word)
    if glotto:
        need_glotto.add(glotto)
    return key

for r in wold_borrow:
    if not r['Source_word'].strip():
        continue
    s = source_node(r['Source_languoid'], r['Source_languoid_glottocode'], r['Source_word'])
    rels['BORROWED_FROM'].append({'from': f"wold:{r['Target_Form_ID']}", 'to': s,
        'relation': r['Source_relation'], 'certain': r['Source_certain'],
        'source_meaning': r['Source_meaning'], 'dataset': 'wold'})

for r in rd(SABOR, 'forms.csv'):
    if r.get('Borrowed') != 'True' or not r.get('Donor_Value', '').strip():
        continue
    lang = r['Donor_Language'].strip()
    s = source_node(lang, name2glotto.get(lang, ''), r['Donor_Value'])
    rels['BORROWED_FROM'].append({'from': f"sabor:{r['ID']}", 'to': s,
        'relation': 'immediate', 'certain': '', 'source_meaning': r.get('Donor_Meaning', ''),
        'dataset': 'sabor'})

# stitching: SourceForm SAME_AS Form (same glottocode, same lower-cased word)
for key, p in nodes['SourceForm'].items():
    g = p.get('glottocode', '')
    if not g:
        continue
    for f in form_index.get((g, norm(p['word'])), []):
        rels['SAME_AS'].append({'from': key, 'to': f, 'basis': 'glottocode+word'})
    rels['IN_LANGUOID'].append({'from_label': 'SourceForm', 'from': key, 'to': g})

# ---------------- SEABOR clusters ----------------
for r in seabor_borrow:
    c = r['Xenolog_Cluster_ID']
    node('XenologCluster', c, layer=c.split('-')[0])
    rels['IN_CLUSTER'].append({'from': f"seabor:{r['Target_Form_ID']}", 'to': c})

# ---------------- Glottolog tree ----------------
glang = {r['ID']: r for r in rd(GLOT, 'languages.csv')}
gpath = {r['Language_ID']: [x for x in r['Value'].split('/') if x]
         for r in rd(GLOT, 'values.csv') if r['Parameter_ID'] == 'classification'}
todo = set(need_glotto)
for g in list(todo):
    todo.update(gpath.get(g, []))
for g in todo:
    m = glang.get(g, {})
    node('Languoid', g, name=m.get('Name', ''), level=m.get('Level', ''),
         lat=m.get('Latitude', ''), lon=m.get('Longitude', ''), is_isolate=m.get('Is_Isolate', ''))
    path = gpath.get(g, [])
    if path:
        rels['CHILD_OF'].append({'from': g, 'to': path[-1]})

# ---------------- corridor layer (frozen YAML) ----------------
sc = yaml.safe_load(open(os.path.join(CRIT, 'corridor_criteria_south_china.yaml')))
for rid, p in sc['regions'].items():
    node('Region', rid, corridor='south_china_imperial_frontier',
         first_imperial_admin_year=p.get('first_imperial_admin_year'),
         direct_rule_year=p.get('direct_rule_year'), tusi_rule=p.get('tusi_rule'),
         confidence=p.get('confidence'), criteria_tag='corridor-criteria-v1')
for lid, (rid, role) in sc['languages'].items():
    rels['IN_REGION'].append({'from': f"seabor:{lid}", 'to': rid, 'role': role})

am = yaml.safe_load(open(os.path.join(CRIT, 'corridor_criteria_americas.yaml')))
for a in am['audiencias']:
    node('Audiencia', a['id'], seat=a['seat'], founded=a['founded'],
         lat=a['coords'][0], lon=a['coords'][1], criteria_tag='corridor-criteria-v1')
for l in am['languages']:
    for ds in ('wold', 'sabor'):
        dk = f"{ds}:{l['id']}"
        if dk not in nodes['Doculect']:
            continue
        nodes['Doculect'][dk].update({k: v for k, v in {
            'colonial_power': l.get('colonial_power'),
            'sustained_contact_year': l.get('sustained_contact_year'),
            'autonomy_until': l.get('autonomy_until'),
            'history_confidence': l.get('confidence')}.items() if v is not None})
        if l.get('governing_audiencia'):
            rels['GOVERNED_BY'].append({'from': dk, 'to': l['governing_audiencia'],
                                        'from_year': l.get('sustained_contact_year')})

for cname, members in LEGACY.items():
    node('LegacyCorridor', cname, definition='manual, JLC-1511; not externally defined')
    for m in members:
        if f"wold:{m}" in nodes['Doculect']:
            rels['IN_LEGACY_CORRIDOR'].append({'from': f"wold:{m}", 'to': cname})
        else:
            print(f"warning: legacy corridor member not found in WOLD: {m}")

# ---------------- write ----------------
def write(name, rows, fields):
    with open(os.path.join(OUT, name), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        for r in rows:
            w.writerow({k: ('' if r.get(k) is None else r.get(k)) for k in fields})

for label, d in nodes.items():
    fields = ['key'] + sorted({k for p in d.values() for k in p})
    write(f"nodes_{label}.csv", [{'key': k, **p} for k, p in d.items()], fields)

# split IN_LANGUOID by source label for simple LOAD CSV
for lab in ('Doculect', 'SourceForm'):
    write(f"rel_IN_LANGUOID_{lab}.csv",
          [r for r in rels['IN_LANGUOID'] if r['from_label'] == lab], ['from', 'to'])
for t, rows in rels.items():
    if t == 'IN_LANGUOID':
        continue
    fields = ['from', 'to'] + sorted({k for r in rows for k in r} - {'from', 'to'})
    write(f"rel_{t}.csv", rows, fields)
# form -> doculect / concept edges come from nodes_Form.csv columns

counts = {f"node:{l}": len(d) for l, d in nodes.items()}
counts.update({f"rel:{t}": len(r) for t, r in rels.items()})
counts['rel:OF_DOCULECT (from nodes_Form)'] = len(nodes['Form'])
counts['rel:EXPRESSES (from nodes_Form)'] = sum(1 for p in nodes['Form'].values() if p.get('concept'))
with open(os.path.join(OUT, 'counts.txt'), 'w') as f:
    for k, v in sorted(counts.items()):
        f.write(f"{k}\t{v}\n")
print('\n'.join(f"{k:45} {v}" for k, v in sorted(counts.items())))
print('TOTAL nodes', sum(len(d) for d in nodes.values()),
      ' TOTAL rels', sum(len(r) for r in rels.values()) + counts['rel:OF_DOCULECT (from nodes_Form)']
      + counts['rel:EXPRESSES (from nodes_Form)'])
