"""Claim checks against store/rxtwin.rl. Each claim is one read-only Cypher query run through the relate CLI, so
the proof is the printed command and its output. Usage: python -m ingest.claims [store path]
A label version is in force on day D when m.from <= D < m.to."""
import json
import os
import subprocess
import sys

from . import paths

NC, RM = "059140764", "093132819"
HELENE, TORNADO, TODAY = "2024-09-26", "2023-07-19", "9999-12-30"


def exposure(duns, day):
    return f"""MATCH (l:Labeler)-[:LABELS]->(p:Product)-[m:MADE_AT]->(s:Site {{duns:'{duns}'}})
WHERE m.from <= date('{day}') < m.to
RETURN '{day}' AS day, count(DISTINCT p) AS products, count(DISTINCT l) AS labelers,
 collect(DISTINCT l.name) AS labeler_names, count(DISTINCT m.setid) AS labels"""


def letter(source_id, duns, day):
    return f"""MATCH (:Source {{id:'{source_id}'}})-[:ABOUT]->(p:Product)
OPTIONAL MATCH (p)-[m:MADE_AT]->(s:Site) WHERE m.from <= date('{day}') < m.to
WITH p, collect(DISTINCT s.duns) AS duns,
 any(i IN range(0, size(coalesce(p.label_from, [])) - 1)
     WHERE p.label_from[i] <= date('{day}') < p.label_to[i]) AS on_record
RETURN '{day}' AS day, count(p) AS letter_products_in_store,
 sum(CASE WHEN on_record THEN 1 ELSE 0 END) AS with_label_on_record,
 sum(CASE WHEN '{duns}' IN duns THEN 1 ELSE 0 END) AS name_the_plant,
 sum(CASE WHEN on_record AND size(duns) = 0 THEN 1 ELSE 0 END) AS name_no_factory,
 collect(CASE WHEN on_record AND NOT '{duns}' IN duns THEN p.id + ' ' + toString(duns) END) AS others"""


CLAIMS = [
    ("fenwal_acda_north_cove", f"""MATCH (l:Labeler)-[:LABELS]->(p:Product {{id:'0942-0641'}})-[m:MADE_AT]->(s:Site)
WHERE m.from <= date('{HELENE}') < m.to OR m.to = date('9999-12-31')
RETURN l.name AS labeler, m.setid AS setid, m.version AS version, toString(m.from) AS from, toString(m.to) AS to,
 s.duns AS duns, m.from <= date('{HELENE}') < m.to AS in_force_on_helene ORDER BY setid, version"""),
    ("fenwal_acda_label_record", """MATCH (p:Product {id:'0942-0641'})
RETURN p.label_setid AS setid, p.label_version AS version, [d IN p.label_from | toString(d)] AS from,
 [d IN p.label_to | toString(d)] AS to"""),
    ("north_cove_on_helene", exposure(NC, HELENE)),
    ("north_cove_today", exposure(NC, TODAY)),
    ("rocky_mount_on_tornado", exposure(RM, TORNADO)),
    ("rocky_mount_today", exposure(RM, TODAY)),
    ("injectable_labels_naming_no_factory", """MATCH (p:Product)-[:IS]->(:Drug {form_class:'INJ'})
UNWIND range(0, size(coalesce(p.label_setid, [])) - 1) AS i
WITH p, p.label_setid[i] AS sid, p.label_to[i] AS t WHERE t = date('9999-12-31')
OPTIONAL MATCH (p)-[m:MADE_AT {setid: sid}]->() WHERE m.to = date('9999-12-31')
WITH sid, count(m) AS k
WITH sid, sum(k) AS made
RETURN count(*) AS current_injectable_labels, sum(CASE WHEN made = 0 THEN 1 ELSE 0 END) AS name_no_factory,
 round(1000.0 * sum(CASE WHEN made = 0 THEN 1 ELSE 0 END) / count(*)) / 10 AS pct_no_factory"""),
    ("pfizer_letter_on_tornado", letter("pfizer-rocky-mount-2024-01-17", RM, TORNADO)),
    ("pfizer_letter_today", letter("pfizer-rocky-mount-2024-01-17", RM, TODAY)),
    ("baxter_letter_on_helene", letter("baxter-allocation-2024-10-01", NC, HELENE)),
]


def run(store=None):
    store = store or os.path.join(paths.ROOT, "store/rxtwin.rl")
    results = {}
    for name, q in CLAIMS:
        q1 = " ".join(q.split())
        r = subprocess.run(["relate", "--database", store, "--read-only", "--mode", "jsonl", "--max-rows", "0", q1],
                           capture_output=True, text=True)
        rows = [json.loads(x) for x in r.stdout.splitlines() if x.strip()]
        results[name] = rows if r.returncode == 0 else {"error": r.stdout + r.stderr}
        print("##", name)
        for row in rows:
            print(json.dumps(row, ensure_ascii=False))
        if r.returncode:
            print("ERROR", r.stdout, r.stderr)
    json.dump({"queries": dict(CLAIMS), "results": results},
              open(os.path.join(paths.CSV, "claims.json"), "w"), indent=1, ensure_ascii=False)
    return results


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else None)
