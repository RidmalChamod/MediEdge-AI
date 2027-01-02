"""First model test for the Network Agent (Phase 6 task 2; format proposed in #126).

Sends real Network Agent messages to a small model in Ollama and measures:
  - time per answer (ms): decides the time limit (#126 Q5)
  - valid answers: pass the safety check of src/mediedge/network_agent.py (JSON, known server, numbers copied)
  - same as the rules: the answer the rules give (network_agent.reference), i.e. a perfect agent
  - right next server: the server the ambulance really entered next (answer key, data.md §9)

Messages: 800 m, held-out predictions of the road graph (road_next) and the HMM (data.md §11), the A3 serving cell's SINR
(average of the last 5 s, as LinUCB). Seconds are drawn with a fixed seed, the same number from each kind: tools agree,
tools disagree, only the HMM, only the road graph, no prediction (a kind with too few seconds gives its share to the
others). The dry run also gives the rules' score over all seconds, and on the seconds where the tools disagree per
group of seeds (off-peak 1-3, peak 4-6). The HMM's
next server is shown from a probability of 0.2 (v3 STANDBY); "right" = the named server is the next one the ambulance
enters, or no server is named and none comes within 60 s.

Setup (once): install Ollama (https://ollama.com), then `ollama pull llama3.2:3b`. Ollama must be running. The default
address is 127.0.0.1, not localhost: on Windows each request to localhost waits about 2 s first, which would hide the
model's own time.

Usage:
  python scripts/agents/test_ollama.py --dry-run                      # no model: show messages, check the rules' answers
  python scripts/agents/test_ollama.py --model llama3.2:3b --n 100
  python scripts/agents/test_ollama.py --model llama3.2:3b --model qwen2.5:3b --format json    # compare; no schema

Output (git-ignored): results/agents/ollama_<model>_<format>.csv (one row per message) and results/agents/ollama_summary.csv.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge import a3, linucb as lu, network_agent as na  # noqa: E402
from mediedge.scoring import load_edge_map, load_labels, truth_table  # noqa: E402

DATA = ROOT / "data" / "processed"
PRED = ROOT / "results" / "predictions"
OUT = ROOT / "results" / "agents"
KINDS = ("agree", "disagree", "hmm_only", "road_only", "none")
HMM_COLS = ["pred_next_edge", "pred_next_edge_in_s", "pred_edge_prob", "tier", "stay_s", "stay_open"]
ROAD_COLS = ["pred_next_edge", "pred_next_edge_in_s", "stay_s", "stay_open"]


# --- messages --------------------------------------------------------------------------------------------------
def load_rows() -> pd.DataFrame:
    """One row per trip second: truth, both tools' predictions and the flags."""
    for f in ("hmm_isd800_a3.csv", "road_next_isd800_a3.csv"):
        if not (PRED / f).is_file():
            sys.exit(f"[stop] {PRED / f} not found: see data.md section 12")
    edge_map = load_edge_map(DATA / "edge_groups_isd800.csv")
    truth = truth_table(*load_labels(DATA / "site_labels_isd800_a3.csv"), edge_map=edge_map)
    hmm = pd.read_csv(PRED / "hmm_isd800_a3.csv", usecols=["trip_id", "t_trip_s", *HMM_COLS])
    road = pd.read_csv(PRED / "road_next_isd800_a3.csv", usecols=["trip_id", "t_trip_s", *ROAD_COLS])
    for d in (hmm, road):
        d["t_trip_s"] = d.t_trip_s.round().astype(int)
    hmm = hmm.rename(columns={c: f"{c}_hmm" for c in HMM_COLS if c not in ("pred_edge_prob", "tier")})
    road = road.rename(columns={c: f"{c}_road" for c in ROAD_COLS})
    rows = (truth.rename(columns={"next_edge": "true_next_edge", "next_edge_in_s": "true_next_edge_in_s"})
            .merge(road, on=["trip_id", "t_trip_s"], how="left").merge(hmm, on=["trip_id", "t_trip_s"], how="left"))
    rows = rows.sort_values(["trip_id", "t_trip_s"], ignore_index=True)
    flags = [na.trip_flags(g) for _, g in rows.groupby("trip_id", sort=False)]
    return rows.join(pd.concat(flags))


def kind(row) -> str:
    road, hmm = na.tool_view(row, "road"), na.tool_view(row, "hmm")
    if road and hmm:
        return "agree" if road["next_edge"] == hmm["next_edge"] else "disagree"
    return "hmm_only" if hmm else ("none" if not road else "road_only")


def draw(rows: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    """n seconds, about the same number of each kind. A kind with too few seconds gives its share to the others."""
    have = {k: int((rows.kind == k).sum()) for k in KINDS}
    take, left = dict.fromkeys(KINDS, 0), min(n, sum(have.values()))
    while left:
        open_ = [k for k in KINDS if take[k] < have[k]]
        for k in open_[:left]:
            take[k] += 1
            left -= 1
    rng = np.random.default_rng(seed)
    parts = [g.iloc[np.sort(rng.choice(len(g), size=take[k], replace=False))]
             for k in KINDS for g in [rows[rows.kind == k]]]
    return pd.concat(parts, ignore_index=True)


def add_signal(rows: pd.DataFrame, seconds: int = 5) -> pd.DataFrame:
    """sinr_db: the A3 serving cell, average of the last `seconds` s (only for the trips in rows)."""
    serving = pd.read_csv(DATA / "a3_isd800" / "a3_serving.csv", usecols=["trip_id", "time_s", "a3_serving_cell"])
    serving = serving[serving.trip_id.isin(set(rows.trip_id))].set_index(["trip_id", "time_s"]).a3_serving_cell
    out = {}
    for f in sorted((DATA / "traces_isd800").glob("trace_*.csv")):
        d = pd.read_csv(f, usecols=lambda c: c in ("trip_id", "time_s", "t_trip_s") or c.startswith(a3.SINR_PREFIX))
        d = d[d.trip_id.isin(set(rows.trip_id))].rename(columns=lambda c: c.removeprefix(a3.SINR_PREFIX))
        for tid, g in d.groupby("trip_id"):
            cell = pd.Series(serving.reindex(list(zip(g.trip_id, g.time_s))).to_numpy(), index=g.t_trip_s.round().astype(int))
            sig = lu.serving_signal(g.drop(columns=["trip_id", "time_s", "t_trip_s"]).set_axis(cell.index), cell, seconds)
            out[tid] = sig[~sig.index.duplicated()]
    return rows.assign(sinr_db=[out[t].get(s, np.nan) if t in out else np.nan for t, s in zip(rows.trip_id, rows.t_trip_s)])


def rules_right(every: pd.DataFrame) -> None:
    """The rules over all seconds, and where the tools disagree per group of seeds (the rule of the road graph behind
    was found on all seeds: each group checks it on its own)."""
    recs = every.to_dict("records")
    msgs = [na.message(r) for r in recs]
    ok = pd.Series([right(na.reference(m)["next_edge"], r) for m, r in zip(msgs, recs)], index=every.index)
    print(f"rules right over all {len(every)} seconds: {100 * ok.mean():.1f} %")
    d = every[every.kind == "disagree"]
    group = d.trip_id.str.split("-").str[0]
    for g in sorted(group.unique()):
        idx = d.index[group == g]
        old = [right(na.reference({**msgs[i], "flags": {**msgs[i]["flags"], "road_graph_names_server_just_left": False}})
                     ["next_edge"], recs[i]) for i in idx]
        print(f"  tools disagree, {g}: {len(idx)} seconds, rules right {100 * ok[idx].mean():.0f} % "
              f"(without the road-graph-behind rule {100 * np.mean(old):.0f} %)")


# --- the model -------------------------------------------------------------------------------------------------
def ask(url: str, model: str, msg: dict, fmt: str, seed: int, timeout: float) -> tuple[str, float, float]:
    """(answer text, wall-clock ms, Ollama's own ms) of one message."""
    body = {"model": model, "stream": False, "options": {"temperature": 0, "seed": seed},
            "messages": [{"role": "system", "content": na.SYSTEM_PROMPT},
                         {"role": "user", "content": json.dumps(na.model_view(msg))}]}
    if fmt != "none":
        body["format"] = na.ANSWER_SCHEMA if fmt == "schema" else "json"
    req = urllib.request.Request(f"{url}/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.loads(r.read())
    wall = (time.perf_counter() - start) * 1000
    return out.get("message", {}).get("content", ""), wall, out.get("total_duration", 0) / 1e6


def running(url: str) -> list[str]:
    try:
        with urllib.request.urlopen(f"{url}/api/tags", timeout=5) as r:
            return [m["name"] for m in json.loads(r.read()).get("models", [])]
    except (urllib.error.URLError, OSError):
        sys.exit(f"[stop] Ollama does not answer at {url}: install it (https://ollama.com) and start it")


# --- scoring ---------------------------------------------------------------------------------------------------
def right(edge, row) -> bool:
    """A named server is right if it is the next one the ambulance enters; no server is right if none comes within
    60 s (the horizon of 0017)."""
    true_next = row["true_next_edge"] if isinstance(row["true_next_edge"], str) else None
    soon = true_next is not None and row["true_next_edge_in_s"] <= 60
    return edge == true_next if edge is not None else not soon


def score(msg: dict, row, text: str) -> dict:
    ans, problems = na.check(text, msg)
    ref = na.reference(msg)
    return {"valid": ans is not None, "problems": " ".join(problems),
            "same_edge_as_rules": ans is not None and ans["next_edge"] == ref["next_edge"],
            "same_alert_as_rules": ans is not None and ans["alert"] == ref["alert"],
            "right": ans is not None and right(ans["next_edge"], row), "rules_right": right(ref["next_edge"], row)}


def summary(t: pd.DataFrame, model: str, fmt: str) -> dict:
    """One row per run. differ_*: on the valid answers that name another server than the rules, how often the model
    and the rules are right. timed_out: answers without a reply (left out of the times)."""
    ms = t.wall_ms.dropna()
    differ = t[t.valid & ~t.same_edge_as_rules]
    return {"model": model, "format": fmt, "messages": len(t), "timed_out": int(t.wall_ms.isna().sum()),
            "valid_%": 100 * t.valid.mean(),
            "same_edge_as_rules_%": 100 * t.same_edge_as_rules.mean(), "same_alert_as_rules_%": 100 * t.same_alert_as_rules.mean(),
            "right_%": 100 * t.right.mean(), "rules_right_%": 100 * t.rules_right.mean(),
            "median_ms": ms.median() if len(ms) else np.nan, "p95_ms": ms.quantile(0.95) if len(ms) else np.nan,
            "max_ms": ms.max() if len(ms) else np.nan, "changed_a_number": int(t.problems.str.contains("changed").sum()),
            "differ": len(differ), "differ_model_right_%": 100 * differ.right.mean() if len(differ) else np.nan,
            "differ_rules_right_%": 100 * differ.rules_right.mean() if len(differ) else np.nan}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", action="append", help="Ollama model name; give it more than once to compare")
    ap.add_argument("--n", type=int, default=100, help="messages per model (the same ones for every model)")
    ap.add_argument("--format", choices=("schema", "json", "none"), default="schema",
                    help="schema: the answer is held to ANSWER_SCHEMA; json: any JSON; none: free text")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--url", default="http://127.0.0.1:11434")
    ap.add_argument("--timeout", type=float, default=120, help="s per answer before it counts as failed")
    ap.add_argument("--dry-run", action="store_true", help="no model: print 3 messages and check the rules' own answers")
    a = ap.parse_args()

    every = load_rows()
    every = every.assign(kind=[kind(r) for r in every.to_dict("records")])
    rows = add_signal(draw(every, a.n, a.seed))
    msgs = [na.message(r) for r in rows.to_dict("records")]
    print(f"{len(msgs)} messages: " + ", ".join(f"{k} {int((rows.kind == k).sum())}" for k in KINDS))

    if a.dry_run:
        for i in np.linspace(0, len(msgs) - 1, 3).astype(int):
            print(f"\n--- {rows.kind.iat[i]}: {msgs[i]['trip_id']} at {msgs[i]['t_trip_s']} s")
            print(json.dumps(na.model_view(msgs[i])))
            print("rules' answer:", json.dumps(na.reference(msgs[i])))
        bad = [m for m in msgs if na.check(json.dumps(na.reference(m)), m)[0] is None]
        right = np.mean([score(m, r, json.dumps(na.reference(m)))["right"] for m, r in zip(msgs, rows.to_dict("records"))])
        print(f"\n[{'ok' if not bad else '!!'}] the rules' answers pass the check: {len(msgs) - len(bad)} of {len(msgs)}; "
              f"right next server (60 s): {100 * right:.0f} %")
        rules_right(every)
        return

    if not a.model:
        sys.exit("[stop] give --model (e.g. llama3.2:3b), or --dry-run")
    have = running(a.url)
    OUT.mkdir(parents=True, exist_ok=True)
    table = []
    for model in a.model:
        if not any(h == model or h.split(":")[0] == model for h in have):
            print(f"[skip] {model} is not in Ollama: ollama pull {model}")
            continue
        ask(a.url, model, msgs[0], a.format, a.seed, a.timeout)              # loads the model; not measured
        res = []
        for i, (m, r) in enumerate(zip(msgs, rows.to_dict("records")), 1):
            try:
                text, wall, own = ask(a.url, model, m, a.format, a.seed, a.timeout)
            except (urllib.error.URLError, OSError, TimeoutError) as e:
                text, wall, own = f"[error] {e}", np.nan, np.nan
            res.append({"trip_id": m["trip_id"], "t_trip_s": m["t_trip_s"], "kind": r["kind"], "wall_ms": wall,
                        "ollama_ms": own, **score(m, r, text), "answer": text,
                        "rules_answer": json.dumps(na.reference(m))})
            if i % 20 == 0:
                print(f"  {model}: {i} of {len(msgs)}", flush=True)
        t = pd.DataFrame(res)
        t.to_csv(OUT / f"ollama_{model.replace(':', '-').replace('/', '-')}_{a.format}.csv", index=False)
        table.append(summary(t, model, a.format))
        print(t.groupby("kind")[["valid", "same_edge_as_rules", "right"]].mean().mul(100).round(0).to_string())
    if table:
        s = pd.DataFrame(table)
        path = OUT / "ollama_summary.csv"
        s.to_csv(path, mode="a", header=not path.is_file(), index=False, float_format="%.1f")
        print("\n" + s.round(1).to_string(index=False))
        print(f"[ok] {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
