// Tab 4: the forecast model and its review. Scripts fill only data-draw elements; the HTML holds the text.
// Dollar fields are stored in whole dollars (the dashboard's convention) and drawn in $M.
(function () {
  const C = (i) => dash.colors[i];
  const USD = { fc_fan: ['rr_p10', 'rr_p25', 'rr_p50', 'rr_p75', 'rr_p90', 'downside_rr_p50', 'holds_rr_p50'], fc_netnew: ['net_new_p10', 'net_new_p50', 'net_new_p90'], fc_scen: ['run_rate', 'net_new'] };
  const rows = (id) => {
    const d = dash.data(id); if (d.status !== 'ok') return null;
    const raw = Array.isArray(d.data) ? d.data : (d.data && d.data.rows) || [];
    const f = USD[id] || [];
    return raw.map((r) => { const o = { ...r }; f.forEach((k) => { if (o[k] != null && o[k] !== '') o[k] = +o[k] / 1e6; }); return o; });
  };
  const mk = (W, H, label) => d3.create('svg').attr('viewBox', [0, 0, W, H]).attr('height', H).attr('role', 'img').attr('aria-label', label || '');
  const done = (el, svg) => el.replaceChildren(svg.node(), el.querySelector(':scope > .tip') || document.createElement('span'));
  const yGrid = (svg, y, m, W, fmt, n) => svg.append('g').attr('class', 'grid').attr('transform', `translate(${m.l},0)`)
    .call(d3.axisLeft(y).ticks(n || 5).tickSize(-(W - m.l - m.r)).tickFormat(fmt)).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
  const pct = (v, dp) => v == null || v === '' || isNaN(+v) ? '—' : (+v).toFixed(dp == null ? 0 : dp) + '%';
  const pp = (v) => v == null || v === '' || isNaN(+v) ? '—' : (+v).toFixed(1);
  const bold = (t) => { const b = document.createElement('b'); b.textContent = t; return b; };
  const pill = (t, cls) => { const p = document.createElement('span'); p.className = 'pill ' + (cls || ''); p.textContent = t; return p; };
  const MODEL = { C2: ['Median of six (C2, base)', 0], B1: ['Growth holds (B1)', 1], M1: ['Momentum + peers (downside)', 2], B2: ['Hold net-new', 3], B3: ['Hold sequential growth', 4], AVG: ['Average B1 + M1 (diagnostic)', 5], NN: ['Hold net-new, YoY form (NN)', 6], FADE: ['Growth fades (FADE)', 7] };

  // Run-rate history and forecast fan
  dash.draw('fc-fan', (el) => {
    const rs = rows('fc_fan'); if (!rs) { S1.bad(el, dash.data('fc_fan').status); return; }
    el.classList.remove('dash-skeleton');
    const d = rs.map((r) => ({ ...r, dt: S1.date(r.period_end) })).sort((a, b) => a.dt - b.dt);
    const hist = d.filter((r) => r.kind === 'history'), fut = d.filter((r) => r.kind !== 'history');
    const join = [hist[hist.length - 1], ...fut];
    const W = el.clientWidth, H = 360, m = { t: 16, r: W < 560 ? 64 : 150, b: 28, l: 52 };
    const x = d3.scaleUtc().domain([d[0].dt, d[d.length - 1].dt]).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(d, (r) => r.rr_p90) * 1.05]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => S1.fmtM(v), 6);
    S1.yTitle(svg, 'Run-rate ($)');
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(W < 560 ? 4 : 8).tickFormat(d3.utcFormat("%b '%y"))).call(S1.axisStyle);
    const area = (lo, hi) => d3.area().x((r) => x(r.dt)).y0((r) => y(r[lo] != null ? r[lo] : r.rr_p50)).y1((r) => y(r[hi] != null ? r[hi] : r.rr_p50));
    svg.append('path').datum(hist).style('fill', C(0)).style('opacity', 0.18).attr('d', area('rr_p10', 'rr_p90'));
    svg.append('path').datum(join).style('fill', C(0)).style('opacity', 0.12).attr('d', area('rr_p10', 'rr_p90'));
    svg.append('path').datum(join).style('fill', C(0)).style('opacity', 0.18).attr('d', area('rr_p25', 'rr_p75'));
    const ln = (k) => d3.line().x((r) => x(r.dt)).y((r) => y(r[k] != null ? r[k] : r.rr_p50));
    svg.append('path').datum(hist).attr('fill', 'none').style('stroke', C(0)).attr('stroke-width', 2.2).attr('d', ln('rr_p50'));
    svg.append('path').datum(join).attr('fill', 'none').style('stroke', C(0)).attr('stroke-width', 2).attr('stroke-dasharray', '5 3').attr('d', ln('rr_p50'));
    svg.append('path').datum(join).attr('fill', 'none').style('stroke', C(2)).attr('stroke-width', 1.8).attr('stroke-dasharray', '2 3').attr('d', ln('downside_rr_p50'));
    svg.append('path').datum(join).attr('fill', 'none').style('stroke', C(1)).attr('stroke-width', 1.8).attr('stroke-dasharray', '6 2 1 2').attr('d', ln('holds_rr_p50'));
    svg.append('g').selectAll('circle').data(hist.filter((r) => r.disclosed_near)).join('circle').attr('cx', (r) => x(r.dt)).attr('cy', (r) => y(r.rr_p50)).attr('r', 3.5).style('fill', 'var(--color-fg)');
    const lastF = fut[fut.length - 1];
    if (W >= 560) {
      const labs = [[lastF.holds_rr_p50, C(1), 'Growth holds ' + S1.fmtB2(lastF.holds_rr_p50)], [lastF.rr_p50, C(0), 'Base ' + S1.fmtB2(lastF.rr_p50)], [lastF.downside_rr_p50, C(2), 'Downside ' + S1.fmtB2(lastF.downside_rr_p50)]]
        .map(([v, c, t]) => ({ v, c, t, y: y(v) + 4 })).sort((a, b) => a.y - b.y);
      for (let i = 1; i < labs.length; i++) if (labs[i].y - labs[i - 1].y < 14) labs[i].y = labs[i - 1].y + 14;
      labs.forEach((o) => svg.append('text').attr('x', x(lastF.dt) + 8).attr('y', o.y).style('fill', o.c).style('font-weight', 600).text(o.t));
    }
    const ex = fut.find((r) => r.kind === 'extrapolation');
    const exStart = fut.filter((r) => r.kind !== 'extrapolation').slice(-1)[0];
    if (ex && exStart) {
      svg.insert('rect', ':first-child').attr('x', x(exStart.dt)).attr('y', m.t).attr('width', x(lastF.dt) - x(exStart.dt)).attr('height', H - m.t - m.b).style('fill', 'var(--cds-chart-grid)').style('opacity', 0.6);
      svg.append('text').attr('x', (x(exStart.dt) + x(lastF.dt)) / 2).attr('y', m.t + 12).attr('text-anchor', 'middle').style('fill', 'var(--cds-text-secondary)').style('font-size', '11px').text('extrapolation');
    }
    const t = S1.tip(el);
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', (ev) => { const i = d3.bisector((r) => r.dt).center(d, x.invert(d3.pointer(ev)[0])); const r = d[i]; if (!r) return;
        const L = [S1.line(r.fiscal_quarter + ' · ' + (r.kind === 'history' ? 'rebuilt' : r.kind)), S1.line(S1.fmtB2(r.rr_p50) + ' (+' + Math.round(r.yoy_pct_p50) + '%)', '80%: ' + S1.fmtB2(r.rr_p10) + '–' + S1.fmtB2(r.rr_p90))];
        if (r.holds_rr_p50 != null) L.push(S1.line('Growth holds ' + S1.fmtB2(r.holds_rr_p50), '(+' + Math.round(r.holds_yoy_pct_p50) + '%)'));
        if (r.downside_rr_p50 != null) L.push(S1.line('Downside ' + S1.fmtB2(r.downside_rr_p50), '(+' + Math.round(r.downside_yoy_pct_p50) + '%)'));
        t.show(ev, L); })
      .on('pointerleave', () => t.hide());
    done(el, svg);
  });

  // Each model's backtest forecast against the rebuilt Databricks path
  dash.draw('fc-path', (el) => {
    const rs = rows('fc_path'); if (!rs) { S1.bad(el, dash.data('fc_path').status); return; }
    el.classList.remove('dash-skeleton');
    const h = +(el.getAttribute('data-h') || 1);
    const d = rs.filter((r) => +r.h === h).map((r) => ({ ...r, dt: S1.date(r.target) })).sort((a, b) => a.dt - b.dt);
    const W = el.clientWidth, H = 280, m = { t: 14, r: 12, b: 26, l: 40 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.dt)).range([m.l, W - m.r]);
    const ks = ['actual_pct', 'B1_pct', 'M1_pct'];
    const y = d3.scaleLinear().domain([d3.min(d, (r) => d3.min(ks, (k) => r[k])) - 5, d3.max(d, (r) => d3.max(ks, (k) => r[k])) + 5]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v + '%', 5);
    S1.yTitle(svg, 'Run-rate growth, year over year (%)');
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(W < 460 ? 4 : 6).tickFormat(d3.utcFormat('%Y'))).call(S1.axisStyle);
    [['actual_pct', 'var(--color-fg)', 2.4, null], ['B1_pct', C(0), 1.8, '5 3'], ['M1_pct', C(2), 1.8, '2 3']].forEach(([k, c, w, da]) => {
      svg.append('path').datum(d).attr('fill', 'none').style('stroke', c).attr('stroke-width', w).attr('stroke-dasharray', da).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r[k])));
    });
    const t = S1.tip(el);
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', (ev) => { const i = d3.bisector((r) => r.dt).center(d, x.invert(d3.pointer(ev)[0])); const r = d[i]; if (!r) return;
        t.show(ev, [S1.line(r.fiscal_quarter + ' · forecast made ' + h + 'q earlier'), S1.line('Rebuilt', pct(r.actual_pct)), S1.line('Growth holds (B1)', pct(r.B1_pct)), S1.line('Momentum + peers', pct(r.M1_pct))]); })
      .on('pointerleave', () => t.hide());
    done(el, svg);
  });

  // Net-new ARR: rebuilt history and what each forecast implies
  dash.draw('fc-netnew', (el) => {
    const rs = rows('fc_netnew'); if (!rs) { S1.bad(el, dash.data('fc_netnew').status); return; }
    el.classList.remove('dash-skeleton');
    const qs = Array.from(new Set(rs.map((r) => r.fiscal_quarter)));
    const KIND = { 'Rebuilt history': C(0), 'Base case (C2)': C(0), 'Growth holds (B1)': C(1), 'Downside (lead fades like peers)': C(2) };
    const W = el.clientWidth, H = 260, m = { t: 14, r: 10, b: 30, l: 50 };
    const x = d3.scaleBand().domain(qs).range([m.l, W - m.r]).padding(0.2);
    const y = d3.scaleLinear().domain([0, d3.max(rs, (r) => r.net_new_p90) * 1.05]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => S1.fmtM(v), 5);
    S1.yTitle(svg, 'Net-new ARR in the quarter ($)');
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickSizeOuter(0)).call(S1.axisStyle).selectAll('text').style('font-size', W < 560 ? '9px' : null);
    const t = S1.tip(el);
    qs.forEach((q) => {
      const g = rs.filter((r) => r.fiscal_quarter === q), bw = x.bandwidth() / g.length;
      g.forEach((r, i) => {
        const x0 = x(q) + i * bw, fut = r.kind !== 'Rebuilt history';
        svg.append('rect').attr('x', x0 + 1).attr('width', bw - 2).attr('y', y(r.net_new_p50)).attr('height', y(0) - y(r.net_new_p50)).attr('rx', 2)
          .style('fill', KIND[r.kind]).style('opacity', fut ? 0.5 : 0.9)
          .on('pointerenter pointermove', (ev) => t.show(ev, [S1.line(q + ' · ' + r.kind), S1.line('Net-new ' + S1.fmtB2(r.net_new_p50), '80%: ' + S1.fmtB2(r.net_new_p10) + '–' + S1.fmtB2(r.net_new_p90))])).on('pointerleave', () => t.hide());
        svg.append('line').attr('x1', x0 + bw / 2).attr('x2', x0 + bw / 2).attr('y1', y(r.net_new_p10)).attr('y2', y(r.net_new_p90)).style('stroke', 'var(--color-fg)').style('opacity', 0.6);
      });
    });
    done(el, svg);
  });

  // Error by model: comps against Databricks, for one horizon
  dash.draw('fc-errs', (el) => {
    const rs = rows('fc_diag'); if (!rs) { S1.bad(el, dash.data('fc_diag').status); return; }
    el.classList.remove('dash-skeleton');
    const order = ['B1', 'M1', 'B2', 'B3', 'AVG'];
    const W = el.clientWidth, panels = W < 560 ? 1 : 2, gap = 24, pw = (W - gap * (panels - 1)) / panels, H = 200, m = { t: 22, r: 14, b: 26, l: W < 560 ? 150 : 170 };
    const wrap = document.createElement('div'); wrap.style.display = 'grid'; wrap.style.gridTemplateColumns = `repeat(${panels}, 1fr)`; wrap.style.gap = gap + 'px';
    const t = S1.tip(el);
    [1, 2].forEach((h) => {
      const d = order.map((k) => rs.find((r) => r.model === k && +r.h === h)).filter(Boolean);
      const x = d3.scaleLinear().domain([0, d3.max(d, (r) => Math.max(r.comps_mae_pp, r.dbx_mae_pp)) * 1.1]).range([m.l, pw - m.r]);
      const yb = d3.scaleBand().domain(d.map((r) => r.model)).range([m.t, H - m.b]).padding(0.4);
      const svg = mk(pw, H, 'Mean absolute error by model, ' + h + ' quarter' + (h > 1 ? 's' : '') + ' ahead');
      svg.append('text').attr('x', m.l).attr('y', 13).style('fill', 'var(--color-fg)').style('font-weight', 600).text(h + ' quarter' + (h > 1 ? 's' : '') + ' ahead · error in points of growth');
      svg.append('g').attr('class', 'grid').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(5).tickSize(-(H - m.t - m.b))).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
      svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(yb).tickSize(0).tickFormat((k) => MODEL[k][0])).call(S1.axisStyle).call((g) => g.select('.domain').remove());
      d.forEach((r) => {
        const cy = yb(r.model) + yb.bandwidth() / 2;
        svg.append('line').attr('x1', x(r.comps_mae_pp)).attr('x2', x(r.dbx_mae_pp)).attr('y1', cy).attr('y2', cy).style('stroke', 'var(--cds-chart-muted)').attr('stroke-width', 2);
        svg.append('circle').attr('cx', x(r.comps_mae_pp)).attr('cy', cy).attr('r', 5).style('fill', 'var(--color-bg)').style('stroke', 'var(--color-fg)').attr('stroke-width', 1.8);
        svg.append('circle').attr('cx', x(r.dbx_mae_pp)).attr('cy', cy).attr('r', 5).style('fill', C(MODEL[r.model][1]));
        svg.append('rect').attr('x', m.l).attr('y', yb(r.model) - 4).attr('width', pw - m.l - m.r).attr('height', yb.bandwidth() + 8).style('fill', 'transparent')
          .on('pointerenter pointermove', (ev) => t.show(ev, [S1.line(MODEL[r.model][0] + ' · ' + h + 'q'), S1.line('Comps', pp(r.comps_mae_pp) + ' pts (bias ' + pp(r.comps_bias_pp) + ')'), S1.line('Databricks', pp(r.dbx_mae_pp) + ' pts (bias ' + pp(r.dbx_bias_pp) + ', too low ' + r.dbx_too_low + ' of ' + r.dbx_origins + ')')])).on('pointerleave', () => t.hide());
      });
      const cell = document.createElement('div'); cell.appendChild(svg.node()); wrap.appendChild(cell);
    });
    el.replaceChildren(wrap, el.querySelector(':scope > .tip') || document.createElement('span'));
  });

  const table = (name, src, cells) => dash.draw(name, (tb) => { const rs = rows(src); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.map((r) => { const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id); cells(r).forEach(([v, c]) => S1.cell(tr, v, c)); return tr; })); });
  const sev = (s) => pill(s, s === 'High' ? 'bad' : s === 'Medium' ? 'warn' : '');
  const lean = (s) => pill(s, s === 'Bull' ? 'good' : s === 'Bear' ? 'bad' : '');
  table('fc-vars', 'fc_vars', (r) => [[r.role], [bold(r.variable)], [r.definition], [r.source], [r.latest], [r.used_in]]);
  table('fc-models', 'fc_models', (r) => [[bold(r.model)], [r.rule], [r.status], [r.result], [r.why]]);
  dash.draw('fc-diag', (tb) => { const rs = rows('fc_diag'); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.slice().sort((a, b) => a.h - b.h || ['B1', 'M1', 'B2', 'B3', 'AVG'].indexOf(a.model) - ['B1', 'M1', 'B2', 'B3', 'AVG'].indexOf(b.model)).map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
      S1.cell(tr, MODEL[r.model][0]); S1.cell(tr, String(r.h), 'r');
      [r.comps_mae_pp, r.comps_bias_pp].forEach((v) => S1.cell(tr, pp(v), 'r')); S1.cell(tr, pct(r.comps_cov80_pct), 'r');
      [r.dbx_mae_pp, r.dbx_bias_pp].forEach((v) => S1.cell(tr, pp(v), 'r')); S1.cell(tr, r.dbx_too_low + ' of ' + r.dbx_origins, 'r'); S1.cell(tr, pct(r.dbx_cov80_pct), 'r');
      S1.cell(tr, pct(r.comps_cov80_cal_pct), 'r'); S1.cell(tr, pct(r.dbx_cov80_cal_pct), 'r');
      return tr; })); });
  table('fc-scen', 'fc_scen', (r) => [[r.fiscal_quarter + (r.status === 'extrapolation' ? ' (extrapolation)' : r.status === 'nowcast' ? ' (nowcast)' : '')], [bold(r.scenario)], [S1.fmtB2(r.run_rate), 'r'], [pct(r.yoy_pct), 'r'], [S1.fmtB2(r.net_new), 'r'], [r.net_new_basis], [r.description]]);
  table('fc-sign', 'fc_sign', (r) => [[bold(r.signpost)], [r.bull_if], [r.bear_if], [r.reading + (String(r.break_affected) === 'true' ? ' · affected by the Aug 2026 PyPI break' : '')], [lean(r.lean)]]);
  const miss = (v) => v == null || v === '' ? '—' : Math.abs(+v).toFixed(1) + ' pts ' + (+v > 0 ? 'too low' : +v < 0 ? 'too high' : '');
  table('fc-example', 'fc_example', (r) => [[bold(MODEL[r.model] ? MODEL[r.model][0] : r.name)], [r.h + ' quarter' + (r.h > 1 ? 's' : '') + ' (' + r.target + ')'], [pct(r.forecast_pct, 1), 'r'], [pct(r.actual_pct, 1), 'r'], [miss(r.miss_pp), 'r']]);
  dash.draw('fc-contest', (tb) => { const rs = rows('fc_contest'); if (!rs) { tb.replaceChildren(); return; }
    const best = {}; ['rc_mae_h1', 'rc_mae_h2', 'dbx_mae_h1', 'dbx_mae_h2'].forEach((k) => { best[k] = d3.min(rs.filter((r) => r.id !== 'p_vs_B1'), (r) => r[k]); });
    tb.replaceChildren(...rs.map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
      const p = r.id === 'p_vs_B1';
      S1.cell(tr, p ? bold('C2 against B1: Diebold-Mariano p') : (r.id === 'C2' ? bold(MODEL[r.id][0]) : (MODEL[r.id] ? MODEL[r.id][0] : r.model)));
      ['rc_mae_h1', 'rc_mae_h2', 'dbx_mae_h1', 'dbx_mae_h2'].forEach((k) => {
        const v = r[k]; const td = S1.cell(tr, v == null ? '—' : p ? (v < 0.001 ? '< 0.001' : (+v).toFixed(3)) : (+v).toFixed(1), 'r');
        if (!p && v === best[k]) td.style.fontWeight = '600';
      });
      ['rc_bias_h1', 'dbx_bias_h1'].forEach((k) => S1.cell(tr, p || r[k] == null ? '' : (r[k] > 0 ? '+' : '') + (+r[k]).toFixed(1), 'r'));
      return tr; })); });
  table('fc-checks', 'fc_checks', (r) => [[bold(r.issue)], [sev(r.severity)], [r.evidence], [r.what_we_did], [r.open]]);
})();
