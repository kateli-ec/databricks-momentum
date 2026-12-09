// Tab 1, 1d market growth: comps YoY chart, growth at equal scale, competitor table.
dash.draw('comp-chart', (el) => {
  const c = dash.data('comps'), q = dash.data('arr_q'), rq = S1.rows('rebuild_q');
  if (c.status !== 'ok' || q.status !== 'ok' || !rq) { S1.bad(el, c.status !== 'ok' ? c.status : q.status !== 'ok' ? q.status : dash.data('rebuild_q').status); return; }
  el.classList.remove('dash-skeleton');
  const start = S1.date('2023-01-01');
  const tick = [['SNOW', 'Snowflake', 1], ['DDOG', 'Datadog', 2], ['MDB', 'MongoDB', 3], ['ESTC', 'Elastic', 4]];
  const fl = q.data.filter((r) => r.point_type === 'observed' && r.stated_yoy_pct && S1.date(r.period_end) >= start).map((r) => ({ d: S1.date(r.period_end), v: +r.stated_yoy_pct, name: 'Databricks, stated floor', rr: +r.value_usd_m }));
  const db = rq.filter((r) => r.yoy_pct_p50 != null && r.period_end <= '2026-07-31' && S1.date(r.period_end) >= start).map((r) => ({ d: S1.date(r.period_end), v: +r.yoy_pct_p50, name: 'Databricks, rebuilt', rr: +r.rr_p50 }));
  const W = el.clientWidth, H = 360, m = { t: 14, r: 16, b: 28, l: 40 };
  const x = d3.scaleUtc().domain([start, S1.date('2026-11-30')]).range([m.l, W - m.r]);
  const y = d3.scaleLinear().domain([0, 90]).range([H - m.b, m.t]);
  const svg = d3.create('svg').attr('viewBox', [0, 0, W, H]).attr('height', H);
  svg.append('g').attr('class', 'grid').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(6).tickSize(-(W - m.l - m.r)).tickFormat((v) => v + '%')).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
  S1.yTitle(svg, 'Revenue growth, year over year (%)');
  svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(W < 500 ? 4 : 8).tickFormat(d3.utcFormat('%b %y'))).call(S1.axisStyle);
  const t = S1.tip(el);
  const show = (ev, d) => t.show(ev, [S1.line(d.name + ' · ' + S1.fmtDay(d.d)), S1.line(Math.round(d.v) + '% YoY', '· run-rate ' + S1.fmtM(d.rr))]);
  tick.forEach(([tk, name, ci]) => {
    const pts = c.data.filter((r) => r.ticker === tk && r.yoy !== null && r.yoy !== '' && S1.date(r.end) >= start).map((r) => ({ d: S1.date(r.end), v: +r.yoy, name, rr: +r.run_rate_m })).sort((a, b) => a.d - b.d);
    svg.append('path').datum(pts).attr('fill', 'none').style('stroke', dash.colors[ci]).attr('stroke-width', 1.8).attr('d', d3.line().x((d) => x(d.d)).y((d) => y(d.v)));
    svg.append('g').selectAll('circle').data(pts).join('circle').attr('cx', (d) => x(d.d)).attr('cy', (d) => y(d.v)).attr('r', 3.5).style('fill', dash.colors[ci]).on('pointerenter pointermove', show).on('pointerleave', () => t.hide());
  });
  svg.append('path').datum(db).attr('fill', 'none').style('stroke', dash.colors[0]).attr('stroke-width', 2.6).attr('d', d3.line().x((d) => x(d.d)).y((d) => y(d.v)));
  svg.append('g').selectAll('circle').data(db).join('circle').attr('cx', (d) => x(d.d)).attr('cy', (d) => y(d.v)).attr('r', 4.5).style('fill', dash.colors[0]).on('pointerenter pointermove', show).on('pointerleave', () => t.hide());
  svg.append('g').selectAll('circle').data(fl).join('circle').attr('cx', (d) => x(d.d)).attr('cy', (d) => y(d.v)).attr('r', 6).style('fill', 'var(--color-bg)').style('stroke', dash.colors[0]).attr('stroke-width', 2).on('pointerenter pointermove', show).on('pointerleave', () => t.hide());
  el.replaceChildren(svg.node(), el.querySelector(':scope > .tip') || document.createElement('span'));
});

dash.draw('scale-chart', (el) => {
  const s = dash.data('scale'); if (s.status !== 'ok') { S1.bad(el, s.status); return; }
  el.classList.remove('dash-skeleton');
  const cmap = { Databricks: [0, 'Databricks'], SNOW: [1, 'Snowflake'], DDOG: [2, 'Datadog'], MDB: [3, 'MongoDB'], ESTC: [4, 'Elastic'] };
  const th = ['$1B', '$2B', '$3B', '$4B', '$5B', '$6B', '$7B'];
  const W = el.clientWidth, H = 300, m = { t: 14, r: 12, b: 28, l: 40 };
  const x = d3.scalePoint().domain(th).range([m.l + 20, W - m.r - 20]);
  const y = d3.scaleLinear().domain([0, 110]).range([H - m.b, m.t]);
  const svg = d3.create('svg').attr('viewBox', [0, 0, W, H]).attr('height', H);
  svg.append('g').attr('class', 'grid').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W - m.l - m.r)).tickFormat((v) => v + '%')).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
  S1.yTitle(svg, 'Revenue growth, year over year (%)', 'Run-rate when each company first passed the level');
  svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickSizeOuter(0)).call(S1.axisStyle);
  const t = S1.tip(el);
  const off = { Databricks: 0, SNOW: -8, DDOG: 8, MDB: -4, ESTC: 4 };
  svg.append('g').selectAll('circle').data(s.data.filter((d) => cmap[d.company])).join('circle')
    .attr('cx', (d) => x(d.threshold) + (off[d.company] || 0)).attr('cy', (d) => y(+d.yoy_pct)).attr('r', (d) => d.company === 'Databricks' ? 7 : 5)
    .style('fill', (d) => dash.colors[cmap[d.company][0]]).style('stroke', 'var(--color-bg)').attr('stroke-width', 1.5)
    .on('pointerenter pointermove', (ev, d) => t.show(ev, [S1.line(cmap[d.company][1] + ' crossed ' + d.threshold), S1.line(Math.round(+d.yoy_pct) + '% YoY', '· ' + S1.fmtD(S1.date(d.quarter)) + ', ' + S1.fmtM(+d.run_rate_m))])).on('pointerleave', () => t.hide());
  el.replaceChildren(svg.node(), el.querySelector(':scope > .tip') || document.createElement('span'));
});

dash.draw('comp-table', (tb) => {
  const c = dash.data('competitors'); if (c.status !== 'ok') { tb.replaceChildren(); return; }
  tb.replaceChildren(...c.data.map((r) => {
    const tr = document.createElement('tr');
    const u = document.createElement('span'); const ua = String(r.use_as_comp || '');
    u.className = 'pill ' + (ua === 'yes' || ua === 'subject' ? 'good' : ua.startsWith('partial') ? 'warn' : ''); u.textContent = ua;
    [r.company, r.status, r.revenue_metric, r.latest_period, r.latest_value_usd_m ? d3.format(',')(+r.latest_value_usd_m) : '', r.latest_yoy_pct ? Math.round(+r.latest_yoy_pct) + '%' : '', u, r.notes || '']
      .forEach((v, i) => S1.cell(tr, v, i === 4 || i === 5 ? 'r' : ''));
    return tr;
  }));
});
