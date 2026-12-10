"""Answer keys in Cypher over the Relate store, written apart from rxtwin/templates.json and from
eval/truth.py. The generator keeps a question only when this and truth.py agree."""
from __future__ import annotations

import relate

IN_FORCE = "m.from <= date($d) AND m.to > date($d)"


class CypherKeys:
    def __init__(self, store: str):
        self.conn = relate.connect(store, read_only=True)

    def q(self, stmt, **params):
        return [dict(r) for r in self.conn.execute(stmt, params).fetchall()]

    def factories(self, p, d):
        r = self.q(f"MATCH (:Product {{id: $p}})-[m:MADE_AT]->(s:Site) WHERE {IN_FORCE} RETURN collect(DISTINCT s.id) AS f", p=p, d=d)
        return frozenset(r[0]["f"]) if r else frozenset()

    def verdict(self, a, b, d):
        r = self.q("""
            MATCH (a:Product {id: $a}), (b:Product {id: $b})
            OPTIONAL MATCH (a)-[ma:MADE_AT]->(sa:Site) WHERE ma.from <= date($d) AND ma.to > date($d)
            WITH a, b, collect(DISTINCT sa) AS fa
            OPTIONAL MATCH (b)-[mb:MADE_AT]->(sb:Site) WHERE mb.from <= date($d) AND mb.to > date($d)
            WITH fa, collect(DISTINCT sb) AS fb
            OPTIONAL MATCH (x:Site)-[:REGISTERED_BY]->(r:Registrant)<-[:REGISTERED_BY]-(y:Site)
              WHERE x IN fa AND y IN fb
            WITH fa, fb, count(r) AS shared_regs
            RETURN CASE
              WHEN size(fa) = 0 OR size(fb) = 0 THEN 'UNKNOWN'
              WHEN size([s IN fa WHERE s IN fb]) > 0 THEN 'SAME_PLANT'
              WHEN shared_regs > 0 THEN 'SAME_REGISTRANT'
              ELSE 'NO_SHARED_SOURCE' END AS verdict""", a=a, b=b, d=d)
        return r[0]["verdict"] if r else None

    def exposure(self, site_id, d):
        r = self.q(f"MATCH (p:Product)-[m:MADE_AT]->(:Site {{id: $s}}) WHERE {IN_FORCE} RETURN collect(DISTINCT p.id) AS ps", s=site_id, d=d)
        return set(r[0]["ps"]) if r else set()

    def nearest(self, p, d, event=None):
        own = self.factories(p, d)
        if not own:
            return "UNKNOWN", None, set()
        rows = self.q("""
            MATCH (p:Product {id: $p})-[m0:MADE_AT]->(s0:Site) WHERE m0.from <= date($d) AND m0.to > date($d)
            WITH p, collect(DISTINCT s0) AS own
            OPTIONAL MATCH (:Event {id: $ev})-[:HIT]->(h:Site)
            WITH p, own, collect(DISTINCT h) AS hits
            WITH p, own + hits AS avoid
            UNWIND avoid AS av
            OPTIONAL MATCH (av)-[:REGISTERED_BY]->(ar:Registrant)
            WITH p, collect(DISTINCT av) AS avoid, collect(DISTINCT ar) AS aregs
            MATCH (p)-[:IS]->(dp:Drug)
            CALL (p, dp) {
              MATCH (dp)<-[:IS]-(q:Product) WHERE q <> p RETURN q, 0 AS hop
              UNION
              MATCH (dp)-[:SUBSTITUTE]-(d2:Drug)<-[:IS]-(q:Product) WHERE q <> p AND d2 <> dp RETURN q, 1 AS hop
            }
            MATCH (q)-[mq:MADE_AT]->(sq:Site) WHERE mq.from <= date($d) AND mq.to > date($d)
            OPTIONAL MATCH (sq)-[:REGISTERED_BY]->(rq:Registrant)
            WITH q, hop, avoid, aregs, collect(DISTINCT sq) AS fq, collect(DISTINCT rq) AS rqs
            WHERE none(s IN fq WHERE s IN avoid) AND none(r IN rqs WHERE r IN aregs)
            RETURN q.id AS q, min(hop) AS hop""", p=p, d=d, ev=event or "")
        if not rows:
            return "NONE_FOUND", None, set()
        best = min(r["hop"] for r in rows)
        return "FOUND", best, {r["q"] for r in rows if r["hop"] == best}

    def label_spans(self, p):
        rows = self.q("""MATCH (:Product {id: $p})-[m:MADE_AT]->(s:Site)
                         RETURN toString(m.from) AS f, toString(m.to) AS t, m.setid AS setid, m.version AS v, collect(DISTINCT s.id) AS sites""", p=p)
        return sorted((r["f"], r["t"], r["setid"], r["v"], frozenset(r["sites"])) for r in rows)

    def labeler_count(self, drug):
        return self.q("MATCH (l:Labeler)-[:LABELS]->(:Product)-[:IS]->(:Drug {id: $d}) RETURN count(DISTINCT l) AS n", d=drug)[0]["n"]

    def product_count_no_factory(self, d):
        return self.q(f"""MATCH (p:Product) WHERE NOT EXISTS {{ MATCH (p)-[m:MADE_AT]->(:Site) WHERE {IN_FORCE} }}
                          RETURN count(p) AS n""", d=d)[0]["n"]

    def site_product_counts(self, d):
        rows = self.q(f"MATCH (p:Product)-[m:MADE_AT]->(s:Site) WHERE {IN_FORCE} RETURN s.id AS s, count(DISTINCT p) AS n", d=d)
        return {r["s"]: r["n"] for r in rows}

    def close(self):
        self.conn.close()
