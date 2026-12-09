// Tab 2: rebuilding the ARR ground truth.
(function () {
  const C = (i) => dash.colors[i];
  const mk = (W, H) => d3.create('svg').attr('viewBox', [0, 0, W, H]).attr('height', H);
  const yGrid = (svg, y, m, W, fmt, ticks) => svg.append('g').attr('class', 'grid').attr('transform', `translate(${m.l},0)`)
    .call((ticks && Array.isArray(ticks) ? d3.axisLeft(y).tickValues(ticks) : d3.axisLeft(y).ticks(ticks || 6)).tickSize(-(W - m.l - m.r)).tickFormat(fmt))
    .call((g) => g.select('.domain').remove()).call(S1.axisStyle);
  const xAxis = (svg, x, H, m, W, f) => svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(W < 500 ? 4 : 8).tickFormat(f || d3.utcFormat('%Y'))).call(S1.axisStyle);
  const done = (el, svg) => el.replaceChildren(svg.node(), el.querySelector(':scope > .tip') || document.createElement('span'));
  const fmtIn = (r) => r.kind.startsWith('yoy') || r.kind === 'fy_growth_floor' ? (r.kind.includes('floor') ? '>' : '~') + Math.round(r.value) + '%' : (r.kind.includes('floor') ? '>' : '~') + S1.fmtB2(+r.value);
  const KIND = { floor: 'floor', approx: 'approx.', yoy_floor: 'YoY floor', yoy_approx: 'YoY approx.', fy_revenue: 'FY revenue', fy_revenue_floor: 'FY revenue floor', fy_growth_floor: 'FY growth floor' };

  // 2b path
  dash.draw('rb-path', (el) => {
    const m0 = dash.data('rebuild_m'), inp = dash.data('rebuild_inputs');
    if (m0.status !== 'ok' || inp.status !== 'ok') { S1.bad(el, m0.status !== 'ok' ? m0.status : inp.status); return; }
    el.classList.remove('dash-skeleton');
    const log = window.S1scale === 'log';
    const start = S1.date(log ? '2019-06-30' : '2022-01-31');
    const pts = S1.rows('rebuild_m').map((r) => ({ d: S1.date(r.date), p10: +r.p10, p50: +r.p50, p90: +r.p90 })).filter((r) => r.d >= start);
    const hist = pts.filter((r) => r.d <= S1.date('2026-07-31')), fut = pts.filter((r) => r.d >= S1.date('2026-07-31'));
    const inRows = S1.rows('rebuild_inputs');
    const ins = inRows.filter((r) => ['floor', 'approx'].includes(r.kind) && S1.date(r.date) >= start);
    const fys = inRows.filter((r) => r.kind.startsWith('fy_revenue') && S1.date(r.date) >= start);
    const W = el.clientWidth, H = 400, m = { t: 14, r: 16, b: 28, l: 56 };
    const x = d3.scaleUtc().domain([start, S1.date('2027-01-31')]).range([m.l, W - m.r]);
    const top = d3.max(pts, (r) => r.p90) * 1.04;
    const y = log ? d3.scaleLog().domain([150, top]).range([H - m.b, m.t]) : d3.scaleLinear().domain([0, top]).range([H - m.b, m.t]);
    const svg = mk(W, H);
    yGrid(svg, y, m, W, (v) => S1.fmtM(v), log ? [200, 500, 1000, 2000, 5000, 10000].filter((v) => v < top) : 6);
    S1.yTitle(svg, 'Run-rate ($)');
    xAxis(svg, x, H, m, W);
    const area = d3.area().x((r) => x(r.d)).y0((r) => y(r.p10)).y1((r) => y(r.p90));
    svg.append('path').datum(hist).style('fill', C(0)).style('opacity', 0.18).attr('d', area);
    svg.append('path').datum(fut).style('fill', C(0)).style('opacity', 0.08).attr('d', area);
    const ln = d3.line().x((r) => x(r.d)).y((r) => y(r.p50));
    svg.append('path').datum(hist).attr('fill', 'none').style('stroke', C(0)).attr('stroke-width', 2.2).attr('d', ln);
    svg.append('path').datum(fut).attr('fill', 'none').style('stroke', C(0)).attr('stroke-width', 1.6).attr('stroke-dasharray', '4 3').attr('d', ln);
    const t = S1.tip(el);
    // FY revenue bars: average run-rate over the fiscal year
    svg.append('g').selectAll('line').data(fys).join('line')
      .attr('x1', (r) => x(d3.utcMonth.offset(S1.date(r.date), -12))).attr('x2', (r) => x(S1.date(r.date)))
      .attr('y1', (r) => y(+r.value)).attr('y2', (r) => y(+r.value)).style('stroke', C(2)).attr('stroke-width', 5).style('opacity', 0.8)
      .on('pointerenter pointermove', (e, r) => t.show(e, [S1.line(fmtIn(r) + ' revenue, fiscal year to ' + S1.fmtD(S1.date(r.date))), S1.line('', 'Rebuilt average run-rate over the year: ' + S1.fmtB2(+r.p50))])).on('pointerleave', () => t.hide());
    // inputs
    const tri = d3.symbol().type(d3.symbolTriangle).size(70);
    const g = svg.append('g');
    g.selectAll('path.fl').data(ins.filter((r) => r.kind === 'floor')).join('path').attr('class', 'fl')
      .attr('transform', (r) => `translate(${x(S1.date(r.date))},${y(+r.value) + 3})`).attr('d', tri).style('fill', 'var(--color-fg)')
      .on('pointerenter pointermove', (e, r) => t.show(e, [S1.line(fmtIn(r) + ' · ' + S1.fmtDay(S1.date(r.date))), S1.line('', '"' + r.quote + '"'), S1.line('Rebuilt: ' + S1.fmtB2(+r.p50), '(' + S1.fmtB2(+r.p10) + '–' + S1.fmtB2(+r.p90) + ')')])).on('pointerleave', () => t.hide());
    g.selectAll('circle').data(ins.filter((r) => r.kind === 'approx')).join('circle')
      .attr('cx', (r) => x(S1.date(r.date))).attr('cy', (r) => y(+r.value)).attr('r', 5).style('fill', 'var(--color-bg)').style('stroke', 'var(--color-fg)').attr('stroke-width', 1.8)
      .on('pointerenter pointermove', (e, r) => t.show(e, [S1.line(fmtIn(r) + ' · ' + S1.fmtDay(S1.date(r.date))), S1.line('', '"' + r.quote + '"'), S1.line('Rebuilt: ' + S1.fmtB2(+r.p50), '')])).on('pointerleave', () => t.hide());
    // hover guide on the path
    const guide = svg.append('line').attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-reference)').attr('stroke-dasharray', '3 3').style('opacity', 0);
    svg.insert('rect', ':first-child').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', (e) => {
        const d = x.invert(d3.pointer(e)[0]); const i = d3.bisector((r) => r.d).center(pts, d); const r = pts[i]; if (!r) return;
        guide.attr('x1', x(r.d)).attr('x2', x(r.d)).style('opacity', 1);
        t.show(e, [S1.line(S1.fmtD(r.d) + (r.d > S1.date('2026-07-31') ? ' · trend extrapolation' : '')), S1.line(S1.fmtB2(r.p50), '(80%: ' + S1.fmtB2(r.p10) + '–' + S1.fmtB2(r.p90) + ')')]);
      }).on('pointerleave', () => { t.hide(); guide.style('opacity', 0); });
    const last = hist[hist.length - 1];
    svg.append('text').attr('x', x(last.d) - 8).attr('y', y(last.p50) - 12).attr('text-anchor', 'end').style('fill', 'var(--color-fg)').style('font-weight', 600).text(S1.fmtB2(last.p50) + ' · Jul 2026');
    done(el, svg);
  });

  dash.draw('rb-qtable', (tb) => {
    const rs = S1.rows('rebuild_q'); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.slice().reverse().filter((r) => r.period_end >= '2021-01-31').map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.fiscal_quarter);
      S1.cell(tr, r.fiscal_quarter); S1.cell(tr, r.period_end);
      [r.rr_p50, r.rr_p10, r.rr_p90, r.net_new_p50, r.net_new_p10, r.net_new_p90].forEach((v) => S1.cell(tr, v == null ? '' : S1.fmtB2(+v), 'r'));
      S1.cell(tr, r.yoy_pct_p50 == null ? '' : Math.round(+r.yoy_pct_p50) + '%', 'r');
      S1.cell(tr, r.level_disclosed_near ? 'yes' : 'inferred');
      return tr;
    }));
  });

  // 2c net-new bars
  dash.draw('rb-nn', (el) => {
    const rs = S1.rows('rebuild_q'); if (!rs) { S1.bad(el, dash.data('rebuild_q').status); return; }
    el.classList.remove('dash-skeleton');
    const d = rs.filter((r) => r.period_end >= '2023-01-31' && r.period_end <= '2026-07-31');
    const W = el.clientWidth, H = 300, m = { t: 14, r: 8, b: 40, l: 52 };
    const x = d3.scaleBand().domain(d.map((r) => r.fiscal_quarter)).range([m.l, W - m.r]).padding(0.25);
    const y = d3.scaleLinear().domain([0, d3.max(d, (r) => +r.net_new_p90) * 1.08]).range([H - m.b, m.t]);
    const svg = mk(W, H);
    yGrid(svg, y, m, W, (v) => S1.fmtM(v), 5);
    S1.yTitle(svg, 'Net-new ARR in the quarter ($)');
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickSizeOuter(0)).call(S1.axisStyle)
      .selectAll('text').attr('transform', 'rotate(-35)').style('text-anchor', 'end').attr('dx', '-0.3em').attr('dy', '0.5em');
    const t = S1.tip(el);
    const show = (e, r) => t.show(e, [S1.line(r.fiscal_quarter + ' (to ' + S1.fmtD(S1.date(r.period_end)) + ')'), S1.line('Net-new ' + S1.fmtB2(+r.net_new_p50), '(80%: ' + S1.fmtB2(+r.net_new_p10) + '–' + S1.fmtB2(+r.net_new_p90) + ')'), S1.line('', r.level_disclosed_near ? 'Quarter ends at a level disclosure' : 'Inferred between disclosures')]);
    svg.append('g').selectAll('rect').data(d).join('rect').attr('x', (r) => x(r.fiscal_quarter)).attr('width', x.bandwidth())
      .attr('y', (r) => y(+r.net_new_p50)).attr('height', (r) => y(0) - y(+r.net_new_p50)).attr('rx', 2)
      .style('fill', C(0)).style('opacity', (r) => r.level_disclosed_near ? 0.95 : 0.45).on('pointerenter pointermove', show).on('pointerleave', () => t.hide());
    svg.append('g').selectAll('line').data(d).join('line').attr('x1', (r) => x(r.fiscal_quarter) + x.bandwidth() / 2).attr('x2', (r) => x(r.fiscal_quarter) + x.bandwidth() / 2)
      .attr('y1', (r) => y(+r.net_new_p10)).attr('y2', (r) => y(+r.net_new_p90)).style('stroke', 'var(--color-fg)').attr('stroke-width', 1.2).style('opacity', 0.7);
    done(el, svg);
  });

  // 2c YoY
  dash.draw('rb-yoy', (el) => {
    const rs = S1.rows('rebuild_q'); if (!rs) { S1.bad(el, dash.data('rebuild_q').status); return; }
    el.classList.remove('dash-skeleton');
    const d = rs.filter((r) => r.period_end >= '2021-01-31' && r.period_end <= '2026-07-31' && r.yoy_pct_p50 != null).map((r) => ({ ...r, d: S1.date(r.period_end) }));
    const W = el.clientWidth, H = 300, m = { t: 14, r: 12, b: 28, l: 40 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.d)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([30, 100]).range([H - m.b, m.t]);
    const svg = mk(W, H);
    yGrid(svg, y, m, W, (v) => v + '%', 6); xAxis(svg, x, H, m, W);
    S1.yTitle(svg, 'Run-rate growth, year over year (%)');
    svg.append('path').datum(d).style('fill', C(0)).style('opacity', 0.18).attr('d', d3.area().x((r) => x(r.d)).y0((r) => y(+r.yoy_pct_p10)).y1((r) => y(+r.yoy_pct_p90)));
    svg.append('path').datum(d).attr('fill', 'none').style('stroke', C(0)).attr('stroke-width', 2.2).attr('d', d3.line().x((r) => x(r.d)).y((r) => y(+r.yoy_pct_p50)));
    const t = S1.tip(el);
    svg.append('g').selectAll('circle').data(d).join('circle').attr('cx', (r) => x(r.d)).attr('cy', (r) => y(+r.yoy_pct_p50)).attr('r', 3.5).style('fill', C(0))
      .on('pointerenter pointermove', (e, r) => t.show(e, [S1.line(r.fiscal_quarter), S1.line(Math.round(+r.yoy_pct_p50) + '% YoY', '(80%: ' + Math.round(+r.yoy_pct_p10) + '–' + Math.round(+r.yoy_pct_p90) + '%)')])).on('pointerleave', () => t.hide());
    done(el, svg);
  });

  // 2d Snowflake test
  dash.draw('snow-chart', (el) => {
    const rs = S1.rows('snow_test'); if (!rs) { S1.bad(el, dash.data('snow_test').status); return; }
    el.classList.remove('dash-skeleton');
    const d = rs.map((r) => ({ ...r, d: S1.date(r.period_end) }));
    const W = el.clientWidth, H = 320, m = { t: 14, r: 12, b: 28, l: 52 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.d)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(d, (r) => Math.max(+r.actual, +r.p90)) * 1.05]).range([H - m.b, m.t]);
    const svg = mk(W, H);
    yGrid(svg, y, m, W, (v) => S1.fmtM(v), 5); xAxis(svg, x, H, m, W);
    S1.yTitle(svg, 'Run-rate ($)');
    svg.append('path').datum(d).style('fill', C(0)).style('opacity', 0.18).attr('d', d3.area().x((r) => x(r.d)).y0((r) => y(+r.p10)).y1((r) => y(+r.p90)));
    svg.append('path').datum(d).attr('fill', 'none').style('stroke', C(0)).attr('stroke-width', 2).attr('d', d3.line().x((r) => x(r.d)).y((r) => y(+r.p50)));
    const t = S1.tip(el);
    svg.append('g').selectAll('circle').data(d).join('circle').attr('cx', (r) => x(r.d)).attr('cy', (r) => y(+r.actual)).attr('r', 3.5).style('fill', C(1))
      .on('pointerenter pointermove', (e, r) => t.show(e, [S1.line('Snowflake · ' + S1.fmtD(r.d)), S1.line('Actual ' + S1.fmtB2(+r.actual), '· rebuilt ' + S1.fmtB2(+r.p50) + ' (' + ((+r.p50 / +r.actual - 1) * 100).toFixed(1) + '%)'), S1.line('', r.input_value ? 'Statement used: ' + (r.input_kind === 'floor' ? '>' : '~') + S1.fmtB2(+r.input_value) : 'No statement this quarter')])).on('pointerleave', () => t.hide());
    svg.append('g').selectAll('path.fl').data(d.filter((r) => r.input_value)).join('path').attr('class', 'fl')
      .attr('transform', (r) => `translate(${x(r.d)},${y(+r.input_value) + 3})`).attr('d', d3.symbol().type(d3.symbolTriangle).size(55)).style('fill', 'var(--color-fg)');
    done(el, svg);
  });

  const table = (name, src, build) => dash.draw(name, (tb) => { const rs = S1.rows(src); if (!rs) { tb.replaceChildren(); return; } tb.replaceChildren(...rs.map(build).filter(Boolean)); });

  table('rb-guidance', 'guidance', (r) => {
    const tr = document.createElement('tr'); tr.setAttribute('data-key', String(r.audit_row));
    S1.cell(tr, S1.fmtD(S1.date(r.date))); S1.cell(tr, r.note);
    S1.cell(tr, (r.bound === 'floor' ? '>' : '~') + S1.fmtB2(+r.guided), 'r');
    [r.p50, r.p10, r.p90].forEach((v) => S1.cell(tr, S1.fmtB2(+v), 'r'));
    S1.cell(tr, Math.round(+r.p_actual_below_guide * 100) + '%', 'r');
    return tr;
  });

  const SCEN = { main: 'Main model', 'headroom_x0.5': 'Floor headroom ×0.5', headroom_x2: 'Floor headroom ×2', irregular_1pct: 'Irregular term 1%', irregular_4pct: 'Irregular term 4%' };
  table('rb-sens', 'sensitivity', (r) => {
    const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
    S1.cell(tr, SCEN[r.id.replace(/-Q.*$/, '')] || r.scenario); S1.cell(tr, r.quarter); S1.cell(tr, S1.fmtB2(+r.rr_p50), 'r'); S1.cell(tr, S1.fmtB2(+r.net_new_p50), 'r'); S1.cell(tr, Math.round(+r.yoy_pct_p50) + '%', 'r');
    return tr;
  });
  const ord = (n) => { const s = ['th', 'st', 'nd', 'rd'], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); };
  table('rb-timing', 'timing', (r) => {
    const tr = document.createElement('tr'); tr.setAttribute('data-key', String(r.audit_row));
    S1.cell(tr, S1.fmtDay(S1.date(r.date))); S1.cell(tr, KIND[r.kind] || r.kind);
    S1.cell(tr, (r.kind === 'floor' ? '>' : '~') + S1.fmtB2(+r.disclosed), 'r');
    [r.p50, r.p10, r.p90].forEach((v) => S1.cell(tr, S1.fmtB2(+v), 'r'));
    const pc = +r.percentile_of_disclosed; const td = S1.cell(tr, ord(Math.round(pc)), 'r'); td.classList.add(pc >= 90 ? 'bad' : pc >= 70 ? 'warn' : 'ok');
    return tr;
  });
  dash.draw('rb-timing-h', (el) => {
    const rs = S1.rows('timing'); if (!rs || !rs.length) { el.textContent = '—'; return; }
    const hi = rs.filter((r) => +r.percentile_of_disclosed >= 90).length, med = d3.median(rs, (r) => +r.percentile_of_disclosed);
    el.textContent = hi === 0 ? `No sign of selective timing: no disclosure sits above the 90th percentile of what the others predict (median: ${ord(Math.round(med))})`
      : `${hi} of ${rs.length} disclosures sit in the top 10% of what the others predict: possible selective timing`;
  });

  table('rb-nrr', 'drv_nrr', (r) => {
    const tr = document.createElement('tr'); tr.setAttribute('data-key', r.period);
    S1.cell(tr, String(r.period).split(' ')[0]); S1.cell(tr, S1.fmtB2(+r.net_new_p50), 'r'); S1.cell(tr, S1.fmtB2(+r.existing_min_p50), 'r');
    S1.cell(tr, Math.round(+r.existing_share_min_pct_p50) + '%', 'r'); S1.cell(tr, Math.round(+r.yoy_pct_p50) + '%', 'r'); S1.cell(tr, S1.link(r.source_url));
    return tr;
  });
  table('rb-cust', 'drv_customers', (r) => {
    const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
    S1.cell(tr, S1.fmtD(S1.date(r.date))); S1.cell(tr, r.tier === 'over_1m' ? '$1M+' : '$10M+');
    S1.cell(tr, (r.bound === 'approx' ? '~' : '>') + d3.format(',')(+r.count_floor), 'r');
    S1.cell(tr, r.run_rate_per_customer_p50 == null ? '' : '$' + (+r.run_rate_per_customer_p50).toFixed(1) + 'M', 'r'); S1.cell(tr, S1.link(r.source_url));
    return tr;
  });
  table('rb-lines', 'drv_lines', (r) => {
    const tr = document.createElement('tr'); tr.setAttribute('data-key', r.line);
    const b = document.createElement('span'); b.textContent = r.line; if (r.line.startsWith('Total')) b.style.fontWeight = '600';
    S1.cell(tr, b); S1.cell(tr, S1.fmtB2(+r.year_ago), 'r'); S1.cell(tr, S1.fmtB2(+r.now), 'r'); S1.cell(tr, r.now_bound); S1.cell(tr, S1.link(r.source_url));
    return tr;
  });

  table('rb-case', 'reconcile', (r) => {
    const tr = document.createElement('tr'); tr.setAttribute('data-key', String(r.year));
    S1.cell(tr, r.year === 2026 ? 'Jun 2026' : String(r.year)); S1.cell(tr, S1.fmtB2(+r.provided), 'r');
    [r.p50, r.p10, r.p90].forEach((v) => S1.cell(tr, S1.fmtB2(+v), 'r'));
    const v = Math.round(+r.provided_vs_p50_pct); S1.cell(tr, (v > 0 ? '+' : '') + (v || 0) + '%', 'r');
    const td = S1.cell(tr, r.inside_80pct_band ? 'yes' : 'no'); td.className = r.inside_80pct_band ? 'ok' : 'warn';
    S1.cell(tr, r.reason || '');
    return tr;
  });
  table('rb-case-sens', 'reconcile_sens', (r) => {
    const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
    S1.cell(tr, r.case); S1.cell(tr, r.fiscal_quarter); S1.cell(tr, S1.fmtB2(+r.rr_p50_baseline), 'r'); S1.cell(tr, S1.fmtB2(+r.rr_p50_with_chart), 'r');
    const v = +r.change_pct; S1.cell(tr, (v > 0 ? '+' : '') + v.toFixed(1) + '%', 'r');
    return tr;
  });
  dash.draw('rb-case-h', (el) => {
    const rs = S1.rows('reconcile'); if (!rs || !rs.length) { el.textContent = '—'; return; }
    const out = rs.filter((r) => !r.inside_80pct_band);
    const med = d3.median(rs, (r) => +r.provided_vs_p50_pct);
    el.textContent = out.length === 0 ? `The case's chart agrees with the rebuild: every point is inside the 80% interval`
      : `The case's chart sits a median ${Math.abs(Math.round(med))}% ${med > 0 ? 'above' : 'below'} the rebuild; ${out.length} of ${rs.length} points fall outside the 80% interval`;
  });

  dash.draw('nc-chart', (el) => {
    const rs = S1.rows('nowcast'); if (!rs) { S1.bad(el, dash.data('nowcast').status); return; }
    el.classList.remove('dash-skeleton');
    const r = rs.find((x) => x.quarter === 'Q3 FY27'); if (!r) { el.replaceChildren(); return; }
    const W = el.clientWidth, H = 130, m = { t: 30, r: 20, b: 28, l: 20 };
    const x = d3.scaleLinear().domain([7000, 10000]).range([m.l, W - m.r]);
    const svg = mk(W, H); const yc = 62;
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickValues([7000, 7500, 8000, 8500, 9000, 9500, 10000]).tickFormat((v) => S1.fmtM(v))).call(S1.axisStyle);
    svg.append('line').attr('x1', x(+r.rr_p5)).attr('x2', x(+r.rr_p95)).attr('y1', yc).attr('y2', yc).style('stroke', C(0)).attr('stroke-width', 2).style('opacity', 0.5);
    svg.append('rect').attr('x', x(+r.rr_p10)).attr('width', x(+r.rr_p90) - x(+r.rr_p10)).attr('y', yc - 9).attr('height', 18).attr('rx', 3).style('fill', C(0)).style('opacity', 0.25);
    svg.append('rect').attr('x', x(+r.rr_p25)).attr('width', x(+r.rr_p75) - x(+r.rr_p25)).attr('y', yc - 9).attr('height', 18).attr('rx', 3).style('fill', C(0)).style('opacity', 0.45);
    svg.append('line').attr('x1', x(+r.rr_p50)).attr('x2', x(+r.rr_p50)).attr('y1', yc - 13).attr('y2', yc + 13).style('stroke', 'var(--color-fg)').attr('stroke-width', 2.5);
    svg.append('text').attr('x', x(+r.rr_p50)).attr('y', yc - 18).attr('text-anchor', 'middle').style('fill', 'var(--color-fg)').style('font-weight', 600).text('Median ' + S1.fmtB2(+r.rr_p50));
    svg.append('line').attr('x1', x(7000)).attr('x2', x(7000)).attr('y1', m.t - 10).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-reference)').attr('stroke-dasharray', '3 3');
    svg.append('text').attr('x', x(7000) + 4).attr('y', m.t - 14).style('fill', 'var(--cds-text-secondary)').text('Last disclosed: >$7B (Jul 2026)');
    svg.append('text').attr('x', W - m.r).attr('y', yc + 30).attr('text-anchor', 'end').style('fill', 'var(--cds-text-secondary)').text('box: 50% and 80% intervals · line: 90%');
    done(el, svg);
  });
  table('rb-nc', 'nowcast', (r) => {
    const tr = document.createElement('tr'); tr.setAttribute('data-key', r.quarter);
    S1.cell(tr, r.quarter + ' (' + S1.fmtD(S1.date(r.period_end)) + ')');
    [r.rr_p50, r.rr_p10, r.rr_p90].forEach((v) => S1.cell(tr, S1.fmtB2(+v), 'r'));
    [r.p_above_8000, r.p_above_8500, r.p_yoy_above_80].forEach((v) => S1.cell(tr, Math.round(+v * 100) + '%', 'r'));
    return tr;
  });

  table('rb-inputs', 'rebuild_inputs', (r) => {
    const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
    S1.cell(tr, r.date); S1.cell(tr, KIND[r.kind] || r.kind); S1.cell(tr, fmtIn(r), 'r');
    let reb = '';
    if (r.p50 != null) reb = r.kind.startsWith('yoy') ? Math.round(+r.p50) + '%' : S1.fmtB2(+r.p50);
    S1.cell(tr, reb, 'r');
    const q = document.createElement('span'); q.className = 'q'; q.textContent = r.quote ? '"' + r.quote + '"' : ''; S1.cell(tr, q);
    S1.cell(tr, S1.link(r.source_url));
    return tr;
  });

  // disclosed product lines (moved from Step 1)
  dash.draw('seg-chart', (el) => {
    const s = dash.data('segments'); if (s.status !== 'ok') { S1.bad(el, s.status); return; }
    el.classList.remove('dash-skeleton');
    const segs = [['Data warehousing (SQL)', 0], ['AI products', 1], ['Lakebase', 3]];
    const W = el.clientWidth, H = 260, m = { t: 14, r: 16, b: 28, l: 52 };
    const data = s.data.map((r) => ({ d: S1.date(r.period_end), v: +r.value_usd_m, seg: r.segment, floor: r.is_floor === 'True', yoy: r.stated_yoy_pct }));
    const x = d3.scaleUtc().domain([S1.date('2023-01-01'), S1.date('2026-09-30')]).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, 1900]).range([H - m.b, m.t]);
    const svg = mk(W, H);
    yGrid(svg, y, m, W, (v) => S1.fmtM(v), 5); svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(d3.utcYear.every(1)).tickFormat(d3.utcFormat('%Y'))).call(S1.axisStyle);
    S1.yTitle(svg, 'Run-rate by product line ($)');
    const t = S1.tip(el);
    segs.forEach(([name, ci]) => {
      const pts = data.filter((r) => r.seg === name).sort((a, b) => a.d - b.d);
      svg.append('path').datum(pts).attr('fill', 'none').style('stroke', C(ci)).attr('stroke-width', 2).attr('d', d3.line().x((d) => x(d.d)).y((d) => y(d.v)));
      svg.append('g').selectAll('circle').data(pts).join('circle').attr('cx', (d) => x(d.d)).attr('cy', (d) => y(d.v)).attr('r', 4.5).style('fill', C(ci))
        .on('pointerenter pointermove', (ev, d) => t.show(ev, [S1.line(d.seg), S1.line((d.floor ? '>' : '') + S1.fmtM(d.v), '· ' + S1.fmtDay(d.d) + (d.yoy ? ', >' + Math.round(+d.yoy) + '% YoY' : ''))])).on('pointerleave', () => t.hide());
    });
    done(el, svg);
  });
})();
