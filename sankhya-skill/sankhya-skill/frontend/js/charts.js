/* ============================================================================
   charts.js — hand-rolled inline SVG charts.
   No charting library: the platform must render identically with no network.
   Every chart returns an SVG string, so views stay declarative.
   ========================================================================== */

(function (App) {
  "use strict";

  const esc = App.esc;
  const NS = 'xmlns="http://www.w3.org/2000/svg"';

  function polar(cx, cy, r, angleDeg) {
    const a = (angleDeg - 90) * Math.PI / 180;
    return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
  }

  /* --------------------------------------------------------- readiness ring */

  App.chart_ring = function (pct, opts) {
    opts = opts || {};
    const size = opts.size || 148, sw = opts.stroke || 13;
    const r = (size - sw) / 2 - 2, c = size / 2;
    const circ = 2 * Math.PI * r;
    const val = Math.max(0, Math.min(100, pct || 0));
    const colour = opts.colour || App.readinessColour(val);
    const dash = (val / 100) * circ;
    return `<svg ${NS} viewBox="0 0 ${size} ${size}" width="${size}" height="${size}"
      role="img" aria-label="${esc(opts.label || "Readiness")} ${val}%">
      <circle cx="${c}" cy="${c}" r="${r}" fill="none" stroke="var(--border)"
              stroke-width="${sw}"/>
      <circle cx="${c}" cy="${c}" r="${r}" fill="none" stroke="${colour}"
              stroke-width="${sw}" stroke-linecap="round"
              stroke-dasharray="${dash.toFixed(2)} ${(circ - dash).toFixed(2)}"
              transform="rotate(-90 ${c} ${c})"/>
      ${opts.ghost !== undefined ? `<circle cx="${c}" cy="${c}" r="${r}" fill="none"
              stroke="${colour}" stroke-opacity=".25" stroke-width="${sw}"
              stroke-linecap="round"
              stroke-dasharray="${((Math.max(0,Math.min(100,opts.ghost)) / 100) * circ).toFixed(2)} ${circ}"
              transform="rotate(-90 ${c} ${c})"/>` : ""}
      <text x="${c}" y="${c - 2}" text-anchor="middle" font-size="${size * 0.23}"
            font-weight="700" fill="var(--ink)">${val.toFixed(0)}<tspan
            font-size="${size * 0.12}" fill="var(--muted)">%</tspan></text>
      <text x="${c}" y="${c + size * 0.135}" text-anchor="middle" font-size="${size * 0.082}"
            fill="var(--muted)" font-weight="600">${esc(opts.caption || "READY")}</text>
    </svg>`;
  };

  /* --------------------------------------------------------------- radar */

  App.chart_radar = function (axes, series, opts) {
    // axes:   [{label, colour}]
    // series: [{name, values:[0..max], colour, fill}]
    opts = opts || {};
    const size = opts.size || 330, max = opts.max || 5;
    const c = size / 2, r = c - (opts.pad || 74);
    const n = axes.length;
    if (!n) return "";

    let rings = "";
    for (let g = 1; g <= max; g++) {
      const pts = [];
      for (let i = 0; i < n; i++) pts.push(polar(c, c, r * g / max, i * 360 / n).map(v => v.toFixed(1)).join(","));
      rings += `<polygon points="${pts.join(" ")}" fill="none" stroke="var(--border)"
                 stroke-width="${g === max ? 1.4 : 1}" ${g === max ? "" : 'stroke-dasharray="2 3"'}/>`;
    }

    let spokes = "", labels = "";
    for (let i = 0; i < n; i++) {
      const [x, y] = polar(c, c, r, i * 360 / n);
      spokes += `<line x1="${c}" y1="${c}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}"
                  stroke="var(--border)" stroke-width="1"/>`;
      const [lx, ly] = polar(c, c, r + 22, i * 360 / n);
      const anchor = Math.abs(lx - c) < 12 ? "middle" : (lx > c ? "start" : "end");
      labels += `<text x="${lx.toFixed(1)}" y="${(ly + 4).toFixed(1)}" text-anchor="${anchor}"
                  font-size="11" font-weight="650"
                  fill="${axes[i].colour || "var(--ink-2)"}">${esc(axes[i].label)}</text>`;
    }

    let polys = "";
    series.forEach(s => {
      const pts = s.values.map((v, i) =>
        polar(c, c, r * Math.max(0, Math.min(max, v)) / max, i * 360 / n)
          .map(x => x.toFixed(1)).join(",")).join(" ");
      polys += `<polygon points="${pts}" fill="${s.colour}" fill-opacity="${s.fill == null ? 0.18 : s.fill}"
                 stroke="${s.colour}" stroke-width="2" stroke-linejoin="round"
                 ${s.dash ? 'stroke-dasharray="5 4" fill-opacity="0.06"' : ""}/>`;
      s.values.forEach((v, i) => {
        const [x, y] = polar(c, c, r * Math.max(0, Math.min(max, v)) / max, i * 360 / n);
        polys += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3" fill="${s.colour}"/>`;
      });
    });

    const legend = series.map(s =>
      `<span class="badge" style="border-color:${s.colour};color:${s.colour}">
         <span style="width:8px;height:8px;border-radius:2px;background:${s.colour};
               display:inline-block;opacity:${s.dash ? .35 : 1}"></span>${esc(s.name)}</span>`).join(" ");

    return `<div class="center"><svg ${NS} viewBox="0 0 ${size} ${size}" width="100%"
       style="max-width:${size}px" role="img" aria-label="Competency radar">
       ${rings}${spokes}${polys}${labels}</svg>
       <div class="row tight center mt-s" style="justify-content:center">${legend}</div></div>`;
  };

  /* ------------------------------------------------------- horizontal bars */

  App.chart_hbar = function (rows, opts) {
    // rows: [{label, value, max?, colour?, sub?, badge?}]
    opts = opts || {};
    const max = opts.max || Math.max(1, ...rows.map(r => r.max || r.value));
    return '<div class="hbars">' + rows.map(r => {
      const pct = Math.max(0, Math.min(100, (r.value / max) * 100));
      return `<div style="margin-bottom:11px">
        <div class="row" style="justify-content:space-between;margin-bottom:4px;gap:8px">
          <span style="font-size:.82rem;font-weight:600">${esc(r.label)}</span>
          <span class="small tabular muted nowrap">${r.display != null ? esc(r.display)
            : App.fmt.n(r.value, opts.decimals == null ? 1 : opts.decimals)}${esc(opts.suffix || "")}</span>
        </div>
        <div class="bar"><i style="width:${pct.toFixed(1)}%;background:${r.colour || "var(--primary-2)"}"></i></div>
        ${r.sub ? '<div class="small muted" style="margin-top:3px">' + esc(r.sub) + "</div>" : ""}
      </div>`;
    }).join("") + "</div>";
  };

  /* ------------------------------------------------- paired supply/demand bars */

  App.chart_gapbars = function (rows, opts) {
    // rows: [{label, current, target, colour}]
    opts = opts || {};
    const max = opts.max || 5;
    return rows.map(r => {
      const cur = Math.max(0, Math.min(max, r.current)) / max * 100;
      const tgt = Math.max(0, Math.min(max, r.target)) / max * 100;
      const short = r.target > r.current;
      return `<div style="margin-bottom:12px">
        <div class="row" style="justify-content:space-between;gap:8px;margin-bottom:4px">
          <span style="font-size:.82rem;font-weight:600">${esc(r.label)}</span>
          <span class="small tabular nowrap" style="color:${short ? "var(--warn)" : "var(--ok)"}">
            ${App.fmt.n(r.current, 1)} / ${App.fmt.n(r.target, 1)}</span>
        </div>
        <div style="position:relative;height:9px;background:var(--border);border-radius:999px">
          <i style="position:absolute;left:0;top:0;height:100%;width:${cur.toFixed(1)}%;
                    background:${r.colour || "var(--primary-2)"};border-radius:999px;display:block"></i>
          <i style="position:absolute;left:${tgt.toFixed(1)}%;top:-3px;height:15px;width:2px;
                    background:var(--accent);display:block" title="Target"></i>
        </div>
      </div>`;
    }).join("");
  };

  /* ------------------------------------------------------------ column chart */

  App.chart_columns = function (rows, opts) {
    // rows: [{label, value, colour}]
    opts = opts || {};
    const W = opts.width || 520, H = opts.height || 190;
    const padL = 34, padB = 46, padT = 12;
    const max = opts.max || Math.max(1, ...rows.map(r => r.value)) * 1.12;
    const n = rows.length || 1;
    const bw = (W - padL - 10) / n;
    let bars = "", grid = "";
    for (let i = 0; i <= 4; i++) {
      const y = padT + (H - padT - padB) * (1 - i / 4);
      grid += `<line x1="${padL}" y1="${y.toFixed(1)}" x2="${W - 4}" y2="${y.toFixed(1)}"
                stroke="var(--border)" stroke-width="1" ${i ? 'stroke-dasharray="2 3"' : ""}/>
               <text x="${padL - 6}" y="${(y + 3.5).toFixed(1)}" text-anchor="end" font-size="9.5"
                fill="var(--muted)">${(max * i / 4).toFixed(max > 20 ? 0 : 1)}</text>`;
    }
    rows.forEach((r, i) => {
      const h = Math.max(1, (r.value / max) * (H - padT - padB));
      const x = padL + i * bw + bw * 0.17, w = bw * 0.66;
      const y = H - padB - h;
      bars += `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}"
                height="${h.toFixed(1)}" rx="3" fill="${r.colour || "var(--primary-2)"}">
                <title>${esc(r.label)}: ${esc(r.display || r.value)}</title></rect>
               <text x="${(x + w / 2).toFixed(1)}" y="${(y - 4).toFixed(1)}" text-anchor="middle"
                font-size="10" font-weight="700" fill="var(--ink-2)">${esc(r.display != null ? r.display : r.value)}</text>
               <text x="${(x + w / 2).toFixed(1)}" y="${H - padB + 13}" text-anchor="middle"
                font-size="9.5" fill="var(--muted)">
                ${esc(App.fmt.trunc(r.label, 13))}</text>
               ${r.label2 ? `<text x="${(x + w / 2).toFixed(1)}" y="${H - padB + 24}"
                 text-anchor="middle" font-size="9.5" fill="var(--muted)">${esc(App.fmt.trunc(r.label2, 13))}</text>` : ""}`;
    });
    return `<svg ${NS} viewBox="0 0 ${W} ${H}" width="100%" role="img"
      aria-label="${esc(opts.label || "Column chart")}">${grid}${bars}</svg>`;
  };

  /* ----------------------------------------------------- projection line chart */

  App.chart_projection = function (series, opts) {
    // series: [{name, points:[{x,y}], colour, dash}]
    opts = opts || {};
    const W = opts.width || 560, H = opts.height || 210;
    const padL = 34, padB = 30, padT = 14, padR = 12;
    const xs = series.flatMap(s => s.points.map(p => p.x));
    const ys = series.flatMap(s => s.points.map(p => p.y));
    const xMin = Math.min(...xs), xMax = Math.max(...xs);
    const yMax = opts.yMax || Math.max(1, ...ys) * 1.15, yMin = 0;
    const X = x => padL + ((x - xMin) / Math.max(1e-9, xMax - xMin)) * (W - padL - padR);
    const Y = y => padT + (1 - (y - yMin) / Math.max(1e-9, yMax - yMin)) * (H - padT - padB);

    let grid = "";
    for (let i = 0; i <= 4; i++) {
      const v = yMin + (yMax - yMin) * i / 4, y = Y(v);
      grid += `<line x1="${padL}" y1="${y.toFixed(1)}" x2="${W - padR}" y2="${y.toFixed(1)}"
                stroke="var(--border)" stroke-width="1" ${i ? 'stroke-dasharray="2 3"' : ""}/>
               <text x="${padL - 6}" y="${(y + 3.5).toFixed(1)}" text-anchor="end" font-size="9.5"
                fill="var(--muted)">${v.toFixed(1)}</text>`;
    }
    for (let x = xMin; x <= xMax; x++) {
      grid += `<text x="${X(x).toFixed(1)}" y="${H - padB + 15}" text-anchor="middle"
                font-size="9.5" fill="var(--muted)">${opts.xLabel ? opts.xLabel(x) : "Y+" + x}</text>`;
    }

    let lines = "";
    series.forEach(s => {
      const d = s.points.map((p, i) => (i ? "L" : "M") + X(p.x).toFixed(1) + " " + Y(p.y).toFixed(1)).join(" ");
      if (s.area) {
        lines += `<path d="${d} L ${X(s.points[s.points.length - 1].x).toFixed(1)} ${Y(0).toFixed(1)}
                  L ${X(s.points[0].x).toFixed(1)} ${Y(0).toFixed(1)} Z"
                  fill="${s.colour}" fill-opacity=".10"/>`;
      }
      lines += `<path d="${d}" fill="none" stroke="${s.colour}" stroke-width="2.2"
                 stroke-linejoin="round" ${s.dash ? 'stroke-dasharray="6 4"' : ""}/>`;
      s.points.forEach(p => {
        lines += `<circle cx="${X(p.x).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="3.2"
                   fill="#fff" stroke="${s.colour}" stroke-width="2">
                   <title>${esc(s.name)} — ${opts.xLabel ? opts.xLabel(p.x) : "Y+" + p.x}: ${p.y.toFixed(2)}</title>
                  </circle>`;
      });
    });

    const legend = series.map(s =>
      `<span class="badge" style="border-color:${s.colour};color:${s.colour}">
        <span style="width:10px;height:2.5px;background:${s.colour};display:inline-block;
        ${s.dash ? "opacity:.6" : ""}"></span>${esc(s.name)}</span>`).join(" ");

    return `<svg ${NS} viewBox="0 0 ${W} ${H}" width="100%" role="img"
      aria-label="${esc(opts.label || "Projection")}">${grid}${lines}</svg>
      <div class="row tight mt-s" style="justify-content:center">${legend}</div>`;
  };

  /* ------------------------------------------------------------- heat colour */

  App.heatColour = function (v, max) {
    const t = Math.max(0, Math.min(1, v / (max || 5)));
    // pale slate -> deep navy
    const r = Math.round(233 - t * 208), g = Math.round(240 - t * 186), b = Math.round(250 - t * 155);
    return { bg: `rgb(${r},${g},${b})`, fg: t > 0.55 ? "#fff" : "var(--ink)" };
  };

  /* ------------------------------------------------------------- donut split */

  App.chart_donut = function (slices, opts) {
    opts = opts || {};
    const size = opts.size || 150, sw = opts.stroke || 22;
    const r = (size - sw) / 2 - 1, c = size / 2, circ = 2 * Math.PI * r;
    const total = slices.reduce((a, s) => a + s.value, 0) || 1;
    let offset = 0, arcs = "";
    slices.forEach(s => {
      const frac = s.value / total, len = frac * circ;
      arcs += `<circle cx="${c}" cy="${c}" r="${r}" fill="none" stroke="${s.colour}"
                stroke-width="${sw}" stroke-dasharray="${len.toFixed(2)} ${(circ - len).toFixed(2)}"
                stroke-dashoffset="${(-offset).toFixed(2)}"
                transform="rotate(-90 ${c} ${c})"><title>${esc(s.label)}: ${s.value}</title></circle>`;
      offset += len;
    });
    const legend = slices.map(s =>
      `<div class="row tight" style="justify-content:space-between;font-size:.79rem;margin-bottom:3px">
        <span class="row tight"><span style="width:9px;height:9px;border-radius:2px;
          background:${s.colour};display:inline-block"></span>${esc(s.label)}</span>
        <b class="tabular">${s.value}</b></div>`).join("");
    return `<div class="row" style="gap:18px;align-items:center">
      <svg ${NS} viewBox="0 0 ${size} ${size}" width="${size}" height="${size}">${arcs}
      ${opts.centre ? `<text x="${c}" y="${c + 5}" text-anchor="middle" font-size="${size * .18}"
        font-weight="700" fill="var(--ink)">${esc(opts.centre)}</text>` : ""}</svg>
      <div style="flex:1;min-width:120px">${legend}</div></div>`;
  };

})(window.App);
