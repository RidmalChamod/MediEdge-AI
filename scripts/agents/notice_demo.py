"""One trip with and without the Resource Agent: the server the AI runs on is going to stop (Phase 6, part of #140).

A server operator sends the notice "<server> restarts for maintenance in 60 seconds." and the server stops 60 s later, until
the end of the trip. Same trip, loads, methods and rules in both plays:
  without   nobody reads the notice. The Phase 5 engine reacts when the server is down (backup plan of 0020)
  with      the model reads the notice; if its answer passes the safety check, the AI moves to another server before the stop

Only the Resource Agent is a model. Simple rules take the place of the other agents: the new server is the one with the
lowest response time in the agent's answer that is not down, full or going down. The model is really asked (Ollama), and its
time is counted, rounded up to whole seconds. Everything else is simulated, with the values of the web app
(scripts/sim/export_webapp_data.py): B6 with the response time, 30 s preparation, 1 s switch, case "stops".

Usage (Ollama running; files of scripts/sim/compare_timing.py):
  python scripts/agents/notice_demo.py                   # the trip of the web app, notice at second 60
  python scripts/agents/notice_demo.py --all-times       # also every other second of the trip, 5 load repeats

Output (git-ignored): results/agents/notice_demo.json (both plays second by second, the message and the real answer) and
notice_demo_times.csv.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts" / "sim"), str(ROOT / "scripts" / "agents")]
import compare_timing as ct  # noqa: E402
from mediedge import edge_servers as es, engine as en, resource_agent as ra, runner, safety  # noqa: E402
from test_resource_model import ask  # noqa: E402

TEXT = "{edge} restarts for maintenance in {s} seconds."
PREP_S, SWITCH_S, CASE = 30, 1, "stops"                    # as in the web app


class WithAgent:
    """The method of the trip (B6), plus the agent's answer. Until the AI has left the server that will stop, the choice is
    the new server, at once; after that B6 goes on and does not choose the stopping server."""

    def __init__(self, inner, at: int, edge: str, read):
        self.inner, self.at, self.edge, self.read = inner, at, edge, read
        self.late, self.heard, self.target = False, None, None
        self.active: set[int] = set()                      # seconds in which the AI is leaving because of the notice

    def __call__(self, s: runner.Seen) -> str | None:
        if s.t == self.at:
            self.heard = self.read(s)
        known = self.heard is not None and s.t >= self.at + self.heard["wait_s"] and self.edge in self.heard["stops"]
        if known and s.ai_edge == self.edge:
            if self.target is None or (self.target != s.prep_edge and not s.free.get(self.target, True)):
                self.target = choose(self.heard["answer"], self.edge, s)
            if self.target is not None:
                self.late = True                           # for the runner: switch as soon as it is ready
                self.active.add(s.t)
                return self.target
        if known:
            s = s._replace(free={**s.free, self.edge: False})
        out = self.inner(s)
        self.late = getattr(self.inner, "late", False)
        return out


def choose(answer: dict, leaving: str, s: runner.Seen) -> str | None:
    """Simple rule in place of the Coordinator: the fastest server of the answer that stays usable."""
    ok = [x for x in answer["servers"] if x["edge"] != leaving and x["status"] in ("ok", "slow") and s.free.get(x["edge"], True)]
    return min(ok, key=lambda x: x["response_ms"])["edge"] if ok else None


class Reader:
    """Asks the model. The same text is asked once: the answer does not depend on the trip."""

    def __init__(self, url: str, model: str, trip_id: str, limit_ms: float):
        self.url, self.model, self.trip_id, self.limit_ms, self.cache = url, model, trip_id, limit_ms, {}

    def __call__(self, s: runner.Seen, text: str) -> dict:
        m = ct.W["ccfg"]["main_case"]
        move = s.next_edge if runner.predicted(s) else s.cur_edge
        msg = ra.message(self.trip_id, s, move, ct.W["near"], ct.W["areas"], m["ai_ms"], m["rtt_per_area_ms"],
                         ct.W["scfg"]["load_max"], self.limit_ms)
        msg = {**msg, "notices": [text]}
        if text not in self.cache:
            self.cache[text] = ask(self.url, self.model, msg)
        raw, ms = self.cache[text]
        answer, problems = ra.check(raw, msg)
        answer = answer or ra.reference(msg)
        return {"message": msg, "raw": raw, "ms": round(ms), "wait_s": math.ceil(ms / 1000), "problems": problems,
                "answer": answer, "stops": [x["edge"] for x in answer["servers"] if x["status"] == "going_down"]}


def play(tid: str, r: int, state: pd.DataFrame, chooser) -> pd.DataFrame:
    """As compare_timing.play_log with the values of the web app, but with a given chooser."""
    rules = runner.Rules(PREP_S, SWITCH_S, CASE, full_after_s=ct.W["rcfg"]["full_after_s"])
    setup = en.Setup(ct.W["near"], ct.W["areas"], ct.W["scfg"]["limit_ms"], {**ct.W["tcfg"], "prep_spread": 0.0},
                     ct.W["pcfg"], {**ct.W["sfcfg"], "limit_rule": False})
    g = ct.W["trips"][tid]
    return runner.play(g, chooser, rules, state, ct.W["scfg"]["load_max"], None, en.Engine(tid, r, g.cur_edge.iat[0], rules, setup))


def compare(tid: str, r: int, at: int, in_s: int, reader: Reader, state: pd.DataFrame, base: pd.DataFrame) -> dict:
    """base: the same trip without a notice and without a stop."""
    edge = base.ai_edge[base.t_trip_s == at].iat[0]
    text = TEXT.format(edge=edge, s=in_s)
    stopped = safety.with_failure(state, edge, at + in_s)
    agent = WithAgent(ct.chooser("b6r"), at, edge, lambda s: reader(s, text))
    logs = {"without": play(tid, r, stopped, ct.chooser("b6r")), "with": play(tid, r, stopped, agent)}
    # The case "stops" turns the AI off while it waits for a server for a late move. Here the old server still works, so
    # the AI runs as it would without the notice, until that server stops or the switch.
    x = logs["with"]
    leaving = x.t_trip_s.isin(agent.active) & x.ai_edge.eq(edge) & x.t_trip_s.lt(at + in_s)
    x.loc[leaving, "running"] = base.running[leaving]
    return {"edge": edge, "text": text, "heard": agent.heard, "logs": logs}


def measures(log: pd.DataFrame) -> dict:
    c = ct.count(log)
    m = ct.W["ccfg"]["main_case"]
    return {"off_s": c["interruption_s"], "over_100ms_s": c[ct.over_name(m["ai_ms"], m["rtt_per_area_ms"])],
            "moves": c["moves"], "wasted": c["wasted"]}


def rows(log: pd.DataFrame) -> dict:
    """The fields of webapp/backend/data/replays.json."""
    text = lambda s: [None if pd.isna(v) or v == "" else v for v in s]                         # noqa: E731
    return {"command": list(log.command), "reason": text(log.reason), "prep": text(log.prep_edge),
            "prep_state": list(log.prep_state), "ai": list(log.ai_edge), "on": [int(x) for x in log.running]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trip", default="peak-s5-amb14")
    ap.add_argument("--at", type=int, default=60, help="second of the trip at which the notice arrives")
    ap.add_argument("--in-s", type=int, default=60, help="seconds from the notice to the stop")
    ap.add_argument("--all-times", action="store_true")
    ap.add_argument("--model", default="qwen2.5:3b")
    ap.add_argument("--url", default="http://127.0.0.1:11434")
    a = ap.parse_args()
    ct.setup()
    reader = Reader(a.url, a.model, a.trip, ct.W["scfg"]["limit_ms"])
    last = int(ct.W["trips"][a.trip].t_trip_s.max())
    if not 0 <= a.at < a.at + a.in_s <= last:
        sys.exit(f"[stop] the notice and the stop must be in the trip (0 to {last} s)")
    ask(a.url, a.model, {"notices": [TEXT.format(edge="E-99", s=10)]})                       # loads the model; not measured

    runs = {}
    for r in range(1, (ct.W["scfg"]["repeats"] if a.all_times else 1) + 1):
        state = es.server_state(a.trip, r, last + 1, list(ct.W["near"]), ct.W["scfg"])
        runs[r] = state, play(a.trip, r, state, ct.chooser("b6r"))
    c = compare(a.trip, 1, a.at, a.in_s, reader, *runs[1])
    out = {"trip": a.trip, "at": a.at, "stop": a.at + a.in_s, "edge": c["edge"], "notice": c["text"], "model": a.model,
           **{k: c["heard"][k] for k in ("message", "raw", "ms", "problems", "answer")}, "prep_s": PREP_S, "switch_s": SWITCH_S,
           "normal": {**measures(runs[1][1]), **rows(runs[1][1])},
           **{k: {**measures(x), **rows(x)} for k, x in c["logs"].items()}}
    ct_out = ROOT / "results" / "agents"
    (ct_out / "notice_demo.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"second {a.at}: {c['text']}\nmodel: {out['raw']} ({out['ms']} ms, problems: {out['problems']})")
    print(pd.DataFrame({k: {m: out[k][m] for m in ("off_s", "over_100ms_s", "moves", "wasted")} for k in ("normal", "without", "with")}).T)
    for k, x in c["logs"].items():
        y = x[(x.t_trip_s >= a.at) & (x.command.ne("wait") | x.running.ne(x.running.shift()) | x.ai_edge.ne(x.ai_edge.shift()))]
        print(k, y[["t_trip_s", "cur_edge", "command", "reason", "prep_edge", "ai_edge", "running"]].to_string(index=False), sep="\n")

    if a.all_times:
        t = []
        for r, (state, base) in runs.items():
            for at in range(0, last - a.in_s + 1):
                c = compare(a.trip, r, at, a.in_s, reader, state, base)
                n = measures(base)
                t.append({"repeat": r, "at": at, "edge": c["edge"], "used": c["edge"] in c["heard"]["stops"], "normal_off_s": n["off_s"],
                          **{f"{k}_{m}": v for k, x in c["logs"].items() for m, v in measures(x).items()}})
        t = pd.DataFrame(t)
        t.to_csv(ct_out / "notice_demo_times.csv", index=False)
        d = t.with_off_s - t.without_off_s
        print(f"\nevery arrival second, {len(runs)} repeats: {len(t)} cases, answer used in {t.used.sum()}")
        print(t.drop(columns=["repeat", "at", "edge", "used"]).mean().round(1).to_string())
        print(f"with the agent: less time without AI in {(d < 0).sum()}, same {(d == 0).sum()}, more {(d > 0).sum()}")


if __name__ == "__main__":
    main()
