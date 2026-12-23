/* ============================================================================
   core.js — API client, DOM helpers, formatting, toasts.
   No framework. Loaded first; everything else hangs off window.App.
   ========================================================================== */

window.App = window.App || {};

(function (App) {
  "use strict";

  /* ------------------------------------------------------------------ auth */

  const TOKEN_KEY = "nirvans.token";
  const USER_KEY = "nirvans.user";

  App.auth = {
    token: null,
    user: null,
    load() {
      try {
        this.token = sessionStorage.getItem(TOKEN_KEY);
        const u = sessionStorage.getItem(USER_KEY);
        this.user = u ? JSON.parse(u) : null;
      } catch (e) { this.token = null; this.user = null; }
      return this.token;
    },
    set(token, user) {
      this.token = token; this.user = user;
      try {
        sessionStorage.setItem(TOKEN_KEY, token);
        sessionStorage.setItem(USER_KEY, JSON.stringify(user));
      } catch (e) { /* private mode — session still works in memory */ }
    },
    clear() {
      this.token = null; this.user = null;
      try { sessionStorage.removeItem(TOKEN_KEY); sessionStorage.removeItem(USER_KEY); }
      catch (e) {}
    }
  };

  /* ------------------------------------------------------------------- api */

  async function request(path, opts = {}) {
    const headers = Object.assign({}, opts.headers || {});
    if (App.auth.token) headers["Authorization"] = "Bearer " + App.auth.token;
    if (opts.body && !(opts.body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(opts.body);
    }
    const res = await fetch(path, Object.assign({}, opts, { headers }));
    let data = null;
    const ct = res.headers.get("content-type") || "";
    if (ct.includes("application/json")) { try { data = await res.json(); } catch (e) {} }
    if (!res.ok) {
      const msg = (data && data.error) || `Request failed (${res.status})`;
      if (res.status === 401 && App.auth.token) { App.auth.clear(); location.hash = "#/login"; }
      const err = new Error(msg); err.status = res.status; err.data = data;
      throw err;
    }
    return data;
  }

  App.api = {
    get:  (p)      => request(p),
    post: (p, b)   => request(p, { method: "POST", body: b || {} }),
    put:  (p, b)   => request(p, { method: "PUT", body: b || {} }),
    upload: (p, fd) => request(p, { method: "POST", body: fd })
  };

  /* --------------------------------------------------------------- helpers */

  App.esc = function (s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  };

  /* Very small markdown subset for assistant replies: **bold**, - lists, line breaks. */
  App.md = function (s) {
    const lines = String(s || "").split("\n");
    let out = "", inList = false;
    for (const raw of lines) {
      let line = App.esc(raw.trim());
      line = line.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
      if (/^[-*]\s+/.test(line)) {
        if (!inList) { out += "<ul>"; inList = true; }
        out += "<li>" + line.replace(/^[-*]\s+/, "") + "</li>";
      } else if (/^\d+\.\s+/.test(line)) {
        if (!inList) { out += "<ul>"; inList = true; }
        out += "<li>" + line.replace(/^\d+\.\s+/, "") + "</li>";
      } else {
        if (inList) { out += "</ul>"; inList = false; }
        if (line) out += "<p>" + line + "</p>";
      }
    }
    if (inList) out += "</ul>";
    return out;
  };

  App.fmt = {
    n: (v, d = 1) => (v === null || v === undefined || isNaN(v)) ? "—" : Number(v).toFixed(d),
    i: (v) => (v === null || v === undefined || isNaN(v)) ? "—" : Math.round(v).toLocaleString("en-IN"),
    pct: (v, d = 1) => (v === null || v === undefined || isNaN(v)) ? "—" : Number(v).toFixed(d) + "%",
    date: (s) => { if (!s) return "—"; const d = new Date(s);
                   return isNaN(d) ? "—" : d.toLocaleDateString("en-IN",
                     { day: "2-digit", month: "short", year: "numeric" }); },
    hours: (h) => !h ? "0 h" : (h >= 1 ? Math.round(h) + " h" : h.toFixed(1) + " h"),
    trunc: (s, n) => { s = String(s || ""); return s.length > n ? s.slice(0, n - 1) + "…" : s; }
  };

  App.readinessColour = function (pct) {
    if (pct >= 85) return "var(--ok)";
    if (pct >= 65) return "var(--primary-2)";
    if (pct >= 50) return "var(--warn)";
    return "var(--danger)";
  };

  App.levelLabel = function (lvl) {
    const names = ["None", "Awareness", "Working", "Practitioner", "Advanced", "Expert"];
    return names[Math.max(0, Math.min(5, Math.round(lvl)))] || "None";
  };

  /* Level track: filled squares up to `cur`, outlined square at the target. */
  App.levelTrack = function (cur, target) {
    let h = '<div class="lvl-track" title="Current ' + App.fmt.n(cur, 1) +
            ' / target ' + target + '">';
    for (let i = 1; i <= 5; i++) {
      const on = cur >= i - 0.25;
      const tgt = Math.round(target) === i && !on;
      h += '<i class="' + (on ? "on" : tgt ? "tgt" : "") + '"></i>';
    }
    return h + "</div>";
  };

  /* --------------------------------------------------------------- toasts */

  App.toast = function (msg, kind) {
    let wrap = document.querySelector(".toast-wrap");
    if (!wrap) {
      wrap = document.createElement("div");
      wrap.className = "toast-wrap";
      document.body.appendChild(wrap);
    }
    const el = document.createElement("div");
    el.className = "toast" + (kind ? " " + kind : "");
    el.textContent = msg;
    wrap.appendChild(el);
    setTimeout(() => { el.style.opacity = "0"; el.style.transition = "opacity .3s"; }, 3200);
    setTimeout(() => el.remove(), 3600);
  };

  /* --------------------------------------------------------------- DOM ops */

  App.$ = (sel, root) => (root || document).querySelector(sel);
  App.$$ = (sel, root) => Array.prototype.slice.call((root || document).querySelectorAll(sel));

  App.loading = (label) =>
    '<div class="loading"><span class="spinner"></span> ' +
    App.esc(label || "Computing…") + "</div>";

  App.empty = (icon, title, sub) =>
    '<div class="empty"><div class="big">' + App.esc(icon) + "</div><div><strong>" +
    App.esc(title) + "</strong></div>" +
    (sub ? '<div class="small mt-s">' + App.esc(sub) + "</div>" : "") + "</div>";

  /* Delegated click handling keeps every view free of manual listener cleanup. */
  App.actions = {};
  document.addEventListener("click", function (ev) {
    const el = ev.target.closest("[data-act]");
    if (!el) return;
    const fn = App.actions[el.getAttribute("data-act")];
    if (fn) { ev.preventDefault(); fn(el, ev); }
  });

  App.DOMAIN_COLOUR = {
    statistical: "#1e6091", technical: "#168aad",
    governance: "#b5651d", behavioural: "#6a4c93"
  };

})(window.App);
