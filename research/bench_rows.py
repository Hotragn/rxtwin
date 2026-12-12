"""Render docs/metrics.md section 1 from the recorded measurement in web/data/metrics.json (relate's `make bench`).

Timings change from run to run, so `make numbers` cannot recompute them. What it can check is that the doc prints
exactly what the recorded run measured. This writes each table row and each footprint line the way the doc writes
them, so the registry can compare the two:

    python -m research.bench_rows            # every row, one per line
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ms(x: float) -> str:
    return f"{x:.1f}" if x < 100 else f"{round(x):,}"


def pair(e: dict) -> str:
    return f"{ms(e['p50_ms'])} / {ms(e['p95_ms'])}"


def rows(d: dict) -> list[str]:
    out = []
    for t in d["tools"]:
        name = t["tool"] + (f" ({t['args']['measure']})" if t["tool"] == "store_summary" else "")
        out.append(f"| `{name}` | {t['rows']} | {pair(t['python'])} | {pair(t['cli_process'])} | "
                   f"{pair(t['cli_engine'])} | {pair(t['wasm'])} |")
    return out


def facts(d: dict) -> list[str]:
    f, c, b = d["footprint"], d["cold_start"], d["browser_load"]
    mb = lambda n: f"{n / 1e6:.1f} MB"  # noqa: E731
    return [
        f"store {mb(f['store_bytes'])} ({f['store_bytes']:,} bytes), {f['nodes']:,} nodes and {f['relationships']:,} relationships",
        f"cold Python {round(c['python']['median_ms'])} ms, relate CLI {round(c['cli']['median_ms'])} ms, median of {c['python']['runs']}",
        f"browser init {b['init_ms'] / 1000:.1f} s, first answer {b['first_answer_ms'] / 1000:.1f} s",
        f"graph.json {mb(f['graph_json']['bytes'])} ({mb(f['graph_json']['gzip_bytes'])} gzipped), "
        f"wasm {mb(f['relate_wasm']['bytes'])} ({mb(f['relate_wasm']['gzip_bytes'])} gzipped)",
        f"runs {d['warmup']} warm-up and {d['runs']} timed",
        "machine " + machine(d),
        "measured " + measured(d),
    ]


def machine(d: dict) -> str:
    m = d["machine"]
    t = m["measured_at"]
    return (f"Machine: {m['cpu']}, {m['cores']} cores, {m['ram_mb']:,} MB RAM, {m['os']}, Python {m['python']}, "
            f"{m['relate_cli']}, headless {m['browser']}. Measured {t[:10]} {t[11:16]} (UTC{t[19:22]}{t[22:]})")


def measured(d: dict) -> str:
    import datetime as dt
    x = dt.date.fromisoformat(d["machine"]["measured_at"][:10])
    return f"{x:%B} {x.day}, {x.year}"


def main():
    d = json.load(open(os.path.join(ROOT, "web", "data", "metrics.json"), encoding="utf-8"))["relate"]
    print("\n".join(rows(d) + facts(d)))


if __name__ == "__main__":
    main()
