// Section 1 drawings: pricing, tiers, competitive landscape, peer history, zoom-in, timeline
(function () {
  const H = {
    link(u) {
      const s = String(u || '').trim();
      if (/^https?:\/\//.test(s)) { const a = document.createElement('a'); a.href = s; a.target = '_blank'; a.rel = 'noopener'; a.textContent = (s.replace(/^https?:\/\/(web\.archive\.org\/web\/\w+\/)?/, '').split('/')[0] || 'link').replace(/^www\./, '').replace(/^https?:\/\//, ''); return a; }
      const sp = document.createElement('span'); sp.textContent = s; return sp;
    },
    links(list) {
      const w = document.createElement('span');
      String(list || '').split(/[;\s]+/).filter((x) => /^https?:\/\//.test(x)).forEach((u, i) => { if (i) w.append(document.createTextNode(' · ')); w.append(H.link(u)); });
      return w;
    },
    cell(tr, v, cls) { const td = document.createElement('td'); if (cls) td.className = cls; if (v instanceof Node) td.append(v); else td.textContent = v == null || v === 'nan' ? '' : v; tr.append(td); return td; },
    pill(t, cls) { const p = document.createElement('span'); p.className = 'pill ' + (cls || ''); p.textContent = t; return p; },
    clean(v) { return v == null || v === 'nan' || v === 'NaN' ? '' : String(v); }
  };
  window.S1H = H;

  // product lines table
  dash.draw('pl-table', (tb) => {
    const d = dash.data('product_lines'); if (d.status !== 'ok') { tb.replaceChildren(); return; }
    tb.replaceChildren(...d.data.map((r) => {
      const tr = document.createElement('tr');
      const nm = document.createElement('b'); nm.textContent = r.product_line;
      H.cell(tr, nm); H.cell(tr, r.includes);
      H.cell(tr, r.start_price_usd ? '$' + (+r.start_price_usd).toFixed(+r.start_price_usd < 0.1 ? 3 : 2) : '—', 'r'); H.cell(tr, r.unit);
      H.cell(tr, H.clean(r.notes)); H.cell(tr, H.link(r.source_url));
      return tr;
    }));
  });
  dash.draw('sku-table', (tb) => {
    const d = dash.data('price_skus'); if (d.status !== 'ok') { tb.replaceChildren(); return; }
    tb.replaceChildren(...d.data.map((r) => {
      const tr = document.createElement('tr');
      H.cell(tr, r.product_line); H.cell(tr, r.sku); H.cell(tr, r.start_price_usd, 'r'); H.cell(tr, r.unit); H.cell(tr, r.cloud); H.cell(tr, r.tier); H.cell(tr, r.serverless); H.cell(tr, H.link(r.source_url));
      return tr;
    }));
  });

  // tier price step charts
  const TIERS = [['Standard', 2], ['Premium', 0], ['Enterprise', 1]];
  dash.draw('tier', (el) => {
    const d = dash.data('tier_prices'); if (d.status !== 'ok') { S1.bad(el, d.status); return; }
    el.classList.remove('dash-skeleton');
    const cloud = el.getAttribute('data-cloud'), ct = el.getAttribute('data-ct');
    const rows = d.data.filter((r) => r.cloud === cloud && r.compute_type === ct).map((r) => ({ d: S1.date(r.date), tier: r.tier, v: +r.price_usd_per_dbu, url: r.source_url }));
    const W = el.clientWidth, Hh = 200, m = { t: 12, r: 36, b: 24, l: 40 };
    const x = d3.scaleUtc().domain([S1.date('2020-01-01'), S1.date('2026-12-31')]).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, 0.7]).range([Hh - m.b, m.t]);
    const svg = d3.create('svg').attr('viewBox', [0, 0, W, Hh]).attr('height', Hh);
    svg.append('g').attr('class', 'grid').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(4).tickSize(-(W - m.l - m.r)).tickFormat((v) => '$' + v.toFixed(2))).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
    S1.yTitle(svg, 'List price per DBU ($)');
    svg.append('g').attr('transform', `translate(0,${Hh - m.b})`).call(d3.axisBottom(x).ticks(W < 360 ? 3 : 6).tickFormat(d3.utcFormat('%Y'))).call(S1.axisStyle);
    const ret = { AWS: '2025-10-01', GCP: '2025-10-01', Azure: '2026-10-01' }[cloud];
    if (ret) { const xr = x(S1.date(ret)); svg.append('line').attr('x1', xr).attr('x2', xr).attr('y1', m.t).attr('y2', Hh - m.b).style('stroke', 'var(--cds-chart-reference)').attr('stroke-dasharray', '3 3'); svg.append('text').attr('x', xr - 4).attr('y', m.t + 10).attr('text-anchor', 'end').text('Standard retired'); }
    const t = S1.tip(el);
    TIERS.forEach(([tier, ci]) => {
      const pts = rows.filter((r) => r.tier === tier).sort((a, b) => a.d - b.d);
      if (!pts.length) return;
      svg.append('path').datum(pts).attr('fill', 'none').style('stroke', dash.colors[ci]).attr('stroke-width', 2).attr('d', d3.line().curve(d3.curveStepAfter).x((p) => x(p.d)).y((p) => y(p.v)));
      svg.append('g').selectAll('circle').data(pts).join('circle').attr('cx', (p) => x(p.d)).attr('cy', (p) => y(p.v)).attr('r', 3).style('fill', dash.colors[ci])
        .on('pointerenter pointermove', (ev, p) => t.show(ev, [S1.line(tier + ' · $' + p.v.toFixed(2) + '/DBU'), S1.line('', 'Captured ' + S1.fmtDay(p.d))])).on('pointerleave', () => t.hide());
      const last = pts[pts.length - 1];
      svg.append('text').attr('x', x(last.d) + 4).attr('y', y(last.v) + 4).style('fill', dash.colors[ci]).text('$' + last.v.toFixed(2));
    });
    el.replaceChildren(svg.node(), el.querySelector(':scope > .tip') || document.createElement('span'));
  });

  // retirement impact bars
  dash.draw('ret-chart', (el) => {
    const d = dash.data('retirement'); if (d.status !== 'ok') { S1.bad(el, d.status); return; }
    el.classList.remove('dash-skeleton');
    const rows = d.data.map((r) => ({ k: r.cloud + ' · ' + r.compute_type.replace(' Compute', ''), v: +r.increase_pct, s: +r.standard_usd, p: +r.premium_usd, note: r.note }));
    const W = el.clientWidth, bh = 26, m = { t: 6, r: 56, b: 6, l: 150 }, Hh = m.t + m.b + bh * rows.length;
    const x = d3.scaleLinear().domain([0, d3.max(rows, (r) => r.v)]).range([m.l, W - m.r]);
    const y = d3.scaleBand().domain(rows.map((r) => r.k)).range([m.t, Hh - m.b]).padding(0.25);
    const svg = d3.create('svg').attr('viewBox', [0, 0, W, Hh]).attr('height', Hh);
    svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).tickSize(0)).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
    const t = S1.tip(el);
    svg.append('g').selectAll('rect').data(rows).join('rect').attr('x', m.l).attr('y', (r) => y(r.k)).attr('height', y.bandwidth()).attr('width', (r) => x(r.v) - m.l).attr('rx', 2)
      .style('fill', (r) => r.k.includes('All-Purpose') ? dash.colors[0] : 'var(--cds-chart-muted)')
      .on('pointerenter pointermove', (ev, r) => t.show(ev, [S1.line(r.k), S1.line('$' + r.s.toFixed(2) + ' → $' + r.p.toFixed(2) + ' per DBU', r.note ? '· ' + r.note : '')])).on('pointerleave', () => t.hide());
    svg.append('g').selectAll('text.v').data(rows).join('text').attr('x', (r) => x(r.v) + 4).attr('y', (r) => y(r.k) + y.bandwidth() / 2 + 4).text((r) => '+' + Math.round(r.v) + '%');
    el.replaceChildren(svg.node(), el.querySelector(':scope > .tip') || document.createElement('span'));
  });
  dash.draw('ret-table', (tb) => {
    const d = dash.data('retirement'); if (d.status !== 'ok') { tb.replaceChildren(); return; }
    tb.replaceChildren(...d.data.map((r) => { const tr = document.createElement('tr'); H.cell(tr, r.cloud); H.cell(tr, r.compute_type); H.cell(tr, '$' + (+r.standard_usd).toFixed(2), 'r'); H.cell(tr, '$' + (+r.premium_usd).toFixed(2), 'r'); H.cell(tr, '+' + Math.round(+r.increase_pct) + '%', 'r'); H.cell(tr, H.clean(r.note)); H.cell(tr, H.link(r.source_url)); return tr; }));
  });

  // competitive matrix: overlap heatmap
  const AREAS = ['overlap_data_eng', 'overlap_warehouse_sql', 'overlap_ai_ml', 'overlap_oltp_postgres', 'overlap_governance', 'overlap_streaming', 'overlap_bi_agents', 'overlap_security'];
  const LEVEL = { High: 85, Medium: 50, Low: 20 };
  const shortName = (c) => String(c).replace(/\s*\(.*\)\s*/g, '').trim();
  dash.draw('ov-table', (tb) => {
    const d = dash.data('matrix'); if (d.status !== 'ok') { tb.replaceChildren(); return; }
    tb.replaceChildren(...d.data.map((r) => {
      const tr = document.createElement('tr');
      const b = document.createElement('b'); b.textContent = shortName(r.company); H.cell(tr, b);
      H.cell(tr, H.clean(r.status).split(' (')[0]);
      AREAS.forEach((a) => {
        const v = H.clean(r[a]).split(/[ (;]/)[0];
        const td = H.cell(tr, v, 'ov');
        const pct = LEVEL[v];
        if (pct) { td.style.background = `color-mix(in srgb, ${dash.colors[0]} ${pct}%, transparent)`; td.style.color = pct > 60 ? 'var(--color-bg)' : 'var(--color-fg)'; }
        else td.style.color = 'var(--color-fg-muted)';
      });
      return tr;
    }));
  });
  dash.draw('prof-table', (tb) => {
    const d = dash.data('matrix'); if (d.status !== 'ok') { tb.replaceChildren(); return; }
    tb.replaceChildren(...d.data.map((r) => {
      const tr = document.createElement('tr');
      const b = document.createElement('b'); b.textContent = r.company; H.cell(tr, b);
      H.cell(tr, H.clean(r.founded)); H.cell(tr, H.clean(r.hq)); H.cell(tr, H.clean(r.main_geographies));
      H.cell(tr, H.clean(r.employees) + (H.clean(r.employees_as_of) ? ' (' + r.employees_as_of + ')' : ''));
      H.cell(tr, H.clean(r.latest_fy_revenue_usd_m) + (H.clean(r.latest_fy) ? ' · ' + r.latest_fy : ''));
      H.cell(tr, H.clean(r.latest_quarter_or_run_rate_usd_m) + (H.clean(r.latest_period) ? ' · ' + r.latest_period : ''));
      H.cell(tr, H.clean(r.latest_yoy_pct)); H.cell(tr, H.clean(r.business_model));
      H.cell(tr, H.clean(r.their_advantage)); H.cell(tr, H.clean(r.databricks_advantage));
      H.cell(tr, (H.clean(r.latest_news_date) ? r.latest_news_date + ': ' : '') + H.clean(r.latest_news));
      H.cell(tr, H.links(r.source_urls));
      return tr;
    }));
  });

  // peer run-rate history and share
  const PEERS = [['Databricks', 0], ['Snowflake', 1], ['Teradata', 2], ['MongoDB', 3], ['Elastic', 4], ['Confluent', 5], ['Cloudera', 6]];
  dash.draw('peer-chart', (el) => {
    const d = dash.data('peer'); if (d.status !== 'ok') { S1.bad(el, d.status); return; }
    el.classList.remove('dash-skeleton');
    const W = el.clientWidth, Hh = 320, m = { t: 14, r: 70, b: 26, l: 48 };
    const x = d3.scaleLinear().domain([2018, 2026]).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, 7600]).range([Hh - m.b, m.t]);
    const svg = d3.create('svg').attr('viewBox', [0, 0, W, Hh]).attr('height', Hh);
    svg.append('g').attr('class', 'grid').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W - m.l - m.r)).tickFormat((v) => '$' + v / 1000 + 'B')).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
    S1.yTitle(svg, 'Run-rate ($B)');
    svg.append('g').attr('transform', `translate(0,${Hh - m.b})`).call(d3.axisBottom(x).ticks(W < 500 ? 4 : 9).tickFormat((v) => v === 2026 ? '2026*' : String(v))).call(S1.axisStyle);
    const t = S1.tip(el);
    PEERS.forEach(([c, ci]) => {
      const pts = d.data.filter((r) => r.company === c).map((r) => ({ yr: +r.year, v: +r.run_rate_usd_m, yoy: r.yoy_pct, pe: r.period_end, basis: r.basis })).sort((a, b) => a.yr - b.yr);
      if (!pts.length) return;
      svg.append('path').datum(pts).attr('fill', 'none').style('stroke', dash.colors[ci]).attr('stroke-width', c === 'Databricks' ? 2.8 : 1.8).attr('d', d3.line().x((p) => x(p.yr)).y((p) => y(p.v)));
      svg.append('g').selectAll('circle').data(pts).join('circle').attr('cx', (p) => x(p.yr)).attr('cy', (p) => y(p.v)).attr('r', c === 'Databricks' ? 4.5 : 3).style('fill', dash.colors[ci])
        .on('pointerenter pointermove', (ev, p) => t.show(ev, [S1.line(c + ' · ' + p.yr), S1.line(S1.fmtM(p.v), (p.yoy ? '· ' + Math.round(+p.yoy) + '% YoY ' : '') + '· ' + p.pe)])).on('pointerleave', () => t.hide());
      const last = pts[pts.length - 1];
      if (last.v > 1400 || last.yr === 2026) svg.append('text').attr('x', x(last.yr) + 5).attr('y', y(last.v) + (c === 'Snowflake' ? 12 : c === 'Databricks' ? -4 : 4)).style('fill', dash.colors[ci]).text(c);
    });
    el.replaceChildren(svg.node(), el.querySelector(':scope > .tip') || document.createElement('span'));
  });
  dash.draw('share-chart', (el) => {
    const d = dash.data('peer'); if (d.status !== 'ok') { S1.bad(el, d.status); return; }
    el.classList.remove('dash-skeleton');
    const years = d3.range(2018, 2027);
    const keys = PEERS.map((p) => p[0]);
    const table = years.map((yr) => { const o = { yr }; keys.forEach((k) => { const r = d.data.find((x) => +x.year === yr && x.company === k); o[k] = r && r.peer_share_pct ? +r.peer_share_pct : 0; }); return o; });
    const series = d3.stack().keys(keys)(table);
    const W = el.clientWidth, Hh = 320, m = { t: 14, r: 12, b: 26, l: 40 };
    const x = d3.scaleLinear().domain([2018, 2026]).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, 100]).range([Hh - m.b, m.t]);
    const svg = d3.create('svg').attr('viewBox', [0, 0, W, Hh]).attr('height', Hh);
    svg.append('g').attr('class', 'grid').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W - m.l - m.r)).tickFormat((v) => v + '%')).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
    S1.yTitle(svg, 'Share of peer-group run-rate (%)');
    svg.append('g').attr('transform', `translate(0,${Hh - m.b})`).call(d3.axisBottom(x).ticks(W < 500 ? 4 : 9).tickFormat((v) => v === 2026 ? '2026*' : String(v))).call(S1.axisStyle);
    const t = S1.tip(el);
    svg.append('g').selectAll('path').data(series).join('path').style('fill', (s) => dash.colors[PEERS.find((p) => p[0] === s.key)[1]]).style('opacity', 0.9)
      .attr('d', d3.area().x((p) => x(p.data.yr)).y0((p) => y(p[0])).y1((p) => y(p[1])))
      .on('pointerenter pointermove', (ev, s) => {
        const yr = Math.round(x.invert(d3.pointer(ev, svg.node())[0]));
        const row = table.find((r) => r.yr === yr); if (!row) return;
        t.show(ev, [S1.line(s.key + ' · ' + yr), S1.line(Math.round(row[s.key]) + '% of peer-set run-rate')]);
      }).on('pointerleave', () => t.hide());
    const lastRow = table[table.length - 1];
    series.forEach((s) => { const v = lastRow[s.key]; if (v >= 7) { const mid = (s[s.length - 1][0] + s[s.length - 1][1]) / 2; svg.append('text').attr('x', x(2026) - 4).attr('y', y(mid) + 4).attr('text-anchor', 'end').style('fill', 'var(--color-bg)').style('font-weight', 600).text(s.key + ' ' + Math.round(v) + '%'); } });
    el.replaceChildren(svg.node(), el.querySelector(':scope > .tip') || document.createElement('span'));
  });

  // valuation and big-events timeline
  dash.draw('val-chart', (el) => {
    const d = dash.data('major_events'); if (d.status !== 'ok') { S1.bad(el, d.status); return; }
    el.classList.remove('dash-skeleton');
    const pts = d.data.filter((r) => r.valuation_usd_b).map((r) => ({ d: S1.date(r.date), v: +r.valuation_usd_b, h: r.headline, talks: /talks/i.test(r.headline) })).sort((a, b) => a.d - b.d);
    const W = el.clientWidth, Hh = 260, m = { t: 20, r: 40, b: 26, l: 48 };
    const x = d3.scaleUtc().domain([S1.date('2019-01-01'), S1.date('2027-01-31')]).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, 240]).range([Hh - m.b, m.t]);
    const svg = d3.create('svg').attr('viewBox', [0, 0, W, Hh]).attr('height', Hh);
    svg.append('g').attr('class', 'grid').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W - m.l - m.r)).tickFormat((v) => '$' + v + 'B')).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
    S1.yTitle(svg, 'Valuation ($B)');
    svg.append('g').attr('transform', `translate(0,${Hh - m.b})`).call(d3.axisBottom(x).ticks(W < 500 ? 4 : 8).tickFormat(d3.utcFormat('%Y'))).call(S1.axisStyle);
    svg.append('path').datum(pts.filter((p) => !p.talks)).attr('fill', 'none').style('stroke', dash.colors[0]).attr('stroke-width', 2).attr('d', d3.line().x((p) => x(p.d)).y((p) => y(p.v)));
    const t = S1.tip(el);
    svg.append('g').selectAll('circle').data(pts).join('circle').attr('cx', (p) => x(p.d)).attr('cy', (p) => y(p.v)).attr('r', 5)
      .style('fill', (p) => p.talks ? 'var(--color-bg)' : dash.colors[0]).style('stroke', dash.colors[0]).attr('stroke-width', 2)
      .on('pointerenter pointermove', (ev, p) => t.show(ev, [S1.line(S1.fmtDay(p.d) + ' · $' + p.v + 'B'), S1.line('', p.h)])).on('pointerleave', () => t.hide());
    svg.append('g').selectAll('text').data(pts.filter((p) => p.v >= 28)).join('text').attr('x', (p) => x(p.d)).attr('y', (p) => y(p.v) - 9).attr('text-anchor', 'middle').text((p) => '$' + p.v + 'B');
    el.replaceChildren(svg.node(), el.querySelector(':scope > .tip') || document.createElement('span'));
  });
  // events vs revenue (interactive)
  const EVCAT = (c) => ({ product_launch: 'product', pricing_change: 'pricing', ipo_news: 'ipo', conference: 'other', leadership: 'other', company: 'other' }[c] || c);
  const CATS = [['funding', 0], ['acquisition', 1], ['product', 2], ['pricing', 5], ['partnership', 3], ['open_source', 4], ['ipo', 7], ['other', 6]];
  const catColor = (c) => dash.colors[(CATS.find((x) => x[0] === c) || [0, 6])[1]];
  window.S1EV = { EVCAT, CATS, catColor };
  dash.draw('ev-rev', (el) => {
    const src = window.S1evSrc === 'all' ? 'events' : 'major_events';
    const ev = dash.data(src), mm = dash.data('rebuild_m');
    if ([ev, mm].some((x) => x.status !== 'ok')) { S1.bad(el, [ev, mm].find((x) => x.status !== 'ok').status); return; }
    el.classList.remove('dash-skeleton');
    const on = window.S1cats;
    const line = S1.rows('rebuild_m').filter((r) => r.date <= '2026-07-31').map((r) => ({ d: S1.date(r.date), v: +r.p50, lo: +r.p10, hi: +r.p90, src: 'rebuilt monthly run-rate (median)' }));
    const evs = ev.data.filter((r) => r.date && r.date !== 'date').map((r) => ({ d: S1.date(r.date), cat: EVCAT(r.category || r.type), text: r.headline || r.description, why: r.why_it_matters || '', url: r.source_url })).filter((e) => e.d >= S1.date('2019-06-01') && e.d <= S1.date('2026-12-31'));
    const W = el.clientWidth, lane = 14, m = { t: 14, r: 16, b: 24, l: 52 }, top = 300, Hh = top + CATS.length * lane + m.b + 8;
    const x = d3.scaleUtc().domain([S1.date('2019-06-01'), S1.date('2026-12-31')]).range([m.l, W - m.r]);
    const y = d3.scaleLog().domain([150, 9000]).range([top - 6, m.t]);
    const svg = d3.create('svg').attr('viewBox', [0, 0, W, Hh]).attr('height', Hh);
    svg.append('g').attr('class', 'grid').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).tickValues([200, 500, 1000, 2000, 4000, 7000]).tickSize(-(W - m.l - m.r)).tickFormat((v) => S1.fmtM(v))).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
    S1.yTitle(svg, 'Run-rate ($, log scale)');
    svg.append('g').attr('transform', `translate(0,${Hh - m.b})`).call(d3.axisBottom(x).ticks(W < 500 ? 4 : 9).tickFormat(d3.utcFormat('%Y'))).call(S1.axisStyle);
    const guide = svg.append('line').attr('y1', m.t).attr('y2', Hh - m.b).style('stroke', 'var(--cds-chart-reference)').attr('stroke-dasharray', '3 3').style('opacity', 0);
    svg.append('path').datum(line).style('fill', dash.colors[0]).style('opacity', 0.15).attr('d', d3.area().x((r) => x(r.d)).y0((r) => y(r.lo)).y1((r) => y(r.hi)));
    svg.append('path').datum(line).attr('fill', 'none').style('stroke', dash.colors[0]).attr('stroke-width', 2.4).attr('d', d3.line().x((r) => x(r.d)).y((r) => y(r.v)));
    const t = S1.tip(el);

    CATS.forEach(([c], i) => { svg.append('text').attr('x', m.l - 6).attr('y', top + i * lane + lane / 2 + 4).attr('text-anchor', 'end').style('font-size', '10px').text(c.replace('_', ' ')); });
    const before = (d) => { const b = line.filter((r) => r.d <= d); return b.length ? b[b.length - 1] : null; };
    svg.append('g').selectAll('circle').data(evs).join('circle')
      .attr('cx', (e) => x(e.d)).attr('cy', (e) => top + CATS.findIndex((c) => c[0] === e.cat) * lane + lane / 2).attr('r', 4.5)
      .style('fill', (e) => catColor(e.cat)).style('opacity', (e) => !on || on.has(e.cat) ? 0.9 : 0.08)
      .on('pointerenter pointermove', (e, r) => {
        if (on && !on.has(r.cat)) return;
        guide.attr('x1', x(r.d)).attr('x2', x(r.d)).style('opacity', 1);
        const b = before(r.d);
        t.show(e, [S1.line(S1.fmtDay(r.d) + ' · ' + r.cat.replace('_', ' ')), S1.line('', r.text), S1.line(b ? 'Run-rate then: ~' + S1.fmtM(b.v) : '', b ? '(rebuilt, ' + S1.fmtD(b.d) + ')' : '')]);
      }).on('pointerleave', () => { t.hide(); guide.style('opacity', 0); });
    el.replaceChildren(svg.node(), el.querySelector(':scope > .tip') || document.createElement('span'));
  });

  const CAT = { funding: 'good', acquisition: 'warn', product: '', partnership: '', pricing: 'bad', ipo: '', open_source: '', company: '' };
  dash.draw('timeline', (el) => {
    const d = dash.data('major_events'); if (d.status !== 'ok') { el.replaceChildren(); return; }
    el.classList.remove('dash-skeleton');
    const on = window.S1cats;
    const rowsAll = d.data.filter((r) => !on || on.has(EVCAT(r.category)));
    const eras = d3.groups(rowsAll.slice().sort((a, b) => a.date < b.date ? -1 : 1), (r) => r.era);
    if (!eras.length) { const p = document.createElement('p'); p.className = 'muted small'; p.textContent = 'No events in the selected categories.'; el.replaceChildren(p); return; }
    el.replaceChildren(...eras.map(([era, rows]) => {
      const sec = document.createElement('div'); sec.className = 'era';
      const h = document.createElement('h4'); h.textContent = era; sec.append(h);
      rows.forEach((r) => {
        const it = document.createElement('div'); it.className = 'ev';
        const dt = document.createElement('div'); dt.className = 'ev-d'; dt.textContent = S1.fmtDay(S1.date(r.date));
        const body = document.createElement('div');
        const top = document.createElement('div'); top.append(H.pill(r.category, CAT[r.category]), document.createTextNode(' '));
        const hb = document.createElement('b'); hb.textContent = r.headline; top.append(hb);
        const why = document.createElement('div'); why.className = 'muted small'; why.append(document.createTextNode(r.why_it_matters + ' · '), H.link(r.source_url));
        body.append(top, why); it.append(dt, body); sec.append(it);
      });
      return sec;
    }));
  });
})();
