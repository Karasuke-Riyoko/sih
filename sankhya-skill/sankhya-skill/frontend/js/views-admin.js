/* ============================================================================
   views-admin.js — administrator analytics.
   ========================================================================== */

(function (App) {
  "use strict";
  const esc = App.esc, fmt = App.fmt, api = App.api;
  const V = App.views = App.views || {};

  const shortDept = d => d
    .replace("National Statistical Office (NSO) - ", "NSO · ")
    .replace("National Sample Survey Training Academy (NSSTA)", "NSSTA")
    .replace("State Directorate of Economics & Statistics", "State DES")
    .replace(" Division", "");

  /* =====================================================================
     Overview
     ===================================================================== */

  V.admin = {
    title: "Workforce Competency Overview",
    subtitle: "Organisation-wide competency intelligence for capacity-building decisions",
    async render(el) {
      el.innerHTML = App.loading("Profiling the whole workforce…");
      const d = await api.get("/api/admin/overview");
      const w = d.workforce, e = d.effectiveness, h = d.heatmap;

      const heatRows = h.departments.map((dept, i) => `
        <tr><td style="font-size:.8rem">${esc(shortDept(dept))}</td>
          ${h.matrix[i].map(v => { const c = App.heatColour(v, 5);
            return `<td class="cell" style="background:${c.bg};color:${c.fg}">${fmt.n(v, 1)}</td>`;
          }).join("")}
          <td class="num tabular small muted">${w.by_department.find(x => x.key === dept)
            ? w.by_department.find(x => x.key === dept).headcount : ""}</td></tr>`).join("");

      el.innerHTML = `
      <div class="grid g-4 mb">
        <div class="card"><div class="stat"><span class="k">Officials profiled</span>
          <span class="v">${w.headcount}</span>
          <span class="d">across ${w.by_department.length} divisions</span></div></div>
        <div class="card"><div class="stat"><span class="k">Average role readiness</span>
          <span class="v" style="color:${App.readinessColour(w.avg_role_readiness)}">
            ${fmt.n(w.avg_role_readiness, 1)}<small>%</small></span>
          <span class="d">${w.readiness_distribution.at_risk_below_65} officials below 65%</span></div></div>
        <div class="card"><div class="stat"><span class="k">Training effectiveness</span>
          <span class="v">${fmt.n(e.effectiveness_index, 0)}</span>
          <span class="d">${fmt.n(e.completion_rate, 0)}% completion ·
            +${fmt.n(e.avg_score_gain, 1)} pt avg gain</span></div></div>
        <div class="card"><div class="stat"><span class="k">Learning delivered</span>
          <span class="v">${fmt.i(w.total_learning_hours)}<small> h</small></span>
          <span class="d">${w.total_completions} completions · ${e.in_progress} in progress</span></div></div>
      </div>

      <div class="grid g-2-1 mb">
        <div class="card">
          <div class="card-head"><div><h3>Competency shortfall across the organisation</h3>
            <p>Aggregate gap = Σ (target − attained) × criticality, over every official</p></div></div>
          ${App.chart_columns(d.top_gaps.slice(0, 9).map(g => ({
            label: g.competency.split(" ").slice(0, 2).join(" "),
            label2: g.competency.split(" ").slice(2, 4).join(" "),
            value: g.aggregate_gap, display: fmt.n(g.aggregate_gap, 0),
            colour: g.colour
          })), { height: 210, width: 620 })}
          <div class="row tight mt-s">
            ${["statistical", "technical", "governance", "behavioural"].map(k =>
              `<span class="badge" style="border-color:${App.DOMAIN_COLOUR[k]};
                color:${App.DOMAIN_COLOUR[k]}">${esc(k)}</span>`).join("")}
          </div>
        </div>
        <div class="card">
          <div class="card-head"><div><h3>Readiness distribution</h3>
            <p>Officials by role readiness band</p></div></div>
          ${App.chart_donut([
            { label: "Ready (≥85%)", value: w.readiness_distribution.ready_85_plus, colour: "#0f7a55" },
            { label: "Developing (65–85%)", value: w.readiness_distribution.developing_65_85, colour: "#1b5091" },
            { label: "At risk (<65%)", value: w.readiness_distribution.at_risk_below_65, colour: "#a51f14" }
          ], { size: 140, centre: String(w.headcount) })}
          <div class="divider"></div>
          <div class="small muted mb-s"><b>Proficiency spread</b>
            (all officials × all competencies)</div>
          ${App.chart_hbar(Object.entries(w.proficiency_bands).map(([k, v]) => ({
            label: k, value: v, display: fmt.i(v)
          })), { decimals: 0 })}
        </div>
      </div>

      <div class="grid g-2-1 mb">
        <div class="card pad-0">
          <div style="padding:16px 18px"><h3>Competency heatmap by division</h3>
            <p class="small muted" style="margin:3px 0 0">Average attained level (0–5) per
              competency domain. Dark = strong, pale = weak.</p></div>
          <div class="table-wrap"><table class="tbl heat">
            <thead><tr><th>Division</th>
              ${h.domains.map(x => `<th class="num">${esc(x.name)}</th>`).join("")}
              <th class="num">Staff</th></tr></thead>
            <tbody>${heatRows}</tbody></table></div>
        </div>
        <div class="card">
          <div class="card-head"><div><h3>Division readiness</h3>
            <p>Lowest first — where capacity building is most needed</p></div></div>
          ${App.chart_hbar(w.by_department.slice().sort((a, b) => a.avg_readiness - b.avg_readiness)
            .slice(0, 8).map(x => ({
              label: shortDept(x.key), value: x.avg_readiness, max: 100,
              display: fmt.n(x.avg_readiness, 0) + "%",
              sub: `${x.headcount} staff · ${x.critical_gaps} critical gaps`,
              colour: App.readinessColour(x.avg_readiness)
            })), { decimals: 0 })}
        </div>
      </div>

      <div class="grid g-2">
        <div class="card pad-0">
          <div style="padding:16px 18px"><h3>Programme uptake and effectiveness</h3>
            <p class="small muted" style="margin:3px 0 0">Score gain is measured pre- vs
              post-assessment for officials who completed</p></div>
          <div class="table-wrap"><table class="tbl"><thead><tr>
            <th>Programme</th><th class="num">Enrolled</th><th class="num">Completed</th>
            <th class="num">Rate</th><th class="num">Gain</th></tr></thead><tbody>
            ${e.top_courses.slice(0, 10).map(c => `<tr>
              <td><b style="font-size:.82rem">${esc(fmt.trunc(c.title, 52))}</b>
                <div><span class="badge ${c.source_label.includes("iGOT") ? "igot" : "tpac"}">
                  ${esc(c.source_label)}</span></div></td>
              <td class="num tabular">${c.enrolled}</td>
              <td class="num tabular">${c.completed}</td>
              <td class="num tabular" style="color:${c.completion_rate >= 70 ? "var(--ok)"
                : c.completion_rate >= 50 ? "var(--warn)" : "var(--danger)"}">
                ${fmt.n(c.completion_rate, 0)}%</td>
              <td class="num tabular">${c.avg_score_gain == null ? "—"
                : "+" + fmt.n(c.avg_score_gain, 0)}</td></tr>`).join("")}
          </tbody></table></div>
        </div>

        <div class="card">
          <div class="card-head"><div><h3>Attention required</h3>
            <p>Programmes with weak completion despite enrolment</p></div></div>
          ${e.underperforming.length ? e.underperforming.map(c => `
            <div style="padding:10px 0;border-bottom:1px solid var(--border)">
              <div class="row" style="justify-content:space-between;gap:8px">
                <b style="font-size:.85rem">${esc(fmt.trunc(c.title, 46))}</b>
                <span class="badge high">${fmt.n(c.completion_rate, 0)}% complete</span></div>
              <div class="small muted mt-s">${c.enrolled} enrolled · ${c.completed} finished ·
                rated ★${c.rating}</div>
            </div>`).join("")
            : App.empty("✓", "No programme is under-performing",
                        "Every programme with meaningful enrolment is above 55% completion.")}
          <button class="btn primary block mt" data-act="go" data-route="capacity">
            Open capacity plan →</button>
        </div>
      </div>`;
    }
  };

  /* =====================================================================
     Competency distribution
     ===================================================================== */

  V.competencies = {
    title: "Competency Distribution",
    subtitle: "Supply versus demand for every competency in the framework",
    async render(el) {
      el.innerHTML = App.loading();
      const d = await api.get("/api/admin/competencies");
      let domain = "all";

      function draw() {
        const rows = d.competencies.filter(c => domain === "all" || c.domain === domain);
        App.$("#cbody").innerHTML = rows.map(c => `<tr>
          <td><b>${esc(c.competency)}</b>
            <div class="row tight" style="margin-top:3px">
              <span class="badge" style="border-color:${c.colour};color:${c.colour}">
                ${esc(c.domain)}</span>
              ${c.is_emerging ? '<span class="badge accent">emerging</span>' : ""}</div></td>
          <td style="width:180px">
            <div style="position:relative;height:9px;background:var(--border);border-radius:999px">
              <i style="position:absolute;left:0;height:100%;width:${(c.avg_supply / 5 * 100).toFixed(1)}%;
                background:${c.colour};border-radius:999px;display:block"></i>
              <i style="position:absolute;left:${(c.avg_demand / 5 * 100).toFixed(1)}%;top:-3px;
                height:15px;width:2px;background:var(--accent);display:block"></i></div></td>
          <td class="num tabular">${fmt.n(c.avg_supply, 2)}</td>
          <td class="num tabular">${fmt.n(c.avg_demand, 2)}</td>
          <td class="num tabular"><b>${fmt.n(c.aggregate_gap, 1)}</b></td>
          <td class="num tabular">${c.officials_with_gap}</td>
          <td class="num tabular" style="color:${c.coverage_percent >= 70 ? "var(--ok)"
            : c.coverage_percent >= 40 ? "var(--warn)" : "var(--danger)"}">
            ${fmt.n(c.coverage_percent, 0)}%</td></tr>`).join("");
      }

      el.innerHTML = `
        <div class="card pad-0">
          <div style="padding:16px 18px" class="row">
            <div><h3>All ${d.competencies.length} competencies, ranked by aggregate shortfall</h3>
              <p class="small muted" style="margin:3px 0 0">Bar = average attained level;
                orange marker = average required level across the officials who hold roles
                needing it. Coverage = share of officials already at target.</p></div>
            <div class="spacer"></div>
          </div>
          <div style="padding:0 18px 14px" class="row tight">
            <span class="chip on" data-d="all">All domains</span>
            ${["statistical", "technical", "governance", "behavioural"].map(k =>
              `<span class="chip" data-d="${k}">${k}</span>`).join("")}
          </div>
          <div class="table-wrap"><table class="tbl"><thead><tr>
            <th style="width:30%">Competency</th><th>Supply vs demand</th>
            <th class="num">Attained</th><th class="num">Required</th>
            <th class="num">Aggregate gap</th><th class="num">Officials short</th>
            <th class="num">Coverage</th></tr></thead>
            <tbody id="cbody"></tbody></table></div>
        </div>`;
      App.$$("[data-d]", el).forEach(c => c.onclick = () => {
        domain = c.getAttribute("data-d");
        App.$$("[data-d]", el).forEach(x => x.classList.toggle("on", x === c));
        draw();
      });
      draw();
    }
  };

  /* =====================================================================
     Predictive forecast
     ===================================================================== */

  V.forecast = {
    title: "Predictive Skill Demand",
    subtitle: "Where the workforce will be short of capability, and when",
    async render(el) {
      el.innerHTML = App.loading("Projecting demand and supply…");
      const d = await api.get("/api/admin/forecast");
      const top = d.top_risks;

      const chartFor = c => App.chart_projection([
        { name: "Required level", points: c.trajectory.map(t => ({ x: t.year, y: t.demand }),),
          colour: "#c2410c" },
        { name: "Workforce level", points: c.trajectory.map(t => ({ x: t.year, y: t.supply })),
          colour: "#1b5091", area: true }
      ], { height: 170, width: 480, yMax: 5,
           xLabel: x => x === 0 ? "Now" : "+" + x + "y" });

      el.innerHTML = `
      <div class="grid g-3 mb">
        <div class="card"><div class="stat"><span class="k">Projection horizon</span>
          <span class="v">${d.horizon_years}<small> yr</small></span>
          <span class="d">rolled forward from today's profile</span></div></div>
        <div class="card"><div class="stat"><span class="k">Observed uplift rate</span>
          <span class="v">${fmt.n(d.observed_uplift_rate, 2)}</span>
          <span class="d">levels gained per official per year, from this office's own
            completion record</span></div></div>
        <div class="card"><div class="stat"><span class="k">High-risk competencies</span>
          <span class="v" style="color:var(--danger)">
            ${d.competencies.filter(c => c.risk_band === "High").length}</span>
          <span class="d">demand will outrun supply materially</span></div></div>
      </div>

      <div class="card mb">
        <div class="card-head"><div><h3>How this projection works</h3></div></div>
        <div class="grid g-3 small">
          <div><b>Demand</b><p class="muted">Grows at a rate set by whether the competency is an
            emerging technology, how many divisions list it as a strategic priority, and its
            domain. Rates are shown per competency below — nothing is hidden in a model.</p></div>
          <div><b>Supply</b><p class="muted">Grows linearly at this office's <em>observed</em>
            rate of competency uplift (${fmt.n(d.observed_uplift_rate, 2)} levels/official/year),
            derived from ${fmt.n(d.completions_per_head_per_year, 2)} completions per head
            per year.</p></div>
          <div><b>Risk</b><p class="muted">Projected shortfall × average criticality ×
            share of the workforce exposed. It answers "how much will this hurt, and how
            many people does it touch".</p></div>
        </div>
      </div>

      <div class="stage-head"><h2>Top capability risks</h2><span class="line"></span></div>
      <div class="grid g-2">
        ${top.slice(0, 4).map(c => `
          <div class="card">
            <div class="card-head">
              <div><h3>${esc(c.competency)}</h3>
                <p>${esc(c.domain_name)} · demand growing ${fmt.pct(c.growth_rate * 100, 1)}/yr</p></div>
              <div class="spacer"></div>
              <span class="badge ${c.risk_band === "High" ? "critical"
                : c.risk_band === "Medium" ? "high" : "met"}">${esc(c.risk_band)} risk</span>
            </div>
            ${chartFor(c)}
            <div class="row" style="justify-content:space-between;margin-top:10px">
              <div class="stat"><span class="k">Gap today</span>
                <span class="d tabular">${fmt.n(Math.max(0, c.current_demand - c.current_supply), 2)}</span></div>
              <div class="stat"><span class="k">Gap in ${d.horizon_years} yr</span>
                <span class="d tabular" style="color:var(--danger)">${fmt.n(c.projected_gap, 2)}</span></div>
              <div class="stat"><span class="k">Officials exposed</span>
                <span class="d tabular">${c.officials_exposed}</span></div>
              <div class="stat"><span class="k">Risk score</span>
                <span class="d tabular">${fmt.n(c.risk_score, 1)}</span></div>
            </div>
          </div>`).join("")}
      </div>

      <div class="card mt">
        <div class="card-head"><div><h3>Full projection table</h3>
          <p>Every competency, sorted by risk</p></div></div>
        <div class="table-wrap"><table class="tbl"><thead><tr>
          <th>Competency</th><th class="num">Growth/yr</th><th class="num">Supply now</th>
          <th class="num">Demand now</th><th class="num">Demand +${d.horizon_years}y</th>
          <th class="num">Projected gap</th><th class="num">Exposed</th><th>Risk</th>
        </tr></thead><tbody>
          ${d.competencies.map(c => `<tr>
            <td><b style="font-size:.82rem">${esc(c.competency)}</b>
              ${c.is_emerging ? ' <span class="badge accent">emerging</span>' : ""}</td>
            <td class="num tabular">${fmt.pct(c.growth_rate * 100, 1)}</td>
            <td class="num tabular">${fmt.n(c.current_supply, 2)}</td>
            <td class="num tabular">${fmt.n(c.current_demand, 2)}</td>
            <td class="num tabular">${fmt.n(c.projected_demand, 2)}</td>
            <td class="num tabular"><b style="color:${c.projected_gap > 1 ? "var(--danger)"
              : c.projected_gap > 0.4 ? "var(--warn)" : "var(--ok)"}">${fmt.n(c.projected_gap, 2)}</b></td>
            <td class="num tabular">${c.officials_exposed}</td>
            <td><span class="badge ${c.risk_band === "High" ? "critical"
              : c.risk_band === "Medium" ? "high" : "met"}">${esc(c.risk_band)}</span></td>
          </tr>`).join("")}
        </tbody></table></div>
      </div>`;
    }
  };

  /* =====================================================================
     Capacity plan
     ===================================================================== */

  V.capacity = {
    title: "Capacity Building Plan",
    subtitle: "What to commission, for how many officer-hours, to close the largest gaps",
    async render(el) {
      el.innerHTML = App.loading();
      const d = await api.get("/api/admin/capacity-plan");
      el.innerHTML = `
      <div class="grid g-3 mb">
        <div class="card"><div class="stat"><span class="k">Officer-hours required</span>
          <span class="v">${fmt.i(d.estimated_officer_hours)}</span>
          <span class="d">to close the top ${d.priority_competencies.length} competency gaps</span></div></div>
        <div class="card"><div class="stat"><span class="k">Equivalent officer-days</span>
          <span class="v">${fmt.i(d.estimated_officer_days)}</span>
          <span class="d">at 6 contact hours per day</span></div></div>
        <div class="card"><div class="stat"><span class="k">Programmes shortlisted</span>
          <span class="v">${d.recommended_programmes.length}</span>
          <span class="d">ranked by gap closed per learning hour</span></div></div>
      </div>

      <div class="grid g-2">
        <div class="card">
          <div class="card-head"><div><h3>Priority competencies</h3>
            <p>Largest aggregate shortfall across the workforce</p></div></div>
          ${App.chart_hbar(d.priority_competencies.map(c => ({
            label: c.competency, value: c.aggregate_gap,
            sub: `${c.officials_with_gap} officials short · ${fmt.n(c.coverage_percent, 0)}% already at target`,
            colour: c.colour
          })), { decimals: 1 })}
        </div>

        <div class="card pad-0">
          <div style="padding:16px 18px"><h3>Recommended commissioning list</h3>
            <p class="small muted" style="margin:3px 0 0">Value per hour = aggregate gap
              addressed ÷ programme duration. High value-per-hour programmes give the most
              capability per rupee of officer time.</p></div>
          <div class="table-wrap"><table class="tbl"><thead><tr>
            <th>Programme</th><th class="num">Hours</th><th class="num">Gap value</th>
            <th class="num">Per hour</th></tr></thead><tbody>
            ${d.recommended_programmes.map(p => `<tr>
              <td><b style="font-size:.83rem">${esc(p.title)}</b>
                <div class="row tight" style="margin-top:3px">
                  <span class="badge ${p.source_label.includes("iGOT") ? "igot" : "tpac"}">
                    ${esc(p.source_label)}</span>
                  <span class="badge">${esc(p.level)}</span></div>
                <div class="small muted" style="margin-top:3px">
                  ${esc(p.competencies_addressed.slice(0, 3).join(" · "))}</div></td>
              <td class="num tabular">${p.hours}</td>
              <td class="num tabular">${fmt.n(p.gap_value, 0)}</td>
              <td class="num tabular"><b>${fmt.n(p.value_per_hour, 2)}</b></td>
            </tr>`).join("")}
          </tbody></table></div>
        </div>
      </div>`;
    }
  };

  /* =====================================================================
     Officials register
     ===================================================================== */

  V.officials = {
    title: "Officials Register",
    subtitle: "Individual readiness across the workforce — lowest first",
    async render(el) {
      el.innerHTML = App.loading("Profiling every official…");
      const d = await api.get("/api/admin/officials");
      let q = "";

      function draw() {
        const rows = d.officials.filter(o => !q ||
          (o.name + o.department + o.role + (o.top_gap || "")).toLowerCase().includes(q));
        App.$("#obody").innerHTML = rows.map(o => `<tr>
          <td><b>${esc(o.name)}</b><div class="small muted mono">${esc(o.emp_code)}</div></td>
          <td class="small">${esc(o.role)}</td>
          <td class="small muted">${esc(shortDept(o.department))}</td>
          <td style="width:130px"><div class="bar"><i style="width:${o.readiness}%;
            background:${App.readinessColour(o.readiness)}"></i></div>
            <div class="small tabular" style="margin-top:3px;color:${App.readinessColour(o.readiness)}">
              ${fmt.n(o.readiness, 1)}%</div></td>
          <td class="num tabular">${o.promotion_readiness == null ? "—" : fmt.n(o.promotion_readiness, 0) + "%"}</td>
          <td class="num">${o.critical_gaps ? `<span class="badge critical">${o.critical_gaps}</span>`
            : o.high_gaps ? `<span class="badge high">${o.high_gaps}</span>` : "—"}</td>
          <td class="small">${esc(o.top_gap || "—")}</td>
          <td class="num tabular">${o.completed}</td>
          <td class="num tabular">${fmt.i(o.hours)}</td></tr>`).join("");
        App.$("#ocount").textContent = rows.length + " of " + d.officials.length;
      }

      el.innerHTML = `
        <div class="card pad-0">
          <div style="padding:16px 18px" class="row">
            <div><h3>Workforce register</h3>
              <p class="small muted" style="margin:3px 0 0">Every profile is computed by the
                same AI engine the officials themselves see — no separate administrator model.</p></div>
            <div class="spacer"></div>
            <input type="search" id="q" placeholder="Search name, division, gap…" style="width:260px">
            <span class="small muted" id="ocount"></span>
          </div>
          <div class="table-wrap" style="max-height:660px"><table class="tbl"><thead><tr>
            <th>Official</th><th>Role</th><th>Division</th><th>Role readiness</th>
            <th class="num">Promotion</th><th class="num">Gaps</th><th>Top gap</th>
            <th class="num">Done</th><th class="num">Hours</th></tr></thead>
            <tbody id="obody"></tbody></table></div>
        </div>`;
      App.$("#q").oninput = e => { q = e.target.value.toLowerCase().trim(); draw(); };
      draw();
    }
  };

  /* =====================================================================
     System / audit
     ===================================================================== */

  V.system = {
    title: "System & Integration",
    subtitle: "Engine status, iGOT connectivity and the audit trail",
    async render(el) {
      el.innerHTML = App.loading();
      const [h, audit] = await Promise.all([api.get("/api/health"), api.get("/api/admin/audit")]);
      el.innerHTML = `
      <div class="grid g-3 mb">
        <div class="card">
          <div class="card-head"><div><h3>Semantic engine</h3></div>
            <div class="spacer"></div><span class="badge ok dot">running</span></div>
          <div class="small"><b>Backend:</b> <span class="mono">${esc(h.semantic_backend)}</span></div>
          <p class="small muted mt-s">TF-IDF (1–2 grams) → truncated SVD → L2-normalised
            latent semantic space, shared by competencies, courses and free text. Upgrades
            automatically to transformer embeddings if <span class="mono">sentence-transformers</span>
            is installed.</p>
        </div>
        <div class="card">
          <div class="card-head"><div><h3>Language model</h3></div>
            <div class="spacer"></div>
            <span class="badge ${h.llm.enabled ? "ok" : ""} dot">${h.llm.enabled ? "connected" : "local"}</span></div>
          <div class="small"><b>Provider:</b> <span class="mono">${esc(h.llm.provider)}</span></div>
          <div class="small"><b>Model:</b> <span class="mono">${esc(h.llm.model)}</span></div>
          <p class="small muted mt-s">${esc(h.llm.note)}</p>
        </div>
        <div class="card">
          <div class="card-head"><div><h3>iGOT Karmayogi</h3></div>
            <div class="spacer"></div>
            <span class="badge ${h.igot.connected ? "ok" : ""} dot">${esc(h.igot.mode)}</span></div>
          <div class="small"><b>Catalogue:</b> ${h.igot.catalogue_size} courses</div>
          <div class="small"><b>Endpoint:</b> <span class="mono">${esc(h.igot.base_url || "not configured")}</span></div>
          <p class="small muted mt-s">${esc(h.igot.note)}</p>
          ${h.igot.degraded ? `<div class="why">Degraded: ${esc(h.igot.last_error)} —
            serving the cached catalogue.</div>` : ""}
        </div>
      </div>

      <div class="card">
        <div class="card-head"><div><h3>Audit trail</h3>
          <p>Append-only record of authentication, profile changes and privileged access</p></div></div>
        <div class="table-wrap"><table class="tbl"><thead><tr>
          <th>When</th><th>Official</th><th>Action</th><th>Detail</th></tr></thead><tbody>
          ${audit.events.map(e => `<tr>
            <td class="small nowrap">${esc(new Date(e.ts).toLocaleString("en-IN"))}</td>
            <td class="small">${esc(e.name || "—")}</td>
            <td><span class="badge ${e.action.includes("denied") || e.action.includes("failed")
              ? "critical" : ""}">${esc(e.action)}</span></td>
            <td class="small muted mono">${esc(fmt.trunc(e.detail, 70))}</td></tr>`).join("")}
        </tbody></table></div>
      </div>`;
    }
  };

})(window.App);
