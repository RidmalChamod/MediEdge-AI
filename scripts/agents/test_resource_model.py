"""Model test for the Resource Agent (Phase 6, #138): does a small model understand the notices of the server operators?

Sends the notices of configs/notices.json to a model in Ollama, each one for several servers, and compares the answer with
the stored meaning. The instructions were changed with the group "examples"; the group "new" was written before that and is the
real test. The servers and their states come from real decisions (make_resource_messages.py).

Usage (Ollama running, results/agents/resource_messages.jsonl made):
  python scripts/agents/test_resource_model.py --model qwen2.5:3b --group new

Output (git-ignored): results/agents/resource_<model>_<group>.csv, one row per question.
"""
import argparse
import json
import random
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge import resource_agent as ra  # noqa: E402

OUT = ROOT / "results" / "agents"


def ask(url: str, model: str, msg: dict, seed: int = 1, timeout: float = 60) -> tuple[str, float]:
    """(answer text, ms)."""
    body = {"model": model, "stream": False, "format": ra.ANSWER_SCHEMA, "options": {"temperature": 0, "seed": seed},
            "messages": [{"role": "system", "content": ra.SYSTEM_PROMPT}, {"role": "user", "content": json.dumps(ra.model_view(msg))}]}
    req = urllib.request.Request(f"{url}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.loads(r.read())
    return out["message"]["content"], (time.perf_counter() - start) * 1000


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="qwen2.5:3b")
    ap.add_argument("--group", choices=("examples", "new"), default="new")
    ap.add_argument("--servers", type=int, default=4, help="how many different servers per text")
    ap.add_argument("--url", default="http://127.0.0.1:11434")
    a = ap.parse_args()
    source = OUT / "resource_messages.jsonl"
    if not source.is_file():
        sys.exit(f"[stop] {source} not found: run make_resource_messages.py first")
    msgs = [json.loads(x)["message"] for x in source.read_text(encoding="utf-8").splitlines()]
    random.Random(2026).shuffle(msgs)
    first = {}                                             # server -> a message that has it
    for m in msgs:
        for s in m["servers"]:
            first.setdefault(s["edge"], m)
    ask(a.url, a.model, ra.with_notices(msgs[0], ra.load_notices("E-01")[:1]))      # loads the model; not measured
    rows = []
    for edge in sorted(first)[:a.servers]:
        for i, n in enumerate(ra.load_notices(edge, a.group)):
            m = ra.with_notices(first[edge], [n])
            text, ms = ask(a.url, a.model, m)
            ans, problems = ra.check(text, m)
            rows.append({"text": i, "edge": edge, "notice": n.text, "stops": n.stops, "valid": ans is not None,
                         "right": ans is not None and {**ans, "reason": ""} == ra.right_answer(m, [n]), "ms": ms,
                         "problems": " ".join(problems), "answer": text})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / f"resource_{a.model.replace(':', '-').replace('/', '-')}_{a.group}.csv", index=False)
    print(f"{a.model}, group {a.group}: right {t.right.sum()} of {len(t)}, accepted by the check {t.valid.sum()}, "
          f"median {t.ms.median():.0f} ms, max {t.ms.max():.0f} ms")
    print(t.groupby("text").agg(notice=("notice", "first"), right=("right", "sum"), of=("right", "size")).to_string())


if __name__ == "__main__":
    main()
