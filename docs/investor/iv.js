// Investor dashboard charts and tables. Colours follow the entity, in fixed order.
(function () {
  const C = (i) => dash.colors[i] || dash.colors[0];
  const ENT = { DBX: ['Databricks', 0], SNOW: ['Snowflake', 1], BQ: ['BigQuery', 2], MDB: ['MongoDB', 3], DDOG: ['Datadog', 4], ESTC: ['Elastic', 5], TDC: ['Teradata', 6], CFLT: ['Confluent', 7], CLDR: ['Cloudera', 2] };
  const mk = (W, H, label) => d3.create('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', label || '');
  const yGrid = (svg, y, m, W, f, n, title) => {
    const g = svg.append('g');
    if (title) g.append('text').attr('class', 'ytitle').attr('x', 0).attr('y', m.t - 14).style('fill', 'var(--cds-text-secondary)').style('font-size', '11px').style('font-weight', 600).text(title);
    y.ticks(n || 5).forEach((v) => {
      g.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(v)).attr('y2', y(v)).style('stroke', 'var(--cds-chart-grid)');
      g.append('text').attr('x', m.l - 6).attr('y', y(v) + 4).attr('text-anchor', 'end').style('fill', 'var(--cds-text-secondary)').style('font-size', '11px').text(f(v));
    });
  };
  const xAxis = (svg, x, H, m, n, fmt) => svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(n || 5).tickFormat(fmt || d3.utcFormat('%Y')).tickSizeOuter(0)).call(S1.axisStyle);
  const put = (el, svg) => { el.classList.remove('dash-skeleton'); const t = el.querySelector(':scope > .tip'); el.replaceChildren(svg.node()); if (t) el.appendChild(t); };
  const need = (el, ids) => { for (const id of ids) { if (!S1.rows(id)) { S1.bad(el, S1.status(id)); return false; } } return true; };
  const signed = (v, d) => (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(d == null ? 1 : d);
  const hover = (svg, m, W, H, pts, x, t, lines) => svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).style('fill', 'transparent')
    .on('pointermove', (ev) => { const i = d3.bisector((r) => r.dt).center(pts, x.invert(d3.pointer(ev)[0])); const r = pts[i]; if (r) t.show(ev, lines(r)); })
    .on('pointerleave', () => t.hide());

  // ---- Momentum: rebuilt run-rate with its range and the company's own statements ----
  dash.draw('iv-rr', (el) => {
    if (!need(el, ['iv_history', 'iv_disclosures'])) return;
    const h = S1.rows('iv_history').map((r) => ({ ...r, dt: S1.date(r.period_end) }));
    const ds = S1.rows('iv_disclosures').map((r) => ({ ...r, dt: S1.date(r.period_end) }));
    const W = el.clientWidth || 640, H = 300, m = { t: 14, r: 16, b: 26, l: 52 };
    const x = d3.scaleUtc().domain(d3.extent(h, (r) => r.dt)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(h, (r) => r.rr_p90) * 1.05]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => '$' + (v / 1000) + 'B', 5); xAxis(svg, x, H, m, 5);
    svg.append('path').datum(h).style('fill', C(0)).style('opacity', 0.16).attr('d', d3.area().x((r) => x(r.dt)).y0((r) => y(r.rr_p10)).y1((r) => y(r.rr_p90)));
    svg.append('path').datum(h).attr('fill', 'none').style('stroke', C(0)).attr('stroke-width', 2).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.rr)));
    svg.append('g').selectAll('circle').data(ds).join('circle').attr('cx', (r) => x(r.dt)).attr('cy', (r) => y(r.value)).attr('r', 5)
      .style('fill', 'var(--color-panel)').style('stroke', 'var(--color-fg)').attr('stroke-width', 2);
    const t = S1.tip(el);
    hover(svg, m, W, H, h, x, t, (r) => {
      const d = ds.find((q) => q.period_end === r.period_end);
      const out = [S1.line(r.fiscal_quarter + ' · ' + S1.fmtD(r.dt)), S1.line('Rebuilt run-rate', S1.fmtB2(r.rr) + ' (range ' + S1.fmtB2(r.rr_p10) + '–' + S1.fmtB2(r.rr_p90) + ')'), S1.line('YoY growth', S1.pct(r.yoy_pct))];
      if (d) out.push(S1.line('Company said', (d.is_floor ? '>' : '') + S1.fmtM(d.value) + (d.stated_yoy_pct ? ', >' + Math.round(d.stated_yoy_pct) + '% YoY' : '')));
      return out;
    });
    put(el, svg);
  });

  // ---- Momentum: net-new run-rate added per quarter ----
  dash.draw('iv-nn', (el) => {
    if (!need(el, ['iv_history', 'iv_scen'])) return;
    const hist = S1.rows('iv_history').filter((r) => r.net_new != null).map((r) => ({ ...r, fc: false }));
    const sc = S1.rows('iv_scen').filter((r) => r.fiscal_quarter !== 'Q2 FY28');
    const pick = (q, s) => sc.find((r) => r.fiscal_quarter === q && r.scenario === s);
    const fc = ['Q3 FY27', 'Q4 FY27'].map((q) => { const b = pick(q, 'Base'), lo = sc.find((r) => r.id === q + '-Bear'), hi = sc.find((r) => r.id === q + '-Bull');
      return b && { fiscal_quarter: q, net_new: b.net_new, net_new_p10: lo ? lo.net_new : b.net_new, net_new_p90: hi ? hi.net_new : b.net_new, fc: true, basis: b.net_new_basis }; }).filter(Boolean);
    const h = hist.concat(fc);
    const W = el.clientWidth || 640, H = 260, m = { t: 32, r: 12, b: 26, l: 52 };
    const x = d3.scaleBand().domain(h.map((r) => r.fiscal_quarter)).range([m.l, W - m.r]).padding(0.28);
    const y = d3.scaleLinear().domain([0, d3.max(h, (r) => r.net_new_p90) * 1.05]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => S1.fmtM(v), 4, 'Run-rate added in the quarter ($)');
    const every = Math.ceil(h.length / Math.max(2, Math.floor(W / 70)));
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickValues(h.map((r) => r.fiscal_quarter).filter((_, i) => (h.length - 1 - i) % every === 0)).tickSizeOuter(0)).call(S1.axisStyle);
    const t = S1.tip(el);
    const g = svg.append('g').selectAll('g').data(h).join('g');
    const bar = (r) => { const x0 = x(r.fiscal_quarter), w = x.bandwidth(), y0 = y(0), y1 = y(r.net_new), rr = Math.min(4, w / 2, y0 - y1);
      return `M${x0},${y0}V${y1 + rr}Q${x0},${y1} ${x0 + rr},${y1}H${x0 + w - rr}Q${x0 + w},${y1} ${x0 + w},${y1 + rr}V${y0}Z`; };
    g.filter((r) => !r.fc).append('path').style('fill', C(0)).attr('d', bar);
    g.filter((r) => r.fc).append('path').style('fill', C(0)).style('fill-opacity', 0.14).style('stroke', C(0)).attr('stroke-width', 1.5).attr('stroke-dasharray', '4 3').attr('d', bar);
    g.append('line').attr('x1', (r) => x(r.fiscal_quarter) + x.bandwidth() / 2).attr('x2', (r) => x(r.fiscal_quarter) + x.bandwidth() / 2)
      .attr('y1', (r) => y(r.net_new_p10)).attr('y2', (r) => y(r.net_new_p90)).style('stroke', 'var(--color-fg)').style('opacity', 0.55).attr('stroke-width', 1.5);
    if (fc.length) { const f0 = fc[0]; svg.append('text').attr('x', x(f0.fiscal_quarter)).attr('y', m.t + 2).attr('dy', '0.7em').style('fill', 'var(--color-fg-muted)').style('font-size', '11px').text('Base case'); }
    g.append('rect').attr('x', (r) => x(r.fiscal_quarter) - 2).attr('width', x.bandwidth() + 4).attr('y', m.t).attr('height', H - m.t - m.b).style('fill', 'transparent')
      .on('pointerenter pointermove', (ev, r) => t.show(ev, [S1.line(r.fiscal_quarter + (r.fc ? ' · base case' : ' · rebuilt')), S1.line('Net-new run-rate', S1.fmtB2(r.net_new)), S1.line(r.fc ? '10th–90th pct' : 'Range', S1.fmtB2(r.net_new_p10) + '–' + S1.fmtB2(r.net_new_p90))]))
      .on('pointerleave', () => t.hide());
    put(el, svg);
  });

  // ---- Momentum: year-over-year growth, history and the three cases ----
  dash.draw('iv-yoy', (el) => {
    if (!need(el, ['iv_history', 'iv_fan'])) return;
    const h = S1.rows('iv_history').filter((r) => r.yoy_pct != null).map((r) => ({ ...r, dt: S1.date(r.period_end) }));
    const last = h[h.length - 1];
    const f = S1.rows('iv_fan').filter((r) => r.kind === 'nowcast' || r.kind === 'forecast').map((r) => ({ ...r, dt: S1.date(r.period_end) }));
    const cases = [['Base case', 'yoy_pct', 0, '6 4', 2.2], ['Growth holds', 'holds_yoy_pct', 1, '2 3', 1.8], ['Downside', 'down_yoy_pct', 5, '6 4', 1.8]]
      .map(([n, k, c, dash_, w]) => ({ n, c, dash_, w, pts: [{ dt: last.dt, v: last.yoy_pct, q: last.fiscal_quarter }].concat(f.map((r) => ({ dt: r.dt, v: r[k], q: r.fiscal_quarter }))) }));
    const W = el.clientWidth || 640, H = 260, m = { t: 32, r: 120, b: 26, l: 44 };
    const all = h.map((r) => r.yoy_pct).concat(...cases.map((c) => c.pts.map((p) => p.v)));
    const x = d3.scaleUtc().domain([h[0].dt, f[f.length - 1].dt]).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([Math.min(40, d3.min(all) - 5), d3.max(all) + 5]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v + '%', 5, 'Run-rate growth, year over year (%)'); xAxis(svg, x, H, m, 5);
    svg.append('path').datum(h).attr('fill', 'none').style('stroke', C(0)).attr('stroke-width', 2.2).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.yoy_pct)));
    svg.append('g').selectAll('circle').data(h.slice(-5)).join('circle').attr('cx', (r) => x(r.dt)).attr('cy', (r) => y(r.yoy_pct)).attr('r', 3.5).style('fill', C(0));
    const ends = [];
    cases.forEach((c) => {
      svg.append('path').datum(c.pts).attr('fill', 'none').style('stroke', C(c.c)).attr('stroke-width', c.w).attr('stroke-dasharray', c.dash_).attr('d', d3.line().x((p) => x(p.dt)).y((p) => y(p.v)));
      const e = c.pts[c.pts.length - 1]; ends.push({ y: y(e.v), t: c.n + ' ' + S1.pct(e.v) });
    });
    ends.sort((a, b) => a.y - b.y); for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 14) ends[i].y = ends[i - 1].y + 14;
    ends.forEach((e) => svg.append('text').attr('x', W - m.r + 6).attr('y', e.y).attr('dy', '0.35em').style('fill', 'var(--color-fg)').style('font-size', '11px').text(e.t));
    svg.append('text').attr('x', x(last.dt)).attr('y', y(last.yoy_pct) - 9).attr('text-anchor', 'end').style('fill', 'var(--color-fg)').style('font-size', '11px').style('font-weight', 600).text(S1.pct(last.yoy_pct) + ' · Jul 2026');
    const t = S1.tip(el);
    const pts = h.map((r) => ({ dt: r.dt, lines: [S1.line(r.fiscal_quarter + ' · rebuilt'), S1.line('YoY growth', S1.pct(r.yoy_pct))] }))
      .concat(f.map((r) => ({ dt: r.dt, lines: [S1.line(r.fiscal_quarter + ' · ' + r.kind), S1.line('Base case', S1.pct(r.yoy_pct)), S1.line('Growth holds', S1.pct(r.holds_yoy_pct)), S1.line('Downside', S1.pct(r.down_yoy_pct))] })));
    hover(svg, m, W, H, pts, x, t, (p) => p.lines);
    put(el, svg);
  });

  // ---- Growth drivers: product-line run-rate as stated by the company ----
  dash.draw('iv-seg', (el) => {
    if (!need(el, ['iv_segments', 'iv_history'])) return;
    const hist = S1.rows('iv_history').map((r) => ({ ...r, dt: S1.date(r.period_end) }));
    const hs = hist.slice().sort((a, b) => a.dt - b.dt);
    const rrAt = (dt) => { const i = hs.findIndex((r) => r.dt >= dt); if (i <= 0) return (i === 0 ? hs[0] : hs[hs.length - 1]).rr; const a = hs[i - 1], b = hs[i]; return a.rr + (b.rr - a.rr) * (dt - a.dt) / (b.dt - a.dt); };
    const LN = [['AI products', 4, 'AI'], ['Data warehousing (SQL)', 3, 'SQL'], ['Lakebase', 2, 'Lakebase']];
    const rows = S1.rows('iv_segments').map((r) => ({ ...r, dt: S1.date(r.period_end) }));
    const W = el.clientWidth || 480, H = 240, m = { t: 32, r: 130, b: 26, l: 48 };
    const x = d3.scaleUtc().domain(d3.extent(rows, (r) => r.dt)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(rows, (r) => r.value) * 1.15]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => S1.fmtM(v), 4, 'Run-rate by product line ($)'); xAxis(svg, x, H, m, 4, d3.utcFormat('%b %Y'));
    const t = S1.tip(el); const ends = [];
    LN.forEach(([seg, c, short]) => {
      const p = rows.filter((r) => r.segment === seg).sort((a, b) => a.dt - b.dt); if (!p.length) return;
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(c)).attr('stroke-width', 2).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.value)));
      svg.append('g').selectAll('path').data(p).join('path').attr('transform', (r) => `translate(${x(r.dt)},${y(r.value)})`)
        .attr('d', (r) => d3.symbol(r.source_type === 'press' ? d3.symbolSquare : d3.symbolCircle, r.source_type === 'press' ? 90 : 80)())
        .style('fill', (r) => r.is_floor ? 'var(--color-panel)' : C(c)).style('stroke', C(c)).attr('stroke-width', 2)
        .on('pointerenter pointermove', (ev, r) => t.show(ev, [S1.line(seg + ' · ' + S1.fmtD(r.dt)), S1.line((r.is_floor ? 'More than ' : 'About ') + S1.fmtM(r.value), r.stated_yoy_pct ? 'growth >' + Math.round(r.stated_yoy_pct) + '%' : ''), S1.line('Share of total run-rate', (r.is_floor ? '≥' : '~') + Math.round(100 * r.value / rrAt(r.dt)) + '%'), S1.line(r.source_type === 'press' ? 'Press report' : 'Company release', r.source_title ? r.source_title.slice(0, 60) : '')]))
        .on('pointerleave', () => t.hide());
      const e = p[p.length - 1]; ends.push({ y: y(e.value), t: short + ' ' + (e.is_floor ? '>' : '~') + S1.fmtM(e.value) + ' · ' + (e.is_floor ? '≥' : '~') + Math.round(100 * e.value / rrAt(e.dt)) + '% of total' });
    });
    ends.sort((a, b) => a.y - b.y); for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 14) ends[i].y = ends[i - 1].y + 14;
    ends.forEach((e) => svg.append('text').attr('x', W - m.r + 6).attr('y', e.y).attr('dy', '0.35em').style('fill', 'var(--color-fg)').style('font-size', '11px').text(e.t));
    put(el, svg);
  });

  // ---- Adoption and competition: share of downloads, one panel per source ----
  const SIGS = el => (el.getAttribute('data-signals') || 'pypi,npm,desktop,dbt').split(',');
  // data-measure="downloads" draws downloads per quarter instead of the share
  const fmtN = (v) => v >= 1e9 ? (v / 1e9).toFixed(1).replace(/\.0$/, '') + 'B' : v >= 1e6 ? (v / 1e6).toFixed(v >= 1e7 ? 0 : 1) + 'M' : v >= 1e3 ? Math.round(v / 1e3) + 'K' : String(Math.round(v));
  const adopt = (el) => {
    if (!need(el, ['iv_adoption'])) return;
    const abs = el.getAttribute('data-measure') === 'downloads', val = (r) => (abs ? r.downloads : r.value);
    const fy = abs ? (v) => fmtN(v).replace(/\.0M$/, 'M') : (v) => v + '%', fv = abs ? fmtN : (v) => Math.round(v) + '%', ft = abs ? (v) => fmtN(v) + ' downloads' : (v) => v.toFixed(1) + '%';
    const all = S1.rows('iv_adoption');
    const sigs = SIGS(el);
    const W = el.clientWidth || 640, cols = sigs.length === 1 ? 1 : (W < 620 ? 1 : 2), gap = 16, pw = (W - gap * (cols - 1)) / cols, H = 220, m = { t: 44, r: 40, b: 24, l: abs ? 42 : 36 };
    const wrap = document.createElement('div'); wrap.style.display = 'grid'; wrap.style.gridTemplateColumns = `repeat(${cols}, 1fr)`; wrap.style.gap = gap + 'px';
    const t = S1.tip(el);
    sigs.forEach((s) => {
      const d = all.filter((r) => r.signal === s).map((r) => ({ ...r, dt: S1.date(r.quarter_end) }));
      if (!d.length) return;
      const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.dt)).range([m.l, pw - m.r]);
      const y = d3.scaleLinear().domain([0, d3.max(d, val) * 1.08]).nice().range([H - m.b, m.t]);
      const svg = mk(pw, H, d[0].signal_name + (abs ? ': downloads per quarter' : ': share of downloads') + ', Databricks, Snowflake and BigQuery');
      svg.append('text').attr('x', 0).attr('y', 13).style('fill', 'var(--color-fg)').style('font-weight', 600).style('font-size', '12px').text(d[0].signal_name);
      yGrid(svg, y, m, pw, fy, 4, abs ? 'Downloads per quarter' : 'Share of downloads (%)'); xAxis(svg, x, H, m, 4);
      const ents = ['BQ', 'SNOW', 'DBX'], ends = [];
      ents.forEach((e) => {
        const p = d.filter((r) => r.entity === e).sort((a, b) => a.dt - b.dt); if (!p.length) return;
        svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(ENT[e][1])).attr('stroke-width', 2).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(val(r))));
        const l = p[p.length - 1]; ends.push({ x: x(l.dt), y: y(val(l)), v: val(l) });
      });
      ends.sort((a, b) => a.y - b.y); for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 12) ends[i].y = ends[i - 1].y + 12;
      ends.forEach((o) => svg.append('text').attr('x', o.x + 4).attr('y', o.y + 4).style('fill', 'var(--color-fg)').style('font-size', '11px').text(fv(o.v)));
      const qs = Array.from(new Set(d.map((r) => +r.dt))).sort((a, b) => a - b).map((v) => ({ dt: new Date(v) }));
      hover(svg, m, pw, H, qs, x, t, (q) => {
        const rs = d.filter((r) => +r.dt === +q.dt);
        return [S1.line(d[0].signal_name + ' · ' + (rs[0] ? rs[0].fiscal_quarter : '')), ...['DBX', 'SNOW', 'BQ'].map((e) => { const r = rs.find((z) => z.entity === e); return S1.line(ENT[e][0], r ? ft(val(r)) : 'n/a'); })];
      });
      const c = document.createElement('div'); c.appendChild(svg.node()); wrap.appendChild(c);
    });
    el.classList.remove('dash-skeleton');
    el.replaceChildren(wrap, el.querySelector(':scope > .tip') || document.createElement('span'));
  };
  dash.draw('iv-adopt', adopt);
  dash.draw('iv-adopt-abs', adopt);

  // ---- Adoption: Databricks share on Linux servers vs desktops ----
  dash.draw('iv-osplit', (el) => {
    if (!need(el, ['iv_osplit'])) return;
    const d = S1.rows('iv_osplit').filter((r) => r.entity === 'DBX').map((r) => ({ ...r, dt: S1.date(r.quarter_end) }));
    const W = el.clientWidth || 640, H = 260, m = { t: 14, r: 64, b: 26, l: 40 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.dt)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(d, (r) => r.share_pct) * 1.1]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v + '%', 4); xAxis(svg, x, H, m, 5);
    [['Linux', 0, null], ['Desktop', 0, '5 4']].forEach(([s, ci, dash_]) => {
      const p = d.filter((r) => r.system === s).sort((a, b) => a.dt - b.dt);
      const path = svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(ci)).attr('stroke-width', 2).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.share_pct)));
      if (dash_) path.attr('stroke-dasharray', dash_);
      const l = p[p.length - 1];
      svg.append('text').attr('x', x(l.dt) + 4).attr('y', y(l.share_pct) + 4).style('fill', 'var(--color-fg)').style('font-size', '11px').text((s === 'Linux' ? 'Servers ' : 'Desktops ') + l.share_pct.toFixed(1) + '%');
    });
    const qs = Array.from(new Set(d.map((r) => +r.dt))).sort((a, b) => a - b).map((v) => ({ dt: new Date(v) }));
    const t = S1.tip(el);
    hover(svg, m, W, H, qs, x, t, (q) => { const rs = d.filter((r) => +r.dt === +q.dt); const L = rs.find((r) => r.system === 'Linux'), D = rs.find((r) => r.system === 'Desktop');
      return [S1.line((L || D).fiscal_quarter), S1.line('Linux servers', L ? L.share_pct.toFixed(1) + '%' : 'n/a'), S1.line('Desktops', D ? D.share_pct.toFixed(1) + '%' : 'n/a')]; });
    put(el, svg);
  });

  // ---- Product mix: share of Databricks package downloads by product line ----
  const LINES = [['Platform tooling', 2], ['SQL and BI', 3], ['AI', 4]];
  dash.draw('iv-mix', (el) => {
    if (!need(el, ['iv_mix'])) return;
    const d = S1.rows('iv_mix').map((r) => ({ ...r, dt: S1.date(r.quarter_end) }));
    const W = el.clientWidth || 640, H = 260, m = { t: 14, r: 120, b: 26, l: 40 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.dt)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, 100]).range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v + '%', 4); xAxis(svg, x, H, m, 5);
    LINES.forEach(([ln, ci]) => {
      const p = d.filter((r) => r.line === ln).sort((a, b) => a.dt - b.dt);
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(ci)).attr('stroke-width', 2).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.share_pct)));
      const l = p[p.length - 1];
      svg.append('text').attr('x', x(l.dt) + 4).attr('y', y(l.share_pct) + 4).style('fill', 'var(--color-fg)').style('font-size', '11px').text(ln + ' ' + Math.round(l.share_pct) + '%');
    });
    const qs = Array.from(new Set(d.map((r) => +r.dt))).sort((a, b) => a - b).map((v) => ({ dt: new Date(v) }));
    const t = S1.tip(el);
    hover(svg, m, W, H, qs, x, t, (q) => { const rs = d.filter((r) => +r.dt === +q.dt);
      return [S1.line(rs[0].fiscal_quarter), ...LINES.map(([ln]) => { const r = rs.find((z) => z.line === ln); return S1.line(ln, r ? r.share_pct.toFixed(1) + '% of downloads' + (r.yoy_pct != null ? ', ' + signed(r.yoy_pct, 0) + '% YoY' : '') : 'n/a'); })]; });
    put(el, svg);
  });

  // ---- Competition: YoY revenue growth, Databricks rebuilt vs listed peers ----
  dash.draw('iv-comps', (el) => {
    if (!need(el, ['iv_comps'])) return;
    const d = S1.rows('iv_comps').map((r) => ({ ...r, dt: S1.date(r.period_end) }));
    const W = el.clientWidth || 640, H = 300, m = { t: 32, r: 92, b: 26, l: 40 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.dt)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(d, (r) => r.yoy_pct) * 1.05]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v + '%', 5, 'Revenue growth, year over year (%)'); xAxis(svg, x, H, m, 5);
    const ends = [];
    ['ESTC', 'DDOG', 'MDB', 'SNOW', 'DBX'].forEach((e) => {
      const p = d.filter((r) => r.entity === e).sort((a, b) => a.dt - b.dt); if (!p.length) return;
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(ENT[e][1])).attr('stroke-width', e === 'DBX' ? 2.5 : 2).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.yoy_pct)));
      const l = p[p.length - 1]; ends.push({ e, x: x(l.dt), y: y(l.yoy_pct), v: l.yoy_pct });
    });
    ends.sort((a, b) => a.y - b.y); for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
    ends.forEach((o) => svg.append('text').attr('x', W - m.r + 6).attr('y', o.y + 4).style('fill', 'var(--color-fg)').style('font-size', '11px').text(ENT[o.e][0] + ' ' + Math.round(o.v) + '%'));
    const t = S1.tip(el);
    svg.append('g').selectAll('circle').data(d).join('circle').attr('cx', (r) => x(r.dt)).attr('cy', (r) => y(r.yoy_pct)).attr('r', 8).style('fill', 'transparent')
      .on('pointerenter pointermove', (ev, r) => t.show(ev, [S1.line(ENT[r.entity][0] + ' · quarter to ' + S1.fmtD(r.dt)), S1.line('YoY growth', S1.pct(r.yoy_pct)), S1.line('Run-rate', S1.fmtB2(r.run_rate))]))
      .on('pointerleave', () => t.hide());
    put(el, svg);
  });

  // ---- Competition: YoY growth at the first quarter each company crossed $1B ... $7B ----
  dash.draw('iv-scale', (el) => {
    if (!need(el, ['iv_scale'])) return;
    const d = S1.rows('iv_scale');
    const th = ['$1B', '$2B', '$3B', '$4B', '$5B', '$6B', '$7B'];
    const W = el.clientWidth || 640, H = 316, m = { t: 32, r: 16, b: 44, l: 40 };
    const x = d3.scalePoint().domain(th).range([m.l + 24, W - m.r - 24]);
    const y = d3.scaleLinear().domain([0, 110]).range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v + '%', 5, 'Revenue growth, year over year (%)');
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickSizeOuter(0)).call(S1.axisStyle);
    svg.append('text').attr('class', 'xtitle').attr('x', W - m.r).attr('y', H - 6).attr('text-anchor', 'end').style('fill', 'var(--cds-text-secondary)').style('font-size', '11px').style('font-weight', 600).text('Run-rate when each company first passed the level');
    const off = { DBX: 0, SNOW: -9, MDB: -4, DDOG: 4, ESTC: 9 };
    const t = S1.tip(el);
    const pts = d.filter((r) => ENT[r.entity]).sort((a, b) => (a.entity === 'DBX') - (b.entity === 'DBX'));
    svg.append('g').selectAll('circle').data(pts).join('circle')
      .attr('cx', (r) => x(r.threshold) + off[r.entity]).attr('cy', (r) => y(r.yoy_pct)).attr('r', (r) => r.entity === 'DBX' ? 7 : 5)
      .style('fill', (r) => C(ENT[r.entity][1])).style('stroke', 'var(--color-bg)').attr('stroke-width', 2);
    pts.filter((r) => r.entity === 'DBX').forEach((r) => svg.append('text').attr('x', x(r.threshold) + 10).attr('y', y(r.yoy_pct) + 4).style('fill', 'var(--color-fg)').style('font-size', '11px').text(Math.round(r.yoy_pct) + '%'));
    svg.append('g').selectAll('circle').data(pts).join('circle').attr('cx', (r) => x(r.threshold) + off[r.entity]).attr('cy', (r) => y(r.yoy_pct)).attr('r', 10).style('fill', 'transparent')
      .on('pointerenter pointermove', (ev, r) => t.show(ev, [S1.line(ENT[r.entity][0] + ' first passed ' + r.threshold), S1.line('YoY growth', S1.pct(r.yoy_pct)), S1.line('Quarter to', S1.fmtD(S1.date(r.quarter))), S1.line('Run-rate', S1.fmtB2(r.run_rate))]))
      .on('pointerleave', () => t.hide());
    put(el, svg);
  });

  // ---- Competition: run-rate over time, Databricks rebuilt vs Snowflake and Teradata ----
  dash.draw('iv-peer-rr', (el) => {
    if (!need(el, ['iv_peer_rr'])) return;
    const d = S1.rows('iv_peer_rr').filter((r) => r.period_end >= '2019-01-01').map((r) => ({ ...r, dt: S1.date(r.period_end) }));
    const W = el.clientWidth || 640, H = 300, m = { t: 32, r: 118, b: 26, l: 48 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.dt)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(d, (r) => r.rr_p90 || r.run_rate) * 1.05]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => '$' + (v / 1000) + 'B', 5, 'Annualised revenue ($B)'); xAxis(svg, x, H, m, W < 480 ? 4 : 6);
    // Databricks on the peers' basis (quarterly revenue x 4) is the like-for-like line; its run-rate (latest month x 12) is dashed
    const db = d.filter((r) => r.entity === 'DBX').sort((a, b) => a.dt - b.dt), dq = db.filter((r) => r.rev_q4 != null);
    svg.append('path').datum(dq).style('fill', C(0)).style('opacity', 0.15).attr('d', d3.area().x((r) => x(r.dt)).y0((r) => y(r.rev_q4_p10)).y1((r) => y(r.rev_q4_p90)));
    svg.append('path').datum(db).attr('fill', 'none').style('stroke', C(0)).attr('stroke-width', 1.5).attr('stroke-dasharray', '4 3').attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.run_rate)));
    const ends = [];
    const lr = db[db.length - 1]; ends.push({ x: x(lr.dt), y: y(lr.run_rate), t: 'Run-rate ' + S1.fmtB2(lr.run_rate) });
    // the Methods peer group (tab 1d); Cloudera stops in 2021 (taken private), Confluent in 2025 (acquired)
    const last = d3.max(d, (r) => r.dt);
    [['CLDR', 'run_rate'], ['CFLT', 'run_rate'], ['ESTC', 'run_rate'], ['MDB', 'run_rate'], ['TDC', 'run_rate'], ['SNOW', 'run_rate'], ['DBX', 'rev_q4']].forEach(([e, f]) => {
      const p = d.filter((r) => r.entity === e && r[f] != null).sort((a, b) => a.dt - b.dt); if (!p.length) return;
      const main = e === 'DBX' || e === 'SNOW';
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(ENT[e][1])).attr('stroke-width', e === 'DBX' ? 2.5 : main ? 2 : 1.5).style('opacity', main ? 1 : 0.85).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r[f])));
      const l = p[p.length - 1];
      if (last - l.dt < 200 * 864e5) ends.push({ x: x(l.dt), y: y(l[f]), t: ENT[e][0] + ' ' + S1.fmtB2(l[f]) });
    });
    ends.sort((a, b) => a.y - b.y); for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
    ends.forEach((o) => svg.append('text').attr('x', o.x + 4).attr('y', o.y + 4).style('fill', 'var(--color-fg)').style('font-size', '11px').text(o.t));
    // the first quarter Databricks passed Snowflake on the same basis
    const sn = new Map(d.filter((r) => r.entity === 'SNOW').map((r) => [r.period_end, r.run_rate]));
    const cross = dq.find((r) => sn.has(r.period_end) && r.rev_q4 > sn.get(r.period_end));
    if (cross) {
      const cx = x(cross.dt), cy = y(cross.rev_q4);
      svg.append('circle').attr('cx', cx).attr('cy', cy).attr('r', 5).style('fill', C(0)).style('stroke', 'var(--color-bg)').attr('stroke-width', 2);
      svg.append('line').attr('x1', cx).attr('x2', cx - 30).attr('y1', cy).attr('y2', cy - 34).style('stroke', 'var(--cds-text-secondary)');
      svg.append('text').attr('x', cx - 34).attr('y', cy - 46).attr('text-anchor', 'end').style('fill', 'var(--color-fg)').style('font-size', '11px').style('font-weight', 600).text('Passed Snowflake');
      svg.append('text').attr('x', cx - 34).attr('y', cy - 33).attr('text-anchor', 'end').style('fill', 'var(--cds-text-secondary)').style('font-size', '11px').text('quarter to ' + d3.utcFormat('%b %Y')(cross.dt) + ': ' + S1.fmtB2(cross.rev_q4) + ' vs ' + S1.fmtB2(sn.get(cross.period_end)));
    }
    const t = S1.tip(el);
    svg.append('g').selectAll('circle').data(d).join('circle').attr('cx', (r) => x(r.dt)).attr('cy', (r) => y(r.entity === 'DBX' && r.rev_q4 != null ? r.rev_q4 : r.run_rate)).attr('r', 7).style('fill', 'transparent')
      .on('pointerenter pointermove', (ev, r) => t.show(ev, [S1.line(ENT[r.entity][0] + ' · quarter to ' + S1.fmtD(r.dt)),
        ...(r.entity === 'DBX' ? [...(r.rev_q4 != null ? [S1.line('Quarterly revenue × 4', S1.fmtB2(r.rev_q4) + ' (' + S1.fmtB2(r.rev_q4_p10) + '–' + S1.fmtB2(r.rev_q4_p90) + ')')] : []), S1.line('Run-rate (month × 12)', S1.fmtB2(r.run_rate))]
          : [S1.line('Quarterly revenue × 4', S1.fmtB2(r.run_rate))])]))
      .on('pointerleave', () => t.hide());
    put(el, svg);
  });

  // ---- Go-to-market: net revenue retention as each company states it (filled = exact/approx, open = floor/ceiling) ----
  dash.draw('iv-nrr', (el) => {
    if (!need(el, ['iv_nrr'])) return;
    const d = S1.rows('iv_nrr').filter((r) => r.period_end >= '2020-01-01').map((r) => ({ ...r, dt: S1.date(r.period_end) }));
    const W = el.clientWidth || 640, H = 300, m = { t: 32, r: 136, b: 26, l: 44 };
    const x = d3.scaleUtc().domain([S1.date('2020-01-01'), S1.date('2026-12-31')]).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([100, d3.max(d, (r) => r.nrr_pct) + 5]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v + '%', 5, 'Net revenue retention (%)'); xAxis(svg, x, H, m, 6);
    const solid = (r) => r.nrr_bound === 'exact' || r.nrr_bound === 'approx';
    const sym = { floor: 'above ', ceiling: 'below ', approx: '~', exact: '' };
    const ends = []; const t = S1.tip(el);
    ['ESTC', 'DDOG', 'MDB', 'SNOW', 'DBX'].forEach((e) => {
      const p = d.filter((r) => r.entity === e).sort((a, b) => a.dt - b.dt); if (!p.length) return;
      const c = C(ENT[e][1]);
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', c).attr('stroke-width', e === 'DBX' ? 2.5 : 1.8).attr('stroke-dasharray', e === 'DBX' ? '5 3' : null).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.nrr_pct)));
      svg.append('g').selectAll('circle').data(p).join('circle').attr('cx', (r) => x(r.dt)).attr('cy', (r) => y(r.nrr_pct)).attr('r', e === 'DBX' ? 4.5 : 3.5)
        .style('fill', (r) => solid(r) ? c : 'var(--color-bg)').style('stroke', c).attr('stroke-width', 1.8)
        .on('pointerenter pointermove', (ev, r) => t.show(ev, [S1.line(ENT[e][0] + ' · ' + r.label), S1.line('Net revenue retention', sym[r.nrr_bound] + Math.round(r.nrr_pct) + '%')])).on('pointerleave', () => t.hide());
      const l = p[p.length - 1]; ends.push({ e, x: x(l.dt), y: y(l.nrr_pct), txt: ENT[e][0] + ' ' + sym[l.nrr_bound] + Math.round(l.nrr_pct) + '%' });
    });
    ends.sort((a, b) => a.y - b.y); for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
    ends.forEach((o) => svg.append('text').attr('x', W - m.r + 6).attr('y', o.y + 4).style('fill', 'var(--color-fg)').style('font-size', '11px').text(o.txt));
    put(el, svg);
  });

  // ---- Adoption: share of listed companies naming a relationship in SEC filings ----
  dash.draw('iv-secrel', (el) => {
    if (!need(el, ['iv_secrel'])) return;
    const d = S1.rows('iv_secrel').filter((r) => r.quarter_end >= '2020-01-31').map((r) => ({ ...r, dt: S1.date(r.quarter_end) }));
    const W = el.clientWidth || 640, H = 280, m = { t: 32, r: 100, b: 26, l: 40 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.dt)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(d, (r) => r.share_pct) * 1.08]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v + '%', 5, 'Share of all relationships named (%)'); xAxis(svg, x, H, m, 6);
    const ends = [];
    ['ESTC', 'MDB', 'SNOW', 'DBX'].forEach((e) => {
      const p = d.filter((r) => r.entity === e).sort((a, b) => a.dt - b.dt); if (!p.length) return;
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(ENT[e][1])).attr('stroke-width', e === 'DBX' ? 2.5 : 1.8).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.share_pct)));
      const l = p[p.length - 1]; ends.push({ e, x: x(l.dt), y: y(l.share_pct), v: l.share_pct });
    });
    ends.sort((a, b) => a.y - b.y); for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
    ends.forEach((o) => svg.append('text').attr('x', o.x + 4).attr('y', o.y + 4).style('fill', 'var(--color-fg)').style('font-size', '11px').text(ENT[o.e][0] + ' ' + Math.round(o.v) + '%'));
    const qs = Array.from(new Set(d.map((r) => +r.dt))).sort((a, b) => a - b).map((v) => ({ dt: new Date(v) }));
    const t = S1.tip(el);
    hover(svg, m, W, H, qs, x, t, (q) => { const rs = d.filter((r) => +r.dt === +q.dt);
      return [S1.line(rs[0].fiscal_quarter), ...['DBX', 'SNOW', 'MDB', 'ESTC'].map((e) => { const r = rs.find((z) => z.entity === e); return S1.line(ENT[e][0], r ? Math.round(r.share_pct) + '% (' + r.companies + ' companies)' : 'n/a'); })]; });
    put(el, svg);
  });

  // ---- Go-to-market: open roles by function (one snapshot) ----
  dash.draw('iv-gtm', (el) => {
    if (!need(el, ['iv_gtm'])) return;
    const d = S1.rows('iv_gtm').filter((r) => r.open_roles > 1);
    const W = el.clientWidth || 640, bh = 26, m = { t: 6, r: 120, b: 6, l: 220 }, H = m.t + m.b + d.length * (bh + 10);
    const x = d3.scaleLinear().domain([0, d3.max(d, (r) => r.open_roles)]).range([m.l, W - m.r]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    const t = S1.tip(el);
    d.forEach((r, i) => {
      const yy = m.t + i * (bh + 10);
      svg.append('text').attr('x', m.l - 8).attr('y', yy + bh / 2 + 4).attr('text-anchor', 'end').style('fill', 'var(--color-fg)').style('font-size', '12px').text(r.function);
      const w = x(r.open_roles) - m.l;
      svg.append('path').style('fill', C(0)).attr('d', `M${m.l},${yy}H${m.l + w - 4}Q${m.l + w},${yy} ${m.l + w},${yy + 4}V${yy + bh - 4}Q${m.l + w},${yy + bh} ${m.l + w - 4},${yy + bh}H${m.l}Z`);
      svg.append('text').attr('x', m.l + w + 6).attr('y', yy + bh / 2 + 4).style('fill', 'var(--color-fg)').style('font-size', '12px').text(r.open_roles + ' roles · ' + Math.round(r.share_pct) + '%');
      svg.append('rect').attr('x', 0).attr('y', yy).attr('width', W).attr('height', bh).style('fill', 'transparent')
        .on('pointerenter pointermove', (ev) => t.show(ev, [S1.line(r.function), S1.line('Open roles', String(r.open_roles)), S1.line('Share', r.share_pct.toFixed(1) + '%')])).on('pointerleave', () => t.hide());
    });
    put(el, svg);
  });

  // ---- Forecast fan: history, the base case range, growth holds and the downside ----
  dash.draw('iv-fan', (el) => {
    if (!need(el, ['iv_fan', 'iv_disclosures'])) return;
    const d = S1.rows('iv_fan').map((r) => ({ ...r, dt: S1.date(r.period_end) }));
    const ds = S1.rows('iv_disclosures').map((r) => ({ ...r, dt: S1.date(r.period_end) })).filter((r) => r.dt >= d[0].dt);
    const h = d.filter((r) => r.kind === 'history'), jo = h[h.length - 1];
    const f = [{ ...jo, rr_p25: jo.rr, rr_p75: jo.rr, rr_p10: jo.rr, rr_p90: jo.rr, holds_rr: jo.rr, down_rr: jo.rr }].concat(d.filter((r) => r.kind !== 'history'));
    const W = el.clientWidth || 640, H = 340, m = { t: 32, r: 130, b: 26, l: 52 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.dt)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(f, (r) => Math.max(r.rr_p90, r.holds_rr)) * 1.05]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => '$' + (v / 1000) + 'B', 5, 'Run-rate ($B)'); xAxis(svg, x, H, m, 5);
    svg.append('path').datum(h).style('fill', C(0)).style('opacity', 0.16).attr('d', d3.area().x((r) => x(r.dt)).y0((r) => y(r.rr_p10)).y1((r) => y(r.rr_p90)));
    svg.append('path').datum(f).style('fill', C(0)).style('opacity', 0.12).attr('d', d3.area().x((r) => x(r.dt)).y0((r) => y(r.rr_p10)).y1((r) => y(r.rr_p90)));
    svg.append('path').datum(f).style('fill', C(0)).style('opacity', 0.18).attr('d', d3.area().x((r) => x(r.dt)).y0((r) => y(r.rr_p25)).y1((r) => y(r.rr_p75)));
    svg.append('path').datum(h).attr('fill', 'none').style('stroke', C(0)).attr('stroke-width', 2).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.rr)));
    svg.append('path').datum(f).attr('fill', 'none').style('stroke', C(0)).attr('stroke-width', 2).attr('stroke-dasharray', '6 4').attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.rr)));
    svg.append('path').datum(f).attr('fill', 'none').style('stroke', C(1)).attr('stroke-width', 2).attr('stroke-dasharray', '2 3').attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.holds_rr)));
    svg.append('path').datum(f).attr('fill', 'none').style('stroke', C(5)).attr('stroke-width', 2).attr('stroke-dasharray', '8 3 2 3').attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.down_rr)));
    svg.append('g').selectAll('circle').data(ds).join('circle').attr('cx', (r) => x(r.dt)).attr('cy', (r) => y(r.value)).attr('r', 5)
      .style('fill', 'var(--color-panel)').style('stroke', 'var(--color-fg)').attr('stroke-width', 2);
    const l = f[f.length - 1];
    const ends = [{ t: 'Growth holds ' + S1.fmtM(l.holds_rr), y: y(l.holds_rr) }, { t: 'Base ' + S1.fmtM(l.rr), y: y(l.rr) }, { t: 'Downside ' + S1.fmtM(l.down_rr), y: y(l.down_rr) }].sort((a, b) => a.y - b.y);
    for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
    ends.forEach((o) => svg.append('text').attr('x', x(l.dt) + 6).attr('y', o.y + 4).style('fill', 'var(--color-fg)').style('font-size', '11px').text(o.t));
    const t = S1.tip(el);
    hover(svg, m, W, H, d, x, t, (r) => {
      const out = [S1.line(r.fiscal_quarter + ' · ' + S1.fmtD(r.dt) + (r.kind === 'history' ? ' (rebuilt)' : ' (' + r.kind + ')'))];
      out.push(S1.line(r.kind === 'history' ? 'Run-rate' : 'Base (C2)', S1.fmtB2(r.rr) + ', ' + S1.pct(r.yoy_pct) + ' YoY'));
      out.push(S1.line('Range', S1.fmtB2(r.rr_p10) + '–' + S1.fmtB2(r.rr_p90)));
      if (r.kind !== 'history') { out.push(S1.line('Growth holds', S1.fmtB2(r.holds_rr) + ', ' + S1.pct(r.holds_yoy_pct))); out.push(S1.line('Downside', S1.fmtB2(r.down_rr) + ', ' + S1.pct(r.down_yoy_pct))); }
      const q = ds.find((z) => z.period_end === r.period_end); if (q) out.push(S1.line('Company said', '>' + S1.fmtM(q.value)));
      return out;
    });
    put(el, svg);
  });

  // ---- tables ----
  const tbody = (name, src, build) => dash.draw(name, (el) => {
    const rs = S1.rows(src); if (!rs) { el.replaceChildren(); return; }
    el.replaceChildren(...build(rs).map(([key, cells]) => { const tr = document.createElement('tr'); tr.setAttribute('data-key', key); cells.forEach((c) => S1.cell(tr, c[0], c[1])); return tr; }));
  });
  const pill = (txt) => { const s = document.createElement('span'); const t = String(txt || ''); s.className = 'pill ' + (/^Bull/.test(t) ? 'good' : /^Bear/.test(t) ? 'bad' : ''); s.textContent = t; return s; };
  // status: colour + icon + word, from the monitor's lean
  const status = (lean, note) => { const t = String(lean || ''); const s = document.createElement('span');
    const [cls, ic, w] = /^Bull/.test(t) ? ['good', '✓', 'Supports the call'] : /^Bear/.test(t) ? ['bad', '✕', 'Against the call'] : /^Pending/.test(t) ? ['pend', '◷', 'Pending'] : ['pend', '·', t];
    s.className = 'pill ' + cls; const i = document.createElement('span'); i.className = 'ic'; i.setAttribute('aria-hidden', 'true'); i.textContent = ic; s.append(i, document.createTextNode(w + (note ? ', ' + note : ''))); return s; };
  const SIGN_NAME = { disclosure: "Databricks' October release (quarter to Oct 31 2026)", net_new: 'Run-rate added in the quarter', nrr: 'Net revenue retention, next disclosure', snowflake: "Snowflake's growth (it reports first for the same quarter)", sec_relationships: 'Companies naming Databricks in SEC filings (share of all relationships named)' };
  const SIGN = ['disclosure', 'net_new', 'nrr', 'snowflake', 'sec_relationships'];
  tbody('iv-sign-t', 'iv_monitors', (rs) => SIGN.map((id, i) => [id, rs.find((r) => r.id === id)]).filter(([, r]) => r)
    .map(([id, r]) => [id, [[String(SIGN.indexOf(id) + 1), 'r'], [SIGN_NAME[id]], [r.reading], [status(r.lean)], [r.bull_if.replace(/\s*\(scorecard\)/, '')], [r.bear_if], [r.next_reading, 'muted']]]));
  tbody('iv-warn-t', 'iv_monitors', (rs) => rs.filter((r) => r.id === 'early_warning').map((r) => [r.id, [['Download early-warning rules (desktop installs, dbt, SEC, GitHub, Hacker News)'], [r.reading], [status(r.lean, 'with a data caveat')], [r.bear_if]]]));
  // the three cases, from the headline rows; "what has to happen" from the scenario descriptions
  dash.draw('iv-cases-t', (el) => {
    const hd = S1.rows('iv_headline'), sc = S1.rows('iv_scen'); if (!hd || !sc) { el.replaceChildren(); return; }
    const H = (id) => hd.find((r) => r.id === id) || {};
    const D = (s) => (sc.find((r) => r.fiscal_quarter === 'Q3 FY27' && r.scenario === s) || {}).description || '';
    const rr = (r) => S1.fmtB2(r.rr) + ' (' + S1.pct(r.yoy_pct) + ')';
    const rows = [['Downside', 'Downside: lead fades like peers', 'Lead fades like peers'], ['Base', 'Base case', 'Base'], ['Growth holds', 'Growth holds', 'Growth holds']].map(([k, label, s]) => {
      const o = H('Q3 FY27-' + k), j = H('Q4 FY27-' + k);
      return [k, [[label], [rr(o), 'r'], [rr(j), 'r'], [S1.fmtB2(o.net_new) + ', ' + S1.fmtB2(j.net_new), 'r'], [D(s), 'muted']]];
    });
    const o = H('Q3 FY27-Base'), j = H('Q4 FY27-Base');
    rows.push(['range', [['Base case, 80% range'], [S1.fmtB2(o.rr_p10) + '–' + S1.fmtB2(o.rr_p90), 'r muted'], [S1.fmtB2(j.rr_p10) + '–' + S1.fmtB2(j.rr_p90), 'r muted'], ['', 'r'], ['10th–90th percentile of the base case: a range, not a separate case. The low end means about ' + S1.fmtB2((j.rr_p10 - H('Q2 FY27').rr) / 2) + ' added in each of the next two quarters, against ' + S1.fmtB2(H('avg4').net_new) + ' a quarter recently: a sharp cut in customer spending.', 'muted']]]);
    el.replaceChildren(...rows.map(([key, cells]) => { const tr = document.createElement('tr'); tr.setAttribute('data-key', key); cells.forEach((c) => S1.cell(tr, c[0], c[1])); return tr; }));
  });
  // October release: three bands from the fixed thresholds
  dash.draw('iv-oct', (el) => {
    const mo = S1.rows('iv_monitors'), sc = S1.rows('iv_scorecard'); if (!mo || !sc) { el.replaceChildren(); return; }
    const d = mo.find((r) => r.id === 'disclosure');
    if (!d) { el.replaceChildren(); return; }
    const band = (lean, title, body, note) => { const b = document.createElement('div'); b.className = 'band';
      const l = document.createElement('div'); l.append(status(lean)); const tt = document.createElement('b'); tt.textContent = title; l.append(tt);
      const r = document.createElement('div'); const p = document.createElement('div'); p.textContent = body; r.append(p);
      if (note) { const n = document.createElement('div'); n.className = 'muted'; n.textContent = note; r.append(n); }
      b.append(l, r); return b; };
    const q = (t) => String(t).replace(/\s*\(scorecard\)/, '').replace(/Headline >(\$[\d.]+B)/, 'Headline \u201csurpasses $1\u201d').replace(/growth >(\d+%)/, 'growth \u201c>$1\u201d');
    const bd = ['Q3 FY27-Base', 'Q3 FY27-Downside'].map((id) => sc.find((r) => r.id === id)).filter(Boolean);
    const lo10 = sc.find((r) => r.id === 'Q3 FY27-Bear');
    const lo = d3.min(bd, (r) => r.conservative_headline_usd_m), hi = d3.max(bd, (r) => r.likely_headline_usd_m), gf = d3.min(bd, (r) => r.likely_growth_floor_pct);
    const mid = 'Headline \u201csurpasses $' + (lo / 1000).toFixed(1) + 'B\u201d to \u201csurpasses $' + (hi / 1000).toFixed(1) + 'B\u201d, growth \u201c>' + gf + '%\u201d';
    el.replaceChildren(
      band('Bull', 'Better than the call', q(d.bull_if), 'Growth is holding at July’s pace or faster; the base case is too low.'),
      band('Bull', 'In line with the call', mid, 'Base case (' + S1.fmtB2(bd[0] && bd[0].rr) + ') and downside case (' + S1.fmtB2(bd[1] && bd[1].rr) + ') round to the same headline.'),
      band('Bear', 'Worse than the call', q(d.bear_if), 'Far below the downside case (' + S1.fmtB2(bd[1] && bd[1].rr) + '): the true figure would sit below the base case’s 80% range (low end ' + S1.fmtB2(lo10 && lo10.rr) + '), which breaks the call. Anything between this band and the one above means we refit and lower the forecast.'));
  });
  tbody('iv-sigmap-t', 'iv_sigmap', (rs) => rs.slice().sort((a, b) => a.order - b.order).map((r) => { const b = document.createElement(r.tier === 1 ? 'b' : 'span'); b.textContent = r.result; return [r.id, [[r.driver], [r.signal], [b], [r.caveat, 'muted']]]; }));
  tbody('iv-paid-t', 'iv_paid', (rs) => rs.map((r) => [r.id, [[String(r.priority), 'r'], [r.dataset], [r.question, 'muted'], [r.why]]]));
  // growth equation: total growth = (retention - 100) + new customers, at the latest retention statement
  dash.draw('iv-eq', (el) => {
    const h = S1.rows('iv_history'), n = S1.rows('iv_nrr'); if (!h || !n) { el.replaceChildren(); return; }
    const nr = n.filter((r) => r.entity === 'DBX').sort((a, b) => a.period_end.localeCompare(b.period_end)).pop();
    const q = nr && h.find((r) => r.period_end === nr.period_end); if (!q) { el.replaceChildren(); return; }
    const g = Math.round(q.yoy_pct), ex = Math.round(nr.nrr_pct - 100), fl = nr.nrr_bound === 'floor';
    const lab = S1.fmtD(S1.date(nr.period_end));
    const box = (v, t, hl) => { const d = document.createElement('div'); d.className = 'box' + (hl ? ' hl' : ''); const b = document.createElement('b'); b.textContent = v; const s = document.createElement('span'); s.textContent = t; d.append(b, s); return d; };
    const op = (t) => { const d = document.createElement('div'); d.className = 'op'; d.textContent = t; return d; };
    el.replaceChildren(box(g + ' pts', 'Growth, year to ' + lab), op('='), box((fl ? '≥ ' : '') + ex + ' pts', 'Existing customers (retention ' + (fl ? 'above ' : '') + Math.round(nr.nrr_pct) + '%)', true), op('+'), box((fl ? '≤ ' : '') + (g - ex) + ' pts', 'New customers'));
  });
  const SCN = ['Range: 10th percentile', 'Lead fades like peers', 'Base', 'Growth holds', 'Range: 90th percentile'];
  tbody('iv-scen-t', 'iv_scen', (rs) => rs.filter((r) => r.fiscal_quarter !== 'Q2 FY28').slice().sort((a, b) => a.fiscal_quarter.localeCompare(b.fiscal_quarter) || SCN.indexOf(a.scenario) - SCN.indexOf(b.scenario))
    .map((r) => [r.id, [[r.fiscal_quarter], [r.scenario], [S1.fmtB2(r.rr), 'r'], [S1.pct(r.yoy_pct), 'r'], [S1.fmtB2(r.net_new), 'r'], [r.description, 'muted']]]));
  tbody('iv-score-t', 'iv_scorecard', (rs) => rs.map((r) => [r.id, [[r.fiscal_quarter], [r.scenario], [S1.fmtB2(r.rr), 'r'], [r.wording]]]));
  tbody('iv-mon-t', 'iv_monitors', (rs) => rs.map((r) => [r.id, [[r.monitor], [r.reading], [pill(r.lean)], [r.bull_if], [r.bear_if], [r.next_reading, 'muted']]]));
  tbody('iv-deb-t', 'iv_debates', (rs) => rs.map((r) => [r.id, [[r.debate], [r.bull], [r.bear], [r.our_view]]]));
  const fmtP = (v) => v == null ? '—' : (v < 0.001 ? '< 0.001' : v.toFixed(v < 0.01 ? 4 : 2));
  const MOD = { C2: 'C2: median of six (base)', B1: 'B1: growth holds', B2: 'B2: hold run-rate added', B3: 'B3: hold quarterly growth', NN: 'NN: hold yearly run-rate added', M1: 'M1: lead fades like peers', FADE: 'FADE: growth fades at peers\' pace' };
  const MODD = { C2: 'Each quarter, the middle value of the six forecasts below', B1: 'Year-over-year growth stays at its latest rate', B2: 'Run-rate added each quarter stays at the latest quarter\'s amount', B3: 'Quarter-on-quarter growth stays at its latest rate', NN: 'Run-rate added over the next year equals the amount added over the last year', M1: 'Growth = peers\' growth + Databricks\' lead, and the lead shrinks at the pace peers\' leads did', FADE: 'Growth slows at the average pace seen across 36 listed software companies' };
  tbody('iv-contest-t', 'iv_contest', (rs) => rs.map((r) => r.id === 'p_vs_B1'
    ? [r.id, [['C2 vs B1, p-value'], ['How likely a gap this large is by luck alone (below 0.05 = convincing)', 'muted'], [fmtP(r.rc_mae_h1), 'r'], [fmtP(r.rc_mae_h2), 'r'], [fmtP(r.dbx_mae_h1), 'r'], [fmtP(r.dbx_mae_h2), 'r']]]
    : [r.id, [[MOD[r.id] || r.model], [MODD[r.id] || '', 'muted'], [r.rc_mae_h1.toFixed(2), 'r'], [r.rc_mae_h2.toFixed(2), 'r'], [r.dbx_mae_h1.toFixed(2), 'r'], [r.dbx_mae_h2.toFixed(2), 'r']]]));
  tbody('iv-sig-t', 'iv_signals', (rs) => rs.map((r) => [r.id, [[String(r.rank), 'r'], [r.signal], [r.tier_label], [r.comps_panel_best_ratio == null ? '—' : r.comps_panel_best_ratio.toFixed(2), 'r'], [r.dbx_1q_share_improved_pct == null ? '—' : Math.round(r.dbx_1q_share_improved_pct) + '%', 'r']]]));
  tbody('iv-seg-t', 'iv_segments', (rs) => rs.slice().sort((a, b) => a.segment.localeCompare(b.segment) || a.period_end.localeCompare(b.period_end))
    .map((r) => [r.id, [[r.segment], [r.period_end, 'nw'], [(r.is_floor ? '>' : '~') + S1.fmtM(r.value), 'r'], [r.stated_yoy_pct ? '>' + Math.round(r.stated_yoy_pct) + '%' : '—', 'r'], [S1.link(r.source_url)]]]));
  tbody('iv-split-t', 'iv_split', (rs) => rs.map((r) => [r.id, [[r.fiscal_quarter], [S1.pct(r.base_yoy_pct), 'r'], [r.new_customer_points + ' pts', 'r'], [S1.pct(r.implied_nrr_pct), 'r']]]));
  tbody('iv-roles-t', 'iv_roles', (rs) => rs.slice().sort((a, b) => b.open_roles - a.open_roles).map((r) => [r.id, [[r.function], [r.region], [String(r.open_roles), 'r']]]));
  tbody('iv-disc-t', 'iv_disclosures', (rs) => rs.map((r) => [r.id, [[r.announce_date], [r.period_end, 'nw'], [(r.is_floor ? '>' : '') + S1.fmtM(r.value), 'r'], [r.stated_yoy_pct ? '>' + Math.round(r.stated_yoy_pct) + '%' : '—', 'r'], [r.quote], [S1.link(r.source_url)]]]));
})();
