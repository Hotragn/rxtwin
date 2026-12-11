// Relate WASM 1.6.0 features RxTwin relies on, checked the same way in Node and in headless Chrome.
// runFeatures(relate, parseEnvelope) takes an initialised relate-wasm module and returns plain facts.
export function runFeatures(relate, parseEnvelope) {
  const db = new relate.RelateDb();
  const ex = (q, o) => parseEnvelope(db.execute(q, null, o ?? null));
  const count = (label) => ex(`MATCH (x:${label}) RETURN count(x) AS n`).rows[0].n;
  const out = {};

  const ro = ex("CREATE (:X)", { readOnly: true });
  out.read_only = { error: ro.error, written: count("X") };

  ex("UNWIND range(1, 300) AS i CREATE (:N {i: i})");
  db.setStatementTimeout(200);
  const t0 = performance.now();
  const slow = ex("MATCH (a:N), (b:N), (c:N) WHERE a.i * b.i * c.i = -1 RETURN count(*) AS n");
  out.timeout = { error: slow.error, ms: Math.round(performance.now() - t0) };
  db.setStatementTimeout(0);
  out.timeout.after = ex("RETURN 1 AS one").rows;

  db.begin();
  ex("CREATE (:T)");
  const inside = count("T");
  db.rollback();
  const afterRollback = count("T");
  db.begin();
  ex("CREATE (:T)");
  db.commit();
  out.transactions = { inside, after_rollback: afterRollback, after_commit: count("T") };

  out.classify = {};
  for (const q of ["MATCH (n) RETURN n", "CREATE (:Q)", "MERGE (q:Q) RETURN q", "CREATE INDEX FOR (n:N) ON (n.i)",
                   "MATCH (n) FOREACH (x IN [1] | SET n.hack = 1) RETURN 1"]) {
    const c = parseEnvelope(db.classify(q, null));
    out.classify[q] = c.queryType;
  }
  out.classify_ran_nothing = count("Q");
  out.components = ex("CALL dbms.components() YIELD name, versions RETURN name, versions").rows;
  db.free?.();
  return out;
}
