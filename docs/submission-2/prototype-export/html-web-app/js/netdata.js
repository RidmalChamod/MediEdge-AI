/* Network view data: one sample ambulance trip, built from the team's real Colombo layout.
   - Route: our SUMO test trip (NW corner of the study area -> National Hospital Gate 1), traced from docs/img/ambulance-test-route.png
   - Towers: real site positions from data/processed/towers_hetnet.csv (M = macro, S = small cell)
   - Tower changes: worked out along the route with a simple signal model (A3 rule, 3 dB)
   - Everything else (preparation times, scores, agent messages) is ILLUSTRATIVE, following the Round 1 design.
   Will be replaced by SUMO + Simu5G output (Round 4). */
window.NET = (() => {
  const T = 576; // 9.6 min trip (SUMO)
  const KM = 3.6;

  /* AI model variants (Round 1 proposal) */
  const MODELS = {
    full: { name: "Full model", size: "3.8 GB", acc: 97 },
    quant: { name: "Compact model", size: "0.8 GB", acc: 95 },
    light: { name: "Light model", size: "0.2 GB", acc: 91 },
    nano: { name: "Backup model in the ambulance", size: "on board", acc: 85 },
  };
  const MIN_ACC = { Critical: 97, High: 95, Medium: 91, Low: 85 };

  /* Patient priority over time (Medical agent) */
  const priority = t => (t >= 242 ? "Critical" : "High");

  /* Tower changes along the route. pred = when the next tower was predicted, start = prepare order sent */
  const HO = [
    { from: "M01", to: "M09", at: 56, pred: 2, start: 6, prep: 33, model: "quant",
      cands: [["M09", .82], ["M02", .14], ["M08", .04]],
      servers: [["E-M09", 35, 33, .91, "close, free GPU"], ["E-M02", 58, 36, .64, "busier"], ["E-M08", 22, 47, .52, "far: slow copy"]] },
    { from: "M09", to: "M10", at: 178, pred: 104, start: 116, prep: 31, model: "quant",
      cands: [["M10", .74], ["M17", .21], ["M16", .05]],
      servers: [["E-M10", 41, 31, .88, "close, fast copy"], ["E-M11", 37, 35, .79, "next site"], ["E-M17", 64, 39, .55, "busy"]] },
    { from: "M10", to: "S21", at: 322, pred: 236, start: 250, prep: 62, model: "full", shared: "E-M18",
      cands: [["S21", .66], ["M18", .31], ["M11", .03]],
      servers: [["E-M18", 29, 62, .93, "serves S21 and M18: one copy for 2 towers"], ["E-S21", 18, 0, .41, "small cell: GPU too small for Full"], ["E-M11", 52, 66, .58, "further away"]] },
    { from: "S21", to: "M18", at: 348, pred: 322, start: 322, prep: 0, model: "full", same: true,
      cands: [["M18", .93], ["M17", .05], ["M24", .02]],
      servers: [["E-M18", 46, 0, .97, "already running the AI"]] },
    { from: "M18", to: "M25", at: 460, pred: 382, start: 395, prep: 49, model: "full", spare: "M24",
      cands: [["M25", .64], ["M24", .61], ["M26", .08]],
      servers: [["E-M25", 33, 49, .9, "close, free GPU"], ["E-M24", 40, 51, .86, "spare copy (detour possible)"], ["E-M26", 91, 70, .22, "GPU 91% used"]] },
    { from: "M25", to: "M33", at: 540, pred: 462, start: 470, prep: 44, model: "full",
      cands: [["M33", .88], ["M26", .1], ["M32", .02]],
      servers: [["E-M33", 27, 44, .94, "hospital site, free GPU"], ["E-M26", 88, 66, .3, "GPU 88% used"]] },
  ];
  HO.forEach(h => { h.ready = h.start + h.prep; h.margin = h.at - h.ready; h.pReady = h.same ? 1 : Math.min(.99, .95 + h.margin / 600); h.server = h.shared || h.servers[0][0]; });
  // without MediEdge AI the AI restarts after every change (reactive baseline A)
  const REACT = [33, 31, 41, 58, 49, 44];
  const weak = [356, 380];
  const upgrade = { at: 242, prep: 58 }; // Critical -> upgrade current server to Full, old model keeps running

  /* the 6 container stages (Round 1 proposal) */
  const STAGES = ["Order sent", "Copy model", "Load to memory", "Start GPU", "Warm up", "Ready"];
  const CUT = [0, .05, .5, .7, .85, 1];
  function stage(h, t) {
    if (h.same) return t >= h.start ? { i: 5, f: 1 } : { i: -1, f: 0 };
    if (t < h.start) return { i: -1, f: 0 };
    const f = Math.min(1, (t - h.start) / h.prep);
    let i = 0; for (let k = 0; k < 5; k++) if (f >= CUT[k]) i = k;
    if (f >= 1) i = 5;
    return { i, f };
  }

  /* events: who said what. who: sys, dec (decision layer), k8s, med, net, res, coord */
  const EV = [];
  const add = (t, who, kind, text) => EV.push({ t, who, kind, text });
  add(0, "sys", "info", "Trip started. Going to the National Hospital, Gate 1 (3.6 km).");
  add(1, "med", "info", "Chest pain, sweating: serious. The AI must be at least 95% accurate.");
  HO.forEach((h, k) => {
    if (h.same) { add(h.pred, "dec", "ok", `The same computer also covers tower ${h.to}. Nothing to copy.`); }
    else {
      add(h.pred, "dec", "info", `Next tower is probably ${h.to} (${Math.round(h.cands[0][1] * 100)}% sure).`);
      add(h.pred + 3, "dec", "info", `Picked the computer at ${h.server.replace("E-", "tower ")} and the ${MODELS[h.model].name.toLowerCase()}.`);
      add(h.start, "k8s", "info", `Getting the AI ready at ${h.server.replace("E-", "tower ")} (takes ${h.prep} s).`);
      add(h.ready, "k8s", "ok", `AI is ready at ${h.server.replace("E-", "tower ")}, ${h.margin} s before the ambulance gets there.`);
    }
    add(h.at, "sys", "ok", `Moved from tower ${h.from} to ${h.to}. The AI did not stop.`);
  });
  add(118, "res", "warn", "The computer at tower M17 is busy. Not used.");
  add(242, "med", "alarm", "Oxygen is falling. Patient is now critical: use the full model (97% accurate).");
  add(244, "coord", "info", "Switch to the full model now. The current AI keeps working until the new one is ready.");
  add(244 + upgrade.prep, "k8s", "ok", "Full model is ready. Switched with no break.");
  add(238, "net", "warn", "Tower S21 is small. The ambulance will be there for only about 25 s.");
  add(240, "res", "warn", "The computer at tower S21 is too small for the full model.");
  add(246, "coord", "info", "Use the computer at tower M18. It covers S21 and M18, so one copy is enough.");
  add(weak[0], "net", "warn", "Weak signal here. The backup AI inside the ambulance took over. No break.");
  add(weak[1], "net", "ok", "Signal is back. The full model is working again.");
  add(384, "dec", "warn", "Two roads ahead (towers M25 and M24). Getting the AI ready on both, to be safe.");
  add(386, "res", "warn", "The computer at tower M26 is very busy. Not used.");
  add(460, "dec", "info", "Ambulance took the M25 road. The spare copy at M24 was not needed.");
  add(T, "sys", "ok", "Arrived. 6 tower changes and the AI never stopped (today it would stop for 256 s).");
  add(T + .1, "coord", "ok", "Trip score 94 / 100. Saved so the next trip is even better.");
  EV.sort((a, b) => a.t - b.t);

  /* serving tower and server at time t */
  function now(t) {
    let k = 0; HO.forEach((h, i) => { if (t >= h.at) k = i + 1; });
    const tower = k === 0 ? HO[0].from : HO[k - 1].to;
    const server = k === 0 ? "E-M01" : HO[k - 1].server;
    const next = HO[k] || null;
    const isWeak = t > weak[0] && t < weak[1];
    const pr = priority(t);
    const upgrading = t >= 244 && t < 244 + upgrade.prep;
    let model = k <= 2 && !(t >= 244 + upgrade.prep) ? "quant" : "full";
    if (isWeak) model = "nano";
    return { k, tower, server, next, isWeak, pr, model, upgrading };
  }

  /* signal strength (dBm) seen from the serving tower and the next one */
  function rsrp(t) {
    const n = now(t), prevAt = n.k ? HO[n.k - 1].at : -60, nextAt = n.next ? n.next.at : T + 60;
    const mid = (prevAt + nextAt) / 2, half = Math.max(20, (nextAt - prevAt) / 2);
    let s = -78 - 22 * Math.abs(t - mid) / half;
    let nx = n.next ? -110 + 30 * Math.max(0, 1 - (nextAt - t) / (half * 2)) : -125;
    if (n.isWeak) { s -= 26; nx -= 20; }
    return { s: Math.round(s), nx: Math.round(nx) };
  }

  /* 15 reserved radio blocks (PRBs) for the ambulance */
  const prb = t => { const n = now(t); if (n.isWeak) return 15; return Math.min(15, (n.pr === "Critical" ? 9 : 6) + Math.round(1.5 + 1.5 * Math.sin(t / 9))); };
  const latency = t => now(t).isWeak ? 3 : Math.round(11 + 4 * Math.abs(Math.sin(t / 13)));

  /* edge servers: GPU use and what they are doing */
  const SERVERS = ["E-M01", "E-M09", "E-M10", "E-M11", "E-M17", "E-S21", "E-M18", "E-M24", "E-M25", "E-M26", "E-M33"];
  const BASE = { "E-M01": 30, "E-M09": 35, "E-M10": 41, "E-M11": 37, "E-M17": 64, "E-S21": 18, "E-M18": 29, "E-M24": 40, "E-M25": 33, "E-M26": 91, "E-M33": 27 };
  function serverState(id, t) {
    const n = now(t);
    let st = "Idle", gpu = BASE[id];
    HO.forEach(h => {
      if (h.same) return;
      const ids = [h.server]; if (h.spare) ids.push("E-" + h.spare);
      if (ids.includes(id) && t >= h.start && t < h.ready) { st = "Getting ready"; gpu += 25; }
      if (ids.includes(id) && t >= h.ready && t < h.at) { st = id === h.server ? "Ready and waiting" : "Ready (spare)"; gpu += 30; }
      if (h.spare && id === "E-" + h.spare && t >= h.at) st = "Spare, not needed";
    });
    if (id === n.server) { st = n.isWeak ? "Paused: weak signal" : "Working for the ambulance"; gpu += 30; }
    if (id === "E-M10" && n.upgrading) { st = "Working + upgrading"; gpu += 15; }
    HO.forEach(h => { const ids = h.spare ? [h.server, "E-" + h.spare] : [h.server]; if (!h.same && t >= h.pred && t < h.start && h.cands[1][1] >= .2 && h.cands[1][1] < .6 && id === "E-" + h.cands[1][0]) st = "Standby"; });
    return { st, gpu: Math.min(97, gpu) };
  }

  /* Compare methods (Round 1 baselines). ILLUSTRATIVE expected values, not results. */
  const BASELINES = [
    { id: "A", name: "Start after the change (today)", what: "Starts the AI only after the tower change", down: 256, ready: 0, waste: 0, acc: 100 },
    { id: "B", name: "Always start 30 s early", what: "Always starts 30 s before; preparation takes 25–67 s", down: 74, ready: 52, waste: .3, acc: 100 },
    { id: "C", name: "No route guessing", what: "Picks a server without knowing the road ahead", down: 61, ready: 64, waste: 2.4, acc: 100 },
    { id: "D", name: "Always the full model", what: "No smaller model when time is short", down: 38, ready: 78, waste: .7, acc: 100 },
    { id: "E", name: "Ignores the patient", what: "Learns servers but ignores patient priority", down: 6, ready: 93, waste: .6, acc: 81 },
    { id: "★", name: "MediEdge AI", what: "All parts working together", down: 0, ready: 98, waste: .5, acc: 100, ours: true },
  ];

  return { T, KM, MODELS, MIN_ACC, HO, REACT, weak, STAGES, stage, EV, now, rsrp, prb, latency, SERVERS, serverState, BASELINES, priority, upgrade };
})();
