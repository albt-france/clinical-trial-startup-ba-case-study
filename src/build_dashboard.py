"""Self-contained interactive dashboard (one HTML file, Plotly embedded, works offline): site/dashboard/index.html

Tabs: (1) EU trial landscape - PUBLIC DATA, (2) Feedback & backlog - M1, (3) Cycle times & baselines - M2,
(4) Decision patterns - M2, (5) Data quality & actions - M3. Every number is read from data/output.
"""
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "output"
DST = ROOT / "site" / "dashboard"
DST.mkdir(parents=True, exist_ok=True)
BLUE, GREY, RED, ORANGE, AQUA, YELLOW, INK, MUTED = "#2A78D6", "#A3A19A", "#D03B3B", "#EB6834", "#1BAF7A", "#EDA100", "#0B0B0B", "#52514E"
PHASE_C = {"Phase I": AQUA, "Phase II": ORANGE, "Phase III": BLUE}
CAT_C = {"how_to": BLUE, "bug": RED, "feature_request": AQUA, "data_issue": YELLOW, "access": GREY}
FOOT = "Independent case study based on public data · fictional company and products · not affiliated with any employer or client"


def r(name, **kw):
    return pd.read_csv(OUT / f"{name}.csv", **kw)


def style(fig, title, h=360, legend=True):
    fig.update_layout(title=dict(text=title, x=0, font=dict(size=14, color=INK)), height=h, margin=dict(l=50, r=20, t=50, b=40),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Segoe UI, Arial", size=12, color=MUTED),
                      showlegend=legend, legend=dict(orientation="h", y=-0.18), hovermode="closest")
    fig.update_xaxes(gridcolor="#E1E0D9", zeroline=False)
    fig.update_yaxes(gridcolor="#E1E0D9", zeroline=False)
    return fig


def table(df, cols=None):
    df = df[cols] if cols else df
    head = "".join(f"<th>{c}</th>" for c in df.columns)
    body = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>" for row in df.astype(str).values)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


figs = {}
# ---------------- tab 1: CTIS ----------------
ps = r("ctis_by_phase_sponsor")
ps = ps[ps.phase_group.isin(["Phase I", "Phase II", "Phase III"]) & ps.sponsor_group.isin(["Pharmaceutical company", "Hospital or clinic"])]
f = go.Figure()
for sg, c in [("Pharmaceutical company", BLUE), ("Hospital or clinic", GREY)]:
    d = ps[ps.sponsor_group == sg]
    f.add_bar(x=d.phase_group, y=d.median_sites, name=f"{sg}: median sites", marker_color=c,
              customdata=d[["median_countries", "trials"]], hovertemplate="%{x}<br>median sites %{y}<br>median countries %{customdata[0]}<br>trials %{customdata[1]}<extra></extra>")
figs["c1"] = style(f, "Median sites per trial by phase and sponsor type", legend=True)
tc = r("ctis_top_countries").head(15).iloc[::-1]
figs["c2"] = style(go.Figure(go.Bar(x=tc.pct_of_trials, y=tc.country, orientation="h", marker_color=BLUE,
                                    customdata=tc[["trials", "pharma_trials"]], hovertemplate="%{y}: %{x}% of trials<br>%{customdata[0]} trials, %{customdata[1]} pharma<extra></extra>")),
                   "Share of trials that include each country (top 15)", h=420, legend=False)
sb = r("ctis_spread_buckets")
figs["c3"] = style(go.Figure(go.Bar(x=sb.spread_bucket, y=sb.multi_country_trials, marker_color=BLUE)),
                   "Multi-country trials: days between first and last country decision", legend=False)
cm = r("ctis_monthly", parse_dates=["month"])
cm = cm[(cm.month >= "2025-01-01") & (cm.month < "2026-11-01")]   # partial first and last months left out
f = go.Figure()
for sg, c in [("Pharmaceutical company", BLUE), ("Hospital or clinic", GREY), ("Academic", AQUA), ("Other non-commercial or unspecified", YELLOW)]:
    d = cm[cm.sponsor_group == sg]
    f.add_scatter(x=d.month, y=d.trials, name=sg, mode="lines", line=dict(color=c))
figs["c4"] = style(f, "Trials in the sample by month of overall decision (sample = 5,000 most recent)")

# ---------------- tab 2: feedback ----------------
fm = r("fb_monthly", parse_dates=["month"]).groupby(["month", "category"]).items.sum().unstack(fill_value=0)
f = go.Figure()
for c in ["how_to", "bug", "feature_request", "data_issue", "access"]:
    f.add_bar(x=fm.index, y=fm[c], name=c.replace("_", " "), marker_color=CAT_C[c])
figs["f1"] = style(f.update_layout(barmode="stack"), "Feedback items per month by category")
rw = r("fb_release_weeks")
f = go.Figure()
f.add_scatter(x=rw.week_after_release + 1, y=rw.how_to_per_release, name="how-to questions", line=dict(color=BLUE, width=3))
f.add_scatter(x=rw.week_after_release + 1, y=rw.bugs_per_release_excl_bulk, name="bug reports (excl. bulk import)", line=dict(color=RED, width=3))
figs["f2"] = style(f.update_xaxes(title="week after a release"), "False signal: how-to questions spike for 2 weeks after each release, bugs stay flat (per release)")
br = r("fb_bulk_release").iloc[0]
bw = r("fb_bulk_weekly", parse_dates=["week"]).set_index("week").bulk_import_items
wk0 = pd.Timestamp(br.release_date) - pd.Timedelta(days=pd.Timestamp(br.release_date).weekday())
bw = bw.reindex(pd.date_range(wk0 - pd.Timedelta(weeks=8), wk0 + pd.Timedelta(weeks=10), freq="W-MON"), fill_value=0).rename_axis("week").reset_index()
f = go.Figure(go.Bar(x=bw.week, y=bw.bulk_import_items, marker_color=RED))
f.add_vline(x=pd.Timestamp(br.release_date).timestamp() * 1000, line_dash="dash", line_color=MUTED)
f.add_annotation(x=pd.Timestamp(br.release_date), y=bw.bulk_import_items.max(), text=f"Site Selection {br.version}", showarrow=False, xanchor="right", yanchor="top")
figs["f3"] = style(f, f"Clustered bug: {int(br.items_6_weeks_after)} 'bulk import' reports in 6 weeks after one release", legend=False)
pc = r("triage_precision_by_category")
f = go.Figure(go.Bar(x=pc.category.str.replace("_", " "), y=pc.precision * 100, marker_color=[BLUE if p > 0.9 else GREY for p in pc.precision],
                     customdata=pc[["proposed", "true_duplicates"]], hovertemplate="%{x}: %{y:.0f}%<br>%{customdata[1]} of %{customdata[0]} proposals confirmed<extra></extra>"))
figs["f4"] = style(f.update_yaxes(title="% confirmed", range=[0, 100]), "Duplicate helper: share of proposals confirmed on review", legend=False)
sv = r("triage_severity_vs_priority").set_index("reported_severity")
figs["f5"] = style(go.Figure(go.Heatmap(z=sv.values, x=sv.columns, y=sv.index, colorscale=[[0, "#F0EFEC"], [1, BLUE]], text=sv.values, texttemplate="%{text}", showscale=False)),
                   "Reported severity vs suggested priority (impact x urgency)", legend=False).update_yaxes(autorange="reversed")

# ---------------- tab 3: cycle times ----------------
mo = r("ct_monthly", parse_dates=["activation_month"])
f = go.Figure()
f.add_scatter(x=mo.activation_month, y=mo.median_recorded, name="recorded 'activated' (definition in force)", line=dict(color=RED, width=2))
f.add_scatter(x=mo.activation_month, y=mo.median_consistent, name="consistent: selection to initiation visit", line=dict(color=BLUE, width=3))
f.add_vline(x=pd.Timestamp("2025-07-01").timestamp() * 1000, line_dash="dash", line_color=MUTED)
f.add_annotation(x=pd.Timestamp("2025-07-01"), y=mo.median_consistent.max(), text="definition change 2025-07-01", showarrow=False, xanchor="left")
figs["t1"] = style(f.update_yaxes(title="median days"), "Same sites, two definitions: the recorded cycle time drops by 3 weeks in July 2025")
yp = r("ct_by_year_phase")
yr = r("ct_by_year")
f = go.Figure()
for ph, c in PHASE_C.items():
    d = yp[yp.phase == ph]
    f.add_bar(x=d.activation_year.astype(str), y=d.median_days, name=ph, marker_color=c)
f.add_scatter(x=yr.activation_year.astype(str), y=yr.median_consistent, name="all phases (pooled)", mode="lines+markers", line=dict(color=INK, width=3, dash="dot"))
figs["t2"] = style(f.update_layout(barmode="group").update_yaxes(title="median days"), "Simpson effect: the pooled median falls in 2026 while every phase gets slower")
st = r("ct_steps")
f = go.Figure()
for ph, c in PHASE_C.items():
    d = st[st.phase == ph]
    f.add_bar(y=d.step.str[2:], x=d.median_days, name=ph, orientation="h", marker_color=c)
figs["t3"] = style(f.update_layout(barmode="group"), "Median days per step and phase (consistent dates)", h=380)

# ---------------- tab 4: decisions ----------------
dp = r("dp_by_country").sort_values("override_rate")
f = go.Figure(go.Bar(x=dp.override_rate * 100, y=dp.country_code, orientation="h", marker_color=[RED if v > 0.4 else BLUE for v in dp.override_rate],
                     customdata=dp[["decisions", "top_reason", "top_reason_share"]],
                     hovertemplate="%{y}: %{x:.0f}% overridden (%{customdata[0]} decisions)<br>top reason: %{customdata[1]} (%{customdata[2]:.0%})<extra></extra>"))
f.add_vline(x=40, line_dash="dash", line_color=MUTED)
figs["d1"] = style(f.update_xaxes(title="% of site recommendations replaced by the user"), "Site Selection: override rate by country (countries with 5+ decisions)", h=460, legend=False)
rs = r("dp_reasons")
rs["pct"] = rs.overrides / rs.groupby("country_group").overrides.transform("sum") * 100
f = go.Figure()
for g, c in [("Countries with override rate > 40%", RED), ("All other countries", GREY)]:
    d = rs[rs.country_group == g]
    f.add_bar(x=d.override_reason, y=d.pct, name=g, marker_color=c)
figs["d2"] = style(f.update_yaxes(title="% of overrides"), "Override reasons: one reason dominates in the two outlier countries")
dy = r("dp_by_year")
f = go.Figure()
for t, c in [("site_selection", BLUE), ("country_allocation", ORANGE)]:
    d = dy[dy.rec_type == t]
    f.add_scatter(x=d.decision_year, y=d.acceptance_rate * 100, name=t.replace("_", " "), mode="lines+markers", line=dict(color=c, width=3))
figs["d3"] = style(f.update_yaxes(title="% accepted", range=[0, 100]).update_xaxes(dtick=1), "Acceptance of recommendations by year")

# ---------------- tab 5: quality & actions ----------------
im = r("dq_impossible_monthly", parse_dates=["visit_month"])
f = go.Figure(go.Bar(x=im.visit_month, y=im.impossible, marker_color=RED, name="impossible"))
figs["q1"] = style(f, "Sites 'activated' before approval, by month of initiation visit (one country only)", legend=False)
dm = r("dq_definition_monthly", parse_dates=["activation_month"])
dm = dm[dm.activation_month < "2026-11-01"]
figs["q2"] = style(go.Figure(go.Scatter(x=dm.activation_month, y=dm.share_equal_contract * 100, line=dict(color=BLUE, width=3))).update_yaxes(title="%", range=[0, 105]),
                   "Share of activation dates equal to the contract date", legend=False)
lk = r("leakage_check")
figs["q3"] = style(go.Figure(go.Bar(x=lk.model, y=lk.auc_held_out_studies, marker_color=[GREY, RED], text=lk.auc_held_out_studies, textposition="outside")).update_yaxes(range=[0, 1.1], title="AUC on held-out studies"),
                   "Leakage: 'slow site' model looks near-perfect only with first patient in date", legend=False)

dq = r("dq_checks")
bl = pd.read_csv(ROOT / "backlog" / "ado_import.csv")[["Work Item Type", "Priority", "Title", "Tags"]]
ctis = r("ctis_summary").iloc[0]
tri = r("triage_summary").iloc[0]
ths = r("triage_thresholds")
recall = ths[ths.threshold.astype(str) == "0.55"].recall.iloc[0]
de = r("ct_definition_effect").set_index("period")
yrs = yr.set_index("activation_year")
mix = r("ct_mix_adjusted").set_index("activation_year")

TABS = [
    ("landscape", "EU trial landscape", "public", "PUBLIC DATA",
     f"<p class='lead'>{int(ctis.trials):,} trials from the EU CTIS public search (overall decisions {ctis.first_decision} to {ctis.last_decision}), as published in the EU Clinical Trials Information System, extracted {ctis.extraction_date}. "
     f"Pharmaceutical-company sponsors: {int(ctis.pharma_trials):,} trials. Groups under 5 trials are not shown; no sponsor names.</p>",
     ["c1", "c2", "c3", "c4"]),
    ("feedback", "Feedback & backlog", "sim", "SIMULATED",
     f"<p class='lead'>4,000 feedback items for the three fictional products. The helper proposed {int(tri.duplicate_candidates)} duplicate pairs (recall {recall:.0%} of known duplicates); "
     "a person confirms each one. The how-to spike after releases is expected and not escalated.</p>",
     ["f1", "f2", "f3", "f4", "f5"]),
    ("cycle", "Cycle times & baselines", "sim", "SIMULATED",
     f"<p class='lead'>Recorded median: {int(yrs.loc[2025,'median_recorded'])} days (2025) to {int(yrs.loc[2026,'median_recorded'])} (2026). On a fixed definition: {int(yrs.loc[2025,'median_consistent'])} to {int(yrs.loc[2026,'median_consistent'])}, "
     f"and every phase is slower; with 2025 phase weights, 2026 is {mix.loc[2026].iloc[0]:.0f} days. Recommended baseline: selection to initiation visit, by phase.</p>",
     ["t1", "t2", "t3"]),
    ("decisions", "Decision patterns", "sim", "SIMULATED",
     "<p class='lead'>Users keep the tool's first site in most decisions, except in two countries where about half are replaced, mostly for 'Competing studies at site': the rule does not fit the field there.</p>",
     ["d1", "d2", "d3"]),
    ("quality", "Data quality & actions", "sim", "SIMULATED",
     "<p class='lead'>Eight checks on the milestone data, the leakage check, and the backlog proposed from the evidence (ready to import into Azure Boards).</p>",
     ["q1", "q2", "q3"]),
]
extra = {"cycle": "<div class='card'><h3>Baseline candidates</h3>" + table(pd.DataFrame([
            ["Site cycle time, consistent (selection to initiation visit), by phase", "Primary baseline"],
            ["Site cycle time as recorded", "Not comparable over time (definition change)"],
            ["Time to first site activated, per study", "Secondary, quarterly"],
            ["Site recommendation acceptance rate, with reasons", "Primary for Site Selection"],
            ["Country allocation proposal kept unchanged", "Track once 'accepted' is defined"]], columns=["Candidate", "Recommendation (the PM decides)"])) + "</div>",
         "quality": "<div class='card'><h3>Quality checks</h3>" + table(dq, ["check_id", "dimension", "rule", "failing_rows", "pct_rows"]) + "</div>"
                    + "<div class='card'><h3>Proposed backlog (Azure Boards CSV)</h3>" + table(bl) + "</div>"}

nav = "".join(f"<button data-tab='{k}'{' class=on' if i == 0 else ''}>{n}</button>" for i, (k, n, *_ ) in enumerate(TABS))
sections = ""
for i, (k, n, tagc, tag, lead, ids) in enumerate(TABS):
    charts = "".join(f"<div class='card'><div id='{c}' class='chart'></div></div>" for c in ids)
    sections += f"<section id='tab-{k}'{'' if i == 0 else ' hidden'}><div class='head'><h2>{n}</h2><span class='tag {tagc}'>{tag}</span></div>{lead}<div class='grid'>{charts}</div>{extra.get(k, '')}</section>"
fig_json = {k: json.loads(v.to_json()) for k, v in figs.items()}

HTML = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Clinical-trial planning products: BA case study dashboard</title>
<style>
:root {{ --bg:#F4F4F2; --card:#FCFCFB; --line:#E1E0D9; --ink:#0B0B0B; --muted:#52514E; --accent:#2A78D6; }}
* {{ box-sizing:border-box; }} body {{ margin:0; font-family:'Segoe UI', Arial, sans-serif; background:var(--bg); color:var(--ink); }}
.wrap {{ max-width:1280px; margin:0 auto; padding:20px 16px 40px; }}
h1 {{ font-size:24px; margin:0 0 4px; }} .sub {{ color:var(--muted); margin:0 0 14px; font-size:14px; }}
nav {{ display:flex; gap:6px; flex-wrap:wrap; margin-bottom:12px; }}
nav button {{ border:1px solid var(--line); background:var(--card); color:var(--ink); padding:7px 12px; border-radius:6px; cursor:pointer; font:inherit; font-size:14px; }}
nav button.on {{ background:var(--accent); border-color:var(--accent); color:#fff; }}
.head {{ display:flex; align-items:center; gap:12px; }} .head h2 {{ font-size:19px; margin:6px 0; }}
.tag {{ font-size:11px; font-weight:700; letter-spacing:.08em; padding:4px 8px; border-radius:4px; }}
.public {{ background:#E3EEFB; color:#1C5CAB; }} .sim {{ background:#FBE9E0; color:#9A3B12; }}
.lead {{ color:var(--muted); font-size:14px; max-width:1100px; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(520px, 1fr)); gap:12px; }}
.card {{ background:var(--card); border:1px solid var(--line); border-radius:8px; padding:10px 12px; margin-top:12px; overflow-x:auto; }}
.grid .card {{ margin-top:0; }} .card h3 {{ font-size:15px; margin:4px 0 8px; }}
table {{ border-collapse:collapse; width:100%; font-size:13px; }} th {{ text-align:left; color:var(--muted); border-bottom:1px solid var(--line); padding:5px 6px; }}
td {{ border-bottom:1px solid #EFEEE9; padding:5px 6px; vertical-align:top; }}
footer {{ margin-top:24px; color:#898781; font-size:12px; }}
@media (max-width:600px) {{ .grid {{ grid-template-columns:1fr; }} }}
</style><script>{get_plotlyjs()}</script></head><body><div class="wrap">
<h1>From user feedback to evidence: a business analyst's first quarter on three clinical-trial planning products</h1>
<p class="sub">Fictional mid-size pharmaceutical company · products: Country Allocation, Site Selection, Start-Up Tracker · public EU CTIS data for context</p>
<nav>{nav}</nav>{sections}
<footer>{FOOT}. Public data: EU Clinical Trials Information System (CTIS), source: European Medicines Agency, extracted 2026-11-28. All product data are simulated.</footer>
</div>
<script>
const FIGS = {json.dumps(fig_json)};
const drawn = {{}};
function draw(tab) {{
  document.querySelectorAll('#tab-' + tab + ' .chart').forEach(el => {{
    if (!drawn[el.id]) {{ Plotly.newPlot(el.id, FIGS[el.id].data, FIGS[el.id].layout, {{responsive: true, displaylogo: false}}); drawn[el.id] = 1; }}
    else Plotly.Plots.resize(el);
  }});
}}
document.querySelectorAll('nav button').forEach(b => b.onclick = () => {{
  document.querySelectorAll('nav button').forEach(x => x.classList.remove('on')); b.classList.add('on');
  document.querySelectorAll('section').forEach(s => s.hidden = s.id !== 'tab-' + b.dataset.tab);
  draw(b.dataset.tab);
}});
const start = location.hash.slice(1);
const btn = document.querySelector("nav button[data-tab='" + start + "']");
if (btn) btn.click(); else draw('landscape');
</script></body></html>"""
(DST / "index.html").write_text(HTML, encoding="utf-8")
print(f"dashboard: {len(figs)} charts, {(DST / 'index.html').stat().st_size / 1e6:.1f} MB")
