// Stand-in for the dashboard runtime the published artifacts use: serves the embedded datasets (window.DATA)
// and runs each registered draw. Every tab is drawn once at full width, then the inactive tabs are hidden.
(function () {
  window.__errors = [];
  const draws = {}, ons = [], CALC = {};
  window.dash = {
    colors: [0, 1, 2, 3, 4, 5, 6, 7].map((i) => 'var(--c' + i + ')'),
    calc(id, spec) { CALC[id] = spec; },
    data(id) {
      if (CALC[id]) {
        try { return { status: 'ok', data: CALC[id].fn(...CALC[id].inputs.map((k) => window.dash.data(k).data)) }; }
        catch (e) { window.__errors.push('calc ' + id + ': ' + e.message); return { status: 'error', data: null }; }
      }
      const d = (window.DATA || {})[id];
      if (!d) { window.__errors.push('missing dataset ' + id); return { status: 'missing', data: [] }; }
      return { status: 'ok', data: d, columns: Object.keys(d[0] || {}) };
    },
    draw(name, fn) { if (fn) { draws[name] = fn; return; } run(name); },
    onData(fn) { ons.push(fn); fn(); },
    setLink() {}, params() { return {}; }, setParams() {},
  };
  function run1(el, fn) {
    try { typeof fn === 'function' ? fn(el) : fn.update(el, fn.mount(el)); el.dataset.w = el.clientWidth; }
    catch (e) { window.__errors.push(el.getAttribute('data-draw') + ': ' + e.message); }
  }
  function run(name) {
    const fn = draws[name]; if (!fn) return;
    document.querySelectorAll('[data-draw="' + name + '"]').forEach((el) => { if (!el.closest('[hidden]')) run1(el, fn); });
  }
  const runAll = () => { ons.forEach((f) => f()); Object.keys(draws).forEach(run); };
  window.__boot = function () {
    runAll();
    document.querySelectorAll('[data-wash]').forEach((e) => { e.hidden = true; e.removeAttribute('data-wash'); });
    document.body.classList.remove('booting');
    if (location.hash) { const t = document.getElementById(location.hash.slice(1)); if (t) setTimeout(() => t.scrollIntoView(), 50); }
  };
  // redraw a visible chart whose width changed since it was drawn: on a real window resize, or when a tab drawn
  // at another width is shown again
  function refit() {
    for (const [name, fn] of Object.entries(draws)) document.querySelectorAll('[data-draw="' + name + '"]').forEach((el) => {
      if (el.closest('[hidden]') || el.dataset.w == null || el.clientWidth === 0) return;
      if (Math.abs(el.clientWidth - +el.dataset.w) > 30) run1(el, fn);
    });
  }
  let timer;
  window.addEventListener('resize', () => { clearTimeout(timer); timer = setTimeout(refit, 200); });
  new MutationObserver(() => { clearTimeout(timer); timer = setTimeout(refit, 60); })
    .observe(document.documentElement, { subtree: true, attributes: true, attributeFilter: ['hidden'] });
})();
