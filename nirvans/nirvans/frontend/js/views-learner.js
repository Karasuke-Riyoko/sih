/* ============================================================================
   views-learner.js — the officer-facing views.
   ========================================================================== */

(function (App) {
  "use strict";
  const esc = App.esc, fmt = App.fmt, api = App.api;
  const V = App.views = App.views || {};

  const DOM_ORDER = ["statistical", "technical", "governance", "behavioural"];
  const DOM_SHORT = { statistical: "Statistical", technical: "Technical",
                      governance: "Governance", behavioural: "Behavioural" };

  function courseBadges(c) {
    return `<span class="badge ${c.source === "igot" ? "igot" : "tpac"}">${esc(c.source_label)}</span>
            <span class="badge">${esc(c.level)}</span>
            <span class="badge">${esc(fmt.hours(c.duration_hours))}</span>
            <span class="badge">${esc(c.modality)}</span>
            <span class="badge">★ ${esc(c.rating)}</span>`;
  }

  function courseCard(item, opts) {
    opts = opts || {};
    const c = item.course || item;
    const match = item.match_percent;
    const covers = (item.covers || []).slice(0, 3);
    return `<div class="course">
      <div class="row" style="justify-content:space-between;align-items:flex-start;gap:10px">
        <div class="t">${opts.seq ? '<span class="badge accent">' + opts.seq + "</span> " : ""}${esc(c.title)}</div>
        ${match != null ? `<div class="match nowrap">${fmt.n(match, 0)}%</div>` : ""}
      </div>
      <div class="meta">${courseBadges(c)}</div>
      <div class="desc">${esc(fmt.trunc(c.description, 210))}</div>
      ${item.reason ? `<div class="why">${esc(item.reason)}</div>` : ""}
      ${covers.length ? `<div class="row tight">${covers.map(x =>
        `<span class="badge ${esc(x.severity)}">${esc(x.competency)} +${fmt.n(x.closes, 1)}</span>`).join("")}</div>` : ""}
      <div class="row" style="justify-content:space-between;margin-top:auto;padding-top:6px">
        <span class="small muted">${esc(c.provider)}</span>
        <span class="row tight">
          <button class="btn sm" data-act="course-detail" data-id="${esc(c.id)}">Details</button>
          ${opts.enrolled ? '<span class="badge ok">Enrolled</span>'
            : `<button class="btn sm primary" data-act="enrol" data-id="${esc(c.id)}">Enrol</button>`}
        </span>
      </div>
    </div>`;
  }
  App.courseCard = courseCard;

  /* =====================================================================
     Dashboard
     ===================================================================== */

  V.dashboard = {
    title: "My Competency Dashboard",
    subtitle: "AI-inferred competency profile, skill gaps and readiness",
    async render(el) {
      el.innerHTML = App.loading("Profiling competencies and computing gaps…");
      const [prof, gaps, path, enr] = await Promise.all([
        api.get("/api/me/profile"), api.get("/api/me/gaps"),
        api.get("/api/me/path"), api.get("/api/me/enrolments")
      ]);
      App.cache = { prof, gaps, path };

      const ds = prof.domain_summary;
      const dg = gaps.domain_gaps;
      const axes = DOM_ORDER.map(d => ({ label: DOM_SHORT[d], colour: App.DOMAIN_COLOUR[d] }));
      const radar = App.chart_radar(axes, [
        { name: "Your level", values: DOM_ORDER.map(d => ds[d]), colour: "#1b5091" },
        { name: "Role target", values: DOM_ORDER.map(d => dg[d].avg_target), colour: "#c2410c", dash: true }
      ], { size: 330 });

      const completedHours = enr.enrolments
        .filter(e => e.status === "completed").reduce((a, e) => a + (e.hours || 0), 0);
      const inProgress = enr.enrolments.filter(e => e.status === "in_progress");

      const sev = gaps.severity_counts;

      el.innerHTML = `
      <div class="grid g-4 mb">
        <div class="card">
          <div class="stat"><span class="k">Role readiness</span>
            <span class="v" style="color:${App.readinessColour(gaps.role_readiness)}">
              ${fmt.n(gaps.role_readiness, 1)}<small>%</small></span>
            <span class="d">against ${esc(gaps.role_name)}</span></div>
          <div class="bar mt-s"><i style="width:${gaps.role_readiness}%;
            background:${App.readinessColour(gaps.role_readiness)}"></i></div>
        </div>
        <div class="card">
          <div class="stat"><span class="k">Promotion readiness</span>
            <span class="v" style="color:${App.readinessColour(gaps.promotion_readiness || 0)}">
              ${gaps.promotion_readiness == null ? "—" : fmt.n(gaps.promotion_readiness, 1) + "<small>%</small>"}</span>
            <span class="d">${gaps.next_roles.length ? "for " + esc(gaps.next_roles[0].name) : "top of ladder"}</span></div>
          <div class="bar mt-s"><i style="width:${gaps.promotion_readiness || 0}%;
            background:${App.readinessColour(gaps.promotion_readiness || 0)}"></i></div>
        </div>
        <div class="card">
          <div class="stat"><span class="k">Open skill gaps</span>
            <span class="v">${sev.critical + sev.high + sev.moderate}</span>
            <span class="d">${sev.critical} critical · ${sev.high} high · ${sev.moderate} moderate</span></div>
        </div>
        <div class="card">
          <div class="stat"><span class="k">Learning logged</span>
            <span class="v">${fmt.i(completedHours)}<small> h</small></span>
            <span class="d">${enr.enrolments.filter(e => e.status === "completed").length} completed ·
              ${inProgress.length} in progress</span></div>
        </div>
      </div>

      <div class="grid g-2-1 mb">
        <div class="card">
          <div class="card-head"><div><h3>Competency profile vs role requirement</h3>
            <p>Averaged across each competency domain. Solid = your inferred level,
               dashed = what ${esc(gaps.role_name)} requires.</p></div></div>
          <div class="grid g-2" style="align-items:center">
            ${radar}
            <div>${App.chart_gapbars(DOM_ORDER.map(d => ({
              label: DOM_SHORT[d] + "  (" + dg[d].open_gaps + " open)",
              current: ds[d], target: dg[d].avg_target, colour: App.DOMAIN_COLOUR[d]
            })), {})}
            <div class="small muted mt-s">Orange marker = target level.
              Profile computed in ${prof.compute_ms} ms from ${esc(prof.official.trainings.length)}
              training records, qualifications, assignment text and assessment results.</div></div>
          </div>
        </div>

        <div class="card">
          <div class="card-head"><div><h3>Projected impact</h3>
            <p>If you complete your recommended pathway</p></div></div>
          <div class="center">
            ${App.chart_ring(path.projected_readiness, { size: 152, caption: "PROJECTED",
              ghost: path.current_readiness })}
            <div class="mt-s"><span class="badge ok">+${fmt.n(path.readiness_uplift, 1)} points</span></div>
            <div class="small muted mt-s">${path.course_count} courses ·
              ${fmt.i(path.total_hours)} hours · about ${path.estimated_weeks} weeks
              at 6 h/week</div>
            <button class="btn primary block mt" data-act="go" data-route="path">
              View my learning path →</button>
          </div>
        </div>
      </div>

      <div class="grid g-2">
        <div class="card">
          <div class="card-head"><div><h3>Priority skill gaps</h3>
            <p>Ranked by shortfall × criticality × departmental priority</p></div>
            <div class="spacer"></div>
            <button class="btn sm ghost" data-act="go" data-route="gaps">All gaps →</button></div>
          ${gaps.top_gaps.slice(0, 6).map(g => `
            <div style="margin-bottom:13px">
              <div class="row" style="justify-content:space-between;gap:8px">
                <span style="font-weight:600;font-size:.86rem">${esc(g.competency)}</span>
                <span class="badge ${esc(g.severity)}">${esc(g.severity)}</span>
              </div>
              <div class="row" style="justify-content:space-between;margin-top:5px">
                ${App.levelTrack(g.current_level, g.target_level)}
                <span class="small muted tabular">${fmt.n(g.current_level, 1)} → ${g.target_level}
                  · ${esc(App.levelLabel(g.target_level))}</span>
              </div>
            </div>`).join("")}
        </div>

        <div class="card">
          <div class="card-head"><div><h3>Top recommendations</h3>
            <p>From iGOT Karmayogi and the NSSTA TPAC calendar</p></div>
            <div class="spacer"></div>
            <button class="btn sm ghost" data-act="go" data-route="path">More →</button></div>
          ${path.stages.flatMap(s => s.items).slice(0, 3).map(i => `
            <div style="padding:11px 0;border-bottom:1px solid var(--border)">
              <div class="row" style="justify-content:space-between;gap:8px">
                <b style="font-size:.87rem">${esc(i.course.title)}</b>
                <span class="match nowrap">${fmt.n(i.match_percent, 0)}%</span></div>
              <div class="row tight mt-s">${courseBadges(i.course)}</div>
              <div class="small muted" style="margin-top:6px">${esc(i.reason)}</div>
            </div>`).join("")}
          ${gaps.strengths.length ? `<div class="mt">
            <div class="small muted mb-s"><b>Your strengths</b></div>
            <div class="row tight">${gaps.strengths.slice(0, 5).map(s =>
              `<span class="badge met">${esc(s.competency)} · ${fmt.n(s.current_level, 1)}</span>`).join("")}</div>
          </div>` : ""}
        </div>
      </div>`;
    }
  };

  /* =====================================================================
     Skill gaps
     ===================================================================== */

  V.gaps = {
    title: "Skill Gap Analysis",
    subtitle: "Every competency, scored against your role — with the evidence behind it",
    async render(el) {
      el.innerHTML = App.loading("Analysing gaps…");
      const [gaps, prof] = await Promise.all([api.get("/api/me/gaps"), api.get("/api/me/profile")]);
      const byId = {}; prof.profile.forEach(p => byId[p.competency_id] = p);

      let filter = "all", domain = "all";

      function rows() {
        return gaps.gaps.filter(g => {
          if (domain !== "all" && g.domain !== domain) return false;
          if (filter === "open") return g.gap > 0.25;
          if (filter === "critical") return g.severity === "critical" || g.severity === "high";
          if (filter === "met") return g.severity === "met";
          return true;
        });
      }

      function draw() {
        const list = rows();
        App.$("#gapbody").innerHTML = list.length ? list.map(g => {
          const p = byId[g.competency_id] || {};
          return `<tr>
            <td>
              <div style="font-weight:600">${esc(g.competency)}</div>
              <div class="row tight" style="margin-top:3px">
                <span class="badge" style="border-color:${App.DOMAIN_COLOUR[g.domain]};
                  color:${App.DOMAIN_COLOUR[g.domain]}">${esc(DOM_SHORT[g.domain])}</span>
                ${g.is_critical_for_role ? '<span class="badge critical">role-critical</span>' : ""}
                ${g.is_department_priority ? '<span class="badge accent">division priority</span>' : ""}
                ${g.is_emerging ? '<span class="badge">emerging tech</span>' : ""}
              </div>
              <details class="drill"><summary>Why this score?</summary>
                ${(p.evidence || []).length ? (p.evidence || []).map(e =>
                  `<div class="ev ${esc(e.source)}"><span class="src">${esc(e.source)}</span> —
                   ${esc(e.text)}</div>`).join("")
                  : '<div class="ev">Inferred from role tenure only — take an assessment to raise confidence.</div>'}
                <div class="small muted" style="margin-top:5px">
                  Confidence ${fmt.pct((p.confidence || 0) * 100, 0)} ·
                  priority score ${fmt.n(g.priority_score, 1)}</div>
              </details>
            </td>
            <td>${App.levelTrack(g.current_level, g.target_level)}</td>
            <td class="num tabular">${fmt.n(g.current_level, 1)}</td>
            <td class="num tabular">${g.target_level}</td>
            <td class="num tabular"><b style="color:${g.gap > 0.25 ? "var(--warn)" : "var(--ok)"}">
              ${g.gap > 0.25 ? "−" + fmt.n(g.gap, 1) : "met"}</b></td>
            <td class="num tabular">${g.future_gap > 0.25 ? "−" + fmt.n(g.future_gap, 1) : "—"}</td>
            <td><span class="badge ${esc(g.severity)}">${esc(g.severity)}</span></td>
          </tr>`;
        }).join("") : '<tr><td colspan="7" class="empty">No competencies match this filter.</td></tr>';
        App.$("#gapcount").textContent = list.length + " of " + gaps.gaps.length;
      }

      el.innerHTML = `
        <div class="grid g-4 mb">
          ${["critical", "high", "moderate", "met"].map(s => `
            <div class="card"><div class="stat">
              <span class="k">${esc(s)} gaps</span>
              <span class="v">${gaps.severity_counts[s] || 0}</span>
              <span class="d">${s === "met" ? "at or above target" : "below role requirement"}</span>
            </div></div>`).join("")}
        </div>

        <div class="card pad-0">
          <div style="padding:16px 18px" class="row">
            <div><h3>Competency-by-competency assessment</h3>
              <p class="small muted" style="margin:3px 0 0">
                Current level is inferred by the AI profiler; target comes from the competency
                framework for ${esc(gaps.role_name)}. "Next role" shows the shortfall against
                ${gaps.next_roles.length ? esc(gaps.next_roles[0].name) : "the next grade"}.</p></div>
            <div class="spacer"></div>
            <span class="small muted" id="gapcount"></span>
          </div>
          <div style="padding:0 18px 14px" class="row tight">
            <span class="small muted">Show:</span>
            ${[["all", "All"], ["open", "Open gaps"], ["critical", "Critical & high"], ["met", "Already met"]]
              .map(([k, l]) => `<span class="chip ${k === "all" ? "on" : ""}" data-f="${k}">${l}</span>`).join("")}
            <span class="small muted" style="margin-left:12px">Domain:</span>
            <span class="chip on" data-d="all">All</span>
            ${DOM_ORDER.map(d => `<span class="chip" data-d="${d}">${DOM_SHORT[d]}</span>`).join("")}
          </div>
          <div class="table-wrap">
            <table class="tbl"><thead><tr>
              <th style="width:38%">Competency</th><th>Level</th>
              <th class="num">Current</th><th class="num">Target</th>
              <th class="num">Gap</th><th class="num">Next role</th><th>Severity</th>
            </tr></thead><tbody id="gapbody"></tbody></table>
          </div>
        </div>`;

      App.$$("[data-f]", el).forEach(c => c.onclick = () => {
        filter = c.getAttribute("data-f");
        App.$$("[data-f]", el).forEach(x => x.classList.toggle("on", x === c));
        draw();
      });
      App.$$("[data-d]", el).forEach(c => c.onclick = () => {
        domain = c.getAttribute("data-d");
        App.$$("[data-d]", el).forEach(x => x.classList.toggle("on", x === c));
        draw();
      });
      draw();
    }
  };

  /* =====================================================================
     Learning path
     ===================================================================== */

  V.path = {
    title: "My Learning Path",
    subtitle: "Sequenced, de-duplicated and costed — built from your open gaps",
    async render(el) {
      el.innerHTML = App.loading("Building your pathway…");
      const [path, recos, enr] = await Promise.all([
        api.get("/api/me/path"), api.get("/api/me/recommendations?limit=18"),
        api.get("/api/me/enrolments")
      ]);
      const enrolled = new Set(enr.enrolments.map(e => e.course_id));
      const inPath = new Set(path.stages.flatMap(s => s.items.map(i => i.course_id)));

      el.innerHTML = `
      <div class="grid g-4 mb">
        <div class="card"><div class="stat"><span class="k">Courses</span>
          <span class="v">${path.course_count}</span>
          <span class="d">${path.igot_count} iGOT · ${path.tpac_count} NSSTA TPAC</span></div></div>
        <div class="card"><div class="stat"><span class="k">Total effort</span>
          <span class="v">${fmt.i(path.total_hours)}<small> h</small></span>
          <span class="d">≈ ${path.estimated_weeks} weeks at 6 h/week</span></div></div>
        <div class="card"><div class="stat"><span class="k">Readiness now</span>
          <span class="v">${fmt.n(path.current_readiness, 1)}<small>%</small></span>
          <span class="d">against your current role</span></div></div>
        <div class="card"><div class="stat"><span class="k">After completion</span>
          <span class="v" style="color:var(--ok)">${fmt.n(path.projected_readiness, 1)}<small>%</small></span>
          <span class="d">+${fmt.n(path.readiness_uplift, 1)} points projected</span></div></div>
      </div>

      ${path.stages.map((stage, si) => `
        <div class="stage-head">
          <span class="n">${si + 1}</span>
          <h2>${esc(stage.stage)}</h2>
          <span class="badge">${stage.items.length} course${stage.items.length === 1 ? "" : "s"}</span>
          <span class="badge">${fmt.i(stage.items.reduce((a, i) => a + i.course.duration_hours, 0))} h</span>
          <span class="line"></span>
        </div>
        <div class="grid g-3">
          ${stage.items.map(i => courseCard(i, { seq: i.sequence, enrolled: enrolled.has(i.course_id) })).join("")}
        </div>`).join("")}

      <div class="stage-head"><span class="n">+</span><h2>Other strong matches</h2>
        <span class="small muted">Ranked but not in the sequenced path — usually because
          another course already closes the same gap</span><span class="line"></span></div>
      <div class="grid g-3">
        ${recos.recommendations.filter(r => !inPath.has(r.course_id)).slice(0, 6)
          .map(r => courseCard(r, { enrolled: enrolled.has(r.course_id) })).join("")}
      </div>`;
    }
  };

  /* =====================================================================
     Catalogue
     ===================================================================== */

  V.catalogue = {
    title: "Course Catalogue",
    subtitle: "Semantic search across iGOT Karmayogi and NSSTA TPAC programmes",
    async render(el) {
      el.innerHTML = `
        <div class="card mb">
          <div class="row">
            <input type="search" id="q" placeholder="Search by topic, skill or need — e.g. 'estimating district level poverty' or 'protecting respondent data'" style="flex:1">
            <button class="btn primary" id="go">Search</button>
          </div>
          <div class="row tight mt-s">
            <span class="small muted">Source:</span>
            <span class="chip on" data-s="">All</span>
            <span class="chip" data-s="igot">iGOT Karmayogi</span>
            <span class="chip" data-s="nssta_tpac">NSSTA TPAC</span>
            <span class="small muted" style="margin-left:12px">Level:</span>
            <span class="chip on" data-l="">All</span>
            ${["Foundation", "Intermediate", "Advanced"].map(l =>
              `<span class="chip" data-l="${l}">${l}</span>`).join("")}
          </div>
          <div class="hint">Search is semantic, not keyword matching — describe the problem you
            are trying to solve and the engine will find courses whose content is closest in
            meaning.</div>
        </div>
        <div id="status" class="small muted mb"></div>
        <div id="results" class="grid g-3"></div>`;

      let source = "", level = "";
      const enr = await api.get("/api/me/enrolments");
      const enrolled = new Set(enr.enrolments.map(e => e.course_id));

      async function run() {
        const q = App.$("#q").value.trim();
        App.$("#results").innerHTML = App.loading("Searching…");
        const p = new URLSearchParams();
        if (q) p.set("q", q);
        if (source) p.set("source", source);
        if (level) p.set("level", level);
        const data = await api.get("/api/catalogue?" + p.toString());
        App.$("#status").innerHTML = `${data.count} course${data.count === 1 ? "" : "s"}` +
          (q ? ` matching “${esc(q)}”, ranked by semantic similarity` : " in the catalogue") +
          ` · <span class="badge">${esc(data.igot_status.mode)} mode</span>`;
        App.$("#results").innerHTML = data.courses.length
          ? data.courses.map(c => courseCard(c, { enrolled: enrolled.has(c.id) })).join("")
          : App.empty("🔍", "Nothing matched", "Try describing the task rather than naming a tool.");
      }

      App.$("#go").onclick = run;
      App.$("#q").onkeydown = e => { if (e.key === "Enter") run(); };
      App.$$("[data-s]", el).forEach(c => c.onclick = () => {
        source = c.getAttribute("data-s");
        App.$$("[data-s]", el).forEach(x => x.classList.toggle("on", x === c)); run();
      });
      App.$$("[data-l]", el).forEach(c => c.onclick = () => {
        level = c.getAttribute("data-l");
        App.$$("[data-l]", el).forEach(x => x.classList.toggle("on", x === c)); run();
      });
      run();
    }
  };

  /* =====================================================================
     My learning (enrolments)
     ===================================================================== */

  V.learning = {
    title: "My Learning",
    subtitle: "Enrolments, progress and completion — synced with iGOT Karmayogi",
    async render(el) {
      el.innerHTML = App.loading();
      const data = await api.get("/api/me/enrolments");
      const rows = data.enrolments;
      if (!rows.length) {
        el.innerHTML = App.empty("📚", "No enrolments yet",
          "Enrol from your learning path and progress will appear here.");
        return;
      }
      const group = s => rows.filter(r => r.status === s);
      const section = (title, list, colour) => !list.length ? "" : `
        <div class="stage-head"><h2>${esc(title)}</h2>
          <span class="badge">${list.length}</span><span class="line"></span></div>
        <div class="card pad-0"><div class="table-wrap"><table class="tbl">
          <thead><tr><th style="width:42%">Course</th><th>Source</th><th style="width:22%">Progress</th>
            <th class="num">Hours</th><th>Enrolled</th><th></th></tr></thead><tbody>
          ${list.map(r => `<tr>
            <td><b>${esc(r.course ? r.course.title : r.course_id)}</b>
              <div class="small muted">${esc(r.course ? r.course.level + " · " + r.course.modality : "")}</div></td>
            <td><span class="badge ${r.course && r.course.source === "igot" ? "igot" : "tpac"}">
              ${esc(r.course ? r.course.source_label : r.source)}</span></td>
            <td><div class="bar"><i style="width:${r.progress}%;background:${colour}"></i></div>
              <div class="small muted tabular" style="margin-top:3px">${fmt.n(r.progress, 0)}%</div></td>
            <td class="num tabular">${fmt.n(r.hours, 1)}</td>
            <td class="small">${fmt.date(r.enrolled_on)}</td>
            <td class="nowrap">${r.status === "completed" ? '<span class="badge met">done</span>'
              : `<button class="btn sm" data-act="progress" data-id="${r.id}" data-p="${Math.min(100, r.progress + 25)}">
                   +25%</button>
                 <button class="btn sm primary" data-act="progress" data-id="${r.id}" data-p="100">
                   Complete</button>`}</td>
          </tr>`).join("")}
        </tbody></table></div></div>`;

      el.innerHTML = `
        <div class="grid g-3 mb">
          <div class="card"><div class="stat"><span class="k">Completed</span>
            <span class="v">${group("completed").length}</span></div></div>
          <div class="card"><div class="stat"><span class="k">In progress</span>
            <span class="v">${group("in_progress").length}</span></div></div>
          <div class="card"><div class="stat"><span class="k">Hours logged</span>
            <span class="v">${fmt.i(rows.reduce((a, r) => a + (r.hours || 0), 0))}</span></div></div>
        </div>
        ${section("In progress", group("in_progress"), "var(--primary-2)")}
        ${section("Not started", group("enrolled"), "var(--muted)")}
        ${section("Completed", group("completed"), "var(--ok)")}`;
    }
  };

  /* =====================================================================
     Assessments — the intelligent assessment engine
     ===================================================================== */

  V.assess = {
    title: "AI Assessment Engine",
    subtitle: "Generate MCQs and quizzes from any learning material, with instant evaluation",
    async render(el) {
      el.innerHTML = App.loading();
      const [health, past] = await Promise.all([
        api.get("/api/health"), api.get("/api/assessments")
      ]);

      el.innerHTML = `
      <div class="grid g-1-2 mb">
        <div class="card">
          <div class="card-head"><div><h3>1 · Provide material</h3>
            <p>Upload a document or paste text. Nothing is sent outside this server.</p></div></div>

          <label class="field"><span>Upload learning material</span>
            <input type="file" id="file" accept=".txt,.md,.docx,.pptx,.pdf,.html,.csv">
            <div class="hint">Supported: .docx, .pptx, .pdf, .txt, .md, .html, .csv — max 8 MB.
              DOCX and PPTX are parsed natively; PDF needs pypdf installed.</div>
          </label>

          <div class="divider"></div>

          <label class="field"><span>…or paste the text</span>
            <textarea id="text" rows="7" placeholder="Paste at least a few paragraphs of the training material…"></textarea>
          </label>

          <div class="row">
            <label class="field" style="flex:1;margin:0"><span>Questions</span>
              <input type="number" id="count" value="10" min="3" max="25"></label>
            <label class="field" style="flex:1;margin:0"><span>Difficulty</span>
              <select id="difficulty">
                <option value="mixed">Mixed</option><option value="easy">Easy</option>
                <option value="medium">Medium</option><option value="hard">Hard</option>
              </select></label>
          </div>

          <button class="btn primary block mt" id="gen">Generate assessment</button>

          <div class="demo-cred mt">
            <div class="row" style="justify-content:space-between">
              <b>Generation engine</b>
              <span class="badge ${health.llm.enabled ? "ok" : ""}">${esc(health.llm.provider)}</span>
            </div>
            <div class="small muted" style="margin-top:4px">${esc(health.llm.note)}</div>
          </div>

          <button class="btn block mt-s" id="sample">Load a sample training note</button>
        </div>

        <div class="card" id="quiz">
          ${App.empty("🧠", "No assessment generated yet",
            "The engine segments your material, mines key concepts, builds questions with plausible distractors, and grades with explanations.")}
        </div>
      </div>

      ${past.assessments.length ? `<div class="card">
        <div class="card-head"><div><h3>Previous assessments</h3>
          <p>Scores feed back into your competency profile automatically</p></div></div>
        <div class="table-wrap"><table class="tbl"><thead><tr>
          <th>Title</th><th>Source</th><th>Engine</th><th class="num">Score</th><th>Taken</th>
        </tr></thead><tbody>${past.assessments.map(a => `<tr>
          <td><b>${esc(a.title || "Untitled")}</b></td>
          <td class="small muted">${esc(fmt.trunc(a.source_name, 44))}</td>
          <td><span class="badge">${esc(a.engine)}</span></td>
          <td class="num tabular">${a.score == null ? "—" : `<b style="color:${
            a.score >= 70 ? "var(--ok)" : "var(--warn)"}">${fmt.n(a.score, 0)}%</b>`}</td>
          <td class="small">${fmt.date(a.created_at)}</td></tr>`).join("")}
        </tbody></table></div></div>` : ""}`;

      App.$("#sample").onclick = () => {
        App.$("#text").value = SAMPLE_TEXT;
        App.toast("Sample training note loaded — now click Generate.", "ok");
      };

      App.$("#gen").onclick = async () => {
        const btn = App.$("#gen");
        const file = App.$("#file").files[0];
        const text = App.$("#text").value.trim();
        if (!file && text.split(/\s+/).length < 60) {
          App.toast("Upload a file or paste at least ~60 words.", "err"); return;
        }
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner"></span> Generating…';
        App.$("#quiz").innerHTML = App.loading("Extracting concepts and writing questions…");
        try {
          let data;
          if (file) {
            const fd = new FormData();
            fd.append("file", file);
            fd.append("count", App.$("#count").value);
            fd.append("difficulty", App.$("#difficulty").value);
            fd.append("title", file.name);
            data = await api.upload("/api/assessments/generate", fd);
          } else {
            data = await api.post("/api/assessments/generate", {
              text, count: +App.$("#count").value,
              difficulty: App.$("#difficulty").value,
              title: "Quiz from pasted material"
            });
          }
          renderQuiz(data);
        } catch (e) {
          App.$("#quiz").innerHTML = App.empty("⚠️", "Could not generate", e.message);
          App.toast(e.message, "err");
        } finally {
          btn.disabled = false; btn.textContent = "Generate assessment";
        }
      };

      function renderQuiz(data) {
        const responses = {};
        const box = App.$("#quiz");
        box.innerHTML = `
          <div class="card-head"><div><h3>2 · Answer the questions</h3>
            <p>${data.questions.length} questions generated from
               ${fmt.i(data.words_analysed)} words / ${data.sentences_analysed} usable sentences</p></div>
            <div class="spacer"></div><span class="badge">${esc(data.engine)}</span></div>
          ${data.warning ? `<div class="why mb">${esc(data.warning)}</div>` : ""}
          <div class="row tight mb">
            ${Object.entries(data.difficulty_mix).filter(([, v]) => v)
              .map(([k, v]) => `<span class="badge">${v} ${esc(k)}</span>`).join("")}
            ${(data.competencies || []).slice(0, 3).map(c =>
              `<span class="badge accent">${esc(c.competency)}</span>`).join("")}
          </div>
          <div id="qs">${data.questions.map((q, qi) => `
            <div class="q" data-q="${esc(q.id)}">
              <div class="row tight mb-s">
                <span class="badge">Q${qi + 1}</span>
                <span class="badge ${q.difficulty === "Hard" ? "high" : q.difficulty === "Medium" ? "moderate" : "met"}">
                  ${esc(q.difficulty)}</span>
                <span class="badge">${esc(q.bloom)}</span>
                ${(q.competencies || []).slice(0, 1).map(c =>
                  `<span class="badge accent">${esc(c.competency)}</span>`).join("")}
              </div>
              <div class="stem">${esc(q.stem)}</div>
              ${q.options.map((o, oi) => `
                <div class="opt" data-q="${esc(q.id)}" data-o="${oi}">
                  <span class="k">${String.fromCharCode(65 + oi)}</span>
                  <span>${esc(o)}</span></div>`).join("")}
              <div class="expl" style="display:none"></div>
            </div>`).join("")}</div>
          <button class="btn primary block mt" id="submit">Submit for instant evaluation</button>`;

        App.$$(".opt", box).forEach(o => o.onclick = () => {
          const qid = o.getAttribute("data-q");
          App.$$(`.opt[data-q="${qid}"]`, box).forEach(x => x.classList.remove("sel"));
          o.classList.add("sel");
          responses[qid] = +o.getAttribute("data-o");
        });

        App.$("#submit").onclick = async () => {
          if (Object.keys(responses).length < data.questions.length) {
            if (!confirm("Some questions are unanswered. Submit anyway?")) return;
          }
          const btn = App.$("#submit");
          btn.disabled = true; btn.innerHTML = '<span class="spinner"></span> Evaluating…';
          const res = await api.post(`/api/assessments/${data.assessment_id}/submit`, { responses });
          showResult(res, box);
        };
      }

      function showResult(res, box) {
        res.questions.forEach(q => {
          const qEl = App.$(`.q[data-q="${q.id}"]`, box);
          if (!qEl) return;
          App.$$(".opt", qEl).forEach(o => {
            const oi = +o.getAttribute("data-o");
            o.classList.remove("sel");
            o.style.pointerEvents = "none";
            if (oi === q.answer_index) o.classList.add("right");
            else if (oi === q.chosen_index) o.classList.add("wrong");
          });
          const ex = App.$(".expl", qEl);
          ex.style.display = "block";
          ex.innerHTML = `<b style="color:${q.correct ? "var(--ok)" : "var(--danger)"}">
            ${q.correct ? "✓ Correct" : "✗ Incorrect"}</b> — ${esc(q.explanation)}`;
        });

        const head = document.createElement("div");
        head.className = "card mb";
        head.style.borderColor = "var(--primary-2)";
        head.innerHTML = `
          <div class="row" style="gap:22px;align-items:center;flex-wrap:wrap">
            ${App.chart_ring(res.score_percent, { size: 128, caption: "SCORE" })}
            <div style="flex:1;min-width:240px">
              <h3>${esc(res.verdict)} — ${res.correct} of ${res.total} correct</h3>
              <p class="small" style="margin-top:6px">${esc(res.feedback)}</p>
              <div class="row tight">
                ${Object.entries(res.by_difficulty).map(([k, v]) =>
                  `<span class="badge">${esc(k)}: ${v.correct}/${v.total}</span>`).join("")}
              </div>
              ${res.by_competency.length ? `<div class="mt-s">
                <div class="small muted mb-s"><b>Measured competency signal
                  — written back to your profile</b></div>
                ${App.chart_hbar(res.by_competency.slice(0, 4).map(c => ({
                  label: c.competency, value: c.percent, max: 100,
                  display: fmt.n(c.percent, 0) + "%",
                  colour: c.percent >= 70 ? "var(--ok)" : "var(--warn)"
                })), { decimals: 0 })}</div>` : ""}
              <button class="btn primary mt-s" data-act="go" data-route="dashboard">
                See updated competency profile →</button>
            </div>
          </div>`;
        box.insertBefore(head, box.firstChild.nextSibling);
        App.$("#submit", box).remove();
        head.scrollIntoView({ behavior: "smooth", block: "center" });
        App.toast(`Scored ${fmt.n(res.score_percent, 0)}% — profile updated.`, "ok");
      }
    }
  };

  /* =====================================================================
     Assistant
     ===================================================================== */

  V.assistant = {
    title: "Learning Assistant",
    subtitle: "Grounded in your competency profile, gaps and the live catalogue",
    async render(el) {
      const prompts = await api.get("/api/assistant/prompts");
      el.innerHTML = `
        <div class="card chat">
          <div class="chat-log" id="log">
            <div class="msg"><span class="av">AI</span><div class="bub">
              <p><strong>Namaste ${esc((App.auth.user.name || "").split(" ")[0])}.</strong>
              I can explain your skill gaps, recommend what to learn next, check your promotion
              readiness, or find a course on any topic. Everything I say is retrieved from your
              own profile and the catalogue — I do not invent course names.</p></div></div>
          </div>
          <div class="row tight" style="padding:8px 0">
            ${prompts.prompts.map(p => `<span class="chip" data-p="${esc(p)}">${esc(p)}</span>`).join("")}
          </div>
          <div class="chat-in">
            <input type="text" id="msg" placeholder="Ask about your competencies, gaps or courses…">
            <button class="btn primary" id="send">Send</button>
          </div>
        </div>`;

      const log = App.$("#log");
      function add(who, html, sources) {
        const d = document.createElement("div");
        d.className = "msg" + (who === "me" ? " me" : "");
        d.innerHTML = `<span class="av">${who === "me" ? "You" : "AI"}</span>
          <div class="bub">${html}${sources && sources.length ? `
            <div class="row tight" style="margin-top:8px">${sources.map(s =>
              `<span class="badge ${s.type === "course" ? "igot" : ""}">${esc(fmt.trunc(s.title, 34))}</span>`
            ).join("")}</div>` : ""}</div>`;
        log.appendChild(d);
        log.scrollTop = log.scrollHeight;
        return d;
      }

      async function send(text) {
        text = (text || App.$("#msg").value).trim();
        if (!text) return;
        App.$("#msg").value = "";
        add("me", "<p>" + esc(text) + "</p>");
        const pending = add("ai", '<span class="spinner"></span>');
        try {
          const res = await api.post("/api/assistant", { message: text });
          pending.remove();
          add("ai", App.md(res.reply), res.sources);
        } catch (e) {
          pending.remove();
          add("ai", "<p>Sorry — " + esc(e.message) + "</p>");
        }
      }

      App.$("#send").onclick = () => send();
      App.$("#msg").onkeydown = e => { if (e.key === "Enter") send(); };
      App.$$("[data-p]", el).forEach(c => c.onclick = () => send(c.getAttribute("data-p")));
    }
  };

  /* =====================================================================
     Profile
     ===================================================================== */

  V.profile = {
    title: "My Profile",
    subtitle: "The inputs the AI uses to infer your competencies — keep them current",
    async render(el) {
      el.innerHTML = App.loading();
      const [fw, prof] = await Promise.all([api.get("/api/framework"), api.get("/api/me/profile")]);
      const o = prof.official;
      const trainings = o.trainings || [];

      el.innerHTML = `
      <div class="grid g-2-1">
        <div class="card">
          <div class="card-head"><div><h3>Service particulars</h3>
            <p>Designation, tenure, qualification and assignment all feed the competency
               inference engine.</p></div></div>
          <div class="grid g-2">
            <label class="field"><span>Job role (competency framework)</span>
              <select id="role_id">${fw.roles.map(r =>
                `<option value="${esc(r.id)}" ${r.id === o.role_id ? "selected" : ""}>${esc(r.name)}</option>`).join("")}</select></label>
            <label class="field"><span>Department / Division</span>
              <select id="department">${fw.departments.map(d =>
                `<option ${d === o.department ? "selected" : ""}>${esc(d)}</option>`).join("")}</select></label>
            <label class="field"><span>Location</span>
              <input type="text" id="location" value="${esc(o.location || "")}"></label>
            <label class="field"><span>Preferred language</span>
              <select id="preferred_language">${["English", "Hindi", "Bengali", "Tamil", "Telugu", "Marathi"]
                .map(l => `<option ${l === o.preferred_language ? "selected" : ""}>${l}</option>`).join("")}</select></label>
            <label class="field"><span>Total service (years)</span>
              <input type="number" id="years_experience" value="${o.years_experience || 0}" min="0" max="45" step="1"></label>
            <label class="field"><span>Years in current role</span>
              <input type="number" id="years_in_role" value="${o.years_in_role || 0}" min="0" max="45" step="1"></label>
            <label class="field"><span>Highest qualification</span>
              <input type="text" id="qualification" value="${esc(o.qualification || "")}"
                placeholder="e.g. M.Sc Statistics"></label>
            <label class="field"><span>Specialisation</span>
              <input type="text" id="specialisation" value="${esc(o.specialisation || "")}"
                placeholder="e.g. sampling theory"></label>
          </div>
          <label class="field"><span>Current assignment (free text — the engine reads this semantically)</span>
            <textarea id="current_assignment" rows="3">${esc(o.current_assignment || "")}</textarea>
            <div class="hint">Describe what you actually work on. The profiler matches this text
              against the competency framework, so specific wording gives a better profile.</div></label>
          <button class="btn primary" id="save">Save and re-run analysis</button>
        </div>

        <div class="card">
          <div class="card-head"><div><h3>Inferred profile</h3>
            <p>Overall ${fmt.n(prof.overall_score, 2)} / 5</p></div></div>
          ${App.chart_radar(DOM_ORDER.map(d => ({ label: DOM_SHORT[d], colour: App.DOMAIN_COLOUR[d] })),
            [{ name: "Inferred", values: DOM_ORDER.map(d => prof.domain_summary[d]), colour: "#1b5091" }],
            { size: 270 })}
          <div class="divider"></div>
          <div class="small muted">Evidence on file</div>
          <div class="row tight mt-s">
            <span class="badge">${trainings.length} trainings</span>
            <span class="badge">${Object.keys(o.assessment_scores || {}).length} assessed competencies</span>
            <span class="badge">${Object.keys(o.self_assessment || {}).length} self-ratings</span>
          </div>
        </div>
      </div>

      <div class="card mt">
        <div class="card-head"><div><h3>Training history</h3>
          <p>Completed programmes raise your modelled competency levels, decayed by age —
             technical skills decay faster than statistical ones.</p></div></div>
        ${trainings.length ? `<div class="table-wrap"><table class="tbl">
          <thead><tr><th>Programme</th><th>Course ID</th><th class="num">Year</th></tr></thead>
          <tbody>${trainings.map(t => `<tr>
            <td>${esc(t.title || t.course_id)}</td>
            <td class="mono muted">${esc(t.course_id || "—")}</td>
            <td class="num tabular">${t.year || "—"}</td></tr>`).join("")}
          </tbody></table></div>` : App.empty("📄", "No training records",
            "Complete a course from your learning path and it will be recorded here.")}
      </div>

      <div class="card mt">
        <div class="card-head"><div><h3>Self-assessment</h3>
          <p>Optional. Self-ratings are blended, not trusted outright — objective assessment
             scores always override them.</p></div></div>
        <div class="grid g-2" id="sa">
          ${fw.competencies.filter(c => ["TEC-PYTHON", "TEC-R", "TEC-SQL", "TEC-ML", "TEC-GIS",
            "TEC-VIZ", "STA-SAMPLING", "STA-SURVEY-DESIGN", "GOV-CYBER", "GOV-PRIVACY",
            "BEH-LEADERSHIP", "BEH-COMMUNICATION"].includes(c.id)).map(c => `
            <label class="field"><span>${esc(c.name)}</span>
              <select data-sa="${esc(c.id)}">
                <option value="">— not rated —</option>
                ${[0, 1, 2, 3, 4, 5].map(l => `<option value="${l}"
                  ${String(o.self_assessment[c.id]) === String(l) ? "selected" : ""}>
                  ${l} · ${esc(App.levelLabel(l))}</option>`).join("")}
              </select></label>`).join("")}
        </div>
      </div>`;

      App.$("#save").onclick = async () => {
        const btn = App.$("#save");
        btn.disabled = true; btn.innerHTML = '<span class="spinner"></span> Re-running…';
        const body = {};
        ["role_id", "department", "location", "preferred_language", "qualification",
         "specialisation", "current_assignment"].forEach(k => body[k] = App.$("#" + k).value);
        ["years_experience", "years_in_role"].forEach(k => body[k] = +App.$("#" + k).value);
        const sa = {};
        App.$$("[data-sa]", el).forEach(s => { if (s.value !== "") sa[s.getAttribute("data-sa")] = +s.value; });
        body.self_assessment = sa;
        try {
          await api.put("/api/me/profile", body);
          App.toast("Profile saved — competency analysis re-run.", "ok");
          App.go("dashboard");
        } catch (e) {
          App.toast(e.message, "err");
        } finally { btn.disabled = false; btn.textContent = "Save and re-run analysis"; }
      };
    }
  };

  /* ------------------------------------------------------------- actions */

  App.actions["enrol"] = async (el) => {
    el.disabled = true; el.textContent = "…";
    try {
      const res = await App.api.post("/api/me/enrol", { course_id: el.getAttribute("data-id") });
      App.toast(res.message || "Enrolled.", "ok");
      el.outerHTML = '<span class="badge ok">Enrolled</span>';
    } catch (e) { App.toast(e.message, "err"); el.disabled = false; el.textContent = "Enrol"; }
  };

  App.actions["progress"] = async (el) => {
    el.disabled = true;
    try {
      await App.api.post(`/api/me/enrolments/${el.getAttribute("data-id")}/progress`,
                         { progress: +el.getAttribute("data-p") });
      App.toast("Progress updated — competency profile refreshed.", "ok");
      App.render();
    } catch (e) { App.toast(e.message, "err"); el.disabled = false; }
  };

  App.actions["course-detail"] = async (el) => {
    const id = el.getAttribute("data-id");
    try {
      const d = await App.api.get("/api/catalogue/" + encodeURIComponent(id));
      const c = d.course;
      alert(`${c.title}\n\n${c.provider} · ${c.level} · ${c.duration_hours} h · ${c.modality}\n` +
            `Languages: ${c.languages.join(", ")}\n\n${c.description}\n\n` +
            `Competencies delivered:\n` +
            d.competencies.map(x => `  • ${x.competency} → level ${x.level}`).join("\n") +
            `\n\n${c.url}`);
    } catch (e) { App.toast(e.message, "err"); }
  };

  const SAMPLE_TEXT = `Data Quality Assurance in Official Statistics — Training Note

The National Quality Assurance Framework is the reference document that defines quality dimensions for Indian official statistics. Relevance is the degree to which statistics meet the current and potential needs of users. Accuracy is the closeness between an estimated value and the true population value it is intended to measure.

Timeliness refers to the length of time between the reference period of the data and the date of release. Punctuality is the gap between the actual release date and the date announced in the advance release calendar. Coherence is the degree to which statistics can be reliably combined with other statistical information within a broad analytical framework and over time.

Data editing is the process of detecting and correcting errors in collected data before estimation. Imputation is the replacement of a missing or inconsistent value with a substitute value derived from other observations or from a model. Selective editing prioritises the records whose correction would most change the published aggregate, so scarce scrutiny effort is spent where it matters.

An outlier is an observation that is numerically distant from the rest of the data and which may indicate either a genuine extreme value or a reporting error. The influence of an outlier on an estimate depends on both its distance from the centre of the distribution and its survey weight. Winsorisation is a treatment that caps extreme values at a chosen threshold rather than deleting them.

A quality report documents the methodology, the known limitations and the estimated errors of a statistical product. Sampling error arises because only a subset of the population is observed, and it is quantified by the standard error and the coefficient of variation. Non-sampling error includes coverage error, measurement error, processing error and non-response error, and it is generally harder to quantify than sampling error.

Coverage error occurs when the sampling frame does not perfectly correspond to the target population. Measurement error is the difference between the value recorded and the true value for the responding unit. Processing error is introduced during data entry, coding, editing or tabulation after collection.

The coefficient of variation is the ratio of the standard error to the estimate, expressed as a percentage. A commonly used release threshold is 20 per cent, above which an estimate is flagged as unreliable for publication. Metadata should accompany every release so that users can judge fitness for purpose independently.`;

})(window.App);
