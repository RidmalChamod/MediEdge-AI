"""3GPP A3 handover replay on the task 4 traces (Phase 2 task 2, #64).

Simu5G's own handover rule (best SINR + SINR / 10, no time-to-trigger) gives 51 % ping-pong (EXP-004). This module
replays the traces with the 3GPP A3 event instead, offline, on the beacon SINR of every cell already in the traces
(columns `sinr_<cell>`), without running Simu5G again.

A3 rule (3GPP TS 38.331 §5.5.4.4, simplified to one measurement per cell, no L3 filter):
    a neighbour cell n enters the A3 condition when   sinr_n > sinr_serving + hysteresis_db + offset_db
    the handover to n happens when n has been in the condition for ttt_s seconds in a row.
- Each neighbour has its own time-to-trigger counter (cell-individual triggering). If several neighbours trigger in
  the same second, the one with the highest SINR is chosen. After a handover all counters start again.
- The traces have one row per second, so ttt_s is a whole number of seconds: the condition must hold in ttt_s + 1
  consecutive rows (ttt_s = 0: hand over in the first row the condition holds).
- Start of a trip: A3 starts on Simu5G's serving cell in the first row (`serving_cell`), so both rules start on the
  same cell and every row has a serving cell (the first second has no beacon yet; data.md §7). Only if a trace has
  no `serving_cell` (or it is empty in the first row) does A3 attach to the strongest cell at the first beacon, with
  no serving cell ("") before that. The start is never counted as a handover.
- A missing beacon value keeps the last value of that cell (the UE keeps its last measurement).

Values (hysteresis_db, offset_db, ttt_s, ping_pong_s) come from configs/a3.json, not from this code; they are decided
in the Phase 2 design session (#63). Cells and sites come from a cell file with `cell_id` and `site_id` columns
(default: the tower file in git, data/processed/towers_uniform_isd1732.csv; for another layout pass its file), and the
cell list from the `sinr_` column names, so nothing here depends on the gNB layout (#68).

    from mediedge.a3 import load_config, load_cells, replay_trace
    out = replay_trace(trace_df, load_config(), load_cells())   # adds a3_* columns
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from mediedge.config import DATA_PROCESSED, REPO_ROOT

CONFIG_FILE = REPO_ROOT / "configs" / "a3.json"
# In git, same cell_id/site_id as the generated Simu5G cell file (which is git-ignored). Other layouts: --cells.
CELLS_FILE = DATA_PROCESSED / "towers_uniform_isd1732.csv"
TRACES_DIR = DATA_PROCESSED / "traces"
SINR_PREFIX = "sinr_"


@dataclass(frozen=True)
class A3Config:
    hysteresis_db: float
    offset_db: float
    ttt_s: int          # whole seconds (traces are 1 s)
    ping_pong_s: float  # a handover back to the previous cell within this time is a ping-pong (both marked)

    @property
    def margin_db(self) -> float:
        return self.hysteresis_db + self.offset_db

    def __post_init__(self):
        if self.ttt_s < 0 or int(self.ttt_s) != self.ttt_s:
            raise ValueError(f"ttt_s must be a whole number of seconds >= 0, got {self.ttt_s}")
        if self.ping_pong_s <= 0:
            raise ValueError(f"ping_pong_s must be > 0, got {self.ping_pong_s}")


def load_config(path: Path | str = CONFIG_FILE) -> A3Config:
    """Read the A3 values. Stops with an error if any value is still empty (null): they are decided in #63."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    names = ["hysteresis_db", "offset_db", "ttt_s", "ping_pong_s"]
    missing = [k for k in names if raw.get(k) is None]
    if missing:
        raise ValueError(f"{path}: values not set yet: {', '.join(missing)} (decided in the Phase 2 design session, #63)")
    ttt = raw["ttt_s"]
    if ttt != int(ttt):
        raise ValueError(f"{path}: ttt_s must be a whole number of seconds (traces are 1 s), got {ttt}")
    return A3Config(float(raw["hysteresis_db"]), float(raw["offset_db"]), int(ttt), float(raw["ping_pong_s"]))


def load_cells(path: Path | str = CELLS_FILE) -> dict[str, str]:
    """cell_id -> site_id from a cell file (tower file or Simu5G cell file; both have these columns)."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"cell file not found: {path} (default is the tower file in git; for another layout "
                                f"pass --cells with its towers_*.csv or Simu5G *_cells.csv)")
    cells = pd.read_csv(path, usecols=["cell_id", "site_id"])
    return dict(zip(cells.cell_id, cells.site_id))


def cell_columns(df: pd.DataFrame, cells: dict[str, str]) -> list[str]:
    """The `sinr_<cell>` columns of a trace, checked against the cell file."""
    cols = [c for c in df.columns if c.startswith(SINR_PREFIX)]
    if not cols:
        raise ValueError(f"trace has no '{SINR_PREFIX}<cell>' columns")
    unknown = [c[len(SINR_PREFIX):] for c in cols if c[len(SINR_PREFIX):] not in cells]
    if unknown:
        raise ValueError(f"cells {unknown} are in the trace but not in the cell file; traces and cells do not match")
    return cols


def replay(sinr: np.ndarray, cfg: A3Config, start: int = -1) -> np.ndarray:
    """A3 on one trip. sinr: rows = seconds, columns = cells (NaN = no beacon). start: index of the cell the trip
    starts on (Simu5G's first serving cell); -1 = attach to the strongest cell at the first beacon. Returns the
    serving cell index per row (-1 = not attached yet, only when start = -1)."""
    n, k = sinr.shape
    sinr = pd.DataFrame(sinr).ffill().to_numpy()       # missing beacon: keep the cell's last value
    serving = np.full(n, -1, dtype=int)
    count = np.zeros(k, dtype=int)                     # rows in a row each neighbour has been in the A3 condition
    cur = start
    for t in range(n):
        row = sinr[t]
        if cur < 0:                                    # not attached yet: strongest cell at the first beacon
            if not np.isnan(row).all():
                cur = int(np.nanargmax(row))
            serving[t] = cur
            continue
        cond = row > row[cur] + cfg.margin_db          # NaN compares False: a cell never heard does not trigger
        cond[cur] = False
        count = np.where(cond, count + 1, 0)
        fired = np.flatnonzero(count >= cfg.ttt_s + 1)
        if len(fired):
            cur = int(fired[np.argmax(row[fired])])
            count[:] = 0
        serving[t] = cur
    return serving


def mark_events(serving_cell: list[str], time_s: np.ndarray, cells: dict[str, str], ping_pong_s: float) -> pd.DataFrame:
    """handover / site_change / ping_pong flags per row, with the same definitions as export_traces.py."""
    sc = pd.Series(serving_cell)
    site = sc.map(cells).fillna("")
    prev = sc.shift()
    ho = ((sc != prev) & (prev.fillna("") != "") & (sc != "")).astype(int)   # attach at the start is not a handover
    site_change = ((site != site.shift()) & (ho == 1)).astype(int)
    pp = np.zeros(len(sc), dtype=int)
    idx = np.flatnonzero(ho.to_numpy())
    for i in range(1, len(idx)):
        a, b = idx[i - 1], idx[i]
        if sc[b] == sc[a - 1] and time_s[b] - time_s[a] < ping_pong_s:
            pp[a] = pp[b] = 1
    return pd.DataFrame({"a3_serving_site": site, "a3_handover": ho, "a3_site_change": site_change, "a3_ping_pong": pp})


def start_index(tr: pd.DataFrame, names: np.ndarray, trip) -> int:
    """Index of Simu5G's serving cell in the first row of one trip, or -1 if the trace has none there."""
    if "serving_cell" not in tr.columns:
        return -1
    first = tr.serving_cell.iloc[0]
    if pd.isna(first) or first == "":
        return -1
    hit = np.flatnonzero(names[:-1] == first)
    if not len(hit):
        raise ValueError(f"trip {trip}: first serving cell {first!r} has no '{SINR_PREFIX}{first}' column")
    return int(hit[0])


def replay_trace(df: pd.DataFrame, cfg: A3Config, cells: dict[str, str]) -> pd.DataFrame:
    """Replay A3 on a trace table (one or more trips, columns trip_id, time_s, sinr_*, and serving_cell for the start
    cell). Returns a copy with a3_serving_cell, a3_serving_site, a3_handover, a3_site_change, a3_ping_pong."""
    cols = cell_columns(df, cells)
    names = np.array([c[len(SINR_PREFIX):] for c in cols] + [""])   # index -1 -> ""
    out = []
    for trip, tr in df.groupby("trip_id", sort=False):
        tr = tr.sort_values("time_s")
        idx = replay(tr[cols].to_numpy(dtype=float), cfg, start_index(tr, names, trip))
        serving = names[idx].tolist()
        flags = mark_events(serving, tr.time_s.to_numpy(), cells, cfg.ping_pong_s)
        flags.index = tr.index
        out.append(tr.assign(a3_serving_cell=serving).join(flags))
    return pd.concat(out)


def events(df: pd.DataFrame) -> pd.DataFrame:
    """Handover event list from replay_trace output: trip_id, time_s, from_cell, to_cell, site_change, ping_pong."""
    rows = []
    for trip, tr in df.groupby("trip_id", sort=False):
        cell = tr.a3_serving_cell.to_numpy()
        for i in np.flatnonzero(tr.a3_handover.to_numpy()):
            rows.append((trip, tr.time_s.iat[i], cell[i - 1], cell[i], int(tr.a3_site_change.iat[i]),
                         int(tr.a3_ping_pong.iat[i])))
    return pd.DataFrame(rows, columns=["trip_id", "time_s", "from_cell", "to_cell", "site_change", "ping_pong"])
