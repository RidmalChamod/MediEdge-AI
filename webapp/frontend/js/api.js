/* Calls to the backend. api() returns the answer (true if it is empty), or null after showing the problem. */
let TOKEN = null;
try { TOKEN = sessionStorage.getItem("mediedge-token"); } catch (e) {}
function setToken(x) { TOKEN = x; try { x ? sessionStorage.setItem("mediedge-token", x) : sessionStorage.removeItem("mediedge-token"); } catch (e) {} }
function setOffline(on) { if (S.offline === on) return; S.offline = on; const el = document.getElementById("offline"); if (el) el.hidden = !on; }
async function api(method, path, body) {
  try {
    const r = await fetch(path, { method, headers: { ...(TOKEN ? { "X-Token": TOKEN } : {}), ...(body ? { "Content-Type": "application/json" } : {}) }, body: body ? JSON.stringify(body) : undefined });
    setOffline(r.status >= 500);
    if (r.ok) return r.status === 204 ? true : await r.json();
    if (r.status === 401 && TOKEN) { sessionEnded(); return null; }
    console.warn(method, path, r.status, await r.text());
    if (method !== "GET") toast(t("not_saved"));
  } catch (e) { setOffline(true); if (method !== "GET") toast(t("not_saved")); }
  return null;
}
