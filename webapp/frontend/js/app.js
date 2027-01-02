/* MediEdge AI web app: crew and hospital screens. Started from the Submission 2 prototype; data comes from the backend
   (js/api.js). The network view is in js/net.js. */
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
  staff: null, amb: null, sev: "sev2", oxyOk: true, hosp: 0, chat: [],
  trip: null, call: null, live: null, rep: null, sum: null, hospId: 1, patients: [], tower: null, callAt: 0, toast: null,
  dialog: null, tab: "live"
};
const t = (k, vars) => { let s = (STR[S.lang] && STR[S.lang][k]) || STR.en[k] || k; if (vars) for (const v in vars) s = s.replace("{" + v + "}", vars[v]); return s; };
const hhmm = at => new Date(at * 1000).toTimeString().slice(0, 5);
const hospName = h => h.name.split(" · ")[0];

/* ---------- icons ---------- */
const I = {
  hospital: () => `<svg viewBox="0 0 120 70" width="170" height="100"><rect x="26" y="12" width="68" height="54" rx="4" fill="var(--bg)" stroke="var(--ink)" stroke-width="3"/><rect x="55" y="20" width="10" height="26" fill="var(--red)"/><rect x="47" y="28" width="26" height="10" fill="var(--red)"/><path d="M52 66V52h16v14" fill="none" stroke="var(--ink)" stroke-width="3"/><path d="M34 26h6M34 38h6M80 26h6M80 38h6" stroke="var(--ink)" stroke-width="3"/></svg>`,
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
const TITLES = { welcome: "Choose view", start: "01 Start work", ready: "02 Ready for a call", call: "03 Emergency call", check: "04 Check the patient", sensor: "04b Sensor help", care: "05 Patient care", hosp: "06 Call a hospital", calling: "06b On the call", ai: "07 AI helper", note: "08 Add a note", report: "09 Patient report", done: "10 Patient handed over", net: "N Network monitor", hospital: "H Hospital" };
function go(v, push = true) { if (push && S.view !== v) S.hist.push(S.view); S.view = v; S.settings = false; S.dialog = null; render(true); }
function back() { if (S.settings) { S.settings = false; render(); return; } if (S.hist.length) { S.view = S.hist.pop(); S.dialog = null; render(true); } }

/* ---------- top bar ---------- */
function topbar() {
  const crew = !["welcome", "net", "hospital"].includes(S.view);
  const who = S.view === "net" ? "Network & AI control room" : S.view === "hospital" ? t("role_hosp") : S.staff ? `${S.staff.name} · ${S.amb ? S.amb.name : ""}` : "";
  const weak = S.live && !S.live.ai.on;
  const pill = crew && S.trip ? `<span class="pillx ${weak ? "warn" : ""}" id="aiPill"><span class="dot"></span>${weak ? t("ai_local") : t("ai_on")}</span>` : "";
  const bk = (crew ? S.hist.length : S.view !== "welcome") && !["ready", "done"].includes(S.view) ? `<button type="button" class="topback" data-act="back" aria-label="${t("back_btn")}">← ${t("back_btn")}</button>` : "";
  return `<div class="top">${bk}
    <div class="logo"><i>${I.cross()}</i>MediEdge AI</div><span class="demo">${t("demo")}</span>
    <span class="who">${esc(who)}</span>${pill}
    <div class="seg" role="group" aria-label="Language">${[["en", "EN"], ["si", "සිංහල"], ["ta", "தமிழ்"]].map(([k, l]) => `<button type="button" data-lang="${k}" aria-pressed="${S.lang === k}">${l}</button>`).join("")}</div>
    <div class="seg" role="group" aria-label="${t("theme")}"><button type="button" class="themeb" data-set="theme" data-val="light" aria-pressed="${S.theme === "light"}">${I.sun()}${t("day")}</button><button type="button" class="themeb" data-set="theme" data-val="dark" aria-pressed="${S.theme === "dark"}">${I.moon()}${t("night")}</button></div>
    <button class="icb" type="button" data-act="settings" aria-label="${t("settings")}">${I.gear()}</button>
  </div>`;
}

/* ---------- screens ---------- */
const V = {};
V.welcome = () => `<div class="center"><h2>${t("welcome_t")}</h2><p class="lead why">${t("why")}</p>
  <div class="roles">
    <button class="role" type="button" data-act="role-crew"><div class="art">${I.ambulance()}</div><b>${t("role_crew")}</b><span class="muted">${t("role_crew_d")}</span></button>
    <button class="role" type="button" data-act="role-net"><div class="art">${I.tower()}</div><b>${t("role_net")}</b><span class="muted">${t("role_net_d")}</span></button>
    <button class="role" type="button" data-act="role-hosp"><div class="art">${I.hospital()}</div><b>${t("role_hosp")}</b><span class="muted">${t("role_hosp_d")}</span></button>
  </div></div>`;

V.start = () => `<div class="center"><form class="box form" id="startForm" novalidate>
  <h2 style="text-align:center">${t("start_t")}</h2><p class="lead" style="text-align:center">${t("start_l")}</p>
  ${combo("staff", t("f_name"), t("f_name_h"), S.staff)}
  ${combo("amb", t("f_amb"), t("f_amb_h"), S.amb)}
  <p class="err" id="startErr" role="alert">${S.ended ? t("ended") : ""}</p>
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
  return `<div class="pad"><h2>${t("call_t")}</h2><p class="lead">${t("call_from", { h: hhmm(S.call.created_at) })}</p>
  <div class="cols"><div class="facts">
    <div class="fact"><span>${t("what")}</span><b>${t("what_v")}</b></div>
    <div class="fact"><span>${t("where")}</span><b>${t("where_v")}</b></div>
    <div class="fact"><span>${t("to_hosp")}</span><select class="select" id="hospSel">${h.slice(0, 3).map((x, i) => `<option value="${i}" ${i === S.hosp ? "selected" : ""} ${x.has_route ? "" : "disabled"}>${esc(x.name)}${x.has_route ? "" : " · " + t("no_route")}</option>`).join("")}</select></div>
    <div class="fact"><span>${t("time")}</span><b>${t("min_km", { m: Math.round(S.call.seconds / 60), km: S.call.km })}</b></div>
  </div><div class="map"><div class="cap">${t("route")}</div><div id="callMap"></div></div></div>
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
    <div class="helper"><h3>${I.ok("var(--info)")}${t("helper_t")}</h3><ul id="helperList"></ul><div class="small">${t("helper_small")} ${t("sample_ai")}</div></div>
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
/* the real route of this trip on the road map (js/map.js) */
function routeMap(el, w, h, k) {
  const r = S.route; if (!el || !r) return;
  const box = boxOf(r.xy, w / h, 250), px = box[2] / w;
  el.innerHTML = `<svg viewBox="${box.join(" ")}" width="${w}" height="${h}">${roadsSvg(box, px)}<polyline points="${r.xy.map(p => p.join(",")).join(" ")}" fill="none" stroke="var(--red)" stroke-width="${5 * px}" stroke-linejoin="round" stroke-linecap="round"/>${hospSvg(MAP.hospital, px)}${ambSvg(r.xy[Math.min(k, r.xy.length - 1)], px)}</svg>`;
}

V.net = () => netView();

V.hosp = () => `<div class="pad"><h2>${t("hosp_t")}</h2><p class="lead">${t("hosp_l")}</p>
  <div class="hosp">${DATA.hospitals.map((h, i) => `<div class="h"><b>${esc(h.name)}</b><span class="muted">${h.has_route && S.live ? S.live.km_left + " km " + t("away") : ""}</span><span class="muted">${I.phone()} ${esc(h.phone)}</span><button class="btn sm" type="button" data-call="${i}">${t("call_btn")}</button></div>`).join("")}</div>
  <div class="actions"><button class="btn line" type="button" data-act="back" style="width:360px">${t("back_care")}</button></div></div>`;
V.calling = () => { const h = DATA.hospitals[S.callTo || 0];
  return `<div class="center"><div class="box" style="width:760px;padding:36px"><h2>${esc(h.name)}</h2><p class="lead">${I.phone()} ${esc(h.phone)}</p>
  <div class="callring" id="callTimer">${t("calling")}</div><p class="muted" style="font-size:1.1em">${t("call_share")} ${t("call_sim")}</p>
  <button class="btn" type="button" data-act="endcall" style="width:400px;margin-top:12px">${t("end_call")}</button></div></div>`; };

V.ai = () => `<div class="pad" style="padding-bottom:20px"><h2>${t("ai_t")}</h2><p class="lead">${t("ai_l")}</p>
  <div class="chat" id="chat">${S.chat.map(m => `<div class="msg ${m.who}">${esc(m.text)}</div>`).join("") || `<div class="msg ai">${esc(t("helper_t"))}: ${esc(t("h1"))}</div>`}</div>
  <div class="chips">${["ai_q1", "ai_q2", "ai_q3"].map(k => `<button class="chip" type="button" data-q="${k}">${t(k)}</button>`).join("")}</div>
  <form class="ask" id="askForm"><input class="input" id="askIn" placeholder="${t("ai_ph")}" autocomplete="off"><button class="btn dark" type="submit" style="width:160px">${t("send")}</button><button class="btn line" type="button" data-act="back" style="width:280px">${t("back_care")}</button></form>
  <p class="muted" style="margin:8px 0 0">${t("helper_small")} ${t("sample_ai")}</p></div>`;

V.note = () => `<div class="pad"><h2>${t("note_t")}</h2><p class="lead">${t("note_l")}</p>
  <div class="chips" style="margin-top:20px">${["n1", "n2", "n3", "n4"].map(k => `<button class="chip" type="button" data-note="${k}">${t(k)}</button>`).join("")}</div>
  <textarea class="input" id="noteIn" placeholder="${t("note_ph")}"></textarea>
  <div class="actions"><button class="btn" type="button" data-act="savenote" style="width:360px">${t("save_note")}</button><button class="btn line" type="button" data-act="back" style="width:320px">${t("back_care")}</button></div></div>`;

const readingsText = (r, notes) => { const n = (a, b) => a === b ? a : `${a}–${b}`;
  return `${t("v_hr")} ${n(r.range.heart_min, r.range.heart_max)} bpm · ${t("v_oxy")} ${r.oxygen_sensor ? n(r.range.oxygen_min, r.range.oxygen_max) + "% (" + t("now_w") + " " + r.readings.oxygen + "%)" : t("st_none")} · ${t("v_bp")} ${r.readings.pressure} · ${t("v_br")} ${r.readings.breathing}/min`; };
const alertText = r => r.alerts.length ? r.alerts.map(a => `${hhmm(a.created_at)} ${t(a.kind === "oxygen" ? "alert_t" : "alert_hr_t")} (${a.value}${a.kind === "oxygen" ? "%" : ""})`).join(" · ") : "0";
const careText = r => r.alerts.filter(a => a.seen_at).map(a => `${hhmm(a.seen_at)} ${t("seen_by")}`).join(" · ") || "—";
const notesHtml = r => r.notes.length ? `<ul>${r.notes.map(n => `<li><b>${hhmm(n.created_at)}</b> · ${esc(n.text)} <span class="muted">(${esc(n.author)})</span></li>`).join("")}</ul>` : `<p class="muted">${t("no_notes")}</p>`;
function reportBody(r) {
  const sec = (k, body) => `<div class="sec"><h3>${t(k)}<span class="lock">${I.lock()}${t("locked")}</span></h3><p>${body}</p></div>`;
  return `<div class="rep">${sec("r_pt", `${esc(t("what_v"))} · ${esc(t(r.severity))}`)}${sec("r_vit", esc(readingsText(r)))}${sec("r_alerts", esc(alertText(r)))}${sec("r_care", esc(careText(r)))}
    <div class="sec notes"><h3>${t("r_notes")}</h3>${notesHtml(r)}</div></div>`;
}

V.report = () => { const r = S.rep; if (!r) return `<div class="center"><p class="lead">…</p></div>`;
  const h = DATA.hospitals.find(x => x.id === r.hospital_id), sent = !!r.sent_at;
  return `<div class="pad" style="padding:20px 32px"><h2>${t("rep_t")}</h2><p class="lead">${esc(r.ambulance)} · ${esc(r.paramedic)} · ${esc(hospName(h))}</p>
  ${reportBody(r)}
  ${sent ? `<div class="okmsg" style="margin-top:12px">${I.ok()}<span>${esc(t("sent_ok", { h: h.name }))} <b id="gotIt">${S.live && S.live.received ? "✓ " + t("got_it") : ""}</b></span></div>` : ""}
  <div class="actions" style="margin-top:14px">
    ${sent ? `<button class="btn" type="button" data-act="finish" style="width:400px">${t("finish")}</button>` : `<button class="btn" type="button" data-act="send" style="width:400px">${t("send_hosp")}</button>`}
    <button class="btn line" type="button" data-act="pdf" style="width:230px">${t("pdf")}</button>
    ${sent ? "" : `<button class="btn line" type="button" data-go="note" style="width:230px">${t("add_note")}</button>`}
  </div></div>`; };

V.done = () => { const x = S.sum || { seconds: 0, warnings: 0, available: 0, stopped_s: 0 };
  return `<div class="center">${I.ok().replace('class="ic"', 'class="ic" style="width:96px;height:96px;color:var(--ok)"')}
  <h2 style="margin-top:16px">${t("done_t")}</h2><p class="lead">${esc(t("done_l", { h: hospName(DATA.hospitals[S.hosp]) }))}</p>
  <div class="stats">
    <div class="box"><b>${fmt(x.seconds)}</b><span class="muted">${t("k_time")}</span></div>
    <div class="box"><b>${x.warnings}</b><span class="muted">${t("k_alerts")}</span></div>
    <div class="box"><b style="color:var(--ok)">${x.available}%</b><span class="muted">${t("k_server")}</span></div>
    <div class="box"><b>${x.stopped_s} s</b><span class="muted">${t("k_backup")}</span></div>
  </div><p class="lead">${t("done_today", { s: x.today_s || 0 })}</p><button class="btn" type="button" data-act="nexttrip" style="width:440px">${t("next_trip")}</button></div>`; };

/* ---------- hospital: patients on the way and reports ---------- */
V.hospital = () => `<div class="pad"><div class="row" style="justify-content:space-between;align-items:center"><h2>${t("hp_t")}</h2><select class="select" id="hospView" style="width:520px" aria-label="${t("to_hosp")}">${DATA.hospitals.slice(0, 3).map(h => `<option value="${h.id}" ${h.id === S.hospId ? "selected" : ""}>${esc(hospName(h))}</option>`).join("")}</select></div>
  <p class="lead">${t("hp_l")}</p><div id="hpList" class="hplist"></div></div>`;
function drawHospital() {
  const el = $("#hpList"); if (!el) return;
  el.innerHTML = S.patients.map(r => {
    const open = r.alert && !r.alert.seen_at, left = Math.max(1, Math.round((r.seconds - r.t) / 60));
    const state = r.sent_at ? (r.received_at ? t("hp_got") : t("hp_sent")) : r.status === "driving" && r.t < r.seconds ? t("eta", { m: left, km: r.km_left }) : t("hp_here");
    return `<div class="box hp ${open ? "bad" : ""}"><div class="hph"><b>${esc(r.ambulance)}</b><span>${esc(t("what_v"))}</span><span class="tag">${t(r.severity)}</span><b class="hps">${state}</b></div>
      ${open ? `<div class="hpa">${I.bad()}<b>${t(r.alert.kind === "oxygen" ? "alert_t" : "alert_hr_t")}</b></div>` : ""}
      <div class="hpv"><span>${t("v_hr")} <b>${r.readings.heart}</b></span><span>${t("v_oxy")} <b>${r.readings.oxygen === null ? "–" : r.readings.oxygen + "%"}</b></span><span>${t("v_bp")} <b>${r.readings.pressure}</b></span><span>${t("v_br")} <b>${r.readings.breathing}</b></span></div>
      ${r.sent_at ? `<details data-trip="${r.id}" ${S.openRep === r.id ? "open" : ""}><summary>${t("hp_read")}</summary>${reportBody(r)}</details>${r.received_at ? "" : `<button class="btn sm" type="button" data-got="${r.id}">${t("hp_confirm")}</button>`}` : ""}</div>`; }).join("") || `<p class="muted" style="font-size:1.2em">${t("hp_none")}</p>`;
}
async function loadHospital() { if (S.view !== "hospital") return; const x = await api("GET", `/api/hospitals/${S.hospId}/patients`); if (x && S.view === "hospital") { S.patients = x; drawHospital(); } }

const fmt = s => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

/* ---------- live crew screen updates ---------- */
function setVital(id, val, state) {
  const v = $("#" + id); if (!v) return;
  v.className = "v" + (state === "watch" ? " watch" : state === "alarm" ? " alarm" : "");
  v.querySelector(".n span").textContent = val;
  const word = { ok: t("st_ok"), watch: t("st_watch"), alarm: t("st_alarm"), none: t("st_none") }[state];
  const icon = state === "ok" ? I.ok() : state === "alarm" ? I.bad() : I.warn();
  v.querySelector(".s").innerHTML = `<span class="${state === "ok" ? "ok" : state === "alarm" ? "bad" : "warn"}">${word}</span>${icon}`;
}
function updateCare() {
  const x = S.live; if (S.view !== "care" || !x) return;
  const r = x.readings, open = x.alert && !x.alert.seen_at, after = x.alert && x.alert.seen_at;
  if (x.oxygen_sensor) { setVital("vOX", r.oxygen, r.oxygen < 90 ? "alarm" : r.oxygen < 94 ? "watch" : "ok"); setVital("vHR", r.heart, "watch"); }
  else { setVital("vOX", "--", "none"); setVital("vHR", r.heart, r.heart >= 130 ? "alarm" : "watch"); }
  setVital("vBP", r.pressure, "ok"); setVital("vBR", r.breathing, "ok");
  const list = after && x.oxygen_sensor ? [t("h4"), t("h5"), t("h3")] : [t("h1"), t("h2"), t("h3")];
  const ul = $("#helperList"); if (ul && ul.dataset.k !== String(after)) { ul.dataset.k = String(after); ul.innerHTML = list.map(v => `<li>${esc(v)}</li>`).join(""); }
  routeMap($("#careMap"), 560, 150, x.t);
  const end = x.t >= x.seconds;
  $("#careEta").textContent = end ? "✓ " + t("arrived") : t("eta", { m: Math.max(1, Math.round((x.seconds - x.t) / 60)), km: x.km_left });
  $("#weakBanner").hidden = x.ai.on;
  const pill = $("#aiPill"); if (pill) { pill.className = "pillx" + (x.ai.on ? "" : " warn"); pill.lastChild.textContent = x.ai.on ? t("ai_on") : t("ai_local"); }
  $("#sevTag").textContent = t(x.severity);
  const ab = $("#arriveBtn"); if (ab) ab.classList.toggle("dark", !end);
  const slot = $("#alertSlot");
  if (open && !slot.firstChild) {
    const oxy = x.alert.kind === "oxygen";
    slot.innerHTML = `<div class="sheet"><div class="alert" role="alertdialog" aria-labelledby="alT"><h2 id="alT">${I.bad()}${t(oxy ? "alert_t" : "alert_hr_t")}</h2>
      <p class="muted" style="font-size:1.2em;margin:6px 0 0">${oxy ? `${t("v_oxy")} ${x.alert.value}%` : `${t("v_hr")} ${x.alert.value} bpm`} · ${t("alert_sent")}</p>
      <h3 style="margin-top:16px;color:var(--red)">${t("alert_now")}</h3><ol><li>${t(oxy ? "a1" : "b1")}</li><li>${t(oxy ? "a2" : "b2")}</li></ol>
      <div class="row" style="margin-top:18px"><button class="btn dark" type="button" data-act="seen" style="width:420px">${t("seen")}</button><button class="btn" type="button" data-act="callhosp" style="width:420px">${I.phone()}${t("d_call")}</button></div></div></div>`;
    beep(3, 988);
    setTimeout(() => { const b = $("#alertSlot .btn"); b && b.focus(); }, 50);
  } else if (!open) slot.innerHTML = "";
  const ts = $("#toastSlot"); if (ts && !ts.firstChild && S.toast) ts.innerHTML = toastHtml();
}

/* ---------- the trip moves on in the backend: ask every second ---------- */
async function pollTrip() {
  if (!S.trip) return;
  const x = await api("GET", `/api/trips/${S.trip}/live`); if (!x || x.id !== S.trip) return;
  const old = S.live; S.live = x;
  if (x.ai.tower && S.tower && x.ai.tower !== S.tower && x.ai.on && old && old.ai.on && x.status === "driving") toast(t("tower_toast"));
  S.tower = x.ai.tower || S.tower;
  if (!x.ai.on && S.toast === t("tower_toast")) { S.toast = null; const ts = $("#toastSlot"); if (ts) ts.innerHTML = ""; }      // not true any more
  if (x.alert && !x.alert.seen_at && S.view !== "care" && !(old && old.alert) && ["ai", "note", "hosp"].includes(S.view)) { if (S.view !== "note") go("care"); else beep(3, 988); }
  if (S.view === "report") { const g = $("#gotIt"); if (g && x.received) g.textContent = "✓ " + t("got_it"); }
  updateCare();
}
/* a tab that was in the background for 10 minutes stops asking until somebody looks at it again */
let hiddenAt = 0;
document.addEventListener("visibilitychange", () => { hiddenAt = document.hidden ? Date.now() : 0; });
const asleep = () => hiddenAt && Date.now() - hiddenAt > 600000;
setInterval(() => { if (!asleep()) { pollTrip(); loadHospital(); } }, 1000);
setInterval(() => { if (S.view === "calling") { const el = $("#callTimer"), s = Math.floor((performance.now() - S.callAt) / 1000); if (el) el.textContent = s < 2 ? t("calling") : fmt(s - 2); } }, 250);
let toastTimer = null;
const toastHtml = () => `<div class="toastx" role="status"><span>${esc(S.toast)}</span><button type="button" class="tclose" data-act="closetoast" aria-label="Close">OK</button></div>`;
function toast(msg) { S.toast = msg; clearTimeout(toastTimer); toastTimer = setTimeout(() => { S.toast = null; const ts = $("#toastSlot"); if (ts) ts.innerHTML = ""; }, 10000); const ts = $("#toastSlot"); if (ts) ts.innerHTML = toastHtml(); }

/* ---------- render ---------- */
function render(anim) {
  stage.classList.toggle("dark", S.theme === "dark"); stage.classList.toggle("xl", S.size === "xl");
  document.documentElement.dataset.theme = S.theme; document.documentElement.lang = S.lang;
  let html = `<div id="offline" class="offline" role="alert" hidden>${t("offline")}</div>` + topbar() + `<div class="main" ${anim ? "" : 'style="animation:none"'}>${V[S.view]()}</div>`;
  if (S.dialog === "cant") html += `<div class="sheet"><div class="dialog"><h2 style="font-size:1.6em">${t("cant_t")}</h2><div class="opts">${["r_busy", "r_car", "r_far"].map((k, i) => `<button class="opt" type="button" data-reason="${k}" aria-pressed="${S.reason === k}">${t(k)}</button>`).join("")}</div><div class="row"><button class="btn" type="button" data-act="sendreason" ${S.reason ? "" : "disabled"}>${t("send_reason")}</button><button class="btn line" type="button" data-act="closedlg">${t("cancel")}</button></div></div></div>`;
  if (S.settings) html += settingsHtml();
  stage.innerHTML = html;
  try { history.replaceState(null, "", "#" + S.view); } catch (e) {}
  if (S.view === "care") updateCare();
  if (S.view === "call") routeMap($("#callMap"), 420, 300, 0);
  if (S.view === "hospital") { drawHospital(); loadHospital(); }
  if (S.view === "net") netOpened();
  const err = $("#offline"); if (err) err.hidden = !S.offline;
  if (S.view === "ready") { clearTimeout(S.callTimer); offerCall(); }
  if (S.view === "ai") { const c = $("#chat"); c.scrollTop = c.scrollHeight; }
}
function settingsHtml() {
  const g = (k, set, opts, n = 2) => `<div class="g"><span>${t(k)}</span><div class="opts" style="--n:${n}">${opts.map(([v, l]) => `<button class="opt" type="button" ${set === "lang" ? `data-lang="${v}" aria-pressed="${S.lang === v}"` : `data-set="${set}" data-val="${v}" aria-pressed="${S[set] === v}"`}>${l}</button>`).join("")}</div></div>`;
  return `<div class="drawer" role="dialog" aria-label="${t("settings")}"><div class="panel"><h2 style="font-size:1.7em">${t("settings")}</h2>
    ${g("lang", "lang", [["en", "English"], ["si", "සිංහල"], ["ta", "தமிழ்"]], 3)}
    ${g("text", "size", [["large", t("large")], ["xl", t("xlarge")]])}
    ${g("theme", "theme", [["light", t("light")], ["dark", t("darkt")]])}
    ${g("sound", "sound", [["on", t("s_on")], ["vibrate", t("s_vib")]])}
    <div class="g"><span>${t("view")}</span><div class="opts" style="--n:3"><button class="opt" type="button" data-act="role-crew" aria-pressed="${!["net", "hospital"].includes(S.view)}">${t("v_crew")}</button><button class="opt" type="button" data-act="role-net" aria-pressed="${S.view === "net"}">${t("v_net")}</button><button class="opt" type="button" data-act="role-hosp" aria-pressed="${S.view === "hospital"}">${t("v_hosp")}</button></div></div>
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

/* ---------- AI helper: the backend picks a fixed answer, the texts are in i18n.js ---------- */
async function ask(q) {
  S.chat.push({ who: "me", text: q }); render();
  const a = await api("POST", `/api/trips/${S.trip}/questions`, { text: q }); if (!a) return;
  const r = a.readings;
  S.chat.push({ who: "ai", text: `${t(a.answer, { m: a.minutes })} (${t("now_w")}: ${t("v_hr")} ${r.heart}, ${t("v_oxy")} ${r.oxygen === null ? "–" : r.oxygen + "%"})` });
  if (S.view === "ai") render();
}

/* ---------- clicks ---------- */
stage.addEventListener("click", e => {
  const el = e.target.closest("button"); if (!el) return;
  const d = el.dataset;
  if (d.pick) { pick(d.pick, +d.i); return; }
  if (d.lang) { S.lang = d.lang; render(); return; }
  if (d.set) { S[d.set] = d.val; if (d.set === "sound") beep(1); render(); return; }
  if (d.sev) { S.sev = d.sev; $$("[data-sev]").forEach(b => b.setAttribute("aria-pressed", String(b === el))); return; }
  if (d.tab) { S.tab = d.tab; render(); return; }
  if (d.got) { S.openRep = +d.got; api("POST", `/api/hospitals/${S.hospId}/patients/${d.got}/received`).then(loadHospital); return; }
  if (d.watch) { watchLive(+d.watch); return; }
  if (d.reason) { S.reason = d.reason; render(); return; }
  if (d.q) { ask(t(d.q)); return; }
  if (d.note) { const ta = $("#noteIn"); ta.value = (ta.value ? ta.value + ". " : "") + t(d.note); ta.focus(); return; }
  if (d.call) { S.callTo = +d.call; S.callAt = performance.now(); go("calling"); return; }
  if (d.go) { go(d.go); return; }
  switch (d.act) {
    case "role-crew": S.settings = false; go(S.staff && S.amb ? (S.trip ? (S.rep ? "report" : "care") : "ready") : "start"); break;
    case "role-net": S.settings = false; go("net"); break;
    case "role-hosp": S.settings = false; go("hospital"); break;
    case "settings": S.settings = true; render(); break;
    case "closeset": S.settings = false; render(); break;
    case "signout": if (S.staff) api("DELETE", "/api/shifts/me"); setToken(null); clearTrip(); Object.assign(S, { staff: null, amb: null, settings: false, hist: [] }); go("welcome", false); break;
    case "opencall": go("call"); break;
    case "accept": S.hosp = +$("#hospSel").value; go("check"); break;
    case "cant": S.dialog = "cant"; S.reason = null; render(); break;
    case "closedlg": S.dialog = null; render(); break;
    case "sendreason": api("POST", `/api/calls/${S.call.id}/decline`, { reason: S.reason }).then(ok => { if (ok) { S.dialog = null; S.reason = null; S.hist = []; go("ready", false); } }); break;
    case "sensorhelp": go("sensor"); break;
    case "retry": S.oxyOk = true; go("check", false); break;
    case "nooxy": S.oxyOk = false; startCare(el); break;
    case "startcare": startCare(el); break;
    case "seen": seen(); break;
    case "callhosp": if (S.live && S.live.alert && !S.live.alert.seen_at) seen(); go("hosp"); break;
    case "closetoast": { clearTimeout(toastTimer); S.toast = null; const ts = $("#toastSlot"); if (ts) ts.innerHTML = ""; break; }
    case "endcall": { const h = DATA.hospitals[S.callTo || 0], s = Math.max(1, Math.floor((performance.now() - S.callAt) / 1000));
      el.disabled = true;
      api("POST", `/api/trips/${S.trip}/phone`, { hospital_id: h.id, seconds: s }).then(ok => { S.view = "care"; S.hist = S.hist.filter(v => v !== "hosp" && v !== "calling"); render(true); if (ok) toast(t("call_saved")); }); break; }
    case "savenote": { const v = $("#noteIn").value.trim(); if (!v) { $("#noteIn").focus(); return; } el.disabled = true;
      api("POST", `/api/trips/${S.trip}/notes`, { text: v.slice(0, 500) }).then(async ok => { el.disabled = false; if (!ok) return; if (S.rep) S.rep = await api("GET", `/api/trips/${S.trip}/report`); back(); toast("✓ " + t("save_note")); }); break; }
    case "arrive": el.disabled = true; api("POST", `/api/trips/${S.trip}/arrive`).then(r => { el.disabled = false; if (r) { S.rep = r; go("report"); } }); break;
    case "send": el.disabled = true; api("POST", `/api/trips/${S.trip}/send`).then(r => { el.disabled = false; if (r) { S.rep = r; S.hist = []; render(); beep(1, 1040); } }); break;
    case "pdf": window.print(); break;
    case "finish": el.disabled = true; api("POST", `/api/trips/${S.trip}/finish`).then(r => { el.disabled = false; if (r) { S.sum = r; S.trip = null; go("done"); } }); break;
    case "nexttrip": clearTrip(); S.hist = []; go("ready", false); break;
    case "back": if (["net", "hospital"].includes(S.view) && !S.hist.length) go("welcome", false); else back(); break;
    default: if (d.act) netClick(d.act, el);
  }
});
stage.addEventListener("change", e => {
  if (e.target.id === "hospSel") S.hosp = +e.target.value;
  if (e.target.id === "hospView") { S.hospId = +e.target.value; S.patients = []; drawHospital(); loadHospital(); }
  netChange(e.target);
});
stage.addEventListener("input", e => netInput(e.target));
stage.addEventListener("toggle", e => { const i = +e.target.dataset.trip; if (i) S.openRep = e.target.open ? i : S.openRep === i ? null : S.openRep; }, true);
stage.addEventListener("submit", e => {
  e.preventDefault();
  if (e.target.id === "startForm") {
    if (!S.staff) { $("#startErr").textContent = t("err_name"); $("#in-staff").focus(); return; }
    if (!S.amb) { $("#startErr").textContent = t("err_amb"); $("#in-amb").focus(); return; }
    signIn();
  }
  if (e.target.id === "askForm") { const v = $("#askIn").value.trim(); if (v) ask(v); }
});
async function signIn() {
  const x = await api("POST", "/api/shifts", { staff_id: S.staff.id, ambulance_id: S.amb.name });
  if (x) { setToken(x.token); S.hist = []; S.ended = false; go("ready", false); }
}
/* the next emergency call; tries again while there is no connection */
function offerCall() {
  clearTimeout(S.callTimer);
  S.callTimer = setTimeout(async () => {
    if (S.view !== "ready") return;
    const c = await api("GET", "/api/calls/next"), r = c && await api("GET", `/api/network/replays/${c.replay_id}`);
    if (S.view !== "ready") return;
    if (!r) { offerCall(); return; }
    S.call = c; S.route = r;
    $("#callSlot").innerHTML = `<button class="callcard" type="button" data-act="opencall"><span class="ringbell">${I.phone()}</span><div><b>${t("newcall")}</b><span>${t("what_v")} · ${t("where_v")}</span></div><span class="go">${t("view_call")}</span></button>`; beep(2, 660);
  }, 1500);
}
/* the server does not know this shift any more (the free hosting was restarted): start again with a clear message */
function sessionEnded() { setToken(null); clearTrip(); Object.assign(S, { staff: null, amb: null, hist: [], ended: true }); if (!["net", "hospital", "welcome"].includes(S.view)) go("start", false); }
function clearTrip() { Object.assign(S, { trip: null, live: null, rep: null, sum: null, call: null, tower: null, chat: [], oxyOk: true, sev: "sev2" }); }
function useTrip(x) { S.trip = x.id; S.live = x; S.tower = x.ai.tower; S.hosp = DATA.hospitals.findIndex(h => h.id === x.hospital_id); }
async function startCare(el) {
  el.disabled = true;
  const x = await api("POST", "/api/trips", { call_id: S.call.id, hospital_id: DATA.hospitals[S.hosp].id, severity: S.sev, oxygen_sensor: S.oxyOk });
  el.disabled = false;
  if (x) { useTrip(x); S.hist = []; go("care", false); }
}
async function seen() { const x = await api("POST", `/api/trips/${S.trip}/alert/seen`); if (x) { S.live = x; updateCare(); } }
document.addEventListener("keydown", e => { if (e.key === "Escape" && (S.settings || S.dialog)) { S.settings = false; S.dialog = null; render(); } });

/* ---------- start: lists, map, and the trip that is not finished (after the page was loaded again) ---------- */
(async () => {
  const [lists, map] = await Promise.all([api("GET", "/api/setup"), api("GET", "/api/network/map")]);
  if (!lists || !map) { stage.innerHTML = `<div class="center"><h2>${t("offline")}</h2><button class="btn" onclick="location.reload()">${t("try_again")}</button></div>`; return; }
  window.DATA = lists; window.MAP = map;
  const me = TOKEN && await api("GET", "/api/shifts/me");
  if (me) {
    S.staff = me.staff; S.amb = me.ambulance;
    if (me.trip) {
      useTrip(me.trip); S.route = await api("GET", `/api/network/replays/${me.trip.replay_id}`);
      if (me.trip.status !== "driving") S.rep = await api("GET", `/api/trips/${S.trip}/report`);
    }
  } else setToken(null);
  const h = (location.hash || "").slice(1);
  S.view = ["net", "hospital"].includes(h) ? h : me && h && h !== "welcome" ? (S.trip ? (S.rep ? "report" : "care") : "ready") : "welcome";
  render(true);
})();
