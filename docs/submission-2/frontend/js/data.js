/* Sample records for the prototype. Names, IDs and phone numbers are made up. */
window.DATA = {
  staff: [
    { name: "Nimal Perera", id: "PM-0417" }, { name: "Kasuni Silva", id: "PM-0388" }, { name: "Tharindu Fernando", id: "PM-0452" },
    { name: "Fathima Rizvi", id: "PM-0291" }, { name: "Suresh Kumar", id: "PM-0503" }, { name: "Dilani Jayawardena", id: "PM-0356" },
    { name: "Ruwan Bandara", id: "PM-0274" }, { name: "Nisha Rajendran", id: "PM-0419" }
  ],
  ambulances: [
    { name: "AMB-12", id: "Borella station" }, { name: "AMB-07", id: "Maradana station" }, { name: "AMB-21", id: "Kirulapone station" },
    { name: "AMB-15", id: "Dematagoda station" }, { name: "AMB-03", id: "Wellawatte station" }
  ],
  hospitals: [
    { name: "National Hospital of Sri Lanka · Accident Service (Gate 1)", km: 2.4, min: 7, phone: "sample number" },
    { name: "Sri Jayewardenepura General Hospital · Emergency Unit", km: 6.7, min: 16, phone: "sample number" },
    { name: "Colombo South Teaching Hospital · Emergency Unit", km: 8.1, min: 19, phone: "sample number" },
    { name: "1990 Suwa Seriya control room", km: null, min: null, phone: "1990" }
  ]
};

/* A sample simulated trip for the network view.
   Shape follows the research design: 6 towers on the route, 5 tower changes,
   AI preparation takes 25-67 s and starts early enough to finish before each change. */
window.SIM = (() => {
  const T = 540;                                   // trip length in simulated seconds
  const towers = [0, 0.18, 0.37, 0.56, 0.75, 0.93].map((f, i) => ({ f, name: "T" + (i + 1), server: "E" + (i + 1) }));
  const prep = [41, 33, 58, 27, 49];               // seconds to copy + load + warm up the AI (25-67 s range)
  const margin = [6, 22, 9, 18, 12];               // how early it was ready
  const ho = towers.slice(0, -1).map((tw, k) => {
    const th = T * (tw.f + towers[k + 1].f) / 2;
    const ts = Math.max(0, th - prep[k] - margin[k]);
    return { k, from: tw.name, to: towers[k + 1].name, server: k === 2 ? "E4-b" : towers[k + 1].server, th, ts, d: prep[k], ready: ts + prep[k] };
  });
  const weak = [0.62 * T, 0.68 * T];
  const ev = [];
  const add = (t, type, text) => ev.push({ t, type, text });
  add(0, "info", "Trip started: Borella → National Hospital Gate 1. Connected to tower T1, AI on server E1.");
  ho.forEach(h => {
    add(Math.max(0, h.ts - 8), "info", `Next tower is probably ${h.to} (more than 60% sure). Getting ready.`);
    if (h.k === 2) add(h.ts - 4, "warn", "Server E4 is busy (91% used). Using E4-b at the same site instead.");
    add(h.ts, "info", `Started getting the AI ready on ${h.server}: copy model, load, warm up (${h.d} s).`);
    add(h.ready, "ok", `AI ready on ${h.server}, ${Math.round(h.th - h.ready)} s before the tower change.`);
    add(h.th, "ok", `Tower change ${h.from} → ${h.to}. AI kept working: 0 s break.`);
  });
  add(300, "info", "A side road could lead to another tower (35% chance). Kept on standby, nothing copied.");
  add(392, "warn", "A spare copy prepared for a possible detour was not used: 1 wasted preparation.");
  add(weak[0], "warn", "Weak 5G here. The small AI on the ambulance took over: no break for the paramedic.");
  add(weak[1], "ok", "5G is back. The full AI on the edge server is in charge again.");
  add(T, "ok", "Arrived at National Hospital Gate 1. 5 tower changes, 0 s AI break in total.");
  ev.sort((a, b) => a.t - b.t);
  const rsrp = (i, t) => {                          // signal strength in dBm (simple distance model)
    const d = Math.abs(t / T - towers[i].f) * 3600;
    let v = -62 - 32 * Math.log10(1 + d / 90);
    if (t > weak[0] && t < weak[1]) v -= 22;
    return v;
  };
  const serving = t => { let k = 0; ho.forEach(h => { if (t >= h.th) k = h.k + 1; }); return k; };
  return { T, towers, ho, weak, ev, rsrp, serving, reactive: prep.reduce((a, b) => a + b, 0) };
})();

/* Example results table for "All trips". Illustrative numbers only. */
window.TRIPS = [
  ["Borella → NHSL", 3.6, 5, 0, 100, 208], ["Maradana → NHSL", 2.9, 4, 0, 100, 171], ["Kirulapone → NHSL", 5.8, 7, 0, 100, 296],
  ["Dematagoda → NHSL", 4.1, 5, 0, 100, 219], ["Wellawatte → NHSL", 6.4, 8, 3, 88, 334], ["Borella → Kalubowila", 8.0, 9, 0, 100, 402],
  ["Maradana → NHSL", 3.1, 4, 0, 100, 163], ["Kirulapone → NHSL", 5.5, 6, 0, 100, 257], ["Borella → NHSL", 3.7, 5, 0, 100, 231],
  ["Dematagoda → NHSL", 4.3, 6, 0, 100, 244], ["Wellawatte → NHSL", 6.1, 7, 0, 100, 312], ["Maradana → NHSL", 2.8, 4, 0, 100, 158]
];
