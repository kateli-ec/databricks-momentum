// Build the static website in docs/ from the dashboard sources in site/: a landing page, both dashboards,
// preview images and print PDFs. The dashboards run on a small stand-in for the artifact runtime
// (docs/assets/runtime.js) and read the same dataset files as the published artifacts, embedded per page.
//
// Usage (from the repository root):
//   npm --prefix tools install            # d3 and puppeteer-core
//   CHROME="/path/to/chrome" node tools/build_pages.js
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');
const SITE = path.join(ROOT, 'site');
const OUT = path.join(ROOT, 'docs');
const REPO_URL = 'https://github.com/kateli-ec/databricks-momentum';
const CHROME = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const ART = { 'https://claude.ai/artifact/5AU1hMpKjPqv2KCsiksWuV': '../investor/index.html', 'https://claude.ai/artifact/9GtZ77vvo1CKCWRo4ATy87': '../methods/index.html' };

const MODS = [path.join(__dirname, 'node_modules'), ...(process.env.NODE_PATH || '').split(':').filter(Boolean)];
// cache-busting stamp: GitHub Pages lets browsers keep files for 10 minutes, so each build gets new script and style URLs
const BUILD = Date.now().toString(36);
const d3path = MODS.map((m) => path.join(m, 'd3', 'dist', 'd3.min.js')).find((f) => fs.existsSync(f));
const d3src = fs.readFileSync(d3path, 'utf8');
const ctx = {}; require('vm').runInNewContext(d3src, ctx); const d3 = ctx.d3;

const rd = (p) => fs.readFileSync(p, 'utf8');
const rows = (p) => JSON.parse(rd(p)).rows;
const mk = (p) => fs.mkdirSync(p, { recursive: true });
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

// ---------- datasets ----------
function investorData() {
  const d = {};
  for (const f of fs.readdirSync(path.join(SITE, 'investor_data'))) if (f.endsWith('.json')) d[f.slice(0, -5)] = rows(path.join(SITE, 'investor_data', f));
  return d;
}
function methodsData() {
  const csv = { kpis: 'kpis', arr_q: 'arr_quarterly', segments: 'segments', comps: 'comps_quarterly', scale: 'growth_at_scale', events: 'events',
    competitors: 'competitors', product_lines: 'product_lines', price_skus: 'price_skus', tier_prices: 'tier_prices', retirement: 'retirement',
    matrix: 'competitive_matrix', peer: 'peer_runrate_annual', major_events: 'major_events' };
  const d = {};
  for (const [id, f] of Object.entries(csv)) {
    const r = d3.csvParse(rd(path.join(SITE, 'step1_data', f + '.csv')));
    r.forEach((x) => { for (const k in x) if (x[k] === '') x[k] = null; });
    d[id] = Array.from(r);
  }
  for (const dd of ['step2_data', 'step4_data']) for (const f of fs.readdirSync(path.join(SITE, dd))) if (f.endsWith('.json')) d[f.slice(0, -5)] = rows(path.join(SITE, dd, f));
  return d;
}

// ---------- shared shell ----------
const FAVICON = "data:image/svg+xml," + encodeURIComponent("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='7' fill='#1d1c1a'/><path d='M7 22 L13 15 L18 18 L25 9' fill='none' stroke='#f5f3ee' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/></svg>");
function topbar(active, up) {
  const a = (href, label, key) => `<a href="${up}${href}"${active === key ? ' class="on" aria-current="page"' : ''}>${label}</a>`;
  return `<header class="topbar"><div class="in">
<a class="brand" href="${up}index.html"><span class="mark" aria-hidden="true"></span>Databricks momentum</a>
<nav aria-label="Site">${a('investor/index.html', '<span class="lg">Investor dashboard</span><span class="sm">Investor</span>', 'investor')}${a('methods/index.html', 'Methods', 'methods')}${a('index.html#downloads', 'PDFs', 'pdf')}<a href="${REPO_URL}" class="gh">GitHub</a></nav>
</div></header>`;
}
function footer(up) {
  return `<footer class="site"><div class="in">
<span>Built from free public sources: company press releases, SEC filings, package downloads, GitHub and Hacker News.</span>
<span><a href="${REPO_URL}">Code and data</a> · <a href="${up}index.html#downloads">PDF versions</a></span>
</div></footer>`;
}
function head(title, desc, up) {
  return `<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title><meta name="description" content="${esc(desc)}">
<link rel="icon" href="${FAVICON}"><link rel="stylesheet" href="${up}assets/site.css?v=${BUILD}">`;
}

// ---------- dashboards ----------
function buildDash(kind) {
  const src = kind === 'investor' ? path.join(SITE, 'investor') : SITE;
  const outDir = path.join(OUT, kind); mk(outDir);
  let html = rd(path.join(src, 'index.html'));
  const scripts = [];
  html = html.replace(/<script src="([^"]+)"><\/script>\n?/g, (m, f) => { scripts.push(f); fs.copyFileSync(path.join(src, f), path.join(outDir, f)); return ''; });
  for (const [from, to] of Object.entries(ART)) html = html.split(`href="${from}" target="_blank" rel="noopener"`).join(`href="${to}"`).split(from).join(to);
  if (kind === 'investor') {
    html = html.replace(/Everyone who can open this dashboard can read its attached data files\. Repository: github\.com\/kateli-ec\/databricks-altdata\./,
      `Data files: <a href="${REPO_URL}/tree/main/site/investor_data">site/investor_data/</a> in the <a href="${REPO_URL}">repository</a>.`);
  }
  html = html.replace(/ hidden>/g, ' data-wash>');            // draw every tab at full width, then hide the inactive ones
  const data = kind === 'investor' ? investorData() : methodsData();
  fs.writeFileSync(path.join(outDir, 'data.js'), 'window.DATA = ' + JSON.stringify(data) + ';\n');
  const title = kind === 'investor' ? 'Databricks: revenue momentum and outlook · Investor dashboard' : 'Databricks: Methods dashboard';
  const desc = kind === 'investor' ? 'Where Databricks run-rate is now, where it will be by January 2027, what drives it and what to watch.'
    : 'How the run-rate history was rebuilt, how each alternative-data signal tested, and how the forecast model was chosen.';
  const page = `<!doctype html><html lang="en"><head>${head(title, desc, '../')}
<script src="../assets/d3.min.js"></script><script src="data.js?v=${BUILD}"></script><script src="../assets/runtime.js?v=${BUILD}"></script>
</head><body class="booting dash-page ${kind}">
${topbar(kind, '../')}
<main class="dash" id="dash-root">
${html}
</main>
<div class="boot" aria-hidden="true">Loading charts…</div>
${footer('../')}
${scripts.map((f) => `<script src="${f}?v=${BUILD}"></script>`).join('\n')}
<script>window.__boot();</script>
</body></html>`;
  fs.writeFileSync(path.join(outDir, 'index.html'), page);
}

// ---------- landing page ----------
function buildLanding() {
  const iv = investorData();
  const H = (id) => iv.iv_headline.find((r) => r.id === id);
  const F = (id) => iv.iv_facts.find((r) => r.id === id).value;
  const B = (m) => '$' + (m / 1000).toFixed(2) + 'B';
  const P = (v) => Math.round(v) + '%';
  const now = H('Q2 FY27'), oct = H('Q3 FY27-Base'), jan = H('Q4 FY27-Base'), rec = H('record');
  const val = rows(path.join(SITE, 'step2_data', 'validation.json'));
  const snow = val.find((r) => r.test === 'snow_level');
  const disc = rows(path.join(SITE, 'step2_data', 'rebuild_inputs.json')).length;   // the statements the rebuild uses
  const kpi = (v, l) => `<div class="tile"><div class="v">${v}</div><div class="l">${l}</div></div>`;
  const card = (key, title, text, bullets) => `<article class="dcard">
<a class="shot" href="${key}/index.html"><img src="assets/${key}.png" alt="Preview of the ${title}" loading="lazy" width="1240" height="760"></a>
<div class="body"><h3><a href="${key}/index.html">${title}</a></h3><p>${text}</p><ul>${bullets.map((b) => `<li>${b}</li>`).join('')}</ul>
<div class="actions"><a class="btn" href="${key}/index.html">Open dashboard <span aria-hidden="true">→</span></a><a class="btn ghost" href="pdf/databricks-${key}-dashboard.pdf">PDF</a></div></div>
</article>`;
  const page = `<!doctype html><html lang="en"><head>${head('Databricks: revenue momentum and outlook', 'An alternative-data package and run-rate forecast for Databricks, built from free public sources.', '')}</head>
<body class="landing">
${topbar('home', '')}
<main>
<section class="hero"><div class="in">
<p class="eyebrow">Alternative data and a run-rate forecast · data to October 31 2026</p>
<h1>Databricks is <em>decelerating gently</em> from a record pace</h1>
<p class="lede">Run-rate growth slows from ${P(now.yoy_pct)} in July 2026 to about ${P(jan.yoy_pct)} by January 2027, with run-rate near ${B(jan.rr)}. The base case needs about ${B(jan.net_new)} added per quarter, at or just above the July record, so the slowdown is mostly the larger base.</p>
<div class="tiles">
${kpi(B(now.rr), `Run-rate, July 2026 · up ${P(now.yoy_pct)} (rebuilt)`)}
${kpi(B(rec.net_new), 'Added in the quarter to July 2026, a record')}
${kpi(B(oct.rr), `Base case, October 2026 · up ${P(oct.yoy_pct)}`)}
${kpi(B(jan.rr), `Base case, January 2027 · up ${P(jan.yoy_pct)}`)}
</div>
</div></section>

<section class="dashes"><div class="in">
<h2>Two dashboards</h2>
<div class="dgrid">
${card('investor', 'Investor dashboard', 'The answer for a deal team: the call, why growth lasts, what would change our view, and why to trust the numbers.',
    ['The call: run-rate now, October and January, and three cases', 'Growth drivers: retention, new products, share gains', 'What to watch: five readings with thresholds fixed in advance'])}
${card('methods', 'Methods dashboard', 'The workings for a technical reader: how the history was rebuilt, how every signal tested and how the model was chosen.',
    ['The run-rate rebuild and its validation', `${F('tests')} alternative-data tests and their results`, 'The model contest and its back-tests'])}
</div>
</div></section>

<section class="how"><div class="in">
<h2>How it was built</h2>
<div class="cols">
<div><span class="num">1</span><h3>Free public signals</h3><p>Package downloads, desktop installs, dbt adapters, GitHub, Hacker News, SEC filings that name Databricks, and its job board, each mapped to the business driver it should reflect. ${F('tests')} tests, all out of sample and without look-ahead. One signal helped at the margin, so signals monitor the call rather than drive it.</p></div>
<div><span class="num">2</span><h3>A rebuilt run-rate history</h3><p>Databricks is private and states its run-rate as rounded floors at irregular dates. We drew 4,000 monthly histories consistent with all ${disc} statements it re-read and with annual revenue. Tested on Snowflake, where the truth is known, the method was off by ${(+snow.value).toFixed(1)}% on average${snow.baseline != null ? `, against ${(+snow.baseline).toFixed(1)}% for straight lines through the statements` : ''}.</p></div>
<div><span class="num">3</span><h3>A model chosen by back-test</h3><p>Six forecasting models were scored on how well they would have forecast ${F('refclass_companies')} listed software companies at the same stage (${F('refclass_cases')} one-quarter cases). The rule for picking the winner was written before the scores were seen; the base case is the median of the six. Ranges are widened until back-tests catch the outcome about 80% of the time.</p></div>
</div>
</div></section>

<section class="dl" id="downloads"><div class="in">
<h2>PDF versions</h2>
<div class="dlrow">
<a class="dlcard" href="pdf/databricks-investor-dashboard.pdf"><span class="ext">PDF</span><span><b>Investor dashboard</b><small>All four tabs, print layout</small></span></a>
<a class="dlcard" href="pdf/databricks-methods-dashboard.pdf"><span class="ext">PDF</span><span><b>Methods dashboard</b><small>All tabs with workings expanded</small></span></a>
<a class="dlcard" href="${REPO_URL}"><span class="ext">Code</span><span><b>Repository</b><small>Code, data snapshots, tests, decision log</small></span></a>
</div>
<p class="note">This public version leaves out the revenue chart supplied confidentially with the case. It was only ever a check on the rebuild, never a model input.</p>
</div></section>
</main>
${footer('')}
</body></html>`;
  fs.writeFileSync(path.join(OUT, 'index.html'), page);
}

// ---------- assets ----------
function buildAssets() {
  mk(path.join(OUT, 'assets'));
  fs.writeFileSync(path.join(OUT, 'assets', 'd3.min.js'), d3src);
  fs.copyFileSync(path.join(__dirname, 'site.css'), path.join(OUT, 'assets', 'site.css'));
  fs.copyFileSync(path.join(__dirname, 'runtime.js'), path.join(OUT, 'assets', 'runtime.js'));
  fs.writeFileSync(path.join(OUT, '.nojekyll'), '');
}

// ---------- render checks, previews and PDFs ----------
async function render() {
  const puppeteer = require(require.resolve('puppeteer-core', { paths: MODS }));
  const b = await puppeteer.launch({ executablePath: CHROME, headless: 'new', args: ['--no-sandbox', '--allow-file-access-from-files'] });
  mk(path.join(OUT, 'pdf'));
  const report = {};
  for (const kind of ['investor', 'methods']) {
    const p = await b.newPage(); await p.setViewport({ width: 1240, height: 760, deviceScaleFactor: 1 });
    const errs = []; p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
    await p.goto('file://' + path.join(OUT, kind, 'index.html'), { waitUntil: 'load' });
    await p.waitForFunction(() => !document.body.classList.contains('booting'), { timeout: 30000 });
    await new Promise((r) => setTimeout(r, 800));
    report[kind] = await p.evaluate(() => ({ errors: (window.__errors || []).slice(0, 10),
      unfilled: Array.from(document.querySelectorAll('[data-draw="v"],[data-draw="sv"]')).filter((e) => e.textContent.trim() === '—').length,
      empty: Array.from(document.querySelectorAll('[data-draw]')).filter((e) => !e.closest('[hidden]') && e.textContent.trim() === '' && !e.querySelector('svg,canvas')).map((e) => e.getAttribute('data-draw')).slice(0, 10) }));
    report[kind].pageErrors = errs.slice(0, 10);
    const y0 = await p.evaluate((k) => { const e = k === 'investor' ? document.querySelector('#call h2') : document.querySelector('#title');
      return Math.max(0, e.getBoundingClientRect().top + window.scrollY - (k === 'investor' ? 24 : 40)); }, kind);
    await p.evaluate(() => { document.querySelector('.topbar').style.display = 'none'; });
    await p.screenshot({ path: path.join(OUT, 'assets', kind + '.png'), clip: { x: 0, y: y0 - 56, width: 1240, height: 760 } });
    await p.evaluate(() => { document.querySelector('.topbar').style.display = ''; });
    // print: every tab, workings expanded
    await p.evaluate(() => { window.dispatchEvent(new Event('beforeprint')); document.querySelectorAll('.wk').forEach((w) => w.classList.add('open')); });
    await new Promise((r) => setTimeout(r, 500));
    await p.pdf({ path: path.join(OUT, 'pdf', `databricks-${kind}-dashboard.pdf`), format: 'Letter', printBackground: true, scale: 0.72,
      margin: { top: '0.45in', bottom: '0.5in', left: '0.4in', right: '0.4in' }, displayHeaderFooter: true,
      headerTemplate: '<span></span>', footerTemplate: `<div style="font-size:8px;color:#888;width:100%;padding:0 0.4in;display:flex;justify-content:space-between;font-family:Helvetica,Arial,sans-serif"><span>Databricks · ${kind === 'investor' ? 'Investor' : 'Methods'} dashboard · ${REPO_URL.replace('https://', '')}</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>` });
    await p.close();
  }
  const p = await b.newPage(); await p.setViewport({ width: 1280, height: 900 });
  await p.goto('file://' + path.join(OUT, 'index.html'), { waitUntil: 'load' });
  await p.screenshot({ path: path.join(process.env.CHECK_DIR || require('os').tmpdir(), 'landing_check.png'), fullPage: true });
  await b.close();
  console.log(JSON.stringify(report, null, 1));
}

(async () => {
  fs.rmSync(OUT, { recursive: true, force: true }); mk(OUT);
  buildAssets(); buildDash('investor'); buildDash('methods'); buildLanding();
  await render();
  console.log('built', execSync(`du -sh "${OUT}"`).toString().trim());
})();
