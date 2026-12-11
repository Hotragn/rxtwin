"""List-price spend of the Cerebras runs, from eval/spend_calls.csv, for checking published costs.

    .venv/bin/python -m research.spend [RUN_ID]

Counts fresh calls only (a call answered from the response cache is never sent and costs nothing) at
Cerebras's list prices (docs/sources.md: qwen-3.8-27b $0.99 in and $1.49 out per million tokens;
gpt-oss-120b $0.35 and $0.75). With RUN_ID it prints one line: calls, then cost in dollars to two places.
Owner: research.
"""
import csv
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRICE = {"cerebras/qwen-3.8-27b": (0.99, 1.49), "cerebras/gpt-oss-120b": (0.35, 0.75)}


def spend() -> dict:
    out = defaultdict(lambda: {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0})
    with open(os.path.join(ROOT, "eval", "spend_calls.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["model"] not in PRICE or r["cache_hit"] == "1":
                continue
            pin, pout = PRICE[r["model"]]
            i, o = int(r["prompt_tokens"]), int(r["completion_tokens"])
            x = out[r["run_id"]]
            x["calls"] += 1
            x["input_tokens"] += i
            x["output_tokens"] += o
            x["cost_usd"] += (i * pin + o * pout) / 1e6
    return dict(out)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    s = spend()
    if argv:
        x = s[argv[0]]
        print(f"{x['calls']:,} ${x['cost_usd']:.2f}")
    else:
        print(json.dumps(s, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
