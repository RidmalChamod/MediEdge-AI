/* Network view (control room). Plays recorded simulation trips from the backend, or follows an ambulance that is driving now.
   Every number here comes from the simulation: scripts/sim/export_webapp_data.py. */
const N = { list: [], active: [], results: null, rep: null, t: 0, playing: false, speed: 5, live: null, pick: null, last: 0, agent: null };
const NTABS = ["live", "health", "agents", "agent", "compare", "trips", "how"];
const AREA = () => t("area_w");
const dirName = r => t("dir_" + r.from);
const tripName = r => `${dirName(r)} · ${r.km} km · ${fmt(r.seconds)} · ${t(r.traffic)}`;
const stops = (on, upTo = on.length) => { let n = 0; for (let i = 0; i < upTo; i++) n += !on[i]; return n; };

function netOpened() {
  if (!N.list.length) api("GET", "/api/network/replays").then(x => { if (!x) return; N.list = x; N.pick = N.pick || x[0].id; pickPreview(); });
  if (!N.results && ["compare", "trips"].includes(S.tab)) api("GET", "/api/network/results").then(x => { if (x) { N.results = x; if (S.view === "net") render(); } });
  if (!N.agent && S.tab === "agent") api("GET", "/api/network/agent").then(x => { if (x) { N.agent = x; if (S.view === "net") render(); } });
  drawNet(true);
}
function netView() {
  const tabs = `<div class="tabs" role="tablist">${NTABS.map(k => `<button type="button" role="tab" data-tab="${k}" aria-selected="${S.tab === k}">${t("tab_" + k)}</button>`).join("")}</div>`;
  const body = { live: () => needTrip(netLive), health: () => needTrip(netHealth), agents: () => needTrip(netWatchers), agent: netAgent, compare: netCompare, trips: netTrips, how: netHow }[S.tab];
  return tabs + body();
}
const needTrip = f => N.rep ? `<div class="v4">${playerBar()}${f()}</div>` : netSetup();

/* ---------- choose a trip ---------- */
function netSetup() {
  return `<div class="setup"><div class="panel2 sbox"><h2>${t("setup_t")}</h2>
    <h3>${t("live_now")}</h3><div id="activeList"></div>
    <h3>${t("recorded")}</h3><p class="muted">${t("recorded_d")}</p>
    <label>${t("from_l")}<select class="select big" id="repSel">${N.list.map(r => `<option value="${r.id}" ${r.id === N.pick ? "selected" : ""}>${tripName(r)}</option>`).join("")}</select></label>
    <button class="btn red big" type="button" data-act="simstart" ${N.list.length ? "" : "disabled"}>▶ ${t("start_mon")}</button></div>
    <div class="panel2 spre"><h3>${t("route_pre")}</h3><div id="preMap"></div></div></div>`;
}
async function pickPreview() {
  const id = N.pick, r = await api("GET", `/api/network/replays/${id}`);
  if (r && id === N.pick) { N.preview = r; if (S.view === "net" && !N.rep && ["live", "health", "agents"].includes(S.tab)) render(); }
}
function drawSetup() {
  const el = $("#activeList"); if (!el) return;
  el.innerHTML = N.active.map(a => `<div class="arow"><b>${esc(a.ambulance)}</b><span class="tag">${t(a.severity)}</span><span>${a.warning ? "⚠ " + t("has_warning") : `${Math.round(100 * a.t / a.seconds)}%`}</span><span>${a.ai.on ? "AI: " + a.ai.server : t("backup_w")}</span><button class="btn sm" type="button" data-watch="${a.id}">${t("watch")}</button></div>`).join("") || `<p class="muted">${t("none_now")}</p>`;
  const r = N.preview, m = $("#preMap");
  if (r && m && m.dataset.id !== r.id) { m.dataset.id = r.id; m.innerHTML = mapSvg(r, 380, 480, null); }
}
async function pollActive() {
  if (asleep()) return;
  if (S.view !== "net" || !["live", "health", "agents"].includes(S.tab) || (N.rep && !N.live)) return;
  const x = await api("GET", "/api/network/active"); if (!x || S.view !== "net") return;
  N.active = x;
  if (N.live) { const a = x.find(y => y.id === N.live.id); if (a) { N.live = a; N.t = a.t; } else N.live = { ...N.live, over: true }; drawNet(); }
  else if (!N.rep) drawSetup();
}
async function watchLive(id) {
  const a = N.active.find(x => x.id === id), r = a && await api("GET", `/api/network/replays/${a.replay_id}`);
  if (r) { Object.assign(N, { rep: r, live: a, t: a.t, playing: false }); render(true); }
}

/* ---------- buttons ---------- */
function netClick(act) {
  if (act === "simstart" && N.preview) { Object.assign(N, { rep: N.preview, live: null, t: 0, playing: true }); render(true); }
  if (act === "simstop") { Object.assign(N, { rep: null, live: null, playing: false }); render(true); }
  if (act === "simplay") { if (N.t >= N.rep.seconds - 1) { N.t = 0; N.playing = true; } else N.playing = !N.playing; drawNet(); }
}
function netChange(el) {
  if (el.id === "simSpeed") N.speed = +el.value;
  if (el.id === "repSel") { N.pick = el.value; pickPreview(); }
}
function netInput(el) { if (el.id === "simSeek") { N.t = +el.value; drawNet(); } }
setInterval(() => {
  const now = performance.now(), dt = Math.min(.5, (now - N.last) / 1000); N.last = now;
  if (!N.playing || S.view !== "net" || !N.rep) return;
  N.t = Math.min(N.rep.seconds - 1, N.t + dt * N.speed); if (N.t >= N.rep.seconds - 1) N.playing = false;
  drawNet();
}, 200);
setInterval(pollActive, 1000);

/* ---------- bar above the three trip tabs ---------- */
function playerBar() {
  const r = N.rep;
  return `<div class="nbar2 ${N.live ? "islive" : ""}"><div class="tripl"><span class="muted small">${N.live ? t("live_now") : t("recorded")}</span><b>${N.live ? esc(N.live.ambulance) + " · " : ""}${dirName(r)} → National Hospital</b></div>
    <div class="ctrl">${N.live ? "" : `<button class="play" type="button" data-act="simplay" id="simPlay"></button>
      <label class="muted small">${t("speed")} <select class="select" id="simSpeed">${[[2, "sp_slow"], [5, "sp_norm"], [10, "sp_fast"]].map(([v, k]) => `<option value="${v}" ${N.speed === v ? "selected" : ""}>${t(k)}</option>`).join("")}</select></label>`}
      <button type="button" class="ghost" data-act="simstop">${t("stop_trip")}</button></div>
    <div class="tprog"><div class="row"><small class="muted">${t("trip_prog")}</small><small id="simTime"></small></div><input type="range" id="simSeek" min="0" max="${r.seconds - 1}" step="1" value="0" ${N.live ? "disabled" : ""} aria-label="${t("trip_prog")}"></div>
    <div class="prio" id="prio"></div></div>
    <div class="story2"><span class="lbl">${t("now_t")}</span><b id="story">—</b></div>`;
}
function drawNet(all) {
  if (S.view !== "net" || !["live", "health", "agents"].includes(S.tab)) return;
  if (!N.rep) { drawSetup(); return; }
  const r = N.rep, k = Math.round(N.t), ev = r.events.filter(e => e.t <= k);
  if (!$("#simTime")) return;
  $("#simTime").textContent = `${fmt(k)} / ${fmt(r.seconds - 1)}`; $("#simSeek").value = k;
  const b = $("#simPlay"); if (b) b.textContent = k >= r.seconds - 1 ? t("again") : N.playing ? t("pause") : t("cont");
  $("#story").textContent = N.live && N.live.over ? t("trip_over") : N.live && N.live.warning ? t("has_warning") : ev[ev.length - 1].text;
  $("#prio").innerHTML = `<span class="muted small">${t("lg_comp")}</span><b style="color:var(${r.on[k] ? "--ok" : "--red"})">${r.on[k] ? r.ai[k] : t("backup_w")}</b>`;
  ({ live: drawLive, health: drawHealth, agents: drawWatchers })[S.tab](r, k, ev);
}

/* ---------- live trip: map, 4 steps, timeline ---------- */
function netLive() {
  return `<div class="v5main"><div class="panel2 bigmap"><div id="netMap"></div>
      <div class="legend"><span><i class="lr"></i>${t("lg_route")}</span><span><i class="lg"></i>${t("lg_serving")}</span><span><i class="lc"></i>${t("lg_comp")}</span><span><i class="lb"></i>${t("lg_copy")}</span></div></div>
    <div class="v5right"><div class="panel2 steps5" id="snext"></div>
      <div class="panel2 tl"><div class="tlh"><b>${t("tl_t")}</b></div><div class="chips" id="tlchips"></div><svg viewBox="0 0 600 196" id="tlsvg" preserveAspectRatio="xMidYMid meet"></svg></div></div></div>`;
}
/* the middle of an area: the average place of its towers */
const areaXY = id => { const p = Object.values(MAP.sites).filter(s => s[2] === id); return [0, 1].map(i => p.reduce((a, s) => a + s[i], 0) / p.length); };
function mapSvg(r, w, h, k) {
  const used = [...new Set([...r.ai, ...r.prep])].filter(Boolean).map(areaXY);           // labels must fit on the map
  const box = boxOf([...r.xy, ...used], w / h, 330), px = box[2] / w, line = (pts, c, sw, o = 1) => `<polyline points="${pts.map(p => p.join(",")).join(" ")}" fill="none" stroke="${c}" stroke-width="${sw * px}" opacity="${o}" stroke-linejoin="round" stroke-linecap="round"/>`;
  let m = roadsSvg(box, px) + line(r.xy, "var(--red)", 4, .35);
  const at = k === null ? r.xy[0] : r.xy[k], place = (p, inner) => `<g transform="translate(${p[0]},${p[1]}) scale(${px})">${inner}</g>`;
  const tower = k === null ? null : r.tower[k];
  for (const [id, s] of Object.entries(MAP.sites)) {
    const on = id === tower, mine = k !== null && s[2] === r.area[k];
    if (on) m += `<line x1="${s[0]}" y1="${s[1]}" x2="${at[0]}" y2="${at[1]}" stroke="var(--ok)" stroke-width="${2.5 * px}" stroke-dasharray="${5 * px} ${4 * px}"/>`;
    m += place(s, `<path d="M0 -9l7.5 13h-15z" fill="${on ? "var(--ok)" : "var(--bg)"}" stroke="${on || mine ? "var(--ok)" : "var(--sub)"}" stroke-width="2"/>`);
  }
  m += place(MAP.hospital, `<g transform="translate(14,0)">${hospSvg([0, 0], 1)}</g>`);
  if (k !== null) {
    m += line(r.xy.slice(0, k + 1), "var(--red)", 5);
    const chip = (id, fill, text) => place(areaXY(id), `<rect x="-38" y="-13" width="76" height="26" rx="7" fill="${fill}" stroke="var(--bg)" stroke-width="2"/><text y="5" font-size="13" font-weight="700" fill="#fff" text-anchor="middle">${text}</text>`);
    const prep = r.prep[k] && r.prep[k] !== r.ai[k] ? r.prep[k] : null;
    if (prep) {
      const a = areaXY(r.ai[k]), b = areaXY(prep);
      m += `<path d="M${a} L${b}" fill="none" stroke="var(--info)" stroke-width="${3 * px}" stroke-dasharray="${6 * px} ${6 * px}"/>`;
      m += chip(prep, "var(--info)", r.prep_state[k] === "ready" ? `${prep} ✓` : `${prep} ${prepShare(r, k)}%`);
    }
    m += chip(r.ai[k], r.on[k] ? "var(--ok)" : "var(--sub)", `AI ${r.ai[k]}`);
    if (!r.on[k]) m += place(at, `<circle r="24" fill="none" stroke="var(--warn)" stroke-width="3" stroke-dasharray="4 3"/>`);
  }
  return `<svg viewBox="${box.join(" ")}" width="100%" height="100%" role="img" aria-label="${t("map2_t")}">${m}${ambSvg(at, px)}</svg>`;
}
const prepStart = (r, k) => { while (k > 0 && r.command[k] !== "start") k--; return k; };
const prepShare = (r, k) => Math.min(99, Math.round(100 * (k - prepStart(r, k)) / r.prep_s));

function drawLive(r, k) {
  $("#netMap").innerHTML = mapSvg(r, 560, 520, k);
  const end = k >= r.seconds - 1, prep = r.prep[k], ready = r.prep_state[k] === "ready", next = r.next[k];
  const rows = [
    [t("s_next"), next && next !== r.area[k] ? "done" : "", next && next !== r.area[k] ? `${AREA()} ${next} · ${t("in_s", { s: r.next_in[k] })}` : t("no_change")],
    [t("s_pick"), prep ? "done" : "", prep ? `${prep} · ${r.load[prep][k]}% ${t("busyw")}` : t("stays", { a: r.ai[k] })],
    [t("s_time"), prep ? "done" : "", prep ? `${t("started")} ${fmt(prepStart(r, k))}` : "–"],
    [t("s_ready"), ready ? "done" : prep ? "now" : "", ready ? t("ready_w") : prep ? `<span class="pbar in"><i style="width:${prepShare(r, k)}%"></i></span>${prepShare(r, k)}%` : "–"]];
  $("#snext").innerHTML = `<div class="nxh"><span class="muted">${t("now_in")}</span><b>${AREA()} ${r.area[k]}</b><span class="cd">${r.tower[k] ? t("lg_tower") + " " + r.tower[k] : ""}</span></div>` + (end
    ? `<div class="sdone">${I.ok()}<b>${t("arrived")}</b></div>`
    : `<ol class="s6">${rows.map(([a, st, v], i) => `<li class="${st}"><span class="sn">${st === "done" ? "✓" : i + 1}</span><b>${a}</b><span class="sv">${v}</span></li>`).join("")}</ol>`);
  // timeline: what happened so far
  const X = s => 4 + s / r.seconds * 592;
  const lane = (y, list, color, label) => { let g = "", a = 0; for (let i = 1; i <= k + 1; i++) if (i > k || list[i] !== list[a]) { const c = color(list[a], a); if (c) { const w = X(i) - X(a), s = label(list[a]); g += `<rect x="${X(a)}" y="${y}" width="${Math.max(1.5, w - 1)}" height="20" rx="4" fill="${c}"/>` + (s && w > s.length * 8 ? `<text x="${X(a) + 5}" y="${y + 14.5}" font-size="12" font-weight="700" fill="#fff">${s}</text>` : ""); } a = i; } return g; };
  const name = (y, s) => `<text x="4" y="${y}" font-size="12" font-weight="700" fill="var(--sub)">${s}</text>`;
  const bar = () => [x => x ? "var(--ok)" : "var(--red)", () => ""];
  const areas = [...new Set(r.area)];
  $("#tlsvg").innerHTML = name(11, t("lane_area")) + lane(15, r.area, a => areas.indexOf(a) % 2 ? "#5B6472" : "#3F4652", a => a)
    + name(49, t("lane2")) + lane(53, r.ai.map((a, i) => r.on[i] ? a : ""), a => a ? "var(--ok)" : "var(--red)", a => a)
    + name(87, t("lane3")) + lane(91, r.prep.map((p, i) => p ? p + (r.prep_state[i] === "ready" ? " ✓" : "") : ""), p => p && (/✓/.test(p) ? "#4E9A68" : "var(--info)"), p => p)
    + name(125, t("lane_ours")) + lane(129, r.on, ...bar()) + name(163, t("lane_today")) + lane(167, r.others.today, ...bar())
    + `<line x1="${X(k)}" y1="12" x2="${X(k)}" y2="190" stroke="var(--red)" stroke-width="2"/>`;
  $("#tlchips").innerHTML = `<span class="tchip ok">${t("stop_ours")}: ${stops(r.on, k + 1)} s</span><span class="tchip">${t("today")}: ${stops(r.others.today, k + 1)} s</span>`;
}

/* ---------- computers ---------- */
function netHealth() { return `<div class="panel2 grow"><h3>${t("srv_t")}</h3><p class="muted">${t("srv_d")}</p><div id="srv"></div></div>`; }
function drawHealth(r, k) {
  $("#srv").innerHTML = `<table class="srvt"><tbody>${Object.keys(r.load).sort().map(id => {
    const v = r.load[id][k], [c, s] = id === r.ai[k] && r.on[k] ? ["ok", t("st_work")] : id === r.prep[k] ? r.prep_state[k] === "ready" ? ["info", t("st_wait")] : ["warn", t("st_prep")] : v >= 99 ? ["red", t("st_full")] : ["", t("st_idle")];
    return `<tr><td><b>${id}</b>${id === r.area[k] ? ` 🚑` : ""}</td><td><span class="tag ${c}">${s}</span></td><td class="g"><div class="pb"><i style="width:${v}%;background:${v > 85 ? "var(--red)" : "var(--ok)"}"></i></div></td><td>${v}% ${t("busyw")}</td></tr>`; }).join("")}</tbody></table>`;
}

/* ---------- watchers: messages of the trip, sorted by who noticed ---------- */
const WATCHERS = [["signal", "w_sig", "📶", "var(--info)"], ["computer", "w_comp", "🖥", "var(--warn)"], ["planner", "w_plan", "★", "var(--ok)"]];
function netWatchers() {
  return `<div class="panel2 team"><p class="teamh">${t("w_rules")}</p><div class="avs three">${WATCHERS.map(([k, n, ic, c]) => `<div class="av" id="wn_${k}"><span class="face" style="background:${c}">${ic}</span><b>${t(n)}</b><div class="bubble" id="wb_${k}"></div></div>`).join("")}</div></div>
    <div class="panel2 wlist grow"><h3>${t("w_did")}</h3><div id="wcases"></div></div>`;
}
function drawWatchers(r, k, ev) {
  WATCHERS.forEach(([w]) => { const e = ev.filter(x => x.who === w).pop(); $("#wb_" + w).textContent = e ? e.text : t("w_none2"); $("#wn_" + w).classList.toggle("act", !!e && k - e.t < 8); });
  $("#wcases").innerHTML = [...ev].reverse().map(e => `<div class="evrow ${e.kind}"><time>${fmt(e.t)}</time><span>${{ ok: "✓", warn: "⚠", info: "•" }[e.kind]}</span><span>${esc(e.text)}</span></div>`).join("");
}

/* ---------- the AI agent: one recorded run with and without it ---------- */
function netAgent() {
  const A = N.agent; if (!A) return `<div class="pad"><p class="lead">…</p></div>`;
  const end = A.on.with.length, span = end - A.at, off = w => stops(A.on[w].slice(A.at)), x = k => 100 * (k - A.at) / span;
  const bar = w => { const on = A.on[w]; let g = "", a = A.at; for (let i = A.at + 1; i <= end; i++) if (i === end || on[i] !== on[a]) { g += `<i class="${on[a] ? "" : "off"}" style="left:${x(a)}%;width:${x(i) - x(a)}%"></i>`; a = i; } return g; };
  const row = w => `<div class="orow"><div class="oname"><b>${t("ag1_" + w)}</b><small class="muted">${t("ag1_" + w + "_d", { s: A.on[w].lastIndexOf(0) + (w === "with" ? 0 : 1) - A.at, e: A.new_edge })}</small></div><div class="agbar">${bar(w)}<u style="left:${x(A.stop)}%"></u></div><div class="onum"><b>${off(w)} s</b><small class="muted">${t("ag1_off")}</small></div></div>`;
  const steps = [["ag1_s1", `“${esc(A.notice)}”`], ["ag1_s2", t("ag1_s2d", { e: esc(A.answer.edge), w: esc(A.answer.when) })], ["ag1_s3", t("ag1_s3d")], ["ag1_s4", t("ag1_s4d", { e: A.new_edge, p: A.start.with - A.at, s: A.switch.with - A.at })]];
  return `<div class="pad ag1"><h2>${t("ag1_t")}</h2><p class="lead2">${t("ag1_d")}</p>
  <div class="how">${steps.map(([k, v], i) => `<div class="box"><div class="num">${i + 1}</div><h3>${t(k)}</h3><p>${v}</p></div>`).join("")}</div>
  <h3 class="agh">${t("ag1_after", { e: A.edge })}</h3>${row("without")}${row("with")}
  <p class="muted agn">${t("ag1_all", { n: A.all_times.cases, a: A.all_times.without_s, b: A.all_times.with_s, g: A.all_times.better, q: A.all_times.same, w: A.all_times.worse })}</p>
  <div class="aiTip">${I.ok("var(--info)")}<span>${t("ag1_real", { m: esc(A.model), ms: (A.ms / 1000).toFixed(1) })}</span></div></div>`;
}

/* ---------- results of all trips ---------- */
const METHODS = [["today", "m_today"], ["always", "m_always"], ["mediedge", "m_ours"]];
function netCompare() {
  const R = N.results; if (!R) return `<div class="pad"><p class="lead">…</p></div>`;
  const top = Math.max(...METHODS.map(([m]) => R.methods[m].stop_s));
  return `<div class="pad nc"><h2>${t("cmp2_t")}</h2><p class="lead2">${t("cmp2_d", { n: R.trips.length, r: R.repeats })}</p>
  ${METHODS.map(([m, n]) => { const x = R.methods[m]; return `<div class="orow ${m === "mediedge" ? "ours" : ""}"><div class="oname"><b>${t(n)}</b><small class="muted">${t(n + "_d")}</small></div>
    <div class="cbar"><i style="width:${100 * x.stop_s / top}%"></i></div><div class="onum"><b>${x.stop_s} s</b><small class="muted">${t("per_trip")}</small></div></div>`; }).join("")}
  <div class="box" style="margin-top:14px;padding:6px 14px"><table class="trips"><thead><tr><th>${t("c_what")}</th><th>${t("k_nostop")}</th><th>${t("k_short")}</th><th>${t("k_moves")}</th><th>${t("k_waste")}</th></tr></thead><tbody>${METHODS.map(([m, n]) => { const x = R.methods[m]; return `<tr><td>${t(n)}</td><td>${x.no_stop}%</td><td>${x.only_switch}%</td><td>${x.moves}</td><td>${x.wasted}</td></tr>`; }).join("")}</tbody></table></div>
  <p class="muted" style="margin-top:12px">${t("cmp2_note", { p: R.prep_s, s: R.switch_s })}</p></div>`;
}
function netTrips() {
  const R = N.results; if (!R) return `<div class="pad"><p class="lead">…</p></div>`;
  return `<div class="pad" style="padding:18px 28px"><h2 style="font-size:1.6em">${t("tab_trips")}</h2><p class="lead">${t("trips2_note", { n: R.trips.length, r: R.repeats })}</p>
  <div class="box" style="padding:6px 14px;overflow:auto;max-height:560px"><table class="trips"><thead><tr><th>${t("from_l")}</th><th>${t("traffic_w")}</th><th>km</th><th>${t("k_time")}</th><th>${t("k_areas")}</th><th>${t("m_today")}</th><th>${t("m_ours")}</th></tr></thead><tbody>${R.trips.map(x => `<tr><td>${dirName(x)} <small class="muted">${x.id}</small></td><td>${t(x.traffic)}</td><td>${x.km}</td><td>${fmt(x.seconds)}</td><td>${x.areas}</td><td>${x.stop_s.today} s</td><td><b>${x.stop_s.mediedge} s</b></td></tr>`).join("")}</tbody></table></div></div>`;
}
function netHow() {
  return `<div class="pad" style="padding:22px 32px"><h2 style="font-size:1.7em">${t("how_t")}</h2>
  <div class="how">${[1, 2, 3, 4].map(i => `<div class="box"><div class="num">${i}</div><h3>${t("how" + i)}</h3><p class="muted" style="font-size:1.05em">${t("how" + i + "d")}</p></div>`).join("")}</div>
  <div class="aiTip" style="margin-top:18px">${I.ok("var(--info)")}<span>${t("how_note")}</span></div>
  <div class="box" style="margin-top:18px"><h3>${t("real_t")}</h3><p>${t("real_d")}</p></div></div>`;
}
