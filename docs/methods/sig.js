// Tab 3: alternative-data signals. Charts, tables and the early-warning calculation.
(function () {
  const C = (i) => dash.colors[i];
  const ENT = { DBX: ['Databricks', 0], SNOW: ['Snowflake', 1], BQ: ['BigQuery', 2], MDB: ['MongoDB', 3], DDOG: ['Datadog', 4], ESTC: ['Elastic', 5], CFLT: ['Confluent', 6] };
  const mk = (W, H, label) => d3.create('svg').attr('viewBox', [0, 0, W, H]).attr('height', H).attr('role', 'img').attr('aria-label', label || '');
  const done = (el, svg) => el.replaceChildren(svg.node(), el.querySelector(':scope > .tip') || document.createElement('span'));
  const rows = (id) => { const d = dash.data(id); if (d.status !== 'ok') return null; return Array.isArray(d.data) ? d.data : (d.data && d.data.rows) || []; };
  const fmtV = (v, unit, dp) => v == null || v === '' || isNaN(+v) ? '—' : unit === 'x' ? (+v).toFixed(1) + '×' : (+v).toFixed(dp == null ? (Math.abs(+v) < 10 ? 1 : 0) : dp) + '%';
  const yGrid = (svg, y, m, W, fmt, n) => svg.append('g').attr('class', 'grid').attr('transform', `translate(${m.l},0)`)
    .call(d3.axisLeft(y).ticks(n || 5).tickSize(-(W - m.l - m.r)).tickFormat(fmt)).call((g) => g.select('.domain').remove()).call(S1.axisStyle);

  // Early-warning rule, fixed before computing (research/step4_dashboard.md, section 2)
  const WATCHED = ['desktop', 'dbt', 'sec', 'github', 'hn'];
  dash.calc('sig_watch', {
    title: 'Early-warning status of tracked exhibits',
    description: "Databricks' share in the latest complete quarter against the previous quarter, the year-ago quarter and the low of the previous four quarters. Warning: below that low. Watch: below the previous or year-ago quarter. On track: neither.",
    inputs: ['sig_series'],
    fn: (series) => {
      const rs = Array.isArray(series) ? series : (series && series.rows) || [];
      return WATCHED.map((sig) => {
        const s = rs.filter((r) => r.signal === sig && r.entity === 'DBX').sort((a, b) => (a.quarter_end < b.quarter_end ? -1 : 1));
        if (s.length < 5) return null;
        const n = s.length - 1, v = +s[n].value, prev = +s[n - 1].value, ya = +s[n - 4].value;
        const low4 = Math.min(...s.slice(n - 4, n).map((r) => +r.value));
        const status = v < low4 ? 'Warning' : (v < prev || v < ya) ? 'Watch' : 'On track';
        return { signal: sig, fiscal_quarter: s[n].fiscal_quarter, share_pct: Math.round(v * 100) / 100, prev_quarter_pct: Math.round(prev * 100) / 100,
          year_ago_pct: Math.round(ya * 100) / 100, low_prev4_pct: Math.round(low4 * 100) / 100, status };
      }).filter(Boolean);
    }
  });
  dash.calc('sig_gap_fy23', {
    title: 'Average growth gap in FY23',
    description: "Mean of the median gap (Databricks' YoY log growth minus the peer average, log points) over the four FY23 quarters.",
    inputs: ['sig_target'],
    fn: (target) => { const rs = (Array.isArray(target) ? target : (target && target.rows) || []).filter((r) => String(r.fiscal_quarter).endsWith('FY23')); return rs.length ? Math.round(d3.mean(rs, (r) => +r.gap_p50) * 100) / 100 : null; }
  });
  dash.calc('sig_tests_total', {
    title: 'Number of tests used to choose signals',
    description: 'Sum of tests across the original protocol, the extended protocol and the 4-quarter test, excluding the diagnostic run.',
    inputs: ['sig_tests'],
    fn: (tests) => { const rs = Array.isArray(tests) ? tests : (tests && tests.rows) || []; return rs.filter((r) => r.used_to_choose === true || r.used_to_choose === 'true').reduce((a, r) => a + (+r.tests), 0); }
  });

  // small numbers in sentences and tiles: data-source, data-field, data-where, data-fmt (int, pct0, pct1, r2, r3, pp1)
  dash.draw('sv', (el) => {
    const src = el.getAttribute('data-source'), field = el.getAttribute('data-field'), fmt = el.getAttribute('data-fmt') || 'text';
    const d = dash.data(src);
    if (d.status !== 'ok') { el.textContent = '—'; return; }
    let v;
    if (!field) v = d.data;
    else {
      const rs = Array.isArray(d.data) ? d.data : (d.data && d.data.rows) || [];
      const conds = (el.getAttribute('data-where') || '').split('&').filter(Boolean).map((kv) => kv.split('=').map(decodeURIComponent));
      const r = rs.find((x) => conds.every(([k, val]) => String(x[k]) === val));
      v = r ? r[field] : null;
    }
    if (v == null || v === '') { el.textContent = '—'; return; }
    const n = +v;
    el.textContent = fmt === 'int' ? String(Math.round(n)) : fmt === 'pct0' ? Math.round(n) + '%' : fmt === 'pct1' ? n.toFixed(1) + '%'
      : fmt === 'r2' ? n.toFixed(2) : fmt === 'r3' ? n.toFixed(3) : fmt === 'pp1' ? n.toFixed(1) + ' pp' : String(v);
  });

  // 3a: Databricks YoY vs peers, and the gap with its 80% interval
  dash.draw('sig-gap', (el) => {
    const rs = rows('sig_target'); if (!rs) { S1.bad(el, dash.data('sig_target').status); return; }
    el.classList.remove('dash-skeleton');
    const d = rs.map((r) => ({ ...r, d: S1.date(r.quarter_end) }));
    const W = el.clientWidth, H = 320, m = { t: 16, r: W < 520 ? 52 : 70, b: 28, l: 40 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.d)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, Math.max(90, d3.max(d, (r) => +r.dbx_yoy_pct) * 1.05)]).range([H - m.b, m.t]);
    const svg = mk(W, H, "Databricks' rebuilt YoY growth, peers' revenue growth and the gap between them, by quarter");
    yGrid(svg, y, m, W, (v) => v + '%', 5);
    S1.yTitle(svg, 'Growth, year over year (%)');
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(W < 520 ? 4 : 7).tickFormat(d3.utcFormat('%Y'))).call(S1.axisStyle);
    svg.append('path').datum(d).style('fill', C(2)).style('opacity', 0.2).attr('d', d3.area().x((r) => x(r.d)).y0((r) => y(+r.gap_p10)).y1((r) => y(+r.gap_p90)));
    const L = [['dbx_yoy_pct', 0, 2.6, 'Databricks'], ['peer_yoy_pct', 1, 1.8, 'Peers'], ['gap_p50', 2, 2.2, 'Gap']];
    L.forEach(([k, ci, w]) => svg.append('path').datum(d).attr('fill', 'none').style('stroke', C(ci)).attr('stroke-width', w).attr('d', d3.line().x((r) => x(r.d)).y((r) => y(+r[k]))));
    const last = d[d.length - 1];
    L.forEach(([k, ci, , nm]) => svg.append('text').attr('x', x(last.d) + 6).attr('y', y(+last[k]) + 4).style('fill', C(ci)).style('font-weight', 600).text(Math.round(+last[k]) + (k === 'gap_p50' ? ' pts' : '%')));
    const t = S1.tip(el);
    const guide = svg.append('line').attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-reference)').attr('stroke-dasharray', '3 3').style('opacity', 0);
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', (e) => {
        const i = d3.bisector((r) => r.d).center(d, x.invert(d3.pointer(e)[0])); const r = d[i]; if (!r) return;
        guide.attr('x1', x(r.d)).attr('x2', x(r.d)).style('opacity', 1);
        t.show(e, [S1.line(r.fiscal_quarter), S1.line('Databricks ' + Math.round(+r.dbx_yoy_pct) + '%', '· peers ' + Math.round(+r.peer_yoy_pct) + '%'),
          S1.line('Gap ' + Math.round(+r.gap_p50) + ' pts', '(80%: ' + Math.round(+r.gap_p10) + '–' + Math.round(+r.gap_p90) + ')')]);
      }).on('pointerleave', () => { t.hide(); guide.style('opacity', 0); });
    done(el, svg);
  });

  // one signal: Databricks' share (bold) and any peers named in data-show
  dash.draw('sig-line', (el) => {
    const rs = rows('sig_series'); if (!rs) { S1.bad(el, dash.data('sig_series').status); return; }
    el.classList.remove('dash-skeleton');
    const sig = el.getAttribute('data-signal');
    const show = (el.getAttribute('data-show') || 'DBX').split(',');
    const all = rs.filter((r) => r.signal === sig && show.includes(r.entity)).map((r) => ({ ...r, d: S1.date(r.quarter_end), v: +r.value }));
    if (!all.length) { el.replaceChildren(); return; }
    const unit = all[0].unit;
    const W = el.clientWidth, H = +(el.getAttribute('data-h') || 220), m = { t: 14, r: W < 420 ? 44 : 52, b: 26, l: 40 };
    const x = d3.scaleUtc().domain(d3.extent(all, (r) => r.d)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(all, (r) => r.v) * 1.12]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => unit === 'x' ? v + '×' : v + '%', 4);
    S1.yTitle(svg, ({ npm: 'Databricks share of npm SQL package downloads (%)', pypi: 'Share of client-library downloads (%)', dbt: 'Share of dbt adapter downloads (%)', desktop: 'Share of desktop downloads (%)', github: 'Share of new public repositories (%)', hn: 'Share of Hacker News mentions (%)', sec: 'Share of SEC filers naming each vendor (%)', hnjobs: 'Share of Hacker News job posts (%)', trends: 'Share of search interest (%)', wiki: 'Views relative to the median company article (×)' }[sig] || (unit === 'x' ? 'Ratio (×)' : 'Share (%)')));
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(W < 420 ? 3 : 5).tickFormat(d3.utcFormat('%Y'))).call(S1.axisStyle);
    const by = d3.group(all, (r) => r.entity);
    show.slice().reverse().forEach((e) => {
      const pts = (by.get(e) || []).sort((a, b) => a.d - b.d); if (!pts.length) return;
      const isD = e === 'DBX';
      svg.append('path').datum(pts).attr('fill', 'none').style('stroke', C(ENT[e][1])).attr('stroke-width', isD ? 2.6 : 1.5).style('opacity', isD ? 1 : 0.85)
        .attr('d', d3.line().x((r) => x(r.d)).y((r) => y(r.v)));
      const l = pts[pts.length - 1];
      if (isD) { svg.append('circle').attr('cx', x(l.d)).attr('cy', y(l.v)).attr('r', 3.5).style('fill', C(0)); svg.append('text').attr('x', x(l.d) + 6).attr('y', y(l.v) + 4).style('fill', C(0)).style('font-weight', 600).text(fmtV(l.v, unit)); }
    });
    const t = S1.tip(el);
    const qs = Array.from(d3.group(all, (r) => r.quarter_end).entries()).map(([q, v]) => ({ d: S1.date(q), fq: v[0].fiscal_quarter, v })).sort((a, b) => a.d - b.d);
    const guide = svg.append('line').attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-reference)').attr('stroke-dasharray', '3 3').style('opacity', 0);
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', (e) => {
        const i = d3.bisector((r) => r.d).center(qs, x.invert(d3.pointer(e)[0])); const q = qs[i]; if (!q) return;
        guide.attr('x1', x(q.d)).attr('x2', x(q.d)).style('opacity', 1);
        t.show(e, [S1.line(q.fq), ...show.map((en) => { const r = q.v.find((z) => z.entity === en); return r ? S1.line(ENT[en][0], fmtV(r.v, unit)) : null; }).filter(Boolean)]);
      }).on('pointerleave', () => { t.hide(); guide.style('opacity', 0); });
    done(el, svg);
  });

  const pill = (txt) => { const p = document.createElement('span'); p.className = 'pill ' + (/^(On track|Passes)/.test(txt) ? 'good' : /^(Watch|Untestable)/.test(txt) ? 'warn' : /^(Warning|Fails)/.test(txt) ? 'bad' : ''); p.textContent = txt; return p; };
  const NAME = { desktop: 'PyPI desktop installs', dbt: 'dbt adapter share', sec: 'SEC filing mentions', github: 'GitHub new repositories', hn: 'Hacker News mentions' };

  dash.draw('sig-watch', (tb) => {
    const w = dash.data('sig_watch'); if (w.status !== 'ok' || !Array.isArray(w.data)) { tb.replaceChildren(); return; }
    tb.replaceChildren(...w.data.map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.signal);
      S1.cell(tr, NAME[r.signal] || r.signal); S1.cell(tr, r.fiscal_quarter);
      [r.share_pct, r.prev_quarter_pct, r.year_ago_pct, r.low_prev4_pct].forEach((v) => S1.cell(tr, fmtV(v, 'pct', 1), 'r'));
      S1.cell(tr, pill(r.status));
      return tr;
    }));
  });

  const n3 = (v) => v == null || v === '' ? '' : (+v).toFixed(3);
  const p0 = (v) => v == null || v === '' ? '' : Math.round(+v) + '%';
  dash.draw('sig-score', (tb) => {
    const rs = rows('sig_scorecard'); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.slice().sort((a, b) => a.tier_order - b.tier_order).map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
      const b = document.createElement('b'); b.textContent = r.signal; S1.cell(tr, b);
      S1.cell(tr, r.tier);
      S1.cell(tr, p0(r.orig_draws_improved_pct) + (r.orig_test_quarters ? ' (' + r.orig_test_quarters + ' q)' : ''), 'r');
      S1.cell(tr, n3(r.ext_ratio_qoq), 'r'); S1.cell(tr, n3(r.ext_ratio_yoy), 'r'); S1.cell(tr, p0(r.ext_dbx_draws_improved_pct), 'r');
      S1.cell(tr, n3(r.hz_ratio), 'r');
      S1.cell(tr, pill(r.result)); S1.cell(tr, r.caveat);
      return tr;
    }));
  });

  dash.draw('sig-evidence', (tb) => {
    const rs = rows('sig_evidence'); if (!rs) { tb.replaceChildren(); return; }
    const NM = { npm: 'npm SQL client share', pypi: 'PyPI client-library share (pip)', desktop: 'PyPI desktop installs share' };
    tb.replaceChildren(...rs.map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
      const b = document.createElement('b'); b.textContent = NM[r.id] || r.id; S1.cell(tr, b); S1.cell(tr, r.protocol);
      S1.cell(tr, n3(r.comps_ratio), 'r'); S1.cell(tr, String(r.comps_forecasts), 'r'); S1.cell(tr, r.comps_better, 'r');
      S1.cell(tr, p0(r.dbx_draws_improved_pct), 'r'); S1.cell(tr, (+r.dbx_mae_base_pp).toFixed(1) + ' → ' + (+r.dbx_mae_signal_pp).toFixed(1), 'r'); S1.cell(tr, String(r.dbx_test_quarters), 'r');
      return tr;
    }));
  });

  dash.draw('sig-tests', (tb) => {
    const rs = rows('sig_tests'); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.stage);
      S1.cell(tr, r.stage); S1.cell(tr, String(r.tests), 'r'); S1.cell(tr, r.passes == null ? '—' : String(r.passes), 'r'); S1.cell(tr, r.used_to_choose ? 'yes' : 'no (diagnostic)');
      return tr;
    }));
  });

  // open roles by function, stacked by region (Greenhouse snapshot)
  dash.draw('sig-roles', (el) => {
    const rs = rows('sig_roles'); if (!rs) { S1.bad(el, dash.data('sig_roles').status); return; }
    el.classList.remove('dash-skeleton');
    const fns = ['Go-to-market', 'R&D', 'G&A', 'Other'].filter((f) => rs.some((r) => r.function === f));
    const regs = ['USCA', 'EMEA', 'APAC', 'LATAM', 'Unspecified'].filter((g) => rs.some((r) => r.region === g));
    const table = fns.map((f) => { const o = { f }; regs.forEach((g) => { const r = rs.find((z) => z.function === f && z.region === g); o[g] = r ? +r.open_roles : 0; }); o.total = d3.sum(regs, (g) => o[g]); return o; });
    const W = el.clientWidth, bh = 30, m = { t: 6, r: 44, b: 6, l: 96 }, H = m.t + m.b + bh * fns.length;
    const x = d3.scaleLinear().domain([0, d3.max(table, (r) => r.total)]).range([m.l, W - m.r]);
    const y = d3.scaleBand().domain(fns).range([m.t, H - m.b]).padding(0.22);
    const svg = mk(W, H, 'Databricks open roles by function, split by region');
    svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).tickSize(0)).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
    const st = d3.stack().keys(regs)(table);
    const t = S1.tip(el);
    svg.append('g').selectAll('g').data(st).join('g').style('fill', (s, i) => C(i)).selectAll('rect').data((s) => s.map((p) => ({ p, key: s.key }))).join('rect')
      .attr('x', (d) => x(d.p[0])).attr('width', (d) => Math.max(0, x(d.p[1]) - x(d.p[0]))).attr('y', (d) => y(d.p.data.f)).attr('height', y.bandwidth())
      .on('pointerenter pointermove', (e, d) => t.show(e, [S1.line(d.p.data.f + ' · ' + d.key), S1.line(String(d.p.data[d.key]) + ' open roles', 'of ' + d.p.data.total)])).on('pointerleave', () => t.hide());
    svg.append('g').selectAll('text').data(table).join('text').attr('x', (r) => x(r.total) + 5).attr('y', (r) => y(r.f) + y.bandwidth() / 2 + 4).style('fill', 'var(--color-fg)').text((r) => r.total);
    done(el, svg);
  });

  // federal prime awards naming Databricks, by fiscal quarter
  dash.draw('sig-fed', (el) => {
    const rs = rows('sig_fed'); if (!rs) { S1.bad(el, dash.data('sig_fed').status); return; }
    el.classList.remove('dash-skeleton');
    const d = rs.filter((r) => r.quarter_end >= '2019-01-31').map((r) => ({ ...r, d: S1.date(r.quarter_end), v: +r.amount_usd / 1e6 }));
    const W = el.clientWidth, H = 220, m = { t: 12, r: 10, b: 26, l: 44 };
    const x = d3.scaleUtc().domain([S1.date('2019-01-01'), S1.date('2026-11-30')]).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(d, (r) => r.v) * 1.08 || 1]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, 'Federal prime contract awards naming Databricks by quarter, $M');
    yGrid(svg, y, m, W, (v) => '$' + v + 'M', 4);
    S1.yTitle(svg, 'Contract awards ($M)');
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(W < 420 ? 4 : 8).tickFormat(d3.utcFormat('%Y'))).call(S1.axisStyle);
    const bw = Math.max(2, (W - m.l - m.r) / 32 * 0.7);
    const t = S1.tip(el);
    svg.append('g').selectAll('rect').data(d).join('rect').attr('x', (r) => x(r.d) - bw / 2).attr('width', bw).attr('y', (r) => y(r.v)).attr('height', (r) => y(0) - y(r.v)).attr('rx', 1.5).style('fill', C(0))
      .on('pointerenter pointermove', (e, r) => t.show(e, [S1.line(r.fiscal_quarter), S1.line('$' + r.v.toFixed(1) + 'M', '· ' + r.n_awards + ' award' + (r.n_awards === 1 ? '' : 's'))])).on('pointerleave', () => t.hide());
    done(el, svg);
  });

  // platform totals by year: bars per platform (data-key names the column)
  dash.draw('sig-plat', (el) => {
    const rs = rows('sig_platform'); if (!rs) { S1.bad(el, dash.data('sig_platform').status); return; }
    el.classList.remove('dash-skeleton');
    const key = el.getAttribute('data-key');
    const f = { pypi_downloads: (v) => (v / 1e9).toFixed(0) + 'B', so_questions: (v) => (v / 1e3).toFixed(0) + 'k', wiki_monthly_views: (v) => (v / 1e9).toFixed(1) + 'B' }[key];
    const d = rs.filter((r) => r[key] != null);
    const W = el.clientWidth, bh = 20, m = { t: 2, r: 50, b: 2, l: 44 }, H = m.t + m.b + bh * d.length;
    const x = d3.scaleLinear().domain([0, d3.max(d, (r) => +r[key])]).range([m.l, W - m.r]);
    const y = d3.scaleBand().domain(d.map((r) => String(r.year))).range([m.t, H - m.b]).padding(0.2);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).tickSize(0).tickFormat((v) => v + (key === 'pypi_downloads' && d.find((r) => String(r.year) === v).pypi_partial_year ? '*' : ''))).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
    svg.append('g').selectAll('rect').data(d).join('rect').attr('x', m.l).attr('y', (r) => y(String(r.year))).attr('height', y.bandwidth()).attr('width', (r) => x(+r[key]) - m.l).attr('rx', 2).style('fill', C(0));
    svg.append('g').selectAll('text').data(d).join('text').attr('x', (r) => x(+r[key]) + 4).attr('y', (r) => y(String(r.year)) + y.bandwidth() / 2 + 4).style('fill', 'var(--color-fg)').text((r) => f(+r[key]));
    done(el, svg);
  });

  dash.draw('sig-left', (tb) => {
    const rs = rows('sig_leftout'); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.idea);
      const b = document.createElement('b'); b.textContent = r.idea; S1.cell(tr, b); S1.cell(tr, r.tells); S1.cell(tr, r.paid_only); S1.cell(tr, r.reason);
      return tr;
    }));
  });
})();
