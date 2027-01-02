"""The Resource Agent's message for every decision of the 180 trips (Phase 6 task 3, #138).

Plays B6 with the response time (weights 0.05 / 0 / 0, chosen on all six folds in EXP-012) in the main case, 5 load repeats, and
builds the message of src/mediedge/resource_agent.py at every decision. No model is asked. Checks:
  1. the servers and times of the message lead to the same choice as B6 made from the unrounded values;
  2. with every notice of configs/notices.json for every server of a message, a perfect model's answer passes the check and
     gives the right answer.

Output (git-ignored): results/agents/resource_messages.jsonl, one line per decision: repeat, seed, b6_choice, message.

Usage (needs results/predictions/road_next_isd800_a3.csv, data.md section 12):
  python scripts/agents/make_resource_messages.py --jobs 4
"""
import argparse
import json
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "sim"))
import tune_baselines as tb  # noqa: E402
from mediedge import resource_agent as ra  # noqa: E402

WEIGHTS = (0.05, 0.0, 0.0)
OUT = ROOT / "results" / "agents" / "resource_messages.jsonl"


def messages(tid: str) -> list[dict]:
    """All decisions of one trip."""
    g, main, s = tb.W["trips"][tid], tb.W["main"], tb.W["scfg"]
    out = []
    for r in range(1, s["repeats"] + 1):
        b6 = tb.chooser("b6r", WEIGHTS)
        choose = b6.decide

        def decide(seen, move):
            choice = choose(seen, move)
            m = ra.message(tid, seen, move, tb.W["near"], tb.W["areas"], main["ai_ms"], main["rtt_per_area_ms"], s["load_max"],
                           s["limit_ms"])
            out.append({"repeat": r, "seed": int(g.seed.iat[0]), "b6_choice": choice, "message": m})
            return choice
        b6.decide = decide
        tb.play_run(tid, g, r, b6)
    return out


def b6_from_message(msg: dict, cap: float) -> set[str]:
    """B6's choice from the numbers of the message. More than one server if the rounding makes it too close to tell."""
    cost = {s["edge"]: min(s["response_ms"], cap) / cap + WEIGHTS[0] * (s["role"] != "stay")
            for s in msg["servers"] if s["role"] == "stay" or s["status"] not in ("full", "down")}
    return {e for e, c in cost.items() if c <= min(cost.values()) + 0.11 / cap}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=4, help="trips played at the same time")
    a = ap.parse_args()
    if not tb.PREDS["road"].is_file():
        sys.exit(f"[stop] {tb.PREDS['road']} not found: see data.md section 12")
    tb.setup()
    with Pool(a.jobs, initializer=tb.setup) as pool:
        rows = [x for part in pool.imap(messages, list(tb.W["trips"]), chunksize=5) for x in part]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8")

    cap = tb.W["ccfg"]["response_cap_ms"]
    other = [x for x in rows if x["b6_choice"] not in b6_from_message(x["message"], cap)]
    tried = wrong = 0
    for x in rows:
        for s in x["message"]["servers"]:
            for n in ra.load_notices(s["edge"]) + ra.load_notices(s["edge"], "new"):
                m = ra.with_notices(x["message"], [n])
                tried += 1
                ans, _ = ra.check(ra.perfect_model([n]), m)
                wrong += ans is None or {**ans, "reason": ""} != ra.right_answer(m, [n])
    runs = len({(x["message"]["trip_id"], x["repeat"]) for x in rows})
    print(f"{len(rows)} decisions in {runs} of {len(tb.W['trips']) * tb.W['scfg']['repeats']} runs, "
          f"{len({x['message']['trip_id'] for x in rows})} trips")
    print("servers per message:", dict(sorted(Counter(len(x["message"]["servers"]) for x in rows).items())))
    for role in ("stay", "next", "neighbour"):
        print(f"status, {role}:", dict(Counter(s["status"] for x in rows for s in x["message"]["servers"] if s["role"] == role)))
    print("alert of the rules:", dict(Counter(ra.reference(x["message"])["alert"] for x in rows)))
    for what, n, of in (("another choice than B6", len(other), len(rows)), ("perfect answer to a notice not accepted", wrong, tried)):
        print(f"[{'!!' if n else 'ok'}] {what}: {n} of {of}")
    print(f"[ok] {OUT.relative_to(ROOT)}")
    if other or wrong:
        sys.exit(1)


if __name__ == "__main__":
    main()
