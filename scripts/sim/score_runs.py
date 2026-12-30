"""Score the logs of the test runner with the four measures of decision 0019 (Phase 4 task 4, #105).

Reads one or more logs written by scripts/sim/run_trips.py (results/runs/<method>_<case>_p<prep>_s<switch>.csv) and
scores each with src/mediedge/stay_scoring.py: interruption (split into switch / server full / preparation late),
time over 100 ms, wasted preparations, moves, and the 95th percentile response time, for every AI speed and delay per
area of configs/edge_servers.json. In total and per traffic level (from the trip id: offpeak-..., peak-...).

Output (git-ignored): results/scores/runs_<log name>.csv, and a short table on screen.

Usage (800 m):
  python scripts/sim/run_trips.py --case runs --prep 20 --switch 1 --pred results/predictions/road_graph_isd800_a3.csv
  python scripts/sim/score_runs.py results/runs/always_runs_p20_s1.csv
  python scripts/sim/score_runs.py results/runs/*.csv            # several logs, one file each (also in PowerShell)
Without --pred, run_trips.py uses road_next (the road graph with the stay in the next area).
"""
import argparse
import glob
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from mediedge import edge_servers as es  # noqa: E402
from mediedge import stay_scoring as ss  # noqa: E402
from mediedge.scoring import load_edge_map  # noqa: E402

DATA = ROOT / "data" / "processed"
OUT_DIR = ROOT / "results" / "scores"


def switch_from_name(path: Path) -> int | None:
    m = re.search(r"_s(\d+)$", path.stem)
    return int(m.group(1)) if m else None


def expand(patterns: list[str]) -> list[Path]:
    """The files of every name or pattern: PowerShell does not replace the * itself."""
    out = []
    for p in patterns:
        found = [p] if Path(p).is_file() else sorted(glob.glob(p))
        if not found:
            sys.exit(f"[stop] no file found for {p}: run scripts/sim/run_trips.py first")
        out += [Path(f) for f in found]
    return list(dict.fromkeys(out))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("logs", nargs="+", help="runner logs (results/runs/*.csv)")
    ap.add_argument("--switch", type=int, help="switch time of the run, s (default: from the file name, _s<n>)")
    ap.add_argument("--edge-map", type=Path, default=DATA / "edge_groups_isd800.csv")
    ap.add_argument("--towers", type=Path, default=DATA / "towers_uniform_isd800.csv")
    a = ap.parse_args()
    logs = expand(a.logs)

    scfg, cfg = es.load_config(), ss.load_config()
    near = es.neighbours(pd.read_csv(a.towers), load_edge_map(a.edge_map), scfg["neighbour_m"])
    areas = es.areas_between(near).set_index(["from_edge", "to_edge"]).areas.to_dict()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for f in logs:
        switch_s = a.switch if a.switch is not None else switch_from_name(f)
        if switch_s is None:
            sys.exit(f"[stop] {f.name}: no _s<n> in the name; give --switch")
        log = pd.read_csv(f, keep_default_na=False, na_values={"load": [""], "t_trip_s": [""]})
        log["running"] = log.running.astype(str).str.lower().isin(["true", "1"])
        log["traffic"] = log.trip_id.str.split("-").str[0]
        t = ss.score(log, areas, switch_s, scfg["ai_ms"], scfg["rtt_per_area_ms"], scfg["limit_ms"],
                     cfg["quantile"], by="traffic")
        t["cost"] = [ss.cost(r, cfg["weights"]) for _, r in t.iterrows()]
        t["cost_check"] = [ss.cost(r, cfg["weights_check"]) for _, r in t.iterrows()]
        out = OUT_DIR / f"runs_{f.stem}.csv"
        t.to_csv(out, index=False, float_format="%.4f")

        a1 = t[t.group == "all"].iloc[0]
        print(f"\n{f.name}: {int(a1.runs)} runs (trips x repeats), switch time {switch_s} s. Per run:")
        print(f"  1 interruption {a1.interruption_s:.2f} s (switch {a1.interruption_switch_s:.2f}, server full "
              f"{a1.interruption_full_s:.2f}, preparation late {a1.interruption_late_s:.2f})")
        print(f"  3 wasted {a1.wasted:.2f} of {a1.preparations:.2f} preparations   4 moves {a1.moves:.2f}")
        print(f"  2 time over {scfg['limit_ms']} ms (share of the time the AI runs) and 95th percentile, ms:")
        show = t[t.group == "all"].pivot(index="rtt_per_area_ms", columns="ai_ms", values=["over_limit_share", "p95_ms"])
        print(show.round(3).to_string())
        print(f"[ok] {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
