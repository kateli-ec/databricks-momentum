// Shared helpers, tabs, swatches and the generic number drawing ("v"). Dollar fields in the iv_* datasets are in $M.
window.S1 = (function () {
  const fmtM = (v) => v == null || isNaN(v) ? '—' : (Math.abs(v) >= 1000 ? '$' + (v / 1000).toFixed(1) + 'B' : '$' + Math.round(v) + 'M');
  const fmtB2 = (v) => v == null || isNaN(v) ? '—' : (Math.abs(v) >= 1000 ? '$' + (v / 1000).toFixed(2) + 'B' : '$' + Math.round(v) + 'M');
  const pct = (v) => v == null || v === '' || isNaN(+v) ? '—' : Math.round(+v) + '%';
  const date = (s) => new Date(String(s).slice(0, 10) + 'T00:00:00Z');
  const fmtD = d3.utcFormat('%b %Y');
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
  function axisStyle(g) { g.selectAll('text').style('fill', 'var(--cds-text-secondary)'); g.selectAll('.domain, .tick line').style('stroke', 'var(--cds-chart-axis)'); }
  function link(u) {
    u = String(u || '');
    if (!/^https?:\/\//.test(u)) { return document.createTextNode(u); }
    const a = document.createElement('a'); a.href = u; a.target = '_blank'; a.rel = 'noopener';
    a.textContent = (u.split('/')[2] || 'link').replace(/^www\./, ''); return a;
  }
  function cell(tr, v, cls) { const td = document.createElement('td'); if (cls) td.className = cls; if (v instanceof Node) td.append(v); else td.textContent = v == null ? '' : v; tr.append(td); return td; }
  function rows(id) { const d = dash.data(id); if (d.status !== 'ok') return null; return Array.isArray(d.data) ? d.data : (d.data && d.data.rows) || []; }
  function status(id) { return dash.data(id).status; }
  return { fmtM, fmtB2, pct, date, fmtD, tip, line, bad, axisStyle, link, cell, rows, status };
})();

// colour swatches in legends
dash.onData(() => {
  document.querySelectorAll('.s1 [data-sw]').forEach((s) => {
    const c = dash.colors[+s.getAttribute('data-sw')] || dash.colors[0];
    if (s.classList.contains('hollow') || s.classList.contains('ln') || s.classList.contains('out')) s.style.borderColor = c; else s.style.background = c;
  });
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
    window.dispatchEvent(new Event('resize'));
  };
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => open(t.getAttribute('aria-controls'), true));
    t.addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      const n = tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length]; n.focus(); open(n.getAttribute('aria-controls'), true);
    });
  });
  document.addEventListener('click', (e) => {
    const a = e.target.closest && e.target.closest('.s1 [data-tab]'); if (!a) return;
    e.preventDefault(); open(a.getAttribute('data-tab'), true); window.scrollTo(0, 0);
  });
  const h = (location.hash || '').slice(1);
  if (h) {
    const target = document.getElementById(h);
    const panel = target && (target.getAttribute('role') === 'tabpanel' ? target : target.closest('[role="tabpanel"]'));
    if (panel) { open(panel.id, false); if (target !== panel) setTimeout(() => target.scrollIntoView(), 300); }
  }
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
    : fmt === 'pct' ? Math.round(n) + '%' : fmt === 'pct1' ? n.toFixed(1) + '%' : fmt === 'num1' ? n.toFixed(1) : fmt === 'num2' ? n.toFixed(2)
    : fmt === 'int' ? d3.format(',')(Math.round(n)) : fmt === 'p' ? (n < 0.001 ? '< 0.001' : n.toFixed(n < 0.01 ? 4 : 2)) : String(v);
});
