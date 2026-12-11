/* MediEdge AI prototype v2: screens, flow and the simulated network view. */
{
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const stage = $("#stage"), viewport = $("#viewport");
const fit = () => { stage.style.transform = `scale(${viewport.clientWidth / 1280})`; };
const ro = new ResizeObserver(fit); ro.observe(viewport); fit();

/* ---------- state ---------- */
const S = {
  view: "welcome", hist: [], lang: "en", theme: "light", size: "large", sound: "on", settings: false,
  staff: null, amb: null, sev: "sev2", oxyOk: true, hosp: 0, notes: [], log: [], chat: [],
  trip: false, p: 0, speed: 2, ev: {}, alertOpen: false, alerts: 0, callFrom: "", callAt: 0, sent: false, toast: null,
  dialog: null, tripStart: 0, sim: { t: 0, playing: false, speed: 10 }, tab: "live"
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
  return `<div class="top">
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
V.net = () => `<div class="tabs" role="tablist">${["live", "trips", "how"].map(k => `<button type="button" role="tab" data-tab="${k}" aria-selected="${S.tab === k}">${t("tab_" + k)}</button>`).join("")}</div>${S.tab === "live" ? netLive() : S.tab === "trips" ? netTrips() : netHow()}`;
function netLive() {
  return `<div class="net">
  <div class="kpis">
    <div class="kpi good"><span>${t("k_down")}</span><b id="kDown">0 s</b><em style="font-size:.8em">${t("wout")}: <span id="kReact">0</span> s</em></div>
    <div class="kpi good"><span>${t("k_ready")}</span><b id="kReady">0 / 0</b><em>target ≥ 95%</em></div>
    <div class="kpi"><span>${t("k_waste")}</span><b id="kWaste">0</b><em>fewer is better</em></div>
    <div class="kpi"><span>${t("k_next")}</span><b id="kNext">T2</b><em id="kProb">—</em></div>
    <div class="player"><div class="row"><button class="play" type="button" data-act="simplay" id="simPlay">${S.sim.playing ? t("pause") : t("play")}</button>
      <select class="select" id="simSpeed" style="height:44px;width:84px" aria-label="${t("speed")}">${[5, 10, 20].map(v => `<option value="${v}" ${S.sim.speed === v ? "selected" : ""}>${v}×</option>`).join("")}</select></div>
      <input type="range" id="simSeek" min="0" max="${SIM.T}" step="1" value="${Math.round(S.sim.t)}" aria-label="Trip time"><div class="row2"><small id="simTime"></small><button type="button" data-act="simreset">${t("restart")}</button></div></div>
  </div>
  <div class="leftcol">
    <div class="panel2 netmap"><h3>${t("map_t")}</h3><svg viewBox="0 0 740 300" id="netMap" preserveAspectRatio="xMidYMid meet"></svg><div class="src">${t("src")}</div></div>
    <div class="panel2 chart"><h3>${t("sig_t")}<span class="muted">dBm</span></h3><svg viewBox="0 0 740 150" id="sigChart" preserveAspectRatio="none"></svg></div>
  </div>
  <div class="right">
    <div class="panel2"><h3>${t("prep_t")}: <span id="prepWho">—</span></h3><div class="steps" id="steps"></div>
      <h3 style="margin-top:14px">${t("cmp_t")}</h3><div class="cmp" id="cmp"></div></div>
    <div class="panel2" style="display:flex;flex-direction:column;min-height:0"><h3>${t("log_t")}<span class="muted"><span class="sw">${t("live_soon")}</span></span></h3><div class="log" id="log"></div></div>
  </div></div>`;
}
function netTrips() {
  const rows = TRIPS.map((r, i) => `<tr><td>${i + 1}. ${r[0]}</td><td>${r[1]} km</td><td>${r[2]}</td><td style="color:${r[3] ? "var(--red)" : "var(--ok)"};font-weight:700">${r[3]} s</td><td>${r[4]}%</td><td style="color:var(--red)">${r[5]} s</td></tr>`).join("");
  const ok = TRIPS.filter(r => r[3] === 0).length;
  return `<div class="pad" style="padding:18px 28px"><h2 style="font-size:1.6em">${t("tab_trips")}</h2><p class="lead">${t("trips_note")}</p>
  <div class="cmp" style="max-width:820px;margin:14px 0"><div class="bar"><span>Trips with 0 s break</span><div class="t"><i style="width:${ok / TRIPS.length * 100}%;background:var(--ok)"></i></div><b>${Math.round(ok / TRIPS.length * 100)}%</b></div>
  <div class="bar"><span>Target</span><div class="t"><i style="width:95%;background:var(--ink)"></i></div><b>95%</b></div></div>
  <div class="box" style="padding:6px 14px;overflow:auto"><table class="trips"><thead><tr><th>Trip</th><th>Distance</th><th>Tower changes</th><th>${t("with")}: break</th><th>${t("k_ready")}</th><th>${t("wout")}: break</th></tr></thead><tbody>${rows}</tbody></table></div></div>`;
}
function netHow() {
  return `<div class="pad" style="padding:22px 32px"><h2 style="font-size:1.7em">${t("how_t")}</h2>
  <div class="how">${[1, 2, 3, 4].map(i => `<div class="box"><div class="num">${i}</div><h3>${t("how" + i)}</h3><p class="muted" style="font-size:1.05em">${t("how" + i + "d")}</p></div>`).join("")}</div>
  <div class="aiTip" style="margin-top:18px">${I.ok("var(--info)")}<span>${t("how_note")}</span></div>
  <div class="box" style="margin-top:18px"><h3>${t("cmp_t")}</h3><div class="cmp"><div class="bar"><span>${t("with")}</span><div class="t"><i style="width:2%;background:var(--ok)"></i></div><b>0 s</b></div><div class="bar"><span>${t("wout")}</span><div class="t"><i style="width:100%;background:var(--red)"></i></div><b>25–67 s</b></div></div></div></div>`;
}

/* ---------- live network drawing ---------- */
const MAPPTS = [[40, 275], [170, 250], [240, 185], [420, 160], [580, 130], [700, 95]];
function mapPoint(f) { // f 0..1 along the route polyline
  const seg = []; let L = 0; for (let i = 1; i < MAPPTS.length; i++) { const l = Math.hypot(MAPPTS[i][0] - MAPPTS[i - 1][0], MAPPTS[i][1] - MAPPTS[i - 1][1]); seg.push(l); L += l; }
  let d = f * L; for (let i = 0; i < seg.length; i++) { if (d <= seg[i]) { const r = d / seg[i]; return [MAPPTS[i][0] + (MAPPTS[i + 1][0] - MAPPTS[i][0]) * r, MAPPTS[i][1] + (MAPPTS[i + 1][1] - MAPPTS[i][1]) * r]; } d -= seg[i]; }
  return MAPPTS[MAPPTS.length - 1];
}
function drawNet() {
  if (S.view !== "net" || S.tab !== "live") return;
  const tt = S.sim.t, T = SIM.T, k = SIM.serving(tt), next = SIM.ho[k] || null;
  const weak = tt > SIM.weak[0] && tt < SIM.weak[1];
  const amb = mapPoint(tt / T);
  let m = `<rect width="740" height="300" rx="10" fill="var(--bg)"/>`;
  for (let i = 1; i < 6; i++) m += `<line x1="0" y1="${i * 50}" x2="740" y2="${i * 50 - 14}" stroke="var(--line)" stroke-width="5" opacity=".6"/>`;
  m += `<polyline points="${MAPPTS.map(p => p.join(",")).join(" ")}" fill="none" stroke="var(--red)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" opacity=".85"/>`;
  SIM.towers.forEach((tw, i) => {
    const [x, y] = mapPoint(tw.f), ox = i % 2 ? 0 : 0, ty = y - 58;
    const serving = i === k, isNext = next && i === k + 1;
    const ready = isNext && tt >= next.ready;
    m += `<circle cx="${x}" cy="${ty + 30}" r="${serving ? 70 : 52}" fill="${serving ? "var(--ok)" : "var(--ink)"}" opacity="${serving ? .1 : .04}"/>`;
    m += `<path d="M${x} ${ty} l-10 32 h20z" fill="none" stroke="${serving ? "var(--ok)" : "var(--ink)"}" stroke-width="3"/><circle cx="${x}" cy="${ty - 2}" r="5" fill="${serving ? "var(--ok)" : "var(--ink)"}"/>`;
    m += `<text x="${x}" y="${ty - 12}" text-anchor="middle" font-size="14" font-weight="700" fill="var(--ink)">${tw.name}</text>`;
    const sx = x + 16, sy = ty + 6, col = serving ? "var(--ok)" : ready ? "var(--ok)" : isNext && tt >= next.ts ? "var(--warn)" : "var(--line)";
    m += `<rect x="${sx}" y="${sy}" width="34" height="26" rx="5" fill="var(--surf)" stroke="${col}" stroke-width="3"/><text x="${sx + 17}" y="${sy + 18}" text-anchor="middle" font-size="11" font-weight="700" fill="var(--ink)">${i === 3 ? "E4-b" : tw.server}</text>`;
    if (serving && !weak) m += `<line x1="${x}" y1="${ty + 32}" x2="${amb[0]}" y2="${amb[1]}" stroke="var(--ok)" stroke-width="2.5" stroke-dasharray="5 5"/>`;
  });
  m += `<g transform="translate(${amb[0] - 16},${amb[1] - 11})"><rect width="32" height="22" rx="5" fill="var(--ink)"/><rect x="12" y="4" width="8" height="14" fill="var(--red)"/><rect x="9" y="7" width="14" height="8" fill="var(--red)"/></g>`;
  if (weak) m += `<text x="${amb[0]}" y="${amb[1] + 34}" text-anchor="middle" font-size="13" font-weight="700" fill="var(--warn)">Weak 5G · on-board AI</text>`;
  $("#netMap").innerHTML = m;

  // signal chart: all towers over the trip, cursor at now
  let c = ""; const X = v => v / T * 740, Y = v => 10 + (-55 - v) / 55 * 130;
  for (let i = 0; i < 6; i++) { let d = ""; for (let s = 0; s <= T; s += 6) d += `${s ? "L" : "M"}${X(s).toFixed(1)},${Y(SIM.rsrp(i, s)).toFixed(1)} `; c += `<path d="${d}" fill="none" stroke="${i === k ? "var(--ok)" : next && i === k + 1 ? "var(--warn)" : "var(--sub)"}" stroke-width="${i === k || (next && i === k + 1) ? 3 : 1.5}" opacity="${i === k || (next && i === k + 1) ? 1 : .45}"/>`; }
  SIM.ho.forEach(h => c += `<line x1="${X(h.th)}" y1="0" x2="${X(h.th)}" y2="150" stroke="var(--line)" stroke-dasharray="3 4"/>`);
  c += `<rect x="${X(SIM.weak[0])}" y="0" width="${X(SIM.weak[1]) - X(SIM.weak[0])}" height="150" fill="var(--warn)" opacity=".12"/>`;
  c += `<line x1="${X(tt)}" y1="0" x2="${X(tt)}" y2="150" stroke="var(--red)" stroke-width="2.5"/>`;
  $("#sigChart").innerHTML = c;

  // KPIs
  const done = SIM.ho.filter(h => tt >= h.th);
  $("#kDown").textContent = "0 s";
  $("#kReact").textContent = done.reduce((a, h) => a + h.d, 0);
  $("#kReady").textContent = `${done.filter(h => h.ready <= h.th).length} / ${done.length}`;
  $("#kWaste").textContent = tt >= 392 ? 1 : 0;
  if (next) {
    const prob = tt >= next.ts ? Math.min(.96, .62 + (tt - next.ts) / (next.th - next.ts) * .34) : Math.max(.2, .6 - (next.ts - tt) / 120 * .4);
    $("#kNext").textContent = next.to; $("#kProb").textContent = `${Math.round(prob * 100)}% sure`;
  } else { $("#kNext").textContent = "—"; $("#kProb").textContent = "Arrived"; }
  $("#simTime").textContent = `${fmt(tt)} / ${fmt(T)}`;
  $("#simSeek").value = Math.round(tt);

  // preparation steps for the next server
  if (next) {
    $("#prepWho").textContent = `${next.server} (for ${next.to})`;
    const prog = Math.max(0, Math.min(1, (tt - next.ts) / next.d)), cuts = [.4, .75, 1];
    const parts = [["p_copy", 0, .4], ["p_load", .4, .75], ["p_warm", .75, 1]];
    let h = parts.map(([k2, a, b]) => { const f = Math.max(0, Math.min(1, (prog - a) / (b - a))); return `<div class="step ${f >= 1 ? "done" : f > 0 ? "now" : ""}">${t(k2)}<i style="width:${f * 100}%"></i></div>`; }).join("");
    h += `<div class="step ${prog >= 1 ? "done" : ""}">${t("p_ready")} ${prog >= 1 ? "✓" : ""}<i style="width:${prog >= 1 ? 100 : 0}%"></i></div>`;
    $("#steps").innerHTML = h;
  } else { $("#prepWho").textContent = "—"; $("#steps").innerHTML = `<div class="step done" style="grid-column:1/-1">${t("p_ready")} ✓</div>`; }

  // comparison bars for finished tower changes
  $("#cmp").innerHTML = SIM.ho.map(h => { const fin = tt >= h.th; return `<div class="bar"><span>${h.from} → ${h.to}</span><div class="t"><i style="width:${fin ? h.d / 67 * 100 : 0}%;background:var(--red)"></i></div><b>${fin ? h.d + " s" : "…"}</b></div>`; }).join("") +
    `<div class="muted" style="font-size:.85em">Red = break without MediEdge AI. With MediEdge AI every change: <b style="color:var(--ok)">0 s</b>.</div>`;

  // event log (newest first)
  $("#log").innerHTML = SIM.ev.filter(e => e.t <= tt).reverse().map(e => `<div class="ev ${e.type}"><time>${fmt(e.t)}</time><span>${esc(e.text)}</span></div>`).join("");
}
const fmt = s => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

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
  const ts = $("#toastSlot"); if (ts) ts.innerHTML = S.toast ? `<div class="toastx" role="status">${esc(S.toast)}</div>` : "";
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
  if (S.sim.playing) { S.sim.t = Math.min(SIM.T, S.sim.t + dt * S.sim.speed); if (S.sim.t >= SIM.T) { S.sim.playing = false; const b = $("#simPlay"); b && (b.textContent = t("play")); } drawNet(); }
  if (S.view === "calling") { const el = $("#callTimer"); if (el) { const s = Math.floor((now - S.callAt) / 1000); el.textContent = s < 2 ? t("calling") : fmt(s - 2); } }
}, 250);
let toastTimer = null;
function toast(msg) { S.toast = msg; clearTimeout(toastTimer); toastTimer = setTimeout(() => { S.toast = null; const ts = $("#toastSlot"); if (ts) ts.innerHTML = ""; }, 4500); const ts = $("#toastSlot"); if (ts) ts.innerHTML = `<div class="toastx" role="status">${esc(msg)}</div>`; }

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
  if (S.view === "net" && S.tab === "live") drawNet();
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
    case "endcall": { const h = DATA.hospitals[S.callTo || 0], s = Math.max(1, Math.floor((performance.now() - S.callAt) / 1000)); S.notes.push({ time: clock(), text: `Called ${h.name.split("·")[0].trim()} (${s} s)`, by: S.staff ? S.staff.name : "Crew" }); S.view = "care"; S.hist = S.hist.filter(v => v !== "hosp" && v !== "calling"); render(true); toast(t("call_saved")); break; }
    case "savenote": { const v = $("#noteIn").value.trim(); if (!v) { $("#noteIn").focus(); return; } S.notes.push({ time: clock(), text: v, by: S.staff ? S.staff.name : "Crew" }); back(); toast("✓ " + t("save_note")); break; }
    case "arrive": S.p = 1; go("report"); break;
    case "send": S.hosp = +$("#sendSel").value; S.sent = true; render(); beep(1, 1040); break;
    case "pdf": { const r = $(".rep"); const msg = t("pdf_ok"); S.toast = null; const box = document.createElement("div"); box.className = "toastx"; box.style.bottom = "20px"; box.textContent = msg; $(".main").appendChild(box); setTimeout(() => box.remove(), 4000); break; }
    case "finish": S.trip = false; go("done"); break;
    case "nexttrip": Object.assign(S, { trip: false, p: 0, ev: {}, notes: [], log: [], chat: [], alerts: 0, sent: false, oxyOk: true, sev: "sev2", hist: [] }); vit.hr = 112; vit.ox = 96; go("ready", false); break;
    case "back": back(); break;
    case "simplay": S.sim.playing = !S.sim.playing; if (S.sim.t >= SIM.T) S.sim.t = 0; el.textContent = S.sim.playing ? t("pause") : t("play"); last = performance.now(); drawNet(); break;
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
