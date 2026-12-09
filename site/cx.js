// Tab 3, Step 3b: growth split, customer counts, cost structure, signal-to-driver map, customer groups,
// validation and the archive. Scripts fill only data-draw elements; the HTML holds the text.
(function () {
  const C = (i) => dash.colors[i];
  const ENT = { DBX: ['Databricks', 0], SNOW: ['Snowflake', 1], BQ: ['BigQuery', 2], MDB: ['MongoDB', 3], DDOG: ['Datadog', 4], ESTC: ['Elastic', 5], CFLT: ['Confluent', 6], RS: ['Redshift', 7] };
  const mk = (W, H, label) => d3.create('svg').attr('viewBox', [0, 0, W, H]).attr('height', H).attr('role', 'img').attr('aria-label', label || '');
  const done = (el, svg) => el.replaceChildren(svg.node(), el.querySelector(':scope > .tip') || document.createElement('span'));
  const rows = (id) => { const d = dash.data(id); if (d.status !== 'ok') return null; return Array.isArray(d.data) ? d.data : (d.data && d.data.rows) || []; };
  const yGrid = (svg, y, m, W, fmt, n) => svg.append('g').attr('class', 'grid').attr('transform', `translate(${m.l},0)`)
    .call(d3.axisLeft(y).ticks(n || 5).tickSize(-(W - m.l - m.r)).tickFormat(fmt)).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
  const xAxis = (svg, x, H, m, W) => svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(W < 460 ? 4 : 7).tickFormat(d3.utcFormat('%Y'))).call(S1.axisStyle);
  const pct = (v, dp) => v == null || v === '' || isNaN(+v) ? '—' : (+v).toFixed(dp == null ? 0 : dp) + '%';
  const pts = (v) => v == null || v === '' || isNaN(+v) ? '—' : Math.round(+v) + ' pts';
  const num = (v) => v == null || v === '' || isNaN(+v) ? '—' : d3.format(',')(Math.round(+v));
  const pill = (txt) => { const p = document.createElement('span'); p.className = 'pill ' + (/^Passes$/.test(txt) ? 'good' : /^(Passes as|Passes on|Watch)/.test(txt) ? 'warn' : /^Fails/.test(txt) ? 'bad' : ''); p.textContent = txt; return p; };
  const BOUNDSYM = { floor: '≥ ', ceiling: '≤ ', approx: '≈ ', exact: '' };
  const bold = (t) => { const b = document.createElement('b'); b.textContent = t; return b; };

  // Growth split for one company: bars = existing-customer part (NRR - 1), dots = total growth;
  // the gap between them is the new-customer part. Bounds are marked on the bar.
  dash.draw('cx-decomp', (el) => {
    const rs = rows('cx_decomp'); if (!rs) { S1.bad(el, dash.data('cx_decomp').status); return; }
    el.classList.remove('dash-skeleton');
    const ent = el.getAttribute('data-entity');
    const from = el.getAttribute('data-from') || '2020-01-01';
    const d = rs.filter((r) => r.entity === ent && r.period_end >= from).map((r) => ({ ...r, d: S1.date(r.period_end) })).sort((a, b) => a.d - b.d);
    if (!d.length) { el.replaceChildren(); return; }
    const W = el.clientWidth, H = +(el.getAttribute('data-h') || 240), m = { t: 14, r: 14, b: 26, l: 40 };
    const x = d3.scaleBand().domain(d.map((r) => r.period_end)).range([m.l, W - m.r]).padding(0.25);
    const hi = d3.max(d, (r) => Math.max(+r.growth_p90_pct || +r.growth_pct, +r.existing_pts));
    const lo = Math.min(0, d3.min(d, (r) => +r.growth_pct));
    const y = d3.scaleLinear().domain([lo, hi * 1.1]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v + '%', 4);
    S1.yTitle(svg, 'Points of year-over-year growth');
    const years = d.filter((r, i) => i === 0 || r.period_end.slice(0, 4) !== d[i - 1].period_end.slice(0, 4));
    const few = d.length <= 8, lab = (v) => d3.utcFormat("%b '%y")(S1.date(v));
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickValues(few ? d.map((r) => r.period_end) : years.map((r) => r.period_end)).tickFormat((v) => few ? lab(v) : v.slice(0, 4)).tickSize(0)).call(S1.axisStyle).call((g) => g.select('.domain').remove());
    const t = S1.tip(el);
    const g = svg.append('g');
    g.selectAll('rect.e').data(d).join('rect').attr('x', (r) => x(r.period_end)).attr('width', x.bandwidth()).attr('y', (r) => y(+r.existing_pts)).attr('height', (r) => y(0) - y(+r.existing_pts))
      .attr('rx', 1.5).style('fill', C(1)).style('opacity', (r) => r.existing_bound === 'exact' || r.existing_bound === 'approx' ? 0.85 : 0.45);
    g.selectAll('line.w').data(d.filter((r) => r.growth_p10_pct != null && r.growth_p10_pct !== r.growth_p90_pct)).join('line')
      .attr('x1', (r) => x(r.period_end) + x.bandwidth() / 2).attr('x2', (r) => x(r.period_end) + x.bandwidth() / 2)
      .attr('y1', (r) => y(+r.growth_p10_pct)).attr('y2', (r) => y(+r.growth_p90_pct)).style('stroke', C(0)).attr('stroke-width', 1.5);
    g.selectAll('circle').data(d).join('circle').attr('cx', (r) => x(r.period_end) + x.bandwidth() / 2).attr('cy', (r) => y(+r.growth_pct)).attr('r', Math.min(4, Math.max(2.5, x.bandwidth() / 3))).style('fill', C(0));
    if (d.length <= 8) g.selectAll('text.b').data(d.filter((r) => r.existing_bound === 'floor')).join('text').attr('x', (r) => x(r.period_end) + x.bandwidth() / 2).attr('y', (r) => y(+r.existing_pts) + 14)
      .attr('text-anchor', 'middle').style('fill', 'var(--color-fg)').style('font-size', '11px').text((r) => '≥' + Math.round(+r.existing_pts));
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', (e) => {
        const px = d3.pointer(e)[0]; const r = d.find((z) => px >= x(z.period_end) - x.step() * x.padding() / 2 && px < x(z.period_end) + x.bandwidth() + x.step() * x.padding() / 2); if (!r) return;
        t.show(e, [S1.line(r.label), S1.line('Growth ' + pct(r.growth_pct), r.growth_p10_pct != null && r.growth_p10_pct !== r.growth_p90_pct ? '(80%: ' + pct(r.growth_p10_pct) + '–' + pct(r.growth_p90_pct) + ')' : ''),
          S1.line('NRR ' + BOUNDSYM[r.nrr_bound] + Math.round(+r.nrr_pct) + '%', '→ existing ' + BOUNDSYM[r.existing_bound] + pts(r.existing_pts)),
          S1.line('New customers ' + BOUNDSYM[r.new_bound] + pts(r.new_pts), '(' + pct(r.new_share_pct) + ' of growth)')]);
      }).on('pointerleave', () => t.hide());
    done(el, svg);
  });

  dash.draw('cx-decomp-sum', (tb) => {
    const rs = rows('cx_decomp_summary'); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.entity);
      S1.cell(tr, bold(r.company)); S1.cell(tr, String(r.quarters), 'r'); S1.cell(tr, pct(r.growth_pct), 'r');
      const bd = /bound/.test(r.nrr_basis || '');
      S1.cell(tr, (bd ? '≥ ' : '') + pts(r.existing_pts), 'r'); S1.cell(tr, (bd ? '≤ ' : '') + pts(r.new_pts), 'r');
      S1.cell(tr, (bd ? '≤ ' : '') + pct(r.new_share_pct), 'r'); S1.cell(tr, r.nrr_basis);
      return tr;
    }));
  });

  dash.draw('cx-large', (tb) => {
    const rs = rows('cx_large'); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.entity);
      S1.cell(tr, bold(r.company)); S1.cell(tr, r.period); S1.cell(tr, r.large_threshold);
      S1.cell(tr, num(r.large_then) + ' → ' + num(r.large_now), 'r'); S1.cell(tr, pct(r.large_growth_pct), 'r');
      S1.cell(tr, pct(r.total_growth_pct), 'r'); S1.cell(tr, pct(r.revenue_growth_pct), 'r'); S1.cell(tr, r.basis);
      return tr;
    }));
  });

  // Peers' NRR over time; exact values joined by a line, bounds as open markers; Databricks floors
  dash.draw('cx-nrr', (el) => {
    const rs = rows('cx_decomp'); if (!rs) { S1.bad(el, dash.data('cx_decomp').status); return; }
    el.classList.remove('dash-skeleton');
    const d = rs.filter((r) => r.period_end >= '2020-01-01').map((r) => ({ ...r, d: S1.date(r.period_end), v: +r.nrr_pct }));
    const W = el.clientWidth, H = 260, m = { t: 14, r: W < 460 ? 64 : 78, b: 26, l: 40 };
    const x = d3.scaleUtc().domain([S1.date('2020-01-01'), S1.date('2026-12-31')]).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([100, d3.max(d, (r) => r.v) + 5]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v + '%', 5); xAxis(svg, x, H, m, W);
    S1.yTitle(svg, 'Net revenue retention (%)');
    const t = S1.tip(el);
    const by = d3.group(d, (r) => r.entity);
    const ends = [];
    by.forEach((p, e) => {
      p.sort((a, b) => a.d - b.d);
      const ci = ENT[e][1];
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(ci)).attr('stroke-width', e === 'DBX' ? 2.4 : 1.6).attr('stroke-dasharray', e === 'SNOW' ? null : '4 3')
        .attr('d', d3.line().x((r) => x(r.d)).y((r) => y(r.v)));
      svg.append('g').selectAll('circle').data(p).join('circle').attr('cx', (r) => x(r.d)).attr('cy', (r) => y(r.v)).attr('r', 3)
        .style('fill', (r) => r.nrr_bound === 'exact' || r.nrr_bound === 'approx' ? C(ci) : 'var(--color-bg)').style('stroke', C(ci)).attr('stroke-width', 1.4)
        .on('pointerenter pointermove', (ev, r) => t.show(ev, [S1.line(ENT[e][0] + ' · ' + r.label), S1.line('NRR ' + BOUNDSYM[r.nrr_bound] + Math.round(r.v) + '%', r.nrr_bound === 'floor' ? '(stated as a floor)' : r.nrr_bound === 'ceiling' ? '(stated as a ceiling)' : '')]))
        .on('pointerleave', () => t.hide());
      ends.push({ e, ci, y: y(p[p.length - 1].v), x: x(p[p.length - 1].d) });
    });
    ends.sort((a, b) => a.y - b.y); for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 12) ends[i].y = ends[i - 1].y + 12;
    ends.forEach((o) => svg.append('text').attr('x', W - m.r + 6).attr('y', o.y + 4).style('fill', C(o.ci)).style('font-weight', o.e === 'DBX' ? 600 : 500).style('font-size', '11px').text(ENT[o.e][0]));
    done(el, svg);
  });

  // Cost structure: latest period per comp (TTM where filed, else last fiscal year)
  dash.draw('cx-costs', (tb) => {
    const rs = rows('cx_costs'); if (!rs) { tb.replaceChildren(); return; }
    const latest = Array.from(d3.group(rs, (r) => r.entity).values()).map((v) => v.slice().sort((a, b) => (a.end < b.end ? -1 : 1)).pop()).sort((a, b) => b.revenue_usd_m - a.revenue_usd_m);
    tb.replaceChildren(...latest.map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.entity);
      S1.cell(tr, bold(r.company)); S1.cell(tr, r.label); S1.cell(tr, '$' + d3.format(',')(Math.round(r.revenue_usd_m)) + 'M', 'r'); S1.cell(tr, pct(r.revenue_growth_pct), 'r');
      ['gross_margin_pct', 'snm_pct', 'rnd_pct', 'gna_pct', 'op_margin_gaap_pct', 'sbc_pct', 'op_margin_ex_sbc_pct', 'fcf_margin_pct'].forEach((k) => S1.cell(tr, pct(r[k]), 'r'));
      return tr;
    }));
  });

  dash.draw('cx-costs-dbx', (tb) => {
    const rs = rows('cx_dbx_costs'); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
      S1.cell(tr, r.statement_date || ''); S1.cell(tr, r.measure); S1.cell(tr, bold(r.shown)); S1.cell(tr, r.period); S1.cell(tr, r.speaker);
      return tr;
    }));
  });

  // One cost ratio by fiscal year, one line per comp (data-field)
  dash.draw('cx-ratio', (el) => {
    const rs = rows('cx_costs'); if (!rs) { S1.bad(el, dash.data('cx_costs').status); return; }
    el.classList.remove('dash-skeleton');
    const f = el.getAttribute('data-field');
    const d = rs.filter((r) => r.period === 'FY' && r[f] != null && r.end >= '2019-01-01').map((r) => ({ ...r, d: S1.date(r.end), v: +r[f] }));
    const W = el.clientWidth, H = 220, m = { t: 12, r: W < 460 ? 64 : 76, b: 26, l: 40 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.d)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain(d3.extent(d, (r) => r.v)).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v + '%', 4); xAxis(svg, x, H, m, W);
    S1.yTitle(svg, 'Gross margin (%)');
    const t = S1.tip(el);
    const ends = [];
    d3.group(d, (r) => r.entity).forEach((p, e) => {
      p.sort((a, b) => a.d - b.d); const ci = ENT[e][1];
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(ci)).attr('stroke-width', 1.8).attr('d', d3.line().x((r) => x(r.d)).y((r) => y(r.v)));
      svg.append('g').selectAll('circle').data(p).join('circle').attr('cx', (r) => x(r.d)).attr('cy', (r) => y(r.v)).attr('r', 2.6).style('fill', C(ci))
        .on('pointerenter pointermove', (ev, r) => t.show(ev, [S1.line(r.company + ' · ' + r.label), S1.line(pct(r.v, 1))])).on('pointerleave', () => t.hide());
      ends.push({ e, ci, y: y(p[p.length - 1].v) });
    });
    ends.sort((a, b) => a.y - b.y); for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 12) ends[i].y = ends[i - 1].y + 12;
    ends.forEach((o) => svg.append('text').attr('x', W - m.r + 6).attr('y', o.y + 4).style('fill', C(o.ci)).style('font-size', '11px').text(ENT[o.e][0]));
    done(el, svg);
  });

  dash.draw('cx-drivers', (tb) => {
    const rs = rows('cx_drivers'); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.map((r, i) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
      S1.cell(tr, i === 0 || rs[i - 1].driver !== r.driver ? bold(r.driver) : '');
      S1.cell(tr, r.signal); S1.cell(tr, r.source); S1.cell(tr, r.role); S1.cell(tr, r.evidence); S1.cell(tr, r.caveat);
      return tr;
    }));
  });

  // Customer groups: one share per source, Databricks bold plus named peers (data-src, data-field, data-show)
  dash.draw('cx-groups', (el) => {
    const rs = rows('cx_groups'); if (!rs) { S1.bad(el, dash.data('cx_groups').status); return; }
    el.classList.remove('dash-skeleton');
    const src = el.getAttribute('data-src'), f = el.getAttribute('data-field'), show = (el.getAttribute('data-show') || 'DBX').split(',');
    const d = rs.filter((r) => r.source === src && show.includes(r.entity) && r[f] != null && r.quarter_end >= (el.getAttribute('data-from') || '2020-01-31')).map((r) => ({ ...r, d: S1.date(r.quarter_end), v: +r[f] }));
    const W = el.clientWidth, H = +(el.getAttribute('data-h') || 220), m = { t: 12, r: W < 460 ? 48 : 56, b: 26, l: 40 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.d)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, (d3.max(d, (r) => r.v) || 1) * 1.12]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v + '%', 4); xAxis(svg, x, H, m, W);
    S1.yTitle(svg, ({ sec: 'Share of all relationships named in SEC filings (%)', hn: 'Share of employer–platform mentions (%)', stories: 'Share of new customer stories (%)' }[el.getAttribute('data-src')]) || 'Share (%)');
    const by = d3.group(d, (r) => r.entity);
    show.slice().reverse().forEach((e) => {
      const p = (by.get(e) || []).sort((a, b) => a.d - b.d); if (!p.length) return;
      const isD = e === 'DBX';
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(ENT[e][1])).attr('stroke-width', isD ? 2.6 : 1.5).attr('d', d3.line().x((r) => x(r.d)).y((r) => y(r.v)));
      const l = p[p.length - 1];
      if (isD) { svg.append('circle').attr('cx', x(l.d)).attr('cy', y(l.v)).attr('r', 3.5).style('fill', C(0)); svg.append('text').attr('x', x(l.d) + 6).attr('y', y(l.v) + 4).style('fill', C(0)).style('font-weight', 600).text(pct(l.v)); }
    });
    const t = S1.tip(el);
    const qs = Array.from(d3.group(d, (r) => r.quarter_end).entries()).map(([q, v]) => ({ d: S1.date(q), fq: v[0].fiscal_quarter, v })).sort((a, b) => a.d - b.d);
    const guide = svg.append('line').attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-reference)').attr('stroke-dasharray', '3 3').style('opacity', 0);
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', (e) => {
        const i = d3.bisector((r) => r.d).center(qs, x.invert(d3.pointer(e)[0])); const q = qs[i]; if (!q) return;
        guide.attr('x1', x(q.d)).attr('x2', x(q.d)).style('opacity', 1);
        const dbx = q.v.find((z) => z.entity === 'DBX');
        t.show(e, [S1.line(q.fq), ...show.map((en) => { const r = q.v.find((z) => z.entity === en); return r ? S1.line(ENT[en][0], pct(r.v)) : null; }).filter(Boolean),
          dbx ? S1.line('Databricks companies', dbx.active + ' active · ' + dbx.new + ' new · ' + dbx.retained + ' retained · ' + dbx.lapsed + ' lapsed') : null].filter(Boolean));
      }).on('pointerleave', () => { t.hide(); guide.style('opacity', 0); });
    done(el, svg);
  });

  dash.draw('cx-4a', (tb) => {
    const rs = rows('cx_validate_4a'); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
      S1.cell(tr, r.source); S1.cell(tr, r.pair); S1.cell(tr, r.pooled_spearman == null ? '—' : (+r.pooled_spearman).toFixed(2), 'r'); S1.cell(tr, r.comps_positive, 'r'); S1.cell(tr, String(r.points), 'r'); S1.cell(tr, pill(r.result));
      return tr;
    }));
  });

  dash.draw('cx-4b', (tb) => {
    const rs = rows('cx_validate_4b'); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
      S1.cell(tr, r.source); S1.cell(tr, r.signal); S1.cell(tr, r.best_spec); S1.cell(tr, (+r.best_ratio).toFixed(3), 'r'); S1.cell(tr, r.best_comps_better, 'r');
      S1.cell(tr, r.dbx_draws_improved_pct == null ? '—' : pct(r.dbx_draws_improved_pct) + ' (' + r.dbx_test_quarters + ' q)', 'r');
      S1.cell(tr, r.horizon_ratio == null ? '—' : (+r.horizon_ratio).toFixed(3), 'r'); S1.cell(tr, pill(r.result));
      return tr;
    }));
  });

  dash.draw('cx-archive', (tb) => {
    const rs = rows('cx_archive'); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
      S1.cell(tr, bold(r.item)); S1.cell(tr, r.driver); S1.cell(tr, r.step); S1.cell(tr, r.why);
      return tr;
    }));
  });
  // Databricks Asset Bundles on GitHub: owners active and starting per quarter (counts)
  dash.draw('cx-bundles', (el) => {
    const rs = rows('cx_bundles'); if (!rs) { S1.bad(el, dash.data('cx_bundles').status); return; }
    el.classList.remove('dash-skeleton');
    const L = [['bundle_owners_active_all', 0, 'Owners active', 2.4], ['bundle_owners_starting_all', 2, 'Owners starting', 1.6], ['bundle_owners_active_Organization', 3, 'Organisations active', 1.6]];
    const d = rs.filter((r) => L.some((l) => l[0] === r.metric)).map((r) => ({ ...r, d: S1.date(r.quarter_end), v: +r.value }));
    const W = el.clientWidth, H = 220, m = { t: 12, r: W < 460 ? 44 : 52, b: 26, l: 44 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.d)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(d, (r) => r.v) * 1.1]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => d3.format(',')(v), 4); xAxis(svg, x, H, m, W);
    S1.yTitle(svg, 'Public GitHub owners');
    L.forEach(([k, ci, , w]) => { const p = d.filter((r) => r.metric === k).sort((a, b) => a.d - b.d); if (!p.length) return;
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(ci)).attr('stroke-width', w).attr('d', d3.line().x((r) => x(r.d)).y((r) => y(r.v)));
      const l = p[p.length - 1]; svg.append('text').attr('x', x(l.d) + 5).attr('y', y(l.v) + 4).style('fill', C(ci)).style('font-size', '11px').style('font-weight', 600).text(d3.format(',')(l.v)); });
    const t = S1.tip(el);
    const qs = Array.from(d3.group(d, (r) => r.quarter_end).entries()).map(([q, v]) => ({ d: S1.date(q), fq: v[0].fiscal_quarter, v })).sort((a, b) => a.d - b.d);
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', (e) => { const i = d3.bisector((r) => r.d).center(qs, x.invert(d3.pointer(e)[0])); const q = qs[i]; if (!q) return;
        t.show(e, [S1.line(q.fq), ...L.map(([k, , nm]) => { const r = q.v.find((z) => z.metric === k); return r ? S1.line(nm, d3.format(',')(r.v)) : null; }).filter(Boolean)]); })
      .on('pointerleave', () => t.hide());
    done(el, svg);
  });
  // ---- Step 4 close-out ----
  const ORDER = ['DBX', 'SNOW', 'MDB', 'DDOG', 'ESTC', 'CFLT'];
  const zf = (a) => { const m = d3.mean(a), sd = d3.deviation(a) || 1; return (v) => (v - m) / sd; };
  const rtxt = (r) => r == null ? 'r n/a' : 'r = ' + (r < 0 ? '−' : '') + Math.abs(r).toFixed(2);

  // Signal growth against revenue growth relative to peers, standardised per company, one panel per company
  dash.draw('cx-sigrev', (el) => {
    const rs = rows('cx_sigrev'), st = rows('cx_sigrev_r'); if (!rs || !st) { S1.bad(el, dash.data('cx_sigrev').status); return; }
    el.classList.remove('dash-skeleton');
    const fam = el.getAttribute('data-family');
    const spec = st.find((r) => r.id === fam + '-SPEC') || {};
    const d = rs.filter((r) => r.family === fam);
    const W = el.clientWidth, cols = W < 560 ? 1 : W < 900 ? 2 : 3, gap = 12, pw = (W - gap * (cols - 1)) / cols, H = 150, m = { t: 22, r: 8, b: 20, l: 8 };
    const wrap = document.createElement('div'); wrap.style.display = 'grid'; wrap.style.gridTemplateColumns = `repeat(${cols}, 1fr)`; wrap.style.gap = gap + 'px';
    const t = S1.tip(el);
    ORDER.forEach((e) => {
      const p = d.filter((r) => r.entity === e).map((r) => ({ ...r, dt: S1.date(r.quarter_end) })).sort((a, b) => a.dt - b.dt);
      if (p.length < 4) return;
      const zx = zf(p.map((r) => r.x)), zy = zf(p.map((r) => r.y));
      const x = d3.scaleUtc().domain(d3.extent(p, (r) => r.dt)).range([m.l, pw - m.r]);
      const all = p.flatMap((r) => [zx(r.x), zy(r.y)].concat(r.y_p10 != null ? [zy(r.y_p10), zy(r.y_p90)] : []));
      const y = d3.scaleLinear().domain(d3.extent(all)).nice().range([H - m.b, m.t]);
      const svg = mk(pw, H, ENT[e][0] + ': signal and revenue growth, standardised');
      const sr = st.find((r) => r.id === fam + '-' + e);
      svg.append('text').attr('x', m.l).attr('y', 13).style('fill', 'var(--color-fg)').style('font-weight', 600).style('font-size', '12px').text(ENT[e][0]);
      svg.append('text').attr('x', pw - m.r).attr('y', 13).attr('text-anchor', 'end').style('fill', 'var(--cds-text-secondary)').style('font-size', '11px').text(rtxt(sr && sr.r) + ' · ' + p.length + ' qtrs');
      svg.append('line').attr('x1', m.l).attr('x2', pw - m.r).attr('y1', y(0)).attr('y2', y(0)).style('stroke', 'var(--cds-chart-grid)');
      svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(3).tickFormat(d3.utcFormat('%Y'))).call(S1.axisStyle);
      if (e === 'DBX') svg.append('path').datum(p.filter((r) => r.y_p10 != null)).style('fill', 'var(--color-fg)').style('opacity', 0.1).attr('d', d3.area().x((r) => x(r.dt)).y0((r) => y(zy(r.y_p10))).y1((r) => y(zy(r.y_p90))));
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', 'var(--color-fg)').attr('stroke-width', 1.6).attr('stroke-dasharray', '4 3').attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(zy(r.y))));
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(0)).attr('stroke-width', 2).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(zx(r.x))));
      svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', pw - m.l - m.r).attr('height', H - m.t - m.b).style('fill', 'transparent')
        .on('pointermove', (ev) => { const i = d3.bisector((r) => r.dt).center(p, x.invert(d3.pointer(ev)[0])); const r = p[i]; if (!r) return;
          t.show(ev, [S1.line(ENT[e][0] + ' · ' + r.fiscal_quarter), S1.line('Signal growth', (r.x >= 0 ? '+' : '−') + Math.abs(r.x).toFixed(1) + ' log pts'), S1.line('Revenue growth vs peers', (r.y >= 0 ? '+' : '−') + Math.abs(r.y).toFixed(1) + ' log pts')]); })
        .on('pointerleave', () => t.hide());
      const cell = document.createElement('div'); cell.appendChild(svg.node()); wrap.appendChild(cell);
    });
    el.replaceChildren(wrap, el.querySelector(':scope > .tip') || document.createElement('span'));
  });

  // Pooled scatter: signal growth against revenue growth relative to peers, comps plus Databricks
  dash.draw('cx-sigscatter', (el) => {
    const rs = rows('cx_sigrev'), st = rows('cx_sigrev_r'); if (!rs || !st) { S1.bad(el, dash.data('cx_sigrev').status); return; }
    el.classList.remove('dash-skeleton');
    const fam = el.getAttribute('data-family');
    const d = rs.filter((r) => r.family === fam);
    const W = el.clientWidth, H = 260, m = { t: 14, r: 12, b: 34, l: 48 };
    const qx = d3.quantile(d.map((r) => Math.abs(r.x)).sort(d3.ascending), 0.97) || 1, qy = d3.quantile(d.map((r) => Math.abs(r.y)).sort(d3.ascending), 0.97) || 1;
    const x = d3.scaleLinear().domain([-qx, qx]).nice().range([m.l, W - m.r]).clamp(true), y = d3.scaleLinear().domain([-qy, qy]).nice().range([H - m.b, m.t]).clamp(true);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v, 4);
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(5)).call(S1.axisStyle);
    svg.append('text').attr('x', W - m.r).attr('y', H - 4).attr('text-anchor', 'end').style('fill', 'var(--cds-text-secondary)').style('font-size', '11px').text('Signal growth, log points →');
    svg.append('text').attr('x', m.l).attr('y', m.t - 2).style('fill', 'var(--cds-text-secondary)').style('font-size', '11px').text('↑ Revenue growth vs peers, log points');
    const t = S1.tip(el);
    svg.append('g').selectAll('circle').data(d.slice().sort((a, b) => (a.entity === 'DBX') - (b.entity === 'DBX'))).join('circle').attr('cx', (r) => x(r.x)).attr('cy', (r) => y(r.y))
      .attr('r', (r) => r.entity === 'DBX' ? 4.5 : 3).style('fill', (r) => C(ENT[r.entity][1])).style('opacity', (r) => r.entity === 'DBX' ? 0.95 : 0.6)
      .on('pointerenter pointermove', (ev, r) => t.show(ev, [S1.line(ENT[r.entity][0] + ' · ' + r.fiscal_quarter), S1.line('Signal ' + r.x.toFixed(1), '· revenue vs peers ' + r.y.toFixed(1))])).on('pointerleave', () => t.hide());
    const pc = st.find((r) => r.id === fam + '-COMPS'), pd = st.find((r) => r.id === fam + '-DBX');
    svg.append('text').attr('x', W - m.r).attr('y', m.t + 10).attr('text-anchor', 'end').style('fill', 'var(--color-fg)').style('font-size', '12px').text('Comps pooled ' + rtxt(pc && pc.r) + ' · Databricks ' + rtxt(pd && pd.r));
    done(el, svg);
  });

  dash.draw('cx-signcheck', (tb) => {
    const rs = rows('cx_signcheck'); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.map((r) => {
      const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id);
      S1.cell(tr, r.signal); S1.cell(tr, r.target + (r.lead ? ', lead ' + r.lead : ', same quarter')); S1.cell(tr, r.comps_coef_sign, 'r');
      S1.cell(tr, r.dbx_expected_sign_pct == null ? '—' : pct(r.dbx_expected_sign_pct), 'r');
      S1.cell(tr, pill(/^Expected sign on comps and/.test(r.verdict) ? 'Passes' : /Opposite sign on comps$/.test(r.verdict) ? 'Fails: ' + r.verdict.toLowerCase() : 'Watch: ' + r.verdict.toLowerCase()));
      return tr;
    }));
  });

  // Linux versus laptop: Databricks' share of matched customer tooling (connector + dbt adapter) of three vendors
  dash.draw('cx-osplit', (el) => {
    const rs = rows('cx_osplit'); if (!rs) { S1.bad(el, dash.data('cx_osplit').status); return; }
    el.classList.remove('dash-skeleton');
    const d = rs.filter((r) => r.entity === 'DBX').map((r) => ({ ...r, dt: S1.date(r.quarter_end) }));
    const W = el.clientWidth, H = 230, m = { t: 12, r: 60, b: 26, l: 40 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.dt)).range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, d3.max(d, (r) => r.share_pct) * 1.15]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    yGrid(svg, y, m, W, (v) => v + '%', 4); xAxis(svg, x, H, m, W);
    S1.yTitle(svg, 'Databricks share of downloads (%)');
    [['Linux', 0, 'Linux (servers, pipelines)'], ['Desktop', 2, 'Windows and macOS']].forEach(([k, ci, nm]) => {
      const p = d.filter((r) => r.system === k).sort((a, b) => a.dt - b.dt);
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(ci)).attr('stroke-width', k === 'Linux' ? 2.4 : 1.8).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.share_pct)));
      const l = p[p.length - 1]; svg.append('text').attr('x', x(l.dt) + 5).attr('y', y(l.share_pct) + 4).style('fill', C(ci)).style('font-size', '11px').style('font-weight', 600).text(pct(l.share_pct, 1));
    });
    const t = S1.tip(el);
    const qs = Array.from(d3.group(rs.map((r) => ({ ...r, dt: S1.date(r.quarter_end) })), (r) => r.quarter_end).values()).sort((a, b) => a[0].dt - b[0].dt);
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', (ev) => { const i = d3.bisector((v) => v[0].dt).center(qs, x.invert(d3.pointer(ev)[0])); const v = qs[i]; if (!v) return;
        const g = (sys, e) => v.find((r) => r.system === sys && r.entity === e);
        t.show(ev, [S1.line(v[0].fiscal_quarter), ...['Linux', 'Desktop'].map((sys) => S1.line(sys === 'Linux' ? 'Linux' : 'Windows + macOS', ['DBX', 'SNOW', 'BQ'].map((e) => ENT[e][0] + ' ' + pct(g(sys, e) && g(sys, e).share_pct)).join(' · ')))]); })
      .on('pointerleave', () => t.hide());
    done(el, svg);
  });

  // Product mix: Databricks package downloads by product line, indexed (log scale) and share
  dash.draw('cx-mix', (el) => {
    const rs = rows('cx_mix'); if (!rs) { S1.bad(el, dash.data('cx_mix').status); return; }
    el.classList.remove('dash-skeleton');
    const f = el.getAttribute('data-field') || 'index', logy = f === 'index';
    const d = rs.filter((r) => r[f] != null && (!logy || r.quarter_end >= '2025-01-31')).map((r) => ({ ...r, dt: S1.date(r.quarter_end), v: +r[f] }));
    const W = el.clientWidth, H = 230, m = { t: 12, r: 96, b: 26, l: 44 };
    const x = d3.scaleUtc().domain(d3.extent(d, (r) => r.dt)).range([m.l, W - m.r]);
    const y = logy ? d3.scaleLog().domain([d3.min(d, (r) => r.v) * 0.8, d3.max(d, (r) => r.v) * 1.2]).range([H - m.b, m.t]) : d3.scaleLinear().domain([0, d3.max(d, (r) => r.v) * 1.1]).nice().range([H - m.b, m.t]);
    const svg = mk(W, H, el.getAttribute('aria-label'));
    svg.append('g').attr('class', 'grid').attr('transform', `translate(${m.l},0)`).call((logy ? d3.axisLeft(y).tickValues([50, 100, 200, 500, 1000, 2000, 5000, 10000].filter((v) => v >= y.domain()[0] && v <= y.domain()[1])) : d3.axisLeft(y).ticks(4)).tickSize(-(W - m.l - m.r)).tickFormat(logy ? d3.format('~s') : (v) => v + '%')).call((g) => g.select('.domain').remove()).call(S1.axisStyle);
    S1.yTitle(svg, logy ? 'Downloads, indexed to Q4 FY25 = 100 (log scale)' : 'Share of Databricks downloads (%)');
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(W < 460 ? 3 : 6).tickFormat(d3.utcFormat("%b '%y"))).call(S1.axisStyle);
    const LC = { 'AI': 0, 'SQL and BI': 1, 'Platform tooling': 3 };
    const ends = [];
    d3.group(d, (r) => r.line).forEach((p, line) => { p.sort((a, b) => a.dt - b.dt);
      svg.append('path').datum(p).attr('fill', 'none').style('stroke', C(LC[line])).attr('stroke-width', 2).attr('d', d3.line().x((r) => x(r.dt)).y((r) => y(r.v)));
      const l = p[p.length - 1]; ends.push({ line, y: y(l.v), v: l.v }); });
    ends.sort((a, b) => a.y - b.y); for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 12) ends[i].y = ends[i - 1].y + 12;
    ends.forEach((o) => svg.append('text').attr('x', W - m.r + 6).attr('y', o.y + 4).style('fill', C(LC[o.line])).style('font-size', '11px').style('font-weight', 600).text(o.line + ' ' + (logy ? Math.round(o.v) : pct(o.v))));
    const t = S1.tip(el);
    const qs = Array.from(d3.group(d, (r) => r.quarter_end).values()).sort((a, b) => a[0].dt - b[0].dt);
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', (ev) => { const i = d3.bisector((v) => v[0].dt).center(qs, x.invert(d3.pointer(ev)[0])); const v = qs[i]; if (!v) return;
        t.show(ev, [S1.line(v[0].fiscal_quarter), ...v.map((r) => S1.line(r.line, d3.format(',')(r.downloads) + ' downloads · ' + pct(r.share_pct) + ' of Databricks' + (r.yoy_pct != null ? ' · ' + (r.yoy_pct >= 0 ? '+' : '') + Math.round(r.yoy_pct) + '% YoY' : '')))]); })
      .on('pointerleave', () => t.hide());
    done(el, svg);
  });

  const simpleTable = (name, src, cells) => dash.draw(name, (tb) => { const rs = rows(src); if (!rs) { tb.replaceChildren(); return; }
    tb.replaceChildren(...rs.map((r) => { const tr = document.createElement('tr'); tr.setAttribute('data-key', r.id); cells(r).forEach(([v, c]) => S1.cell(tr, v, c)); return tr; })); });
  simpleTable('cx-findings', 'cx_findings', (r) => [[bold(r.topic)], [r.finding], [r.confidence], [r.evidence], [r.goes_to]]);
  simpleTable('cx-tests', 'cx_tests', (r) => [[bold(r.test)], [r.rule], [r.tests == null ? '—' : String(r.tests), 'r'], [r.passes == null ? '—' : String(r.passes), 'r'], [r.note]]);
  simpleTable('cx-paid', 'cx_paid', (r) => [[String(r.priority), 'r'], [bold(r.dataset)], [r.question], [r.why]]);
})();
