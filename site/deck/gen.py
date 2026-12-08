import json, html
import os
HERE=os.path.dirname(os.path.abspath(__file__))
SITE=os.path.dirname(HERE)
IV=os.path.join(SITE,'investor_data')+'/'
os.chdir(HERE)
L=lambda n: json.load(open(IV+n+'.json'))['rows']
H={r['id']:r for r in L('iv_headline')}; hist=L('iv_history'); fan=L('iv_fan'); disc=L('iv_disclosures')
con={r['id']:r for r in L('iv_contest')}; sig=L('iv_signals'); mon={r['id']:r for r in L('iv_monitors')}
ad={(r['signal'],r['entity'],r['quarter_end']):r['value'] for r in L('iv_adoption')}
why={r['id']:r for r in L('iv_why')}; split={r['id']:r for r in L('iv_split')}; comps={r['id']:r for r in L('iv_comps')}
facts={r['id']:r['value'] for r in L('iv_facts')}; scl=L('iv_scale'); prr=L('iv_peer_rr'); mix={r['id']:r for r in L('iv_mix')}
paid=json.load(open(os.path.join(SITE,'step4_data')+'/'+'cx_paid.json'))['rows']
large=[r for r in json.load(open(os.path.join(SITE,'step4_data')+'/'+'cx_large.json'))['rows'] if r['entity']=='DBX'][0]
B=lambda v: f"${v/1000:.2f}B" if v>=1000 else f"${round(v)}M"
B1=lambda v: f"${v/1000:.1f}B"
P=lambda v: f"{round(v)}%"
e=html.escape
HL=' class="hl"'
import re
def fixdisc(t):
    t=t.replace(' (scorecard)','')
    t=re.sub(r'Headline >\$([0-9.]+)B or more, or growth >([0-9]+)%', r'“Surpasses $\1B” or higher, or growth above \2%', t)
    t=re.sub(r'Headline >\$([0-9.]+)B or lower, or growth >([0-9]+)% or lower', r'“Surpasses $\1B” or lower, or growth of \2% or less', t)
    return t
DARK,LIGHT,PANEL,ACC,BLUE,ORANGE,BODY,MUTED='#14213D','#F7F5F0','#ECE7DC','#B83D0B','#2F5FD0','#D9480F','#3B4658','#5D6676'
def W(id,body,notes,cls='light',src=None):
    foot=f'<p class="source">{src}</p>' if src else ''
    open(f'project/slides/{id}.html','w').write(f'<section id="{id}" class="{cls}{" foot" if src else ""}" data-transition="fade">\n{body}\n{foot}\n<aside>{html.escape(notes,quote=False)}</aside>\n</section>\n')

# ---------- cover ----------
W('cover',f'''<p class="eyebrow on-dark">Alternative data and ARR forecast · December 2026</p>
<h1 class="cover-title">Databricks: growth cools slightly from a record pace</h1>
<p class="cover-sub">Run-rate of about {B(H['Q4 FY27-Base']['rr'])} by January 31 2027, up {P(H['Q4 FY27-Base']['yoy_pct'])} year over year</p>
<p class="cover-meta">Built from free public data · forecast as of December 6 2026 · investor and analyst dashboards behind every number</p>''',
'Answer first: growth cools slightly, it does not stall. The rest of the deck shows how we know, how sure we are, and what would change the view.','dark')

# ---------- 1. call ----------
rows=[('Bear (10th percentile)','Q3 FY27-Bear','Q4 FY27-Bear'),('Downside: lead fades like peers','Q3 FY27-Lead fades like peers','Q4 FY27-Lead fades like peers'),('Base: median of six models','Q3 FY27-Base','Q4 FY27-Base'),('Growth holds at July pace','Q3 FY27-Growth holds','Q4 FY27-Growth holds'),('Bull (90th percentile)','Q3 FY27-Bull','Q4 FY27-Bull')]
sc={r['id']:r for r in L('iv_scen')}
tr=''.join(f'<tr{HL if "Base" in a else ""}><td>{a}</td><td>{B(sc[o]["rr"])} · {P(sc[o]["yoy_pct"])}</td><td>{B(sc[j]["rr"])} · {P(sc[j]["yoy_pct"])}</td></tr>' for a,o,j in rows)
W('call',f'''<p class="eyebrow">1 · The call</p>
<h2>Growth cools slightly from 83%; run-rate reaches about {B1(H['Q4 FY27-Base']['rr'])} by January</h2>
<div class="split">
<div class="col-wide">
<table class="t28"><tr><th style="width:44%">Case</th><th>Oct 31 2026 (nowcast)</th><th>Jan 31 2027</th></tr>{tr}</table>
<p class="note">Run-rate · YoY growth. July 2027, extrapolated: {B1(sc['Q2 FY28-Lead fades like peers']['rr'])}–{B1(sc['Q2 FY28-Base']['rr'])} (downside to base).</p>
</div>
<div class="col-narrow stack">
<div class="card"><h3>Momentum is at a record</h3><p>{B(H['record']['net_new'])} of run-rate added in the quarter to July; growth up four quarters running.</p></div>
<div class="card"><h3>Existing customers drive it</h3><p>Retention above 140%; AI and warehousing each above $1.4B of run-rate.</p></div>
<div class="card"><h3>Fast growers usually cool</h3><p>The base case beat “growth holds” on {facts['refclass_companies']} peers (p = {con['p_vs_B1']['rc_mae_h1']:.4f}).</p></div>
</div></div>''',
f"Base case C2 is the median of six simple models. Bear and bull are the 10th and 90th percentiles of the widened (calibrated) range. Confidence: one quarter ahead, mean absolute error of {con['C2']['rc_mae_h1']:.2f} log points on the reference class against {con['B1']['rc_mae_h1']:.2f} for growth holds; on Databricks’ own history {con['C2']['dbx_mae_h1']:.2f} against {con['B1']['dbx_mae_h1']:.2f}, a tie.",
src='Sources: Databricks releases; rebuilt run-rate; model contest on 36 listed software companies. Investor dashboard, Forecast page.')

# ---------- 2. approach ----------
val={r['test']:r for r in json.load(open(os.path.join(SITE,'step2_data')+'/'+'validation.json'))['rows']}
steps=[('1','Understand the business','How Databricks charges, competes and discloses','Usage pricing; floors, not exact figures','Peer group of five listed comps'),
 ('2','Rebuild the revenue history',f'Fit every company statement as worded; test on Snowflake ({val["snow_level"]["value"]:.1f}% error vs {val["snow_level"]["baseline"]:.1f}% naive)','Trust the method only where truth is known','4,000 plausible monthly histories'),
 ('3','Test the free data',f'{facts["tests"]} tests, rules written before the data; chosen on peers, checked on Databricks','Require the expected direction (sign check)','No signal in the model; signals become monitors'),
 ('4','Forecast and choose',f'Six simple models scored on {facts["refclass_companies"]} listed software companies','A pre-set rule picks the model, not us','Base case: median of six'),
 ('5','Monitor','Five readings with thresholds fixed on Dec 6, before the October release','Decide in advance what proves us wrong','What would change the view')]
cards=''.join(f'<div class="step"><p class="stepn">{n}</p><h3>{t}</h3><p class="stepdo">{d}</p><p class="stepj"><b>Judgement:</b> {j}</p><p class="stepout">→ {o}</p></div>' for n,t,d,j,o in steps)
W('approach',f'''<p class="eyebrow">2 · How we got there</p>
<h2>We rebuilt the numbers, tested the free data honestly, and let a contest pick the model</h2>
<div class="row5">{cards}</div>
<p class="note">Each step’s output is the next step’s input. Every number in the deck traces back to the investor and analyst dashboards.</p>''',
"About 45 seconds. Five steps, each solving one problem. One: understand how Databricks makes money; it charges for compute used, and its public figures are minimums such as 'surpassed $7 billion', not exact numbers. Two: so we could not use the headlines as they are. We rebuilt a monthly revenue history that fits every statement as worded, and before trusting it we ran the same method on Snowflake, where the true numbers are known; it was off by about 1.3%. Three: we tested whether free data such as downloads and SEC filings predicts revenue. The rules were written down before we looked, signals were chosen on listed peers and checked once on Databricks, and a signal had to move in the direction its story predicts. None improved the forecast reliably, so they became monitors. Four: we compared six simple forecasting models on 36 listed software companies, and a rule set in advance picked the median of the six. Five: we fixed, before the October release, what result would change our view.",
src='Sources: analyst dashboard, Start here tab (workflow and decisions).')


# ---------- 2. known: net-new bars + floors ----------
hh=[r for r in hist if r['period_end']>='2023-01-31']
cw,ch=980,560; n=len(hh); bw=cw/n*0.62; mx=1250
def yy(v): return ch-40-(v/mx)*(ch-70)
svg=[f'<svg width="{cw}" height="{ch}" viewBox="0 0 {cw} {ch}" aria-label="Net-new run-rate added per quarter, Q4 FY23 to Q2 FY27">']
for g in (0,250,500,750,1000): svg.append(f'<line x1="70" x2="{cw}" y1="{yy(g):.1f}" y2="{yy(g):.1f}" stroke="#D6D0C4" stroke-width="1"/>')
labs=[]
for i,r in enumerate(hh):
    x=70+(cw-70)/n*i+((cw-70)/n-bw)/2; y=yy(r['net_new'])
    col=BLUE if r['id']!='Q2 FY27' else ORANGE
    svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{yy(0)-y:.1f}" rx="4" fill="{col}"/>')
    svg.append(f'<line x1="{x+bw/2:.1f}" x2="{x+bw/2:.1f}" y1="{yy(r["net_new_p10"]):.1f}" y2="{yy(r["net_new_p90"]):.1f}" stroke="{DARK}" stroke-opacity="0.5" stroke-width="2"/>')
svg.append('</svg>')
axis=''.join(f'<p class="ax" style="left:0;top:{yy(g)-16:.0f}px;width:60px">{"$0" if g==0 else ("$1.0B" if g==1000 else f"${g}M")}</p>' for g in (0,500,1000))
xl=''.join(f'<p class="ax" style="left:{70+(cw-70)/n*i-20:.0f}px;top:{ch-32}px;width:{(cw-70)/n+40:.0f}px;text-align:center">{hh[i]["id"]}</p>' for i in range(0,n,3))
xl+=f'<p class="ax lab" style="left:{cw-330}px;top:{yy(hh[-1]["net_new_p90"])-12:.0f}px;width:250px;text-align:right">Record {B(hh[-1]["net_new"])}</p>'
dr=''.join(f'<tr><td>{r["period_end"][:7]}</td><td>&gt;{B1(r["value"])}</td><td>&gt;{P(r["stated_yoy_pct"])}</td></tr>' for r in disc if r['period_end']>='2025-01-01')
q3=[r for r in hist if r['id']=='Q3 FY26'][0]
W('known',f'''<p class="eyebrow">3 · What we know</p>
<h2>Disclosures show growth rising from above 50% to above 80%; nothing covers the months since July</h2>
<div class="split">
<div class="chartbox" style="width:{cw}px;height:{ch}px">{"".join(svg)}{axis}{xl}</div>
<div class="col-narrow stack">
<table class="t28"><tr><th>Period</th><th>Run-rate</th><th>Growth</th></tr>{dr}</table>
<div class="card warn"><h3>The gap</h3><p>The quarter to October 31 has ended; Databricks has not reported. The year-ago quarter added {B(q3['net_new'])}, a hard comparison.</p></div>
</div></div>''',
'Bars are net-new run-rate per fiscal quarter from the rebuild, with the 10th–90th percentile range as whiskers. The floors on the right are the company’s own words; the rebuild ties to them.',
src='Sources: Databricks press releases (hand-checked); rebuilt quarterly run-rate. Investor dashboard, Momentum page.')

# ---------- 3. money ----------
W('money',f'''<p class="eyebrow">4 · How Databricks makes money</p>
<h2>Most growth comes from existing customers running more workloads</h2>
<div class="eq"><div class="eqbox dark"><p class="big">68 pts</p><p>YoY growth, January 2026</p></div><p class="op">=</p><div class="eqbox blue"><p class="big">≥ 40 pts</p><p>existing customers (retention &gt;140%)</p></div><p class="op">+</p><div class="eqbox"><p class="big">≤ 28 pts</p><p>new customers</p></div></div>
<div class="row3">
<div class="card"><p class="kpi">+{round(float(large['large_growth_pct']))}%</p><p>$1M+ customers in the year to July 2026, against +{round(float(large['total_growth_pct']))}% for all customers</p></div>
<div class="card"><p class="kpi">&gt;{B1(why['warehousing_run_rate']['run_rate_now_floor'])}</p><p>Data warehousing run-rate, growing over 100% (July 2026)</p></div>
<div class="card"><p class="kpi">&gt;{B1(why['ai_run_rate']['run_rate_now_floor'])}</p><p>AI products run-rate (January 2026); Lakebase above $100M</p></div>
</div>''',
f"Consumption billing: revenue follows usage, so expansion by existing customers shows up quickly and can also reverse quickly, as Snowflake’s optimisation cycle in 2022–23 showed. Retention is disclosed only as a floor, so the split is a bound. The base case implies retention of about {round(split['Q4 FY27-15']['implied_nrr_pct'])}–{round(split['Q4 FY27-5']['implied_nrr_pct'])}% if new customers add a peer-like 5–15 points.",
src='Sources: Databricks releases (retention, customer counts, product lines); analyst dashboard tab 3a.')


# ---------- 4b. compete: growth at equal scale + run-rate vs Snowflake ----------
TH=['$1B','$2B','$3B','$4B','$5B','$6B','$7B']; PN={'SNOW':'Snowflake','DDOG':'Datadog','MDB':'MongoDB','ESTC':'Elastic'}
dbx={r['threshold']:r for r in scl if r['entity']=='DBX'}
peer={t:max([r for r in scl if r['entity']!='DBX' and r['threshold']==t],key=lambda r:r['yoy_pct'],default=None) for t in TH}
gw,gh=940,540; gm=110; slot=(gw-70)/len(TH); bw2=slot*0.32
def gy(v): return gh-60-(v/gm)*(gh-100)
g=[f'<svg width="{gw}" height="{gh}" viewBox="0 0 {gw} {gh}" aria-label="Year-over-year growth when each company first passed each run-rate mark: Databricks against the fastest listed peer">']
for v in (0,25,50,75,100): g.append(f'<line x1="70" x2="{gw}" y1="{gy(v):.1f}" y2="{gy(v):.1f}" stroke="#D6D0C4" stroke-width="1"/>')
glab=[]
for i,t in enumerate(TH):
    x0=70+slot*i+slot/2
    d=dbx.get(t); pr=peer[t]
    if d:
        y=gy(d['yoy_pct']); g.append(f'<rect x="{x0-bw2-3:.1f}" y="{y:.1f}" width="{bw2:.1f}" height="{gy(0)-y:.1f}" rx="4" fill="{BLUE}"/>')
        glab.append(f'<p class="ax lab" style="left:{x0-bw2-30:.0f}px;top:{y-36:.0f}px;width:{bw2+54:.0f}px;text-align:center">{P(d["yoy_pct"])}</p>')
    if pr:
        y=gy(pr['yoy_pct']); g.append(f'<rect x="{x0+3:.1f}" y="{y:.1f}" width="{bw2:.1f}" height="{gy(0)-y:.1f}" rx="4" fill="#9AA3B2"/>')
        glab.append(f'<p class="ax" style="left:{x0-24:.0f}px;top:{y-34:.0f}px;width:{bw2+54:.0f}px;text-align:center">{P(pr["yoy_pct"])}</p>')
    else:
        glab.append(f'<p class="ax" style="left:{x0+3+bw2/2-38:.0f}px;top:{gy(0)-40:.0f}px;width:100px;text-align:center;font-size:18px">no peer</p>')
    glab.append(f'<p class="ax" style="left:{x0-60:.0f}px;top:{gh-50}px;width:120px;text-align:center">{t}</p>')
g.append('</svg>')
gax=''.join(f'<p class="ax" style="left:0;top:{gy(v)-16:.0f}px;width:60px">{v}%</p>' for v in (0,50,100))
last=lambda e: max([r for r in prr if r['entity']==e],key=lambda r:r['period_end'])
at=lambda e,d: [r for r in prr if r['entity']==e and r['period_end']==d][0]
db_l,sn_l,td_l=last('DBX'),last('SNOW'),last('TDC')
cross=min([r for r in prr if r['entity']=='DBX' and any(s['entity']=='SNOW' and s['period_end']==r['period_end'] and r['run_rate']>s['run_rate'] for s in prr)],key=lambda r:r['period_end'])
cs=at('SNOW',cross['period_end'])
mlab=lambda d: dt_.date.fromisoformat(d).strftime('%B %Y')
import datetime as dt_
past3=[r for r in scl if r['entity']!='DBX' and TH.index(r['threshold'])>=2]; mx3=max(r['yoy_pct'] for r in past3)
d3=[dbx[t]['yoy_pct'] for t in TH[2:] if t in dbx]
W('compete',f'''<p class="eyebrow">5 · Competition</p>
<h2>Databricks has passed Snowflake on run-rate and, past $3B, grows faster than any peer did at its size</h2>
<div class="split">
<div style="flex:none;width:{gw}px"><div class="chartbox" style="width:{gw}px;height:{gh}px">{"".join(g)}{gax}{"".join(glab)}</div>
<p class="note"><span style="color:{BLUE}">■</span> Databricks &nbsp; <span style="color:#9AA3B2">■</span> Fastest listed peer at the same size (Snowflake, Datadog, MongoDB, Elastic). Growth in the first quarter each company passed each mark.</p></div>
<div class="col-narrow stack">
<div class="card dark"><p class="kpi light">{B(db_l['run_rate'])}</p><p class="on-dark">Databricks, {mlab(db_l['period_end'])}, against Snowflake’s {B(sn_l['run_rate'])} in {mlab(sn_l['period_end'])}</p></div>
<div class="card"><p>Databricks passed Snowflake in the quarter to {mlab(cross['period_end'])}: {B(cross['run_rate'])} against {B(cs['run_rate'])}.</p></div>
<div class="card"><p>Past $3B no peer grew faster than about {P(mx3)}; Databricks grew {P(min(d3))}–{P(max(d3))}. Teradata, the old warehouse leader, is flat at {B(td_l['run_rate'])}.</p></div>
</div></div>''',
"Two charts in one. The bars compare growth at the same size, which removes the excuse that small companies always grow faster: Snowflake was faster at $1B, but from $3B on Databricks grows roughly twice as fast as any listed peer did. On size, Databricks passed Snowflake in the quarter to January 2026 and is still ahead of Snowflake's October quarter. Peers are quarterly revenue times four from SEC filings; Databricks is our rebuilt run-rate, so this is the same basis as every other number in the deck.",
src='Sources: SEC XBRL quarterly revenue × 4 (peers); rebuilt run-rate (Databricks). Investor dashboard, Competition page.')

# ---------- 4. signals ----------
W('signals',f'''<p class="eyebrow">6 · From drivers to signals</p>
<h2>Downloads of customer tooling sit closest to paid, running workloads</h2>
<table class="t28"><tr><th style="width:20%">Driver</th><th style="width:30%">Free signal</th><th style="width:25%">What it stands for</th><th>Caveat</th></tr>
<tr><td>Expansion</td><td>Client-library and connector downloads (PyPI, npm)</td><td>Pipelines running: 97–99% Linux</td><td>PyPI series changed in August 2026</td></tr>
<tr><td>Acquisition</td><td>Desktop installs; Hacker News job posts</td><td>People trying the product</td><td>Free Edition since June 2025</td></tr>
<tr><td>Product mix</td><td>Package downloads by product line</td><td>Direction of AI and SQL use</td><td>Installs, not spend</td></tr>
<tr><td>Share</td><td>dbt adapter and connector shares</td><td>Where new pipelines are built</td><td>Share among three platforms only</td></tr>
<tr><td>Customer wins</td><td>Companies naming Databricks in SEC filings</td><td>Disclosed relationships</td><td>Listed companies only</td></tr></table>''',
'Linux downloads stand for servers and pipelines, Windows and macOS for people. Each signal was tested first on listed peers, where revenue is known, then on Databricks.',
src='Sources: PyPI (public ClickHouse), npm, dbt, SEC EDGAR full-text search, Hacker News. Analyst dashboard tab 3c.')

# ---------- 5. ranking ----------
tier={1:'Predictive',2:'Wrong sign: chance',3:'Tracks the story',4:'Not predictive'}
rr=''.join(f'<tr{HL if r["tier"]==1 else ""}><td>{r["signal"]}</td><td>{tier[r["tier"]]}</td><td>{r["comps_panel_best_ratio"]:.2f}</td></tr>' for r in sig[:8])
W('ranking',f'''<p class="eyebrow">7 · Which signals earned a place</p>
<h2>One signal passed with the expected sign: companies naming Databricks in SEC filings</h2>
<div class="split">
<div class="col-wide"><table class="t24"><tr><th style="width:55%">Signal (top 8 of {len(sig)})</th><th>Result</th><th>Peer error ratio</th></tr>{rr}</table>
<p class="note">Peer error ratio: forecast error with the signal ÷ without it, on listed peers; below 1 is better.</p></div>
<div class="col-narrow stack">
<div class="card dark"><p class="kpi light">{facts['tests']}</p><p class="on-dark">tests used to choose, fixed in advance</p></div>
<div class="card"><p>The SEC signal adds about +0.5 points to the base case (p = 0.17): monitored, not applied.</p></div>
<div class="card"><p>Three download signals passed only with the wrong sign, so we treat them as chance.</p></div>
</div></div>''',
'Momentum and disclosures tell us how much. The alternative data tells us why and where, and warns us if it changes. We tested 416 ways the free data could improve the number; one points the right way but is not significant. That is itself a finding: be sceptical of anyone selling a free-data signal for this company.',
src='Sources: signal ranking (analyst dashboard tab 3g); registered tests and archive (tab 3h).')

# ---------- 6. now ----------
W('now',f'''<p class="eyebrow">8 · What the signals say now</p>
<h2>Developers, product mix and Snowflake all point the same way</h2>
<div class="row3">
<div class="card tall"><h3>Expansion</h3><p class="kpi">{ad[('pypi','DBX','2026-10-31')]:.1f}%</p><p>Databricks’ share of Python client downloads among the three platforms, from {ad[('pypi','DBX','2022-01-31')]:.1f}% in early 2022. dbt adapters: {P(ad[('dbt','DBX','2026-10-31')])}, level with Snowflake ({P(ad[('dbt','SNOW','2026-10-31')])}).</p></div>
<div class="card tall"><h3>Product mix</h3><p class="kpi">~{P(why['ai_run_rate']['share_of_total_net_new_pct_indicative'])}</p><p>Share of net-new run-rate from AI, October 2025 to January 2026, on the company’s rounded floors. AI packages grew {P(mix['2026-10-31-AI']['yoy_pct'])} year over year.</p></div>
<div class="card tall"><h3>Share versus category</h3><p class="kpi">{P(comps['DBX-2026-07-31']['yoy_pct'])} vs {P(comps['SNOW-2026-10-31']['yoy_pct'])}</p><p>Databricks against Snowflake. Snowflake is re-accelerating ({mon['snowflake']['reading'].split(' (')[0]}), so part of the strength is a rising tide.</p></div>
</div>
<p class="note">Live walk: investor dashboard, pages Momentum, Adoption, Product mix and Competition.</p>''',
'Walk the investor dashboard live here. Backup: these three numbers. The gap to Snowflake has widened every year, which points to share gain as well as the tide.',
src='Sources: PyPI and dbt downloads; Databricks releases; SEC filings. Investor dashboard.')

# ---------- 7. forecast: fan ----------
f=[r for r in fan]; fw,fh=900,600
import datetime as dt
D=lambda s: dt.date.fromisoformat(s[:10]).toordinal()
x0,x1=D(f[0]['period_end']),D(f[-1]['period_end']); ymax=14500
X=lambda s: 80+(D(s)-x0)/(x1-x0)*(fw-80-250); Y=lambda v: fh-40-(v/ymax)*(fh-70)
h=[r for r in f if r['kind']=='history']; jo=h[-1]; fc=[jo]+[r for r in f if r['kind']!='history']
def pl(rs,key,k2=None): return ' '.join(f"{X(r['period_end']):.1f},{Y(r[key] if r is not jo or key=='rr' else r['rr']):.1f}" for r in rs)
def band(lo,hi):
    up=[(X(r['period_end']),Y(r.get(hi,r['rr']) if r is not jo else r['rr'])) for r in fc]; dn=[(X(r['period_end']),Y(r.get(lo,r['rr']) if r is not jo else r['rr'])) for r in fc][::-1]
    return ' '.join(f'{a:.1f},{b:.1f}' for a,b in up+dn)
s=[f'<svg width="{fw}" height="{fh}" viewBox="0 0 {fw} {fh}" aria-label="Run-rate history from 2024 and the three forecast cases to July 2027">']
for g in (0,5000,10000): s.append(f'<line x1="80" x2="{fw-250}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" stroke="#D6D0C4" stroke-width="1"/>')
s.append(f'<polygon points="{band("rr_p10","rr_p90")}" fill="{BLUE}" fill-opacity="0.13"/>')
s.append(f'<polygon points="{band("rr_p25","rr_p75")}" fill="{BLUE}" fill-opacity="0.2"/>')
s.append(f'<polyline points="{pl(h,"rr")}" fill="none" stroke="{BLUE}" stroke-width="4"/>')
s.append(f'<polyline points="{pl(fc,"rr")}" fill="none" stroke="{BLUE}" stroke-width="4" stroke-dasharray="12 8"/>')
s.append(f'<polyline points="{pl(fc,"holds_rr")}" fill="none" stroke="{ORANGE}" stroke-width="3" stroke-dasharray="3 6"/>')
s.append(f'<polyline points="{pl(fc,"down_rr")}" fill="none" stroke="{DARK}" stroke-width="3" stroke-dasharray="14 5 3 5"/>')
for r in disc:
    if r['period_end']>=f[0]['period_end']: s.append(f'<circle cx="{X(r["period_end"]):.1f}" cy="{Y(r["value"]):.1f}" r="8" fill="{LIGHT}" stroke="{DARK}" stroke-width="3"/>')
s.append('</svg>')
l=f[-1]; ends=sorted([('Holds '+B1(l['holds_rr']),Y(l['holds_rr'])),('Base '+B1(l['rr']),Y(l['rr'])),('Downside '+B1(l['down_rr']),Y(l['down_rr']))],key=lambda t:t[1])
for i in range(1,3):
    if ends[i][1]-ends[i-1][1]<34: ends[i]=(ends[i][0],ends[i-1][1]+34)
fl=''.join(f'<p class="ax lab" style="left:{fw-240}px;top:{y-17:.0f}px;width:240px">{t}</p>' for t,y in ends)
fl+=''.join(f'<p class="ax" style="left:0;top:{Y(g)-16:.0f}px;width:70px">${g//1000}B</p>' for g in (0,5000,10000))
fl+=''.join(f'<p class="ax" style="left:{X(d)-50:.0f}px;top:{fh-32}px;width:100px;text-align:center">{d[:4]}</p>' for d in ('2025-01-31','2026-01-31','2027-01-31'))
ct=''.join(f'<tr{HL if k=="C2" else ""}><td>{n}</td><td>{con[k]["rc_mae_h1"]:.2f} / {con[k]["rc_mae_h2"]:.2f}</td><td>{con[k]["dbx_mae_h1"]:.2f} / {con[k]["dbx_mae_h2"]:.2f}</td></tr>' for k,n in (('C2','Base: median of six'),('B1','Growth holds'),('M1','Lead fades like peers'),('FADE','Growth fades with size')))
W('forecast',f'''<p class="eyebrow">9 · The forecast</p>
<h2>Base case {B(H['Q4 FY27-Base']['rr'])} at January 31 2027, up {P(H['Q4 FY27-Base']['yoy_pct'])}; downside {B(H['Q4 FY27-Downside']['rr'])} if the lead fades</h2>
<div class="split">
<div class="chartbox" style="width:{fw}px;height:{fh}px">{"".join(s)}{fl}</div>
<div class="col-narrow stack">
<table class="t24"><tr><th style="width:40%">Model</th><th>Peers, 1/2 qtrs</th><th>Databricks</th></tr>{ct}</table>
<p class="note">Mean absolute error of YoY growth, log points, out of sample. Lower is better.</p>
<div class="card"><p>Needs net-new of about {B(H['Q3 FY27-Base']['net_new'])} a quarter, just above the record. The cases separate most in January.</p></div>
</div></div>''',
f"Method in three lines: rebuild the run-rate path with its uncertainty; forecast YoY growth with six simple models and take the median; widen the range to match past errors. Growth holds (B1) was the base case until the December 6 contest; it remains as the upside case. Bands: 25th–75th and 10th–90th percentiles of the base. Circles: company statements.",
src='Sources: rebuilt run-rate; model contest (36 companies, 173 one-quarter cases). Investor dashboard, Forecast page.')

# ---------- 8. watch ----------
W('watch',f'''<p class="eyebrow">10 · What would change the view</p>
<h2>Five readings would change the view before or with the next disclosure</h2>
<table class="t26"><tr><th style="width:26%">Reading</th><th style="width:26%">Now</th><th style="width:24%">Bullish if</th><th>Bearish if</th></tr>
<tr><td>Q3 FY27 headline</td><td>Not yet released</td><td>{e(fixdisc(mon['disclosure']['bull_if']))}</td><td>{e(fixdisc(mon['disclosure']['bear_if']))}</td></tr>
<tr><td>Net-new in the quarter</td><td>Base needs {B(H['Q3 FY27-Base']['net_new'])}</td><td>{e(mon['net_new']['bull_if'])}</td><td>{e(mon['net_new']['bear_if'])}</td></tr>
<tr><td>Retention disclosure</td><td>&gt;140% (Jan 2026)</td><td>{e(mon['nrr']['bull_if'])}</td><td>Below 140%: breaks the base case</td></tr>
<tr><td>Snowflake YoY growth</td><td>{e(mon['snowflake']['reading'].split(' (')[0])}</td><td>{e(mon['snowflake']['bull_if'])}</td><td>{e(mon['snowflake']['bear_if'])}</td></tr>
<tr><td>SEC relationship share</td><td>YoY +15 log points</td><td>{e(mon['sec_relationships']['bull_if'])}</td><td>Falling two quarters running</td></tr></table>
<p class="note">Thresholds fixed on December 6 2026, before the readings exist. Downloads refresh monthly; SEC filings quarterly.</p>''',
'The scorecard translates each case into the wording of a Databricks press release, which rounds down and says surpasses. Past releases came 9 to 46 days after quarter-end, so the October number may arrive any day.',
src='Sources: monitors and scorecard (investor dashboard, Forecast page).')

# ---------- 9. limits ----------
pr=''.join(f'<tr><td>{r["priority"]}</td><td>{e(r["dataset"])}</td><td>{e(r["why"])}</td></tr>' for r in paid[:4])
W('limits',f'''<p class="eyebrow">11 · Limits and next data</p>
<h2>The sample is small and the signals are proxies; cloud-spend panels would tighten the estimate most</h2>
<div class="split">
<div class="col-narrow"><ul class="lim">
<li>Few Databricks data points, mostly rounded floors</li>
<li>Downloads stand in for spend</li>
<li>Relationships learned on listed peers</li>
<li>Free Edition noise since June 2025</li>
<li>PyPI series break in August 2026</li></ul></div>
<div class="col-wide"><table class="t24"><tr><th style="width:6%">#</th><th style="width:38%">Paid data to buy</th><th>Why it helps</th></tr>{pr}</table></div>
</div>''',
'Appendix on request: ground-truth table with sources, cleaning rules, peer results by company, model specification and rebuild steps. The repository is private; access is given on request.',
src='Sources: analyst dashboard tab 3h, “If we could buy data”.')

# ---------- appendix: decisions ----------
dec=[('Rebuild the revenue history instead of using the headlines','Headlines are minimums at irregular dates; exact values would fake precision'),
 ('Test the rebuild on Snowflake first','The one similar company whose true numbers we know'),
 ('Forecast growth rates; judge momentum on net-new run-rate','Comparable across sizes; net-new shows momentum on tough comparisons'),
 ('Write test rules down before looking at results','Stops the test being adjusted until it gives the answer we want'),
 ('Choose signals on peers, check on Databricks','Peers: about 100 quarters of exact revenue; Databricks: about 20 estimated'),
 ('Require the expected direction (sign check)','A signal that predicts the wrong way is more likely chance than insight'),
 ('Alternative data as monitors, not model inputs','None improved the forecast reliably; adding them adds noise'),
 ('Base case = median of six simple models',f'Won a {facts["refclass_companies"]}-company contest under a fixed rule; resists any one bad model'),
 ('Widen the 80% ranges','Back-tests showed the original ranges caught the truth too rarely'),
 ('Free public data only','Anyone can rebuild every number; paid spend data would help most')]
dr=''.join(f'<tr><td>{i}</td><td>{e(a)}</td><td>{e(b)}</td></tr>' for i,(a,b) in enumerate(dec,1))
W('decisions',f'''<p class="eyebrow">Appendix · Key decisions</p>
<h2>Ten decisions behind the numbers, and why we made each</h2>
<table class="t24 dec"><tr><th style="width:4%">#</th><th style="width:46%">Decision</th><th>Why</th></tr>{dr}</table>''',
'For questions of the form "why did you do X?". The full log, dated, is DECISIONS.md in the repository; the analyst dashboard links each decision to its evidence. Costs to acknowledge if asked: the rebuild is a model, not official numbers; the 36-company contest was set up after the first results were known, though its rule was fixed before scoring; free data excludes the card-spend and cloud-bill panels that would likely matter most.',
src='Sources: DECISIONS.md; analyst dashboard, Start here tab.')


order=['cover','call','approach','known','money','compete','signals','ranking','now','forecast','watch','limits','decisions']
deck={"v":5,"createdOnFiles":{"v":1,"at":"2026-12-07T01:25:30Z"},"lists":"css","format":{"v":1,"shared":["project/deck.css"]},
 "title":"Databricks: ARR momentum and outlook","order":order,"cover":"cover",
 "sections":{"s1":{"description":"The answer: growth cools slightly; run-rate near $9.5B by January","start":"cover"},
  "s2":{"description":"What the company has disclosed and how it makes money","start":"known"},
  "s3":{"description":"What the free data can and cannot tell us","start":"signals"},
  "s4":{"description":"The forecast, what to watch and the limits","start":"forecast"},
  "s5":{"description":"Appendix: key decisions","start":"decisions"}},
 "faces":{"space-grotesk":{"family":"Space Grotesk","href":"https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&family=Inter:wght@400;600&display=swap"},
  "inter":{"family":"Inter","href":"https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&family=Inter:wght@400;600&display=swap"}},"designSystems":[]}
json.dump(deck,open('project/deck.json','w'),ensure_ascii=False,indent=1)
print('ok')
