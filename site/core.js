// Shared helpers, tabs, swatches, KPI tiles and the generic number drawing ("v"). Used by both tabs.
window.S1 = (function () {
  const fmtM = (v) => v == null || isNaN(v) ? '—' : (v >= 1000 ? '$' + (v / 1000).toFixed(1) + 'B' : '$' + Math.round(v) + 'M');
  const fmtB2 = (v) => v == null || isNaN(v) ? '—' : (Math.abs(v) >= 1000 ? '$' + (v / 1000).toFixed(2) + 'B' : '$' + Math.round(v) + 'M');
  const pct = (v) => v == null || v === '' || isNaN(+v) ? '—' : Math.round(+v) + '%';
  const date = (s) => new Date(String(s).slice(0, 10) + 'T00:00:00Z');
  const fmtD = d3.utcFormat('%b %Y');
  const fmtDay = d3.utcFormat('%b %-d, %Y');
  function tip(el) {
    let t = el.querySelector(':scope > .tip');
    if (!t) { t = document.createElement('div'); t.className = 'tip'; t.hidden = true; el.appendChild(t); }
    return {
      show(ev, nodes) {
        t.replaceChildren(...nodes); t.hidden = false;
        const r = el.getBoundingClientRect(); const w = t.offsetWidth, h = t.offsetHeight;
        let x = ev.clientX - r.left + 12, y = ev.clientY - r.top - h - 8;
        if (x + w > r.width) x = ev.clientX - r.left - w - 12;
        if (y < 0) y = ev.clientY - r.top + 14;
        t.style.left = Math.max(0, x) + 'px'; t.style.top = y + 'px';
      },
      hide() { t.hidden = true; }
    };
  }
  function line(b, rest) { const d = document.createElement('div'); const bb = document.createElement('b'); bb.textContent = b; d.append(bb, document.createTextNode(rest ? ' ' + rest : '')); return d; }
  function bad(el, st) { if (st === 'error') { const p = document.createElement('p'); p.className = 'muted small'; p.textContent = 'This chart could not load its data.'; el.replaceChildren(p); } else el.replaceChildren(); el.classList.toggle('dash-skeleton', st === 'loading'); }
  function axisStyle(g) { g.selectAll('text').style('fill', 'var(--cds-text-secondary)'); }
  function link(u) {
    u = String(u || '');
    if (!/^https?:\/\//.test(u)) { return document.createTextNode(u); }
    const a = document.createElement('a'); a.href = u; a.target = '_blank'; a.rel = 'noopener';
    a.textContent = (u.split('/')[2] || 'link').replace(/^www\./, ''); return a;
  }
  function cell(tr, v, cls) { const td = document.createElement('td'); if (cls) td.className = cls; if (v instanceof Node) td.append(v); else td.textContent = v == null ? '' : v; tr.append(td); return td; }
  // Step 2 dollar columns are stored in whole dollars (so marks agree with their cells); drawing code works in $M.
  // Same rules as USD in src/site/export_step2.py.
  const LEVEL = new Set(['floor', 'approx', 'fy_revenue', 'fy_revenue_floor']);
  const pre = (...p) => (r) => Object.keys(r).filter((k) => p.some((x) => k.startsWith(x)));
  const USD = {
    rebuild_q: pre('rr_p', 'trend_p', 'net_new_p', 'trend_net_new_p', 'net_new_ttm_p'),
    rebuild_m: () => ['p10', 'p50', 'p90', 'trend_p50'],
    rebuild_inputs: (r) => LEVEL.has(r.kind) ? ['value', 'p10', 'p50', 'p90'] : [],
    snow_test: () => ['actual', 'p10', 'p50', 'p90', 'input_value'],
    validation: (r) => r.unit === 'usd' ? ['value', 'baseline'] : [],
    sensitivity: () => ['rr_p50', 'net_new_p50'],
    guidance: () => ['guided', 'p10', 'p50', 'p90'],
    timing: () => ['disclosed', 'p10', 'p50', 'p90'],
    reconcile: () => ['provided', 'p10', 'p50', 'p90'],
    reconcile_sens: () => ['rr_p50_baseline', 'rr_p50_with_chart'],
    drv_nrr: pre('net_new_p', 'existing_min_p'),
    drv_customers: () => ['rebuilt_run_rate_p50', 'run_rate_per_customer_p50'],
    drv_lines: () => ['now', 'year_ago'],
    nowcast: pre('rr_p'),
  };
  const conv = new WeakMap();
  function rows(id) {
    const d = dash.data(id); if (d.status !== 'ok') return null;
    const raw = Array.isArray(d.data) ? d.data : (d.data && d.data.rows) || [];
    const f = USD[id]; if (!f) return raw;
    if (!conv.has(raw)) conv.set(raw, raw.map((r) => { const o = { ...r }; f(r).forEach((k) => { if (o[k] != null && o[k] !== '') o[k] = +o[k] / 1e6; }); return o; }));
    return conv.get(raw);
  }
  // axis titles: grows the drawing upward (and downward for an x title) so no chart margin has to change
  const yTitle = (svg, text, xtext) => {
    const vb = String(svg.attr('viewBox')).split(/[ ,]+/).map(Number), pt = 18, pb = xtext ? 16 : 0;
    svg.attr('viewBox', [vb[0], vb[1] - pt, vb[2], vb[3] + pt + pb].join(' ')).attr('height', +svg.attr('height') + pt + pb);
    const st = (t) => t.style('fill', 'var(--cds-text-secondary)').style('font-size', '11px').style('font-weight', 600);
    st(svg.append('text').attr('class', 'ytitle').attr('x', vb[0]).attr('y', vb[1] - 6).text(text));
    if (xtext) st(svg.append('text').attr('class', 'xtitle').attr('x', vb[0] + vb[2] - 4).attr('y', vb[1] + vb[3] + pb - 2).attr('text-anchor', 'end').text(xtext));
  };
  return { fmtM, fmtB2, pct, date, fmtD, fmtDay, tip, line, bad, axisStyle, link, cell, rows, yTitle };
})();

// colour swatches in legends and chips
dash.onData(() => {
  document.querySelectorAll('.s1 [data-sw]').forEach((s) => {
    const c = dash.colors[+s.getAttribute('data-sw')] || dash.colors[0];
    if (s.classList.contains('hollow')) s.style.borderColor = c; else s.style.background = c;
  });
});

// "Show workings": collapsed by height, not display, so charts inside keep their width
function openWk(el) { for (let w = el && el.closest('.wk'); w; w = w.parentElement && w.parentElement.closest('.wk')) { w.classList.add('open'); const b = w.querySelector(':scope > .wk-t'); if (b) b.setAttribute('aria-expanded', 'true'); } }
document.querySelector('.s1').addEventListener('click', (e) => {
  const b = e.target.closest('.wk-t'); if (!b) return;
  const w = b.parentElement, on = !w.classList.contains('open');
  w.classList.toggle('open', on); b.setAttribute('aria-expanded', String(on));
});

// tabs: <section role="tabpanel">, all but the open one hidden
(function () {
  const tabs = Array.from(document.querySelectorAll('.s1 [role="tab"]'));
  const open = (id, setLink) => {
    tabs.forEach((t) => {
      const on = t.getAttribute('aria-controls') === id;
      t.setAttribute('aria-selected', String(on));
      t.setAttribute('tabindex', on ? '0' : '-1');
      const p = document.getElementById(t.getAttribute('aria-controls'));
      if (p) p.hidden = !on;
    });
    if (setLink) dash.setLink(id);
  };
  tabs.forEach((t) => t.addEventListener('click', () => { open(t.getAttribute('aria-controls'), true); }));
  document.querySelector('.s1').addEventListener('click', (e) => {
    const l = e.target.closest('a[href^="#"]'); if (!l) return;
    const target = document.getElementById(l.getAttribute('href').slice(1)); if (!target) return;
    const panel = target.getAttribute('role') === 'tabpanel' ? target : target.closest('[role="tabpanel"]'); if (!panel) return;
    e.preventDefault(); if (panel.hidden) open(panel.id, true); openWk(target);
    setTimeout(() => target.scrollIntoView({ block: 'start' }), 60);
  });
  const h = (location.hash || '').slice(1);
  if (h) {
    const target = document.getElementById(h);
    const panel = target && (target.getAttribute('role') === 'tabpanel' ? target : target.closest('[role="tabpanel"]'));
    if (panel) { open(panel.id, false); openWk(target); if (target !== panel) setTimeout(() => target.scrollIntoView(), 300); }
  }
  // print every tab
  let was = null;
  window.addEventListener('beforeprint', () => { if (was) return; was = tabs.map((t) => t.getAttribute('aria-selected')); document.querySelectorAll('.s1 [role="tabpanel"]').forEach((p) => { p.hidden = false; }); });
  window.addEventListener('afterprint', () => { if (!was) return; const i = was.indexOf('true'); was = null; if (tabs[i]) open(tabs[i].getAttribute('aria-controls'), false); });
})();

// generic number: data-source, data-field, data-where ("a=b&c=d"), data-fmt
dash.draw('v', (el) => {
  const src = el.getAttribute('data-source'), field = el.getAttribute('data-field'), fmt = el.getAttribute('data-fmt') || 'text';
  const rs = S1.rows(src);
  if (!rs) { el.textContent = '—'; return; }
  const conds = (el.getAttribute('data-where') || '').split('&').filter(Boolean).map((kv) => kv.split('=').map(decodeURIComponent));
  const r = rs.find((x) => conds.every(([k, v]) => String(x[k]) === v));
  const v = r ? r[field] : null;
  if (v == null || v === '') { el.textContent = '—'; return; }
  const n = +v;
  el.textContent = fmt === 'usdB2' ? S1.fmtB2(n) : fmt === 'usdB' ? S1.fmtM(n) : fmt === 'usdM' ? '$' + Math.round(n) + 'M'
    : fmt === 'usdMraw' ? '$' + n.toFixed(1) + 'M' : fmt === 'pct' ? Math.round(n) + '%' : fmt === 'pct1' ? n.toFixed(1) + '%'
    : fmt === 'pct1s' ? (n > 0 ? '+' : '') + n.toFixed(1) + '%' : fmt === 'prob' ? Math.round(n * 100) + '%' : String(v);
});

// KPI tiles (tab 1)
function kpiVal(k) { const d = dash.data('kpis'); if (d.status !== 'ok') return null; const r = d.data.find((x) => x.kpi === k); return r ? +r.value : null; }
dash.draw('kpi-rr', (el) => { const v = kpiVal('run_rate'); el.textContent = v == null ? '—' : S1.fmtM(v); });
dash.draw('kpi-yoy', (el) => { const v = kpiVal('yoy'); el.textContent = v == null ? '—' : v + '%'; });
dash.draw('snow-last', (el) => { const d = dash.data('comps'); const r = d.status === 'ok' ? d.data.find((x) => x.ticker === 'SNOW' && x.end === '2026-10-31') : null; el.textContent = r ? Math.round(+r.yoy) + '%' : '—'; });
dash.draw('kpis', (el) => {
  const d = dash.data('kpis');
  el.classList.toggle('dash-skeleton', d.status === 'loading');
  if (d.status !== 'ok') { el.replaceChildren(); return; }
  const fmt = (r) => { const v = +r.value; const p = r.is_floor === 'True' ? '>' : '';
    if (r.unit === 'usd_m') return p + S1.fmtM(v); if (r.unit === 'pct') return p + v + '%'; return p + d3.format(',')(v); };
  el.replaceChildren(...d.data.map((r) => {
    const c = document.createElement('div'); c.className = 'kpi';
    const v = document.createElement('div'); v.className = 'v'; v.textContent = fmt(r);
    v.setAttribute('data-source', 'kpis'); v.setAttribute('data-field', r.unit === 'usd_m' ? 'usd' : 'value'); v.setAttribute('data-where', 'kpi=' + r.kpi);
    const l = document.createElement('div'); l.className = 'l'; l.textContent = r.label + ' · ' + S1.fmtD(S1.date(r.as_of));
    c.append(v, l); return c;
  }));
});

// event category chips (tab 1, 1f): listen and set aria-pressed only
(function () {
  const box = document.getElementById('ev-chips'); if (!box) return;
  const all = () => Array.from(box.querySelectorAll('[data-cat]')).map((b) => b.getAttribute('data-cat'));
  box.addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    const cats = all();
    let s = window.S1cats ? new Set(window.S1cats) : new Set(cats);
    if (b.hasAttribute('data-all')) s = new Set(cats);
    else {
      const c = b.getAttribute('data-cat');
      if (s.size === cats.length) s = new Set([c]); else if (s.has(c)) { s.delete(c); if (!s.size) s = new Set(cats); } else s.add(c);
    }
    window.S1cats = s.size === cats.length ? null : s;
    box.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x.hasAttribute('data-all') ? !window.S1cats : !window.S1cats || s.has(x.getAttribute('data-cat')))));
    dash.draw('ev-rev'); dash.draw('timeline');
  });
  const sel = document.getElementById('ev-src');
  if (sel) sel.addEventListener('change', () => { window.S1evSrc = sel.value; dash.draw('ev-rev'); });
  const sc = document.getElementById('rb-scale');
  if (sc) sc.addEventListener('change', () => { window.S1scale = sc.value; dash.draw('rb-path'); });
})();
