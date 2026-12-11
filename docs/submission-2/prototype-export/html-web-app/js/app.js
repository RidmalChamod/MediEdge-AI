/* MediEdge AI prototype v2: screens, flow and the simulated network view. */
{
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const stage = $("#stage"), viewport = $("#viewport");
const fit = () => {
  const w = window.innerWidth, h = window.innerHeight, k = Math.min(w / 1280, h / 800);
  stage.style.width = (w / k) + "px"; stage.style.height = (h / k) + "px"; stage.style.transform = `scale(${k})`;
};
window.addEventListener("resize", fit);
const ro = new ResizeObserver(fit); ro.observe(viewport); fit();

/* ---------- state ---------- */
const S = {
  view: "welcome", hist: [], lang: "en", theme: "light", size: "large", sound: "on", settings: false,
  staff: null, amb: null, sev: "sev2", oxyOk: true, hosp: 0, notes: [], log: [], chat: [],
  trip: false, p: 0, speed: 1, ev: {}, alertOpen: false, alerts: 0, callFrom: "", callAt: 0, sent: false, toast: null,
  dialog: null, tripStart: 0, sim: { t: 0, playing: false, speed: 6, started: false, amb: "AMB-12", revK: -1, revAt: 0, revealing: false }, tab: "live"
};
const t = (k, vars) => { let s = (STR[S.lang] && STR[S.lang][k]) || STR.en[k] || k; if (vars) for (const v in vars) s = s.replace("{" + v + "}", vars[v]); return s; };
const clock = () => { const d = new Date(2026, 11, 11, 10, 44); d.setSeconds(d.getSeconds() + Math.round(S.p * 600)); return d.toTimeString().slice(0, 5); };

/* ---------- icons ---------- */
const I = {
  ok: c => `<svg class="ic" viewBox="0 0 24 24" style="color:${c || "var(--ok)"}"><circle cx="12" cy="12" r="11" fill="currentColor"/><path d="M7 12.5l3.2 3.2L17 9" stroke="#fff" stroke-width="2.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  warn: c => `<svg class="ic" viewBox="0 0 24 24" style="color:${c || "var(--warn)"}"><path d="M12 2L23 21H1z" fill="currentColor"/><rect x="10.8" y="8" width="2.4" height="7" rx="1.2" fill="#fff"/><circle cx="12" cy="17.6" r="1.4" fill="#fff"/></svg>`,
  bad: () => `<svg class="ic" viewBox="0 0 24 24" style="color:var(--red)"><circle cx="12" cy="12" r="11" fill="currentColor"/><rect x="10.6" y="5.5" width="2.8" height="8.5" rx="1.4" fill="#fff"/><circle cx="12" cy="17.4" r="1.6" fill="#fff"/></svg>`,
  cross: () => `<svg viewBox="0 0 24 24" width="20" height="20"><rect x="9" y="3" width="6" height="18" rx="1.5" fill="#fff"/><rect x="3" y="9" width="18" height="6" rx="1.5" fill="#fff"/></svg>`,
  gear: () => `<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3.2"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/></svg>`,
  sun: () => `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="4.5" fill="currentColor"/><path d="M12 1.5v3M12 19.5v3M1.5 12h3M19.5 12h3M4.6 4.6l2.1 2.1M17.3 17.3l2.1 2.1M4.6 19.4l2.1-2.1M17.3 6.7l2.1-2.1"/></svg>`,
  moon: () => `<svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><path d="M20 15.5A8.5 8.5 0 018.5 4a8.5 8.5 0 1011.5 11.5z"/></svg>`,
  lock: () => `<svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor"><rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 018 0v3" stroke="currentColor" stroke-width="2" fill="none"/></svg>`,
  phone: () => `<svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor"><path d="M6.6 10.8a15 15 0 006.6 6.6l2.2-2.2a1 1 0 011-.25 11.4 11.4 0 003.6.57 1 1 0 011 1V20a1 1 0 01-1 1A17 17 0 013 4a1 1 0 011-1h3.5a1 1 0 011 1 11.4 11.4 0 00.57 3.6 1 1 0 01-.25 1z"/></svg>`,
  ambulance: () => `<svg viewBox="0 0 120 70" width="170" height="100"><rect x="6" y="16" width="70" height="38" rx="6" fill="var(--bg)" stroke="var(--ink)" stroke-width="3"/><path d="M76 26h20l14 14v14H76z" fill="var(--bg)" stroke="var(--ink)" stroke-width="3"/><rect x="82" y="30" width="14" height="10" rx="2" fill="var(--surf2)"/><rect x="34" y="26" width="8" height="20" fill="var(--red)"/><rect x="28" y="32" width="20" height="8" fill="var(--red)"/><circle cx="26" cy="56" r="8" fill="var(--ink)"/><circle cx="92" cy="56" r="8" fill="var(--ink)"/><rect x="30" y="8" width="16" height="8" rx="2" fill="var(--red)"/></svg>`,
  tower: () => `<svg viewBox="0 0 120 70" width="170" height="100"><path d="M60 14L46 66h28z" fill="none" stroke="var(--ink)" stroke-width="3"/><path d="M52 40h16M49 52h22" stroke="var(--ink)" stroke-width="3"/><circle cx="60" cy="12" r="5" fill="var(--red)"/><path d="M44 4a24 24 0 000 18M76 4a24 24 0 010 18M36 0a34 34 0 000 26M84 0a34 34 0 010 26" stroke="var(--red)" stroke-width="3" fill="none"/><rect x="88" y="40" width="26" height="26" rx="4" fill="var(--bg)" stroke="var(--ink)" stroke-width="3"/><path d="M94 48h14M94 54h14M94 60h8" stroke="var(--ink)" stroke-width="2"/></svg>`
};

/* ---------- sound ---------- */
let ac = null;
function beep(n = 1, f = 880) {
  if (S.sound !== "on") { try { navigator.vibrate && navigator.vibrate([200, 100, 200]); } catch (e) {} return; }
  try {
    ac = ac || new (window.AudioContext || window.webkitAudioContext)();
    for (let i = 0; i < n; i++) {
      const o = ac.createOscillator(), g = ac.createGain(), at = ac.currentTime + i * .28;
      o.frequency.value = f; o.connect(g); g.connect(ac.destination);
      g.gain.setValueAtTime(.0001, at); g.gain.exponentialRampToValueAtTime(.22, at + .02); g.gain.exponentialRampToValueAtTime(.0001, at + .22);
      o.start(at); o.stop(at + .24);
    }
  } catch (e) {}
}

/* ---------- navigation ---------- */
const TITLES = { welcome: "Choose view", start: "01 Start work", ready: "02 Ready for a call", call: "03 Emergency call", check: "04 Check the patient", sensor: "04b Sensor help", care: "05 Patient care", hosp: "06 Call a hospital", calling: "06b On the call", ai: "07 AI helper", note: "08 Add a note", report: "09 Patient report", done: "10 Patient handed over", net: "N Network monitor" };
function go(v, push = true) { if (push && S.view !== v) S.hist.push(S.view); S.view = v; S.settings = false; S.dialog = null; render(true); }
function back() { if (S.settings) { S.settings = false; render(); return; } if (S.hist.length) { S.view = S.hist.pop(); S.dialog = null; render(true); } }

/* ---------- top bar ---------- */
function topbar() {
  const crew = S.view !== "welcome" && S.view !== "net";
  const who = S.view === "net" ? "Network & AI control room" : S.staff ? `${S.staff.name} · ${S.amb ? S.amb.name : ""}` : "";
  const weak = S.trip && S.p > .6 && S.p < .7;
  const pill = crew && S.trip ? `<span class="pillx ${weak ? "warn" : ""}" id="aiPill"><span class="dot"></span>${weak ? t("ai_local") : t("ai_on")}</span>` : "";
  const bk = crew && S.hist.length && !["ready", "done"].includes(S.view) ? `<button type="button" class="topback" data-act="back" aria-label="${t("back_btn")}">← ${t("back_btn")}</button>` : "";
  return `<div class="top">${bk}
    <div class="logo"><i>${I.cross()}</i>MediEdge AI</div>
    <span class="who">${esc(who)}</span>${pill}
    <div class="seg" role="group" aria-label="Language">${[["en", "EN"], ["si", "සිංහල"], ["ta", "தமிழ்"]].map(([k, l]) => `<button type="button" data-lang="${k}" aria-pressed="${S.lang === k}">${l}</button>`).join("")}</div>
    <div class="seg" role="group" aria-label="${t("theme")}"><button type="button" class="themeb" data-set="theme" data-val="light" aria-pressed="${S.theme === "light"}">${I.sun()}${t("day")}</button><button type="button" class="themeb" data-set="theme" data-val="dark" aria-pressed="${S.theme === "dark"}">${I.moon()}${t("night")}</button></div>
    <button class="icb" type="button" data-act="settings" aria-label="${t("settings")}">${I.gear()}</button>
  </div>`;
}

/* ---------- screens ---------- */
const V = {};
V.welcome = () => `<div class="center"><h2>${t("welcome_t")}</h2><p class="lead">${t("welcome_l")}</p>
  <div class="roles">
    <button class="role" type="button" data-act="role-crew"><div class="art">${I.ambulance()}</div><b>${t("role_crew")}</b><span class="muted">${t("role_crew_d")}</span></button>
    <button class="role" type="button" data-act="role-net"><div class="art">${I.tower()}</div><b>${t("role_net")}</b><span class="muted">${t("role_net_d")}</span></button>
  </div></div>`;

V.start = () => `<div class="center"><form class="box form" id="startForm" novalidate>
  <h2 style="text-align:center">${t("start_t")}</h2><p class="lead" style="text-align:center">${t("start_l")}</p>
  ${combo("staff", t("f_name"), t("f_name_h"), S.staff)}
  ${combo("amb", t("f_amb"), t("f_amb_h"), S.amb)}
  <p class="err" id="startErr" role="alert"></p>
  <button class="btn" type="submit" style="width:100%">${t("start_btn")}</button></form></div>`;
function combo(key, label, hint, chosen) {
  return `<label class="field"><span>${label}<small>${hint}</small></span>
    <input class="input" id="in-${key}" data-combo="${key}" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="list-${key}" value="${chosen ? esc(chosen.name + " · " + chosen.id) : ""}" placeholder="${hint}">
    <div class="list" id="list-${key}" role="listbox" hidden></div>
    <div class="chosen" id="ch-${key}" ${chosen ? "" : "hidden"}>${I.ok()}<span>${chosen ? esc(chosen.name + " · " + chosen.id) : ""}</span></div></label>`;
}

V.ready = () => `<div class="center"><h2>${t("ready_t")}</h2><p class="lead">${t("ready_l")}</p>
  <div class="checks">${[["chk_net", "chk_net_d"], ["chk_ai", "chk_ai_d"], ["chk_sens", "chk_sens_d"]].map(([a, b]) => `<div class="box">${I.ok()}<div><b>${t(a)}</b><div class="muted">${t(b)}</div></div></div>`).join("")}</div>
  <div id="callSlot"><p class="muted" style="font-size:1.2em">${t("waiting")}</p></div></div>`;

V.call = () => { const h = DATA.hospitals;
  return `<div class="pad"><h2>${t("call_t")}</h2><p class="lead">${t("call_l")}</p>
  <div class="cols"><div class="facts">
    <div class="fact"><span>${t("what")}</span><b>${t("what_v")}</b></div>
    <div class="fact"><span>${t("where")}</span><b>${t("where_v")}</b></div>
    <div class="fact"><span>${t("to_hosp")}</span><select class="select" id="hospSel">${h.slice(0, 3).map((x, i) => `<option value="${i}" ${i === S.hosp ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select></div>
    <div class="fact"><span>${t("time")}</span><b>${t("time_v")}</b></div>
  </div><div class="map"><div class="cap">${t("route")}</div>${routeSvg(420, 300, 0)}</div></div>
  <div class="actions"><button class="btn" type="button" data-act="accept" style="width:440px">${t("go_pt")}</button><button class="btn line" type="button" data-act="cant" style="width:360px">${t("cant")}</button></div></div>`; };

V.check = () => `<div class="pad"><h2>${t("check_t")}</h2><p class="lead">${t("check_l")}</p>
  <div class="sensors">${[["s_heart", true], ["s_oxy", S.oxyOk], ["s_bp", true]].map(([k, ok]) => `<div class="sensor">${ok ? I.ok() : I.warn()}<div><b>${t(k)}</b><span class="${ok ? "ok" : "warn"}">${ok ? t("working") : t("not_found")}</span></div></div>`).join("")}</div>
  <h3>${t("how_serious")}</h3>
  <div class="sev" role="group" aria-label="${t("how_serious")}">${[["sev1", "var(--red)"], ["sev2", "var(--warn)"], ["sev3", "var(--info)"], ["sev4", "var(--sub)"]].map(([k, c]) => `<button type="button" data-sev="${k}" style="--c:${c}" aria-pressed="${S.sev === k}"><b>${t(k)}</b><span class="muted">${t(k + "d")}</span></button>`).join("")}</div>
  <div class="aiTip">${I.ok("var(--info)")}<span>${t("ai_suggests")}</span></div>
  <div class="actions"><button class="btn" type="button" data-act="startcare" style="width:440px">${t("start_care")}</button><button class="btn line" type="button" data-act="sensorhelp" style="width:380px">${t("sensor_help")}</button></div></div>`;

V.sensor = () => `<div class="center"><div class="box" style="width:900px;text-align:left;border:3px solid var(--warn);padding:34px 44px">
  <h2 style="display:flex;gap:14px;align-items:center">${I.warn()}${t("sens_t")}</h2>
  <ol style="font-size:1.25em;line-height:1.7;margin:18px 0"><li>${t("sens_1")}</li><li>${t("sens_2")}</li></ol><p class="muted" style="font-size:1.1em">${t("sens_3")}</p>
  <div class="row" style="margin-top:22px"><button class="btn" type="button" data-act="retry" style="width:340px">${t("try_again")}</button><button class="btn line" type="button" data-act="nooxy" style="width:420px">${t("without")}</button></div></div></div>`;

V.care = () => `<div class="care">
  <div class="ptline"><b>${t("r_pt")}: ${t("what_v")}</b><span class="tag" id="sevTag">${t(S.sev)}</span></div>
  <div class="banner" id="weakBanner" hidden>${I.warn()}<span>${t("weak")}</span></div>
  <div class="vit">
    ${vitalBox("vHR", "v_hr", "bpm")}${vitalBox("vOX", "v_oxy", "%")}${vitalBox("vBP", "v_bp", "")}${vitalBox("vBR", "v_br", "/min")}
    <div class="wave"><span class="l">${t("ecg")}</span><svg viewBox="0 0 1200 118" preserveAspectRatio="none">${ecgPath()}</svg></div>
  </div>
  <div class="side">
    <div class="helper"><h3>${I.ok("var(--info)")}${t("helper_t")}</h3><ul id="helperList"></ul><div class="small">${t("helper_small")}</div></div>
    <div class="map"><div class="cap">${t("route")} · ${esc(DATA.hospitals[S.hosp].name.split("·")[0])}</div><div id="careMap"></div><b id="careEta"></b></div>
  </div></div>
  <div class="dock">
    <button class="btn dark" type="button" data-go="ai">${t("d_ask")}</button>
    <button class="btn line" type="button" data-act="callhosp">${I.phone()}${t("d_call")}</button>
    <button class="btn line" type="button" data-go="note">${t("d_note")}</button>
    <button class="btn" type="button" data-act="arrive" id="arriveBtn">${t("d_arrive")}</button>
  </div>
  <div id="toastSlot"></div>
  <div id="alertSlot"></div>`;
const vitalBox = (id, k, unit) => `<div class="v" id="${id}"><div class="l">${t(k)}</div><div class="s"></div><div class="n"><span></span><small>${unit}</small></div></div>`;
function ecgPath() { let d = ""; for (let i = 0; i < 16; i++) { const s = 75, x = i * s, b = 74; d += `${i ? "L" : "M"}${x},${b} L${x + s * .3},${b} L${x + s * .36},${b - 9} L${x + s * .42},${b} L${x + s * .5},${b} L${x + s * .54},${b + 12} L${x + s * .58},${b - 58} L${x + s * .62},${b + 22} L${x + s * .66},${b} L${x + s * .8},${b - 12} L${x + s * .92},${b} `; } return `<path d="${d}" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round"/>`; }
function routeSvg(w, h, p) {
  const pts = [[.05, .88], [.22, .78], [.3, .5], [.55, .42], [.78, .3], [.92, .12]].map(([x, y]) => [x * w, y * h]);
  const d = "M" + pts.map(q => q.join(",")).join(" L");
  let streets = ""; for (let i = 1; i < 6; i++) streets += `<line x1="0" y1="${i * h / 6}" x2="${w}" y2="${i * h / 6 - 10}" stroke="var(--line)" stroke-width="6"/>`;
  return `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" data-p="${p}"><rect width="${w}" height="${h}" rx="10" fill="var(--bg)"/>${streets}<path d="${d}" fill="none" stroke="var(--red)" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
    <rect x="${pts[5][0] - 14}" y="${pts[5][1] - 14}" width="28" height="28" rx="6" fill="var(--red)"/><path d="M${pts[5][0] - 2} ${pts[5][1] - 8}h4v6h6v4h-6v6h-4v-6h-6v-4h6z" fill="#fff"/>
    <circle class="me" r="11" fill="var(--ink)" stroke="var(--bg)" stroke-width="4"/></svg>`;
}
function placeDot(svg, p) { const path = svg.querySelector("path"), c = svg.querySelector(".me"); if (!path || !c) return; const L = path.getTotalLength(), q = path.getPointAtLength(L * Math.min(.98, Math.max(0, p))); c.setAttribute("cx", q.x); c.setAttribute("cy", q.y); }

V.hosp = () => `<div class="pad"><h2>${t("hosp_t")}</h2><p class="lead">${t("hosp_l")}</p>
  <div class="hosp">${DATA.hospitals.map((h, i) => `<div class="h"><b>${esc(h.name)}</b><span class="muted">${h.km ? h.km + " km " + t("away") : ""}</span><span class="muted">${I.phone()} ${esc(h.phone)}</span><button class="btn sm" type="button" data-call="${i}">${t("call_btn")}</button></div>`).join("")}</div>
  <div class="actions"><button class="btn line" type="button" data-act="back" style="width:360px">${t("back_care")}</button></div></div>`;
V.calling = () => { const h = DATA.hospitals[S.callTo || 0];
  return `<div class="center"><div class="box" style="width:760px;padding:36px"><h2>${esc(h.name)}</h2><p class="lead">${I.phone()} ${esc(h.phone)}</p>
  <div class="callring" id="callTimer">${t("calling")}</div><p class="muted" style="font-size:1.1em">${t("call_share")}</p>
  <button class="btn" type="button" data-act="endcall" style="width:400px;margin-top:12px">${t("end_call")}</button></div></div>`; };

V.ai = () => `<div class="pad" style="padding-bottom:20px"><h2>${t("ai_t")}</h2><p class="lead">${t("ai_l")}</p>
  <div class="chat" id="chat">${S.chat.map(m => `<div class="msg ${m.who}">${esc(m.text)}</div>`).join("") || `<div class="msg ai">${esc(t("helper_t"))}: ${esc(t("h1"))}</div>`}</div>
  <div class="chips">${["ai_q1", "ai_q2", "ai_q3"].map(k => `<button class="chip" type="button" data-q="${k}">${t(k)}</button>`).join("")}</div>
  <form class="ask" id="askForm"><input class="input" id="askIn" placeholder="${t("ai_ph")}" autocomplete="off"><button class="btn dark" type="submit" style="width:160px">${t("send")}</button><button class="btn line" type="button" data-act="back" style="width:280px">${t("back_care")}</button></form>
  <p class="muted" style="margin:8px 0 0">${t("helper_small")}</p></div>`;

V.note = () => `<div class="pad"><h2>${t("note_t")}</h2><p class="lead">${t("note_l")}</p>
  <div class="chips" style="margin-top:20px">${["n1", "n2", "n3", "n4"].map(k => `<button class="chip" type="button" data-note="${k}">${t(k)}</button>`).join("")}</div>
  <textarea class="input" id="noteIn" placeholder="${t("note_ph")}"></textarea>
  <div class="actions"><button class="btn" type="button" data-act="savenote" style="width:360px">${t("save_note")}</button><button class="btn line" type="button" data-act="back" style="width:320px">${t("back_care")}</button></div></div>`;

V.report = () => { const h = DATA.hospitals[S.hosp];
  const notes = S.notes.length ? `<ul>${S.notes.map(n => `<li><b>${n.time}</b> · ${esc(n.text)} <span class="muted">(${esc(n.by)})</span></li>`).join("")}</ul>` : `<p class="muted">${t("no_notes")}</p>`;
  const sec = (k, body, locked = true) => `<div class="sec"><h3>${t(k)}${locked ? `<span class="lock">${I.lock()}${t("locked")}</span>` : ""}</h3><p>${body}</p></div>`;
  return `<div class="pad" style="padding:20px 32px"><h2>${t("rep_t")}</h2><p class="lead">${t("rep_l")}</p>
  <div class="rep">
    ${sec("r_pt", `${esc(t("what_v"))} · ${esc(t(S.sev))}`)}
    ${sec("r_vit", S.oxyOk ? "Heartbeat 112 → 104 · Oxygen 86% → 95% after oxygen · Blood pressure 138/86" : "Heartbeat 112 → 138 → 108 · Oxygen: no sensor · Blood pressure 138/86")}
    ${sec("r_alerts", S.alerts ? `${S.alerts} · ${S.oxyOk ? esc(t("alert_t")) : esc(t("alert_hr_t"))}` : "0")}
    ${sec("r_care", S.log.length ? S.log.map(esc).join(" · ") : "—")}
    <div class="sec notes"><h3>${t("r_notes")}</h3>${notes}</div>
  </div>
  ${S.sent ? `<div class="okmsg" style="margin-top:12px">${I.ok()}<span>${esc(t("sent_ok", { h: h.name }))}</span></div>` : ""}
  <div class="actions" style="margin-top:14px">
    ${S.sent ? `<button class="btn" type="button" data-act="finish" style="width:400px">${t("finish")}</button>` :
      `<select class="select" id="sendSel" style="width:360px;height:68px" aria-label="${t("to_hosp")}">${DATA.hospitals.slice(0, 3).map((x, i) => `<option value="${i}" ${i === S.hosp ? "selected" : ""}>${esc(x.name.split("·")[0])}</option>`).join("")}</select><button class="btn" type="button" data-act="send" style="width:300px">${t("send_hosp")}</button>`}
    <button class="btn line" type="button" data-act="pdf" style="width:230px">${t("pdf")}</button>
    <button class="btn line" type="button" data-go="note" style="width:230px">${t("add_note")}</button>
  </div></div>`; };

V.done = () => `<div class="center">${I.ok().replace('class="ic"', 'class="ic" style="width:96px;height:96px;color:var(--ok)"')}
  <h2 style="margin-top:16px">${t("done_t")}</h2><p class="lead">${esc(t("done_l", { h: DATA.hospitals[S.hosp].name }))}</p>
  <div class="stats">
    <div class="box"><b>14 min</b><span class="muted">${t("k_time")}</span></div>
    <div class="box"><b>${S.alerts}</b><span class="muted">${t("k_alerts")}</span></div>
    <div class="box"><b style="color:var(--ok)">100%</b><span class="muted">${t("k_ai")}</span></div>
    <div class="box"><b style="color:var(--ok)">0 s</b><span class="muted">${t("k_break")}</span></div>
  </div><button class="btn" type="button" data-act="nexttrip" style="width:440px">${t("next_trip")}</button></div>`;

/* ---------- network monitor ---------- */
/* ---------- network monitor (control room) ---------- */
const NTABS = ["live", "health", "agents", "compare", "trips", "how"];
V.net = () => `<div class="tabs" role="tablist">${NTABS.map(k => `<button type="button" role="tab" data-tab="${k}" aria-selected="${S.tab === k}">${t("tab_" + k)}</button>`).join("")}</div>${
  S.tab === "live" ? netLive() : S.tab === "health" ? netHealth() : S.tab === "agents" ? netAgents() : S.tab === "compare" ? netCompare() : S.tab === "trips" ? netTrips() : netHow()}`;
const SIMTABS = ["live", "health", "agents"];
const cap1 = x => x.charAt(0).toUpperCase() + x.slice(1);
const fmt = s => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const WHO = { sys: ["System", "var(--sub)"], dec: ["Decision", "var(--info)"], k8s: ["Kubernetes", "var(--ink)"], med: ["Medical agent", "var(--red)"], net: ["Network agent", "var(--info)"], res: ["Resource agent", "var(--warn)"], coord: ["Coordinator", "var(--ok)"] };

/* ---------- network view v4: trip setup, sequential decisions, timeline, AI watchers, other ways ---------- */
const NFROM = [["borella", "Borella (north-west of the study area)", true], ["maradana", "Maradana", false], ["dematagoda", "Dematagoda", false], ["kirulapone", "Kirulapone", false]];
const NTO = [["nhsl", "National Hospital · Accident Service (Gate 1)", true], ["sjgh", "Sri Jayewardenepura General Hospital", false], ["csth", "Colombo South Teaching Hospital", false]];

function playerBar() {
  const amb = DATA.ambulances.find(a => a.name === S.sim.amb) || DATA.ambulances[0];
  const done = S.sim.t >= NET.T;
  return `<div class="nbar2">
    <div class="tripl"><span class="muted small">${t("watching")}</span><b>${amb.name} · Borella → National Hospital</b></div>
    <div class="ctrl">
      <button class="play" type="button" data-act="simplay" id="simPlay">${done ? t("again") : S.sim.playing ? t("pause") : t("cont")}</button>
      <label class="muted small">${t("speed")} <select class="select" id="simSpeed">${[[3, t("sp_slow")], [6, t("sp_norm")], [12, t("sp_fast")]].map(([v, l]) => `<option value="${v}" ${S.sim.speed === v ? "selected" : ""}>${l}</option>`).join("")}</select></label>
      <button type="button" class="ghost" data-act="simstop">${t("stop_trip")}</button>
    </div>
    <div class="tprog"><div class="row"><small class="muted">${t("trip_prog")}</small><small id="simTime"></small></div><input type="range" id="simSeek" min="0" max="${NET.T}" step="1" value="${Math.round(S.sim.t)}" aria-label="Trip time"></div>
    <div class="prio" id="prio"></div></div>
    <div class="story2"><span class="lbl">${t("now_t")}</span><b id="story">—</b></div>`;
}

function netSetup() {
  const sel = (id, list) => `<select class="select big" id="${id}">${list.map(([v, l, on]) => `<option value="${v}" ${on ? "" : "disabled"}>${l}${on ? "" : " · " + t("later")}</option>`).join("")}</select>`;
  return `<div class="setup"><div class="panel2 sbox">
    <h2>${t("setup_t")}</h2><p class="muted">${t("setup_d")}</p>
    <label>${t("amb_l")}<select class="select big" id="simAmb">${DATA.ambulances.map(a => `<option value="${a.name}" ${a.name === S.sim.amb ? "selected" : ""}>${a.name} · ${a.id}</option>`).join("")}</select></label>
    <label>${t("from_l")}${sel("simFrom", NFROM)}</label>
    <label>${t("to_l")}${sel("simTo", NTO)}</label>
    <button class="btn red big" type="button" data-act="simstart">▶ ${t("start_mon")}</button>
    <p class="muted small">${t("one_route")}</p></div>
    <div class="panel2 spre"><h3>${t("route_pre")}</h3><svg viewBox="0 0 387 413" id="preMap"></svg><p class="muted small">3.6 km · ~9.6 min · 6 ${t("tw_changes")}</p></div></div>`;
}

const needTrip = body => S.sim.started ? body() : netSetup();

function netLive() {
  return needTrip(() => `<div class="v4">${playerBar()}
  <div class="v5main">
    <div class="panel2 bigmap"><div class="mapcall" id="mapcall"></div><svg viewBox="0 0 387 413" id="netMap" preserveAspectRatio="xMidYMid meet" role="img" aria-label="${t("map2_t")}"></svg>
      <div class="legend"><span><i class="lr"></i>${t("lg_route")}</span><span><i class="lg"></i>${t("lg_serving")}</span><span><i class="la"></i>${t("lg_next")}</span><span><i class="lc"></i>${t("lg_comp")}</span><span><i class="lb"></i>${t("lg_copy")}</span></div></div>
    <div class="v5right">
      <div class="panel2 steps5" id="snext"></div>
      <div class="panel2 tl"><div class="tlh"><b>${t("tl_t")}</b></div><div class="chips" id="tlchips"></div><svg viewBox="0 0 600 154" id="tlsvg" preserveAspectRatio="xMidYMid meet"></svg></div>
    </div>
  </div></div>`);
}

function netAgents() {
  return needTrip(() => `<div class="v4">${playerBar()}
  <div class="panel2 team"><p class="teamh">${t("w_short")}</p>
    <div class="avs">
      ${[["med", "w_pat", "♥", "var(--red)"], ["net", "w_sig", "📶", "var(--info)"], ["res", "w_comp", "🖥", "var(--warn)"]].map(([k, n, ic, c]) => `<div class="av" id="wn_${k}"><span class="face" style="background:${c}">${ic}</span><b>${t(n)}</b><div class="bubble" id="wb_${k}"></div></div>`).join("")}
      <div class="avarrow">➜</div>
      <div class="av lead" id="wn_coord"><span class="face" style="background:var(--ok)">★</span><b>${t("w_lead")}</b><div class="bubble" id="wb_coord"></div></div>
    </div></div>
  <div class="panel2 wlist"><h3>${t("w_did")}</h3><div id="wcases"></div></div>
  </div>`);
}

function stepsFor(h, k, tt, n) {
  const now = performance.now();
  if (tt < h.pred) { S.sim.revealing = false; return { shown: 0 }; }
  if (S.sim.revK !== k) { S.sim.revK = k; S.sim.revAt = now; }
  const el = now - S.sim.revAt, STEP = 1800;
  const shown = Math.min(3, Math.floor(el / STEP) + 1), think = el % STEP < 800 && Math.floor(el / STEP) < 3;
  S.sim.revealing = shown < 3 || think;
  return { shown, think };
}

function drawLive(tt, n, h, evs) {
  const T = NET.T, amb = routeAt(tt / T), k = h ? NET.HO.indexOf(h) : -1;
  const st = h ? stepsFor(h, k, tt, n) : { shown: 3 }, stg = h ? NET.stage(h, tt) : null;
  const decided = h && st.shown === 3 && !st.think;
  const copying = h && !h.same && decided && tt >= h.start && stg.i < 5, ready = h && !h.same && decided && stg.i === 5;
  // ---------- map ----------
  const P = id => { const s = SITE[id]; return PX(s[2], s[3]); };
  let m = `<defs><marker id="arw" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--info)"/></marker></defs>`;
  m += `<image href="img/colombo-roads.png" x="0" y="0" width="387" height="413" class="roads"/>`;
  const done = Math.max(0, Math.min(1, tt / T)), cut = Math.max(1, Math.floor(done * (RPX.length - 1)) + 1);
  m += `<polyline points="${RPX.map(p => p.map(v => v.toFixed(1)).join(",")).join(" ")}" fill="none" stroke="var(--red)" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" opacity=".35"/>`;
  m += `<polyline points="${[...RPX.slice(0, cut), amb].map(p => p.map(v => v.toFixed(1)).join(",")).join(" ")}" fill="none" stroke="var(--red)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>`;
  const hosp = PX(6.918915, 79.867364);
  m += `<g transform="translate(${hosp[0] + 8},${hosp[1] - 4})"><rect width="22" height="22" rx="5" fill="var(--red)"/><rect x="8.5" y="3.5" width="5" height="15" fill="#fff"/><rect x="3.5" y="8.5" width="15" height="5" fill="#fff"/></g>`;
  // towers and their computers
  const aiAt = n.isWeak ? null : n.server.replace("E-", "");
  const target = h && !h.same ? h.server.replace("E-", "") : null;
  ROUTE_SITES.forEach(id => {
    const [x, y] = P(id), serving = id === n.tower, isNext = h && id === h.to && st.shown >= 1 && !st.think;
    const col = serving ? "var(--ok)" : isNext ? "var(--warn)" : "var(--sub)";
    m += `<path d="M${x} ${y - 9}l7.5 13h-15z" fill="${serving || isNext ? col : "var(--bg)"}" stroke="${col}" stroke-width="2.2"/>`;
    if (serving || isNext) m += `<text x="${x - 10}" y="${y - 10}" font-size="11" font-weight="700" fill="${col}" text-anchor="end">${id}${isNext ? " · " + Math.round(h.cands[0][1] * 100) + "%" : ""}</text>`;
    if (serving && !n.isWeak) m += `<line x1="${x}" y1="${y}" x2="${amb[0]}" y2="${amb[1]}" stroke="var(--ok)" stroke-width="2.5" stroke-dasharray="5 4"/>`;
  });
  const comp = (id, fill, txt, ring) => { const [x, y] = P(id); return `<g transform="translate(${x + 8},${y - 2})"><rect width="26" height="17" rx="4" fill="${fill}" stroke="var(--bg)" stroke-width="1.5"/><text x="13" y="12.5" font-size="9.5" font-weight="700" fill="#fff" text-anchor="middle">${txt}</text>${ring || ""}</g>`; };
  if (aiAt && SITE[aiAt]) m += comp(aiAt, "var(--ok)", "AI");
  if (target && decided) {
    const [ax, ay] = aiAt ? P(aiAt) : amb, [bx, by] = P(target), mx = (ax + bx) / 2 + 30, my = (ay + by) / 2 - 10;
    if (copying) m += `<path d="M${ax + 34} ${ay + 6} Q${mx} ${my} ${bx + 8} ${by + 4}" fill="none" stroke="var(--info)" stroke-width="2.5" stroke-dasharray="5 5" marker-end="url(#arw)" class="flow"/>`;
    m += comp(target, ready ? "var(--info)" : copying ? "var(--info)" : "#9AA6BC", ready ? "✓" : copying ? Math.round(stg.f * 100) + "%" : "…");
    if (h.spare && tt >= h.start) m += comp(h.spare, "#9AA6BC", stg.i === 5 ? "✓" : "…");
  }
  if (n.isWeak) m += `<circle cx="${amb[0]}" cy="${amb[1]}" r="24" fill="none" stroke="var(--warn)" stroke-width="2.5" stroke-dasharray="4 3"/>`;
  m += `<g transform="translate(${amb[0] - 14},${amb[1] - 10})"><rect width="28" height="20" rx="5" fill="var(--ink)" stroke="var(--bg)" stroke-width="2"/><rect x="11.5" y="4" width="5" height="12" fill="var(--red)"/><rect x="8" y="7.5" width="12" height="5" fill="var(--red)"/></g>`;
  $("#netMap").innerHTML = m;
  // callout on the map: one big sentence
  let call;
  if (!h) call = `✓ ${t("arrived")}`;
  else if (n.isWeak) call = `⚠ ${t("c_weak")}`;
  else if (tt < h.pred) call = `${t("c_conn", { a: n.tower })}`;
  else if (!decided) call = `${t("c_think")}`;
  else if (h.same) call = `✓ ${t("same_l", { a: h.server.replace("E-", "") })}`;
  else if (tt < h.start) call = `${t("c_wait", { a: h.server.replace("E-", ""), s: Math.ceil(h.start - tt) })}`;
  else if (copying) call = `${t("c_copy", { a: h.server.replace("E-", ""), p: Math.round(stg.f * 100) })}`;
  else call = `✓ ${t("c_ready", { a: h.server.replace("E-", ""), s: h.margin })}`;
  $("#mapcall").innerHTML = `<b>${call}</b>`;
  // ---------- 4 steps, one short line each ----------
  const box = $("#snext");
  if (!h) { S.sim.revealing = false; box.innerHTML = `<div class="sdone">${I.ok()}<b>${t("arrived")}</b><span class="muted">6 ${t("tw_changes")} · ${t("o_never")}</span><button class="btn red" type="button" data-act="simstop">${t("another")}</button></div>`; }
  else {
    const mod = NET.MODELS[h.model], pr = NET.priority(h.start), srv = h.server.replace("E-", "");
    const lines = [
      [t("d1"), `${t("lg_tower")} ${h.to} · ${Math.round(h.cands[0][1] * 100)}% ${t("sure")}${h.spare ? ` (+ ${h.spare})` : ""}`],
      [t("d2"), h.same ? t("same_s", { a: srv }) : `${t("comp_at")} ${srv} · ${h.servers[0][1]}% ${t("busyw")}`],
      [t("d3"), h.same ? t("nocopy") : `${mod.name} (${t(pr)}) · ${t("start_w")} ${fmt(h.start)}`],
      [t("d4"), ""],
    ];
    let html = `<div class="nxh"><span class="muted">${t("lg_next")} ${t("lg_tower").toLowerCase()}</span><b>${st.shown >= 1 && !(st.shown === 1 && st.think) ? h.to : "?"}</b><span class="cd">${fmt(Math.max(0, h.at - tt))}</span></div><ol class="s6">`;
    lines.forEach(([title, text], i) => {
      let state = "", body = "";
      if (i < 3) {
        if (st.shown > i + 1 || (st.shown === i + 1 && !st.think)) { state = "done"; body = text; }
        else if (st.shown === i + 1) { state = "now"; body = `<span class="dots"></span>`; }
      } else if (decided) {
        if (h.same) { state = "done"; body = t("already"); }
        else if (tt < h.start) { state = "now"; body = `${t("start_w")} ${fmt(h.start)}`; }
        else if (stg.i < 5) { state = "now"; body = `<span class="pbar in"><i style="width:${stg.f * 100}%"></i></span>${Math.round(stg.f * 100)}%`; }
        else { state = "done"; body = t("ready_early", { s: h.margin }); }
      }
      html += `<li class="${state}"><span class="sn">${state === "done" ? "✓" : i + 1}</span><b>${title}</b><span class="sv">${body}</span></li>`;
    });
    box.innerHTML = html + "</ol>";
  }
  // ---------- timeline ----------
  const X = s => 4 + s / T * 592, cutT = tt;
  const seg = (a, b, y, hgt, fill, label) => { if (a >= cutT) return ""; const bb = Math.min(b, cutT); return `<rect x="${X(a)}" y="${y}" width="${Math.max(0, X(bb) - X(a))}" height="${hgt}" rx="4" fill="${fill}"/>` + (X(bb) - X(a) > label.length * 6.6 + 8 ? `<text x="${X(a) + 6}" y="${y + hgt / 2 + 4.5}" font-size="11.5" font-weight="700" fill="#fff">${label}</text>` : ""); };
  let g = `<text x="4" y="13" font-size="12" fill="var(--sub)" font-weight="700">${t("lane1")}</text><text x="4" y="63" font-size="12" fill="var(--sub)" font-weight="700">${t("lane2")}</text><text x="4" y="113" font-size="12" fill="var(--sub)" font-weight="700">${t("lane3")}</text>`;
  [[0, 56, "M01"], [56, 178, "M09"], [178, 322, "M10"], [322, 348, "S21"], [348, 460, "M18"], [460, 540, "M25"], [540, 576, "M33"]].forEach(([a, b, id], i) => g += seg(a, b, 20, 24, i % 2 ? "#5B6472" : "#3F4652", id));
  [[0, 56, "M01", "c"], [56, 178, "M09", "c"], [178, 244, "M10", "c"], [244, 302, "M10", "u"], [302, 322, "M10", "f"], [322, 356, "M18", "f"], [356, 380, "amb", "n"], [380, 460, "M18", "f"], [460, 540, "M25", "f"], [540, 576, "M33", "f"]]
    .forEach(([a, b, id, md]) => g += seg(a, b, 70, 24, md === "n" ? "var(--warn)" : md === "u" ? "#4E9A68" : "var(--ok)", id === "amb" ? "Backup" : md === "u" ? "↑ " + t("m_full") : `${id} · ${md === "c" ? t("m_compact") : t("m_full")}`));
  NET.HO.filter(x => !x.same).forEach(x => { g += seg(x.start, x.ready, 120, 22, "var(--info)", `→ ${x.server.replace("E-", "")}`); if (cutT >= x.ready) g += `<text x="${X(x.ready) + 3}" y="136" font-size="14" fill="var(--ok)" font-weight="700">✓</text>`; });
  if (cutT >= 395) g += seg(395, 444, 140, 8, "#8AA4D6", "");
  NET.HO.forEach(x => { if (x.at <= cutT) g += `<line x1="${X(x.at)}" y1="18" x2="${X(x.at)}" y2="150" stroke="var(--ink)" stroke-width="1.5" stroke-dasharray="3 3" opacity=".55"/>`; });
  g += `<rect x="${X(cutT)}" y="16" width="${Math.max(0, 596 - X(cutT))}" height="136" fill="var(--surf2)" opacity=".5"/><line x1="${X(cutT)}" y1="16" x2="${X(cutT)}" y2="152" stroke="var(--red)" stroke-width="2.5"/>`;
  $("#tlsvg").innerHTML = g;
  const dn = NET.HO.filter(x => tt >= x.at);
  $("#tlchips").innerHTML = `<span class="tchip ok">${t("k_down")}: 0 s</span><span class="tchip">${t("today")}: ${dn.reduce((a, x) => a + NET.REACT[NET.HO.indexOf(x)], 0)} s</span><span class="tchip">${t("k_ready2")}: ${dn.filter(x => x.ready <= x.at).length}/${dn.length}</span><span class="tchip lg"><i style="background:var(--info)"></i>${t("lg_copy")}</span><span class="tchip lg"><i style="background:var(--warn)"></i>Backup</span>`;
}

const CASES = [
  { t: 118, w: ["res"], ic: "🖥", saw: "Computer at M17 is busy", dec: "skip it, use M10", ok: () => true },
  { t: 238, w: ["net", "res"], ic: "📶", saw: "Tower S21 is small and short", dec: "use the M18 computer for S21 and M18", ok: () => true },
  { t: 242, w: ["med"], ic: "♥", saw: "Oxygen falling: patient critical", dec: "switch to the full model", ok: tt => tt >= 302 },
  { t: 356, w: ["net"], ic: "📶", saw: "Weak signal", dec: "backup AI in the ambulance takes over", ok: tt => tt >= 380 },
  { t: 386, w: ["res"], ic: "🖥", saw: "Computer at M26 is very busy", dec: "prepare M25 and M24 instead", ok: tt => tt >= 460 },
  { t: 576, w: ["coord"], ic: "★", saw: "Trip done, all on time", dec: "score 94/100, saved for next trip", ok: () => true },
];
const BUB = { med: [[0, "Heartbeat and oxygen OK"], [242, "Oxygen falling!"], [302, "Patient on full model ✓"]], net: [[0, "Signal good"], [238, "S21 is a short stop"], [356, "Weak signal!"], [380, "Signal back ✓"]], res: [[0, "Computers OK"], [118, "M17 is busy"], [240, "S21 too small"], [386, "M26 is busy"]], coord: [[0, "All fine"], [118, "Skip M17"], [246, "Use M18 for both"], [244, "Full model now"], [356, "Backup AI on"], [386, "Prepare M25 + M24"], [576, "Score 94/100"]] };
function drawAgents(tt) {
  ["med", "net", "res", "coord"].forEach(k => {
    const msgs = BUB[k].filter(([a]) => tt >= a).sort((a, b) => a[0] - b[0]), last = msgs[msgs.length - 1];
    const fresh = last[0] > 0 && tt - last[0] < 25;
    const el = $("#wn_" + k); if (el) { el.classList.toggle("act", fresh && !/✓/.test(last[1])); el.classList.toggle("good", fresh && /✓/.test(last[1])); }
    const b = $("#wb_" + k); if (b) b.textContent = last[1];
  });
  const C = CASES.filter(c => tt >= c.t).reverse();
  $("#wcases").innerHTML = C.length ? C.map((c, i) => `<div class="wrow ${i ? "old" : ""}"><time>${fmt(c.t)}</time><span class="wi">${c.ic}</span><span class="saw">${c.saw}</span><span class="arr">➜</span><span class="wi">★</span><span class="dec">${c.dec}</span><span class="res ${c.ok(tt) ? "okc" : "warnc"}">${c.ok(tt) ? "✓ " + t("w_fixed") : "… " + t("w_working")}</span></div>`).join("") : `<p class="muted">${t("w_none")}</p>`;
}

function netHealth() {
  return needTrip(() => `<div class="v4">${playerBar()}<div class="v4h">
  <div class="panel2"><h3>${t("h_t")}</h3><div id="layers" class="slayers"></div></div>
  <div class="sright">
    <div class="panel2"><h3>${t("lane_t")}<span class="muted" id="laneN"></span></h3><div class="lane" id="lane"></div></div>
    <div class="panel2" id="nano"></div>
    <div class="panel2"><h3>${t("srv_t")}</h3><div id="srv"></div></div>
  </div></div></div>`);
}

const WATCH = [["med", "w_pat", "w_patd", "♥"], ["net", "w_sig", "w_sigd", "📶"], ["res", "w_comp", "w_compd", "🖥"]];
function netCompare() {
  const B = NET.BASELINES;
  const mm = s => s >= 60 ? `${Math.floor(s / 60)} min ${s % 60} s` : `${s} s`;
  const strip = b => {
    let g = "";
    NET.HO.forEach((h, i) => { const w = NET.REACT[i] * b.down / 256; if (w > 0) g += `<i style="left:${h.at / NET.T * 100}%;width:${w / NET.T * 100}%"></i>`; });
    return `<div class="strip">${g}</div>`;
  };
  return `<div class="pad nc"><h2>${t("o_t")}</h2><p class="lead2">${t("o_d")}</p>
  <div class="olegend"><span><i class="g"></i>${t("o_green")}</span><span><i class="r"></i>${t("o_red")}</span><span class="muted">| ${t("o_marks")}</span></div>
  ${B.map(b => `<div class="orow ${b.ours ? "ours" : ""}"><div class="oname"><b>${b.ours ? "MediEdge AI (ours)" : b.name}</b><small class="muted">${b.what}</small></div>${strip(b)}<div class="onum"><b style="color:${b.down ? "var(--red)" : "var(--ok)"}">${b.down ? t("o_stops") + " " + mm(b.down) : t("o_never")}</b><small class="muted">${t("o_ready")}: ${b.ready}% · ${t("k_acc")}: ${b.acc}%</small></div></div>`).join("")}
  <p class="muted small" style="margin-top:10px">${t("c_note")}</p></div>`;
}

/* ---------- drawing ---------- */
function drawPre() {
  const svg = $("#preMap"); if (!svg) return;
  let m = `<image href="img/colombo-roads.png" x="0" y="0" width="387" height="413" class="roads"/><polyline points="${RPX.map(p => p.map(v => v.toFixed(1)).join(",")).join(" ")}" fill="none" stroke="var(--red)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>`;
  const a = RPX[0], hp = PX(6.918915, 79.867364);
  m += `<circle cx="${a[0]}" cy="${a[1]}" r="9" fill="var(--ink)"/><text x="${a[0] + 14}" y="${a[1] + 5}" font-size="15" font-weight="700" fill="var(--ink)">Start</text>`;
  m += `<g transform="translate(${hp[0] + 6},${hp[1] - 2})"><rect width="24" height="24" rx="5" fill="var(--red)"/><rect x="9.5" y="4" width="5" height="16" fill="#fff"/><rect x="4" y="9.5" width="16" height="5" fill="#fff"/></g>`;
  svg.innerHTML = m;
}


function netTrips() {
  const rows = TRIPS.map((r, i) => `<tr><td>${i + 1}. ${r[0]}</td><td>${r[1]} km</td><td>${r[2]}</td><td style="color:${r[3] ? "var(--red)" : "var(--ok)"};font-weight:700">${r[3]} s</td><td>${r[4]}%</td><td style="color:var(--red)">${r[5]} s</td></tr>`).join("");
  const ok = TRIPS.filter(r => r[3] === 0).length;
  return `<div class="pad" style="padding:18px 28px"><h2 style="font-size:1.6em">${t("tab_trips")}</h2><p class="lead">${t("trips_note")}</p>
  <div class="cmp" style="max-width:820px;margin:14px 0"><div class="bar"><span>Trips with 0 s break</span><div class="t"><i style="width:${ok / TRIPS.length * 100}%;background:var(--ok)"></i></div><b>${Math.round(ok / TRIPS.length * 100)}%</b></div>
  <div class="bar"><span>${t("tgt")}</span><div class="t"><i style="width:95%;background:var(--ink)"></i></div><b>95%</b></div></div>
  <div class="box" style="padding:6px 14px;overflow:auto"><table class="trips"><thead><tr><th>Trip</th><th>Distance</th><th>Tower changes</th><th>${t("with")}: break</th><th>${t("k_ready")}</th><th>${t("wout")}: break</th></tr></thead><tbody>${rows}</tbody></table></div></div>`;
}
function netHow() {
  return `<div class="pad" style="padding:22px 32px"><h2 style="font-size:1.7em">${t("how_t")}</h2>
  <div class="how">${[1, 2, 3, 4].map(i => `<div class="box"><div class="num">${i}</div><h3>${t("how" + i)}</h3><p class="muted" style="font-size:1.05em">${t("how" + i + "d")}</p></div>`).join("")}</div>
  <div class="aiTip" style="margin-top:18px">${I.ok("var(--info)")}<span>${t("how_note")}</span></div>
  <div class="box" style="margin-top:18px"><h3>${t("cmp_t")}</h3><div class="cmp"><div class="bar"><span>${t("with")}</span><div class="t"><i style="width:2%;background:var(--ok)"></i></div><b>0 s</b></div><div class="bar"><span>${t("wout")}</span><div class="t"><i style="width:100%;background:var(--red)"></i></div><b>25–67 s</b></div></div></div></div>`;
}

/* ---------- map helpers (real Colombo coordinates) ---------- */
const PX = (la, lo) => [(lo - 79.8529) / 0.0362 * 766, (6.9364 - la) / 0.0362 * 716];
const RPX = GEO.route.map(p => PX(p[0], p[1]));
const RCUM = [0]; for (let i = 1; i < RPX.length; i++) RCUM.push(RCUM[i - 1] + Math.hypot(RPX[i][0] - RPX[i - 1][0], RPX[i][1] - RPX[i - 1][1]));
function routeAt(f) {
  const d = Math.max(0, Math.min(1, f)) * RCUM[RCUM.length - 1];
  for (let i = 1; i < RPX.length; i++) if (RCUM[i] >= d) { const r = (d - RCUM[i - 1]) / (RCUM[i] - RCUM[i - 1] || 1); return [RPX[i - 1][0] + (RPX[i][0] - RPX[i - 1][0]) * r, RPX[i - 1][1] + (RPX[i][1] - RPX[i - 1][1]) * r]; }
  return RPX[RPX.length - 1];
}
const SITE = {}; GEO.sites.forEach(s => SITE[s[0]] = s);
const ROUTE_SITES = ["M01", ...NET.HO.map(h => h.to)];

/* ---------- draw (called every tick while a sim tab is open) ---------- */
function drawNet() {
  if (S.view !== "net" || !SIMTABS.includes(S.tab)) return;
  if (!S.sim.started) { drawPre(); return; }
  const tt = S.sim.t, T = NET.T, n = NET.now(tt), h = n.next;
  // shared bar
  $("#simTime").textContent = `${fmt(tt)} / ${fmt(T)}`; $("#simSeek").value = Math.round(tt);
  const evs = NET.EV.filter(e => e.t <= tt);
  const lastSys = [...evs].reverse().find(e => ["sys", "dec", "k8s"].includes(e.who) || e.kind !== "info");
  $("#story").textContent = tt >= T ? NET.EV[NET.EV.length - 2].text : lastSys ? lastSys.text : "";
  const prC = { Critical: "var(--red)", High: "var(--warn)" }[n.pr] || "var(--info)";
  $("#prio").innerHTML = `<span class="muted small">${t("prio")}</span><b style="color:${prC}">${t(n.pr)}</b><small class="muted">${t("model")}: ${NET.MODELS[n.model].name}</small>`;
  if (S.tab === "live") drawLive(tt, n, h, evs);
  if (S.tab === "health") drawHealth(tt, n);
  if (S.tab === "agents") drawAgents(tt);
}

const LIC = { L0: "🚑", L1: "📶", L2: "📦", L3: "🧭", L4: "🧠", L5: "💬" };
function drawHealth(tt, n) {
  const r = NET.rsrp(tt), lane = NET.prb(tt), h = n.next;
  const busy = NET.HO.some(x => !x.same && tt >= x.start && tt < x.ready) || n.upgrading;
  const agentsBusy = NET.EV.some(e => ["med", "net", "res", "coord"].includes(e.who) && e.t <= tt && tt - e.t < 20);
  const L = [
    ["L5", "L5", agentsBusy ? "warn" : "ok", agentsBusy ? "Giving advice" : "Watching"],
    ["L4", "L4", "ok", h ? `Planning tower ${h.to}` : "Done"],
    ["L3", "L3", busy ? "warn" : "ok", busy ? "Getting AI ready" : "All fine"],
    ["L2", "L2", "ok", NET.MODELS[n.model].name],
    ["L1", "L1", n.isWeak ? "warn" : "ok", n.isWeak ? "Weak signal" : `Tower ${n.tower} · ${r.s > -85 ? "strong" : r.s > -100 ? "good" : "fair"} signal`],
    ["L0", "L0", "ok", `${Math.round(tt / NET.T * NET.KM * 10) / 10} / ${NET.KM} km`],
  ];
  $("#layers").innerHTML = L.map(([id, nm, st, val]) => `<div class="layer ${st}"><span class="lid">${LIC[id]}</span><b>${t(nm)}</b><span class="lval">${val}</span><span class="dot ${st}"></span></div>`).join("");
  $("#laneN").textContent = `${lane} / 15 ${t("in_use")}`;
  $("#lane").innerHTML = Array.from({ length: 15 }, (_, i) => `<i class="${i < lane ? (n.isWeak ? "w" : "u") : ""}"></i>`).join("");
  $("#nano").innerHTML = `<div class="nanoin">${n.isWeak ? I.warn() : I.ok("var(--sub)")}<div><b>${t("nano_t")}</b><div class="${n.isWeak ? "warnc" : "muted"}">${n.isWeak ? t("nano_on") : t("nano_off")}</div></div></div>`;
  const rows = NET.SERVERS.map(id => [id, NET.serverState(id, tt)]).filter(([, s]) => s.st !== "Idle" && s.st !== "Standby");
  $("#srv").innerHTML = rows.length ? `<table class="srvt"><tbody>${rows.map(([id, s]) => { const c = /Serving/.test(s.st) ? "ok" : /Prepar|Upgrad|Waiting/.test(s.st) ? "warn" : /Ready/.test(s.st) ? "info" : "red"; return `<tr><td><b>${id.replace("E-", t("lg_tower") + " ")}</b></td><td><span class="tag ${c}">${s.st}</span></td><td class="g"><div class="pb"><i style="width:${s.gpu}%;background:${s.gpu > 85 ? "var(--red)" : "var(--ok)"}"></i></div></td><td>${s.gpu}% ${t("busyw")}</td></tr>`; }).join("")}</tbody></table>` : "";
}



/* ---------- live crew screen updates ---------- */
const vit = { hr: 112, ox: 96 };
function setVital(id, val, state) {
  const v = $("#" + id); if (!v) return;
  v.className = "v" + (state === "watch" ? " watch" : state === "alarm" ? " alarm" : "");
  v.querySelector(".n span").textContent = val;
  const word = { ok: t("st_ok"), watch: t("st_watch"), alarm: t("st_alarm"), none: t("st_none") }[state];
  const icon = state === "ok" ? I.ok() : state === "alarm" ? I.bad() : I.warn();
  v.querySelector(".s").innerHTML = `<span class="${state === "ok" ? "ok" : state === "alarm" ? "bad" : "warn"}">${word}</span>${icon}`;
}
function updateCare() {
  if (S.view !== "care") return;
  const p = S.p, inAlert = S.ev.alert && !S.ev.alertDone, after = S.ev.alertDone;
  if (S.oxyOk) {
    const ox = inAlert ? Math.max(84, vit.ox) : after ? Math.min(95, vit.ox) : vit.ox;
    setVital("vOX", ox, inAlert ? "alarm" : "ok");
    setVital("vHR", vit.hr, "watch");
  } else {
    setVital("vOX", "--", "none");
    setVital("vHR", inAlert ? 138 : vit.hr, inAlert ? "alarm" : "watch");
  }
  setVital("vBP", "138/86", "ok"); setVital("vBR", 22, "ok");
  const list = after ? [t("h4"), t("h5"), t("h3")] : [t("h1"), t("h2"), t("h3")];
  const ul = $("#helperList"); if (ul && ul.dataset.k !== String(after)) { ul.dataset.k = String(after); ul.innerHTML = list.map(x => `<li>${esc(x)}</li>`).join(""); }
  const cm = $("#careMap"); if (cm && !cm.firstChild) cm.innerHTML = routeSvg(560, 150, p); const sv = cm && cm.querySelector("svg"); if (sv) placeDot(sv, p);
  const left = Math.max(0, 1 - p); $("#careEta").textContent = p >= 1 ? "✓ " + t("d_arrive") : t("eta", { m: Math.max(1, Math.round(9 * left)), km: (3.6 * left).toFixed(1) });
  const weak = p > .6 && p < .7; $("#weakBanner").hidden = !weak;
  const pill = $("#aiPill"); if (pill) { pill.className = "pillx" + (weak ? " warn" : ""); pill.lastChild.textContent = weak ? t("ai_local") : t("ai_on"); }
  $("#sevTag").textContent = t(S.sev);
  const ab = $("#arriveBtn"); if (ab) ab.classList.toggle("dark", p < .9);
  // alert overlay
  const slot = $("#alertSlot");
  if (S.alertOpen && slot && !slot.firstChild) {
    slot.innerHTML = `<div class="sheet"><div class="alert" role="alertdialog" aria-labelledby="alT"><h2 id="alT">${I.bad()}${S.oxyOk ? t("alert_t") : t("alert_hr_t")}</h2>
      <p class="muted" style="font-size:1.2em;margin:6px 0 0">${S.oxyOk ? "Oxygen " + vit.ox + "% and falling" : "Heartbeat 138 a minute"} · ${t("alert_sent")}</p>
      <h3 style="margin-top:16px;color:var(--red)">${t("alert_now")}</h3><ol>${S.oxyOk ? `<li>${t("a1")}</li><li>${t("a2")}</li>` : `<li>${t("b1")}</li><li>${t("b2")}</li>`}</ol>
      <div class="row" style="margin-top:18px"><button class="btn dark" type="button" data-act="seen" style="width:420px">${t("seen")}</button><button class="btn" type="button" data-act="callhosp" style="width:420px">${I.phone()}${t("d_call")}</button></div></div></div>`;
    setTimeout(() => { const b = $("#alertSlot .btn"); b && b.focus(); }, 50);
  } else if (!S.alertOpen && slot) slot.innerHTML = "";
  const ts = $("#toastSlot"); if (ts) ts.innerHTML = S.toast ? `<div class="toastx" role="status"><span>${esc(S.toast)}</span><button type="button" class="tclose" data-act="closetoast" aria-label="Close">OK</button></div>` : "";
}

/* ---------- one clock for the trip and the network replay ---------- */
let last = performance.now();
setInterval(() => {
  const now = performance.now(), dt = Math.min(.5, (now - last) / 1000); last = now;
  if (S.trip && S.p < 1 && !S.alertOpen) {
    S.p = Math.min(1, S.p + dt * S.speed / 120);
    vit.hr = Math.max(100, Math.min(118, vit.hr + Math.round(Math.random() * 4 - 2)));
    if (S.ev.alert && !S.ev.alertDone) vit.ox = Math.max(84, vit.ox - (Math.random() < .2 ? 1 : 0));
    if (S.ev.alertDone && vit.ox < 95 && Math.random() < .25) vit.ox++;
    [[.22, "t1"], [.52, "t2"], [.78, "t3"]].forEach(([at, key]) => { if (S.p >= at && !S.ev[key]) { S.ev[key] = 1; toast(t("tower_toast")); } });
    if (S.p >= .42 && !S.ev.alert) { S.ev.alert = 1; vit.ox = 87; S.alerts++; if (S.view === "care") { S.alertOpen = true; beep(3, 988); } else S.pendingAlert = true; }
  }
  if (S.view === "care") { if (S.pendingAlert) { S.pendingAlert = false; S.alertOpen = true; beep(3, 988); } updateCare(); }
  if (S.sim.playing) { S.sim.t = Math.min(NET.T, S.sim.t + dt * S.sim.speed * (S.sim.revealing && S.tab === "live" ? .12 : 1)); if (S.sim.t >= NET.T) { S.sim.playing = false; const b = $("#simPlay"); b && (b.textContent = t("again")); } drawNet(); }
  else if (S.view === "net" && S.tab === "live" && S.sim.started && S.sim.revealing) drawNet();
  if (S.view === "calling") { const el = $("#callTimer"); if (el) { const s = Math.floor((now - S.callAt) / 1000); el.textContent = s < 2 ? t("calling") : fmt(s - 2); } }
}, 250);
let toastTimer = null;
function toast(msg) { S.toast = msg; clearTimeout(toastTimer); toastTimer = setTimeout(() => { S.toast = null; const ts = $("#toastSlot"); if (ts) ts.innerHTML = ""; }, 10000); const ts = $("#toastSlot"); if (ts) ts.innerHTML = `<div class="toastx" role="status"><span>${esc(msg)}</span><button type="button" class="tclose" data-act="closetoast" aria-label="Close">OK</button></div>`; }

/* ---------- render ---------- */
function render(anim) {
  stage.classList.toggle("dark", S.theme === "dark"); stage.classList.toggle("xl", S.size === "xl");
  document.documentElement.dataset.theme = S.theme; document.documentElement.lang = S.lang;
  let html = topbar() + `<div class="main" ${anim ? "" : 'style="animation:none"'}>${V[S.view]()}</div>`;
  if (S.dialog === "cant") html += `<div class="sheet"><div class="dialog"><h2 style="font-size:1.6em">${t("cant_t")}</h2><div class="opts">${["r_busy", "r_car", "r_far"].map((k, i) => `<button class="opt" type="button" data-reason="${k}" aria-pressed="${S.reason === k}">${t(k)}</button>`).join("")}</div><div class="row"><button class="btn" type="button" data-act="sendreason" ${S.reason ? "" : "disabled"}>${t("send_reason")}</button><button class="btn line" type="button" data-act="closedlg">${t("cancel")}</button></div></div></div>`;
  if (S.settings) html += settingsHtml();
  stage.innerHTML = html;
  const nowEl = $("#now"); nowEl.textContent = (TITLES[S.view] || "").split(" ")[0] + " "; const sp = document.createElement("span"); sp.textContent = (TITLES[S.view] || "").split(" ").slice(1).join(" "); nowEl.appendChild(sp);
  $("#jump").value = S.view;
  try { history.replaceState(null, "", "#" + S.view); } catch (e) {}
  if (S.view === "care") updateCare();
  if (S.view === "call") { const sv = $(".map svg"); sv && placeDot(sv, 0); }
  if (S.view === "net" && SIMTABS.includes(S.tab)) drawNet();
  if (S.view === "ready") { clearTimeout(S.callTimer); S.callTimer = setTimeout(() => { if (S.view !== "ready") return; $("#callSlot").innerHTML = `<button class="callcard" type="button" data-act="opencall"><span class="ringbell">${I.phone()}</span><div><b>${t("newcall")}</b><span>${t("what_v")} · ${t("where_v")}</span></div><span class="go">${t("view_call")}</span></button>`; beep(2, 660); }, 1500); }
  if (S.view === "ai") { const c = $("#chat"); c.scrollTop = c.scrollHeight; }
}
function settingsHtml() {
  const g = (k, set, opts, n = 2) => `<div class="g"><span>${t(k)}</span><div class="opts" style="--n:${n}">${opts.map(([v, l]) => `<button class="opt" type="button" ${set === "lang" ? `data-lang="${v}" aria-pressed="${S.lang === v}"` : `data-set="${set}" data-val="${v}" aria-pressed="${S[set] === v}"`}>${l}</button>`).join("")}</div></div>`;
  return `<div class="drawer" role="dialog" aria-label="${t("settings")}"><div class="panel"><h2 style="font-size:1.7em">${t("settings")}</h2>
    ${g("lang", "lang", [["en", "English"], ["si", "සිංහල"], ["ta", "தமிழ்"]], 3)}
    ${g("text", "size", [["large", t("large")], ["xl", t("xlarge")]])}
    ${g("theme", "theme", [["light", t("light")], ["dark", t("darkt")]])}
    ${g("sound", "sound", [["on", t("s_on")], ["vibrate", t("s_vib")]])}
    <div class="g"><span>${t("view")}</span><div class="opts"><button class="opt" type="button" data-act="role-crew" aria-pressed="${S.view !== "net"}">${t("v_crew")}</button><button class="opt" type="button" data-act="role-net" aria-pressed="${S.view === "net"}">${t("v_net")}</button></div></div>
    <button class="btn" type="button" data-act="closeset" style="margin-top:auto">${t("done")}</button>
    <button class="btn line" type="button" data-act="signout">${t("signout")}</button></div></div>`;
}

/* ---------- combo boxes (type a name or ID, pick from the list) ---------- */
const SRC = { staff: () => DATA.staff, amb: () => DATA.ambulances };
function showList(key, q) {
  const list = $("#list-" + key), inp = $("#in-" + key); if (!list) return;
  const qq = q.trim().toLowerCase();
  const items = SRC[key]().filter(r => !qq || (r.name + " " + r.id).toLowerCase().includes(qq));
  list.innerHTML = items.length ? items.map((r, i) => `<button type="button" role="option" data-pick="${key}" data-i="${SRC[key]().indexOf(r)}" class="${i === 0 ? "hi" : ""}"><b>${esc(r.name)}</b><span class="id">${esc(r.id)}</span></button>`).join("") : `<div class="none">${t("no_match")}</div>`;
  list.hidden = false; inp.setAttribute("aria-expanded", "true");
}
function pick(key, i) {
  const r = SRC[key]()[i]; S[key] = r;
  $("#in-" + key).value = r.name + " · " + r.id; $("#list-" + key).hidden = true; $("#in-" + key).setAttribute("aria-expanded", "false");
  const ch = $("#ch-" + key); ch.hidden = false; ch.querySelector("span").textContent = r.name + " · " + r.id; $("#startErr").textContent = "";
}
stage.addEventListener("input", e => { const k = e.target.dataset.combo; if (k) { S[k] = null; $("#ch-" + k).hidden = true; showList(k, e.target.value); } });
stage.addEventListener("focusin", e => { const k = e.target.dataset && e.target.dataset.combo; if (k && !S[k]) showList(k, e.target.value); });
stage.addEventListener("keydown", e => {
  const k = e.target.dataset && e.target.dataset.combo; if (!k) return;
  const list = $("#list-" + k), opts = $$("button", list); if (list.hidden || !opts.length) return;
  let i = opts.findIndex(o => o.classList.contains("hi"));
  if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); opts[i] && opts[i].classList.remove("hi"); i = (i + (e.key === "ArrowDown" ? 1 : -1) + opts.length) % opts.length; opts[i].classList.add("hi"); opts[i].scrollIntoView({ block: "nearest" }); }
  if (e.key === "Enter") { e.preventDefault(); pick(k, +opts[Math.max(0, i)].dataset.i); }
  if (e.key === "Escape") list.hidden = true;
});
document.addEventListener("click", e => { $$(".list").forEach(l => { if (!l.parentElement.contains(e.target)) l.hidden = true; }); });

/* ---------- AI helper answers (canned for the prototype) ---------- */
function answer(q) {
  const s = q.toLowerCase();
  if (/next|do|කුමක්|என்ன/.test(s)) return t("ai_a1");
  if (/heart|attack|හෘද|மாரடை/.test(s)) return t("ai_a2");
  if (/hospital|රෝහල|மருத்துவ/.test(s)) return t("ai_a3");
  return t("ai_a0");
}
function ask(q) { S.chat.push({ who: "me", text: q }); render(); setTimeout(() => { S.chat.push({ who: "ai", text: answer(q) }); if (S.view === "ai") render(); }, 600); }

/* ---------- clicks ---------- */
stage.addEventListener("click", e => {
  const el = e.target.closest("button"); if (!el) return;
  const d = el.dataset;
  if (d.pick) { pick(d.pick, +d.i); return; }
  if (d.lang) { S.lang = d.lang; render(); return; }
  if (d.set) { S[d.set] = d.val; if (d.set === "sound") beep(1); render(); return; }
  if (d.sev) { S.sev = d.sev; $$("[data-sev]").forEach(b => b.setAttribute("aria-pressed", String(b === el))); return; }
  if (d.tab) { S.tab = d.tab; render(); return; }
  if (d.reason) { S.reason = d.reason; render(); return; }
  if (d.q) { ask(t(d.q)); return; }
  if (d.note) { const ta = $("#noteIn"); ta.value = (ta.value ? ta.value + ". " : "") + t(d.note); ta.focus(); return; }
  if (d.call) { S.callTo = +d.call; S.callAt = performance.now(); go("calling"); return; }
  if (d.go) { go(d.go); return; }
  switch (d.act) {
    case "role-crew": S.settings = false; go(S.staff && S.amb ? (S.trip ? "care" : "ready") : "start"); break;
    case "role-net": S.settings = false; go("net"); break;
    case "settings": S.settings = true; render(); break;
    case "closeset": S.settings = false; render(); break;
    case "signout": Object.assign(S, { staff: null, amb: null, trip: false, settings: false, hist: [] }); go("welcome", false); break;
    case "opencall": go("call"); break;
    case "accept": S.hosp = +$("#hospSel").value; go("check"); break;
    case "cant": S.dialog = "cant"; S.reason = null; render(); break;
    case "closedlg": S.dialog = null; render(); break;
    case "sendreason": S.dialog = null; S.reason = null; go("ready", false); break;
    case "sensorhelp": go("sensor"); break;
    case "retry": S.oxyOk = true; go("check", false); break;
    case "nooxy": S.oxyOk = false; startCare(); break;
    case "startcare": startCare(); break;
    case "seen": S.alertOpen = false; S.ev.alertDone = 1; S.log.push(`${clock()} ${S.oxyOk ? t("a1") : t("b1")}`); updateCare(); break;
    case "callhosp": if (S.alertOpen) { S.alertOpen = false; S.ev.alertDone = 1; } go("hosp"); break;
    case "closetoast": { clearTimeout(toastTimer); S.toast = null; const ts = $("#toastSlot"); if (ts) ts.innerHTML = ""; break; }
    case "endcall": { const h = DATA.hospitals[S.callTo || 0], s = Math.max(1, Math.floor((performance.now() - S.callAt) / 1000)); S.notes.push({ time: clock(), text: `Called ${h.name.split("·")[0].trim()} (${s} s)`, by: S.staff ? S.staff.name : "Crew" }); S.view = "care"; S.hist = S.hist.filter(v => v !== "hosp" && v !== "calling"); render(true); toast(t("call_saved")); break; }
    case "savenote": { const v = $("#noteIn").value.trim(); if (!v) { $("#noteIn").focus(); return; } S.notes.push({ time: clock(), text: v, by: S.staff ? S.staff.name : "Crew" }); back(); toast("✓ " + t("save_note")); break; }
    case "arrive": S.p = 1; go("report"); break;
    case "send": S.hosp = +$("#sendSel").value; S.sent = true; render(); beep(1, 1040); break;
    case "pdf": { const r = $(".rep"); const msg = t("pdf_ok"); S.toast = null; const box = document.createElement("div"); box.className = "toastx"; box.style.bottom = "20px"; box.textContent = msg; $(".main").appendChild(box); setTimeout(() => box.remove(), 8000); break; }
    case "finish": S.trip = false; go("done"); break;
    case "nexttrip": Object.assign(S, { trip: false, p: 0, ev: {}, notes: [], log: [], chat: [], alerts: 0, sent: false, oxyOk: true, sev: "sev2", hist: [] }); vit.hr = 112; vit.ox = 96; go("ready", false); break;
    case "back": back(); break;
    case "simplay": if (S.sim.t >= NET.T) { S.sim.t = 0; S.sim.revK = -1; S.sim.playing = true; } else S.sim.playing = !S.sim.playing; el.textContent = S.sim.playing ? t("pause") : t("cont"); last = performance.now(); drawNet(); break;
    case "simstart": { const a = $("#simAmb"); S.sim.amb = a ? a.value : "AMB-12"; Object.assign(S.sim, { started: true, t: 0, playing: true, revK: -1 }); if (!SIMTABS.includes(S.tab)) S.tab = "live"; render(true); break; }
    case "simstop": Object.assign(S.sim, { started: false, playing: false, t: 0, revK: -1, revealing: false }); render(true); break;
    case "simreset": S.sim.t = 0; drawNet(); break;
  }
});
stage.addEventListener("change", e => {
  if (e.target.id === "simSpeed") S.sim.speed = +e.target.value;
  if (e.target.id === "hospSel") S.hosp = +e.target.value;
});
stage.addEventListener("input", e => { if (e.target.id === "simSeek") { S.sim.t = +e.target.value; drawNet(); } });
stage.addEventListener("submit", e => {
  e.preventDefault();
  if (e.target.id === "startForm") {
    if (!S.staff) { $("#startErr").textContent = t("err_name"); $("#in-staff").focus(); return; }
    if (!S.amb) { $("#startErr").textContent = t("err_amb"); $("#in-amb").focus(); return; }
    go("ready");
  }
  if (e.target.id === "askForm") { const v = $("#askIn").value.trim(); if (v) ask(v); }
});
function startCare() { S.trip = true; S.p = 0; S.ev = {}; S.alertOpen = false; vit.hr = 112; vit.ox = 96; go("care"); }

/* ---------- controls under the tablet ---------- */
$("#jump").innerHTML = Object.entries(TITLES).map(([k, v]) => `<option value="${k}">${v}</option>`).join("");
$("#jump").addEventListener("change", e => {
  const v = e.target.value;
  if (!S.staff && !["welcome", "start", "net"].includes(v)) { S.staff = DATA.staff[0]; S.amb = DATA.ambulances[0]; }
  if (["care", "hosp", "calling", "ai", "note", "report"].includes(v) && !S.trip) { S.trip = true; S.p = .1; }
  if (v === "calling") { S.callTo = 0; S.callAt = performance.now(); }
  go(v);
});
$("#cBack").addEventListener("click", back);
$("#cRestart").addEventListener("click", () => { Object.assign(S, { view: "welcome", hist: [], staff: null, amb: null, trip: false, p: 0, ev: {}, notes: [], log: [], chat: [], alerts: 0, sent: false, alertOpen: false, settings: false }); render(true); });
$("#cSpeed").addEventListener("change", e => { S.speed = +e.target.value; });
document.addEventListener("keydown", e => { if (e.key === "Escape" && (S.settings || S.dialog)) { S.settings = false; S.dialog = null; render(); } });

/* ---------- start ---------- */
const h = (location.hash || "").slice(1);
if (h && V[h]) { if (!["welcome", "start", "net"].includes(h)) { S.staff = DATA.staff[0]; S.amb = DATA.ambulances[0]; if (["care", "hosp", "ai", "note", "report"].includes(h)) { S.trip = true; S.p = .1; } } S.view = h; }
render(true);
}
