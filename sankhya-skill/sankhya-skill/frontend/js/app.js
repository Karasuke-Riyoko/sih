/* ============================================================================
   app.js — shell, hash router, login screen.
   ========================================================================== */

(function (App) {
  "use strict";
  const esc = App.esc;

  const NAV = [
    { group: "My development", items: [
      { id: "dashboard",  icon: "◎", label: "Dashboard" },
      { id: "gaps",       icon: "▤", label: "Skill Gaps" },
      { id: "path",       icon: "↗", label: "Learning Path" },
      { id: "learning",   icon: "▶", label: "My Learning" }
    ]},
    { group: "Learn", items: [
      { id: "catalogue",  icon: "⌕", label: "Course Catalogue" },
      { id: "assess",     icon: "✎", label: "Assessments", pill: "AI" },
      { id: "assistant",  icon: "✦", label: "Assistant", pill: "AI" }
    ]},
    { group: "Account", items: [
      { id: "profile",    icon: "☰", label: "My Profile" }
    ]},
    { group: "Administration", admin: true, items: [
      { id: "admin",        icon: "▦", label: "Workforce Overview" },
      { id: "competencies", icon: "≡", label: "Competency Map" },
      { id: "forecast",     icon: "◈", label: "Skill Forecast", pill: "AI" },
      { id: "capacity",     icon: "◱", label: "Capacity Plan" },
      { id: "officials",    icon: "☷", label: "Officials Register" },
      { id: "system",       icon: "⚙", label: "System & Audit" }
    ]}
  ];

  const ADMIN_ROUTES = new Set(["admin", "competencies", "forecast", "capacity",
                                "officials", "system"]);

  App.go = function (route) {
    location.hash = "#/" + route;
  };

  App.actions["go"] = (el) => App.go(el.getAttribute("data-route"));

  App.actions["logout"] = async () => {
    try { await App.api.post("/api/auth/logout"); } catch (e) {}
    App.auth.clear();
    location.hash = "#/login";
    location.reload();
  };

  /* ------------------------------------------------------------------ login */

  function renderLogin() {
    document.body.innerHTML = `
    <div class="login-wrap"><div class="login">
      <div class="pitch">
        <div class="row tight mb-s">
          <div class="chakra" style="width:30px;height:30px;border:2.5px solid #f0a04b;
            border-radius:50%;position:relative"></div>
          <b style="color:#fff;font-size:1.05rem;letter-spacing:-.02em">Sankhya-Skill</b>
        </div>
        <h1>AI Skill Intelligence &amp; Learning Platform</h1>
        <div class="lead">Competency assessment, automated skill-gap analysis and personalised
          learning pathways for officials of India's Official Statistical System — integrated
          with iGOT Karmayogi and the NSSTA TPAC training calendar.</div>
        <ul>
          <li><span class="tick">✓</span><span><b>Automatic competency profiling</b> from
            designation, tenure, qualifications, assignment and training history</span></li>
          <li><span class="tick">✓</span><span><b>Skill-gap analysis</b> against the competency
            framework for your role — and the next one up</span></li>
          <li><span class="tick">✓</span><span><b>Personalised pathways</b> sequenced and
            de-duplicated from the iGOT and TPAC catalogues</span></li>
          <li><span class="tick">✓</span><span><b>AI assessment engine</b> that writes MCQs from
            any document you upload and grades them with explanations</span></li>
          <li><span class="tick">✓</span><span><b>Predictive workforce analytics</b> for
            administrators planning capacity building</span></li>
        </ul>
      </div>
      <div class="form">
        <h2>Sign in</h2>
        <p class="small muted">Single Sign-On is stubbed for the demo. Use a credential below.</p>
        <form id="loginform" class="mt">
          <label class="field"><span>Email or employee code</span>
            <input type="text" id="identifier" autocomplete="username" required
              value="learner@mospi.gov.in"></label>
          <label class="field"><span>Password</span>
            <input type="password" id="password" autocomplete="current-password" required
              value="learner123"></label>
          <div id="err" class="small" style="color:var(--danger);min-height:18px"></div>
          <button class="btn primary block" type="submit" id="submit">Sign in</button>
        </form>
        <div class="demo-cred">
          <div class="r"><span>Learner (Senior Statistical Officer)</span>
            <b>learner@mospi.gov.in / learner123</b></div>
          <div class="r"><span>Administrator (Director)</span>
            <b>admin@mospi.gov.in / admin123</b></div>
          <div class="row tight mt-s">
            <button class="btn sm" id="asLearner">Use learner</button>
            <button class="btn sm" id="asAdmin">Use admin</button>
          </div>
        </div>
      </div>
    </div></div>`;

    const set = (u, p) => {
      App.$("#identifier").value = u; App.$("#password").value = p;
    };
    App.$("#asLearner").onclick = () => set("learner@mospi.gov.in", "learner123");
    App.$("#asAdmin").onclick = () => set("admin@mospi.gov.in", "admin123");

    App.$("#loginform").onsubmit = async (ev) => {
      ev.preventDefault();
      const btn = App.$("#submit");
      btn.disabled = true; btn.innerHTML = '<span class="spinner"></span> Signing in…';
      App.$("#err").textContent = "";
      try {
        const res = await App.api.post("/api/auth/login", {
          identifier: App.$("#identifier").value.trim(),
          password: App.$("#password").value
        });
        App.auth.set(res.token, res.user);
        location.hash = res.user.is_admin ? "#/admin" : "#/dashboard";
        boot();
      } catch (e) {
        App.$("#err").textContent = e.message;
        btn.disabled = false; btn.textContent = "Sign in";
      }
    };
  }

  /* ------------------------------------------------------------------ shell */

  function renderShell() {
    const u = App.auth.user || {};
    const nav = NAV.filter(g => !g.admin || u.is_admin).map(g => `
      <div class="nav-group"><div class="label">${esc(g.group)}</div>
        ${g.items.map(i => `<a href="#/${i.id}" data-route="${i.id}">
          <span class="ico">${i.icon}</span>${esc(i.label)}
          ${i.pill ? `<span class="pill">${esc(i.pill)}</span>` : ""}</a>`).join("")}
      </div>`).join("");

    document.body.innerHTML = `
    <div class="app">
      <aside class="sidebar">
        <div class="brand">
          <div class="mark"><span class="chakra"></span> Sankhya-Skill</div>
          <div class="tag">AI Skill Intelligence Platform<br>Ministry of Statistics &amp;
            Programme Implementation</div>
        </div>
        <nav class="nav">${nav}</nav>
        <div class="sidebar-foot">
          <div class="who">${esc(u.name || "")}</div>
          <div class="role">${esc(u.role_name || "")}${u.is_admin ? " · Administrator" : ""}</div>
          <button class="btn sm light block" data-act="logout">Sign out</button>
        </div>
      </aside>
      <main class="main">
        <div class="topbar">
          <div><h1 id="ptitle">…</h1><div class="sub" id="psub"></div></div>
          <div class="spacer"></div>
          <span class="badge" title="Every score on this screen is computed live by the AI engine">
            ⚙ engine: live</span>
        </div>
        <div class="content" id="view"></div>
      </main>
    </div>`;
  }

  /* ----------------------------------------------------------------- router */

  App.render = async function () {
    const hash = (location.hash || "#/dashboard").replace(/^#\/?/, "") || "dashboard";
    const route = hash.split("/")[0];
    const u = App.auth.user || {};

    if (ADMIN_ROUTES.has(route) && !u.is_admin) { App.go("dashboard"); return; }
    const view = App.views[route];
    if (!view) { App.go(u.is_admin ? "admin" : "dashboard"); return; }

    App.$$(".nav a").forEach(a => a.classList.toggle("active",
      a.getAttribute("data-route") === route));
    App.$("#ptitle").textContent = view.title;
    App.$("#psub").textContent = view.subtitle || "";

    const el = App.$("#view");
    el.innerHTML = App.loading();
    try {
      await view.render(el);
    } catch (e) {
      console.error(e);
      el.innerHTML = App.empty("⚠️", "Could not load this view", e.message);
      App.toast(e.message, "err");
    }
    window.scrollTo(0, 0);
  };

  /* ------------------------------------------------------------------- boot */

  async function boot() {
    if (!App.auth.token) { renderLogin(); return; }
    try {
      const me = await App.api.get("/api/me");
      App.auth.set(App.auth.token, me);
    } catch (e) {
      App.auth.clear(); renderLogin(); return;
    }
    renderShell();
    if (!location.hash || location.hash === "#/login") {
      location.hash = App.auth.user.is_admin ? "#/admin" : "#/dashboard";
    }
    App.render();
  }

  window.addEventListener("hashchange", () => {
    if (!App.auth.token) { renderLogin(); return; }
    if (!App.$(".app")) { renderShell(); }
    App.render();
  });

  App.auth.load();
  document.addEventListener("DOMContentLoaded", boot);
  if (document.readyState !== "loading") boot();

})(window.App);
