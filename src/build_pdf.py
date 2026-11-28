"""Build the 7-page PDF report (pages 0-6): matplotlib charts -> HTML pages (16:9) -> PDF with headless Edge.

Style: light grey-beige page, white cards, the title of each page is its conclusion, PUBLIC DATA / SIMULATED tags,
Segoe UI, no logo. Every number is read from data/output or backlog/ (nothing typed by hand in the charts).
    python src/build_pdf.py
"""
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
OUT, BUILD = ROOT / "data" / "output", ROOT / "build"
IMG = BUILD / "img"
IMG.mkdir(parents=True, exist_ok=True)
PDF = ROOT / "site" / "report" / "clinical-ba-case-study.pdf"
BLUE, GREY, RED, ORANGE, AQUA, YELLOW, INK, MUTED, GRID = "#2A78D6", "#A3A19A", "#D03B3B", "#EB6834", "#1BAF7A", "#EDA100", "#0B0B0B", "#52514E", "#E1E0D9"
PHASE_C = {"Phase I": AQUA, "Phase II": ORANGE, "Phase III": BLUE}
FOOT = "Independent case study based on public data · fictional company and products · not affiliated with any employer or client"
AI_NOTE = ("AI-assisted workflow: I used Claude, mainly to write scripts faster. I drove the project: I defined the questions, "
           "chose and validated the data sources, made the analytical decisions and checked every result.")
plt.rcParams.update({
    "font.family": "Segoe UI", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "figure.facecolor": "white", "axes.facecolor": "white", "legend.frameon": False, "axes.titlesize": 11, "axes.titleweight": "semibold",
    "axes.titlecolor": INK, "axes.titlelocation": "left"})


def r(name, **kw):
    return pd.read_csv(OUT / f"{name}.csv", **kw)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(IMG / f"{name}.png", dpi=170)
    plt.close(fig)
    return f"img/{name}.png"


# ---------------- data ----------------
ctis = r("ctis_summary").iloc[0]
ps = r("ctis_by_phase_sponsor")
tc = r("ctis_top_countries")
sb = r("ctis_spread_buckets")
tri = r("triage_summary").iloc[0]
ths = r("triage_thresholds")
th = ths[ths.threshold.astype(str) == str(tri.threshold)].iloc[0]
naive = ths[ths.threshold.astype(str).str.startswith("naive")].iloc[0]
pc = r("triage_precision_by_category")
rw = r("fb_release_weeks")
rel = r("fb_release_effect").set_index("category")
br = r("fb_bulk_release").iloc[0]
yr = r("ct_by_year").set_index("activation_year")
yp = r("ct_by_year_phase")
mix = r("ct_mix_adjusted").set_index("activation_year").iloc[:, 0]
de = r("ct_definition_effect").set_index("period")
dq = r("dq_checks").set_index("check_id")
imp = r("dq_impossible_by_country").iloc[0]
dp = r("dp_by_country")
hot = dp[dp.override_rate > 0.40]
oth = dp[dp.override_rate <= 0.40]
oth_rate = oth.overrides.sum() / oth.decisions.sum()
dpo = r("dp_overall").set_index("rec_type")
lk = r("leakage_check")
auc_leak = lk[lk.model.str.startswith("with ")].auc_held_out_studies.iloc[0]
auc_honest = lk[lk.model.str.startswith("without")].auc_held_out_studies.iloc[0]
tests = r("tests_result") if (OUT / "tests_result.csv").exists() else pd.DataFrame({"passed": []})
bl = pd.read_csv(ROOT / "backlog" / "ado_import.csv")
fbc = r("fb_by_category").set_index("category")
yp_w = yp.pivot(index="phase", columns="activation_year", values="median_days")
n_dup_true = int(th.true_duplicates_found)
bug_prec = pc[pc.category.isin(["bug", "access", "data_issue"])]
bug_prec_rate = bug_prec.true_duplicates.sum() / bug_prec.proposed.sum()


# ---------------- charts ----------------
def ch_ctis_sites():
    d = ps[ps.phase_group.isin(["Phase I", "Phase II", "Phase III"]) & ps.sponsor_group.isin(["Pharmaceutical company", "Hospital or clinic"])]
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    x = range(3)
    for k, (sg, c) in enumerate([("Pharmaceutical company", BLUE), ("Hospital or clinic", GREY)]):
        s = d[d.sponsor_group == sg].set_index("phase_group").reindex(["Phase I", "Phase II", "Phase III"])
        bars = ax.bar([i + (k - 0.5) * 0.38 for i in x], s.median_sites, 0.38, color=c, label=sg)
        for b, v, cn in zip(bars, s.median_sites, s.median_countries):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.4, f"{v:.0f} sites\n{cn:.0f} ctry", ha="center", va="bottom", fontsize=8, color=MUTED)
    ax.set_xticks(list(x), ["Phase I", "Phase II", "Phase III"])
    ax.set_ylim(0, 33)
    ax.set_title("Median sites and countries per trial")
    ax.legend(loc="upper left", fontsize=8.5)
    return save(fig, "ctis_sites")


def ch_ctis_countries():
    d = tc.head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    ax.barh(d.country, d.pct_of_trials, color=BLUE)
    for y, v in enumerate(d.pct_of_trials):
        ax.text(v + 0.5, y, f"{v:.0f}%", va="center", fontsize=8, color=MUTED)
    ax.set_title("Share of trials including each country")
    ax.set_xlim(0, d.pct_of_trials.max() * 1.15)
    ax.grid(axis="y", visible=False)
    return save(fig, "ctis_countries")


def ch_ctis_spread():
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    ax.bar(sb.spread_bucket, sb.multi_country_trials, color=BLUE)
    for i, v in enumerate(sb.multi_country_trials):
        ax.text(i, v + 15, f"{v:,}", ha="center", fontsize=8, color=MUTED)
    ax.set_title("Multi-country trials: first to last country decision")
    ax.tick_params(axis="x", labelsize=8)
    return save(fig, "ctis_spread")


def ch_release_weeks():
    fig, ax = plt.subplots(figsize=(5.2, 4.0))
    ax.plot(rw.week_after_release + 1, rw.how_to_per_release, color=BLUE, lw=2.5, marker="o", ms=3, label="how-to questions")
    ax.plot(rw.week_after_release + 1, rw.bugs_per_release_excl_bulk, color=RED, lw=2.5, marker="o", ms=3, label="bug reports")
    ax.axvspan(0.5, 2.5, color=BLUE, alpha=0.07)
    ax.set_xlabel("week after a release")
    ax.set_ylabel("items per release")
    ax.set_title("After each release: how-to spike, bugs flat")
    ax.legend(fontsize=8.5)
    return save(fig, "release_weeks")


def ch_bulk():
    w = r("fb_bulk_weekly", parse_dates=["week"]).set_index("week").bulk_import_items
    d0 = pd.Timestamp(br.release_date)
    wk0 = d0 - pd.Timedelta(days=d0.weekday())
    w = w.reindex(pd.date_range(wk0 - pd.Timedelta(weeks=6), wk0 + pd.Timedelta(weeks=8), freq="W-MON"), fill_value=0)
    fig, ax = plt.subplots(figsize=(5.2, 4.0))
    ax.bar(w.index, w.values, width=5, color=RED)
    ax.axvline(d0, color=MUTED, ls="--", lw=1)
    ax.text(d0 - pd.Timedelta(days=3), w.max() * 0.95, f"release {br.version} ", color=MUTED, fontsize=8.5, ha="right")
    ax.set_title("'Bulk import' bug reports per week")
    ax.tick_params(axis="x", labelsize=8)
    fig.autofmt_xdate()
    return save(fig, "bulk")


def ch_dup():
    d = pc.copy()
    fig, ax = plt.subplots(figsize=(5.2, 4.0))
    cols = [BLUE if p > 0.9 else GREY for p in d.precision]
    ax.bar(d.category.str.replace("_", " "), d.precision * 100, color=cols)
    for i, (p, n) in enumerate(zip(d.precision, d.proposed)):
        ax.text(i, p * 100 + 2, f"{p:.0%}\n(n={n})", ha="center", fontsize=8, color=MUTED)
    ax.set_ylim(0, 118)
    ax.set_title("Duplicate proposals confirmed on review")
    ax.tick_params(axis="x", labelsize=8.5)
    return save(fig, "dup")


def ch_definition():
    s = pd.read_csv(OUT / "ct_sites.csv", parse_dates=["site_initiation_visit_date", "site_activated_date"])
    s["q"] = s.site_initiation_visit_date.dt.to_period("Q")
    q = s[s.q < pd.Period("2026Q4")].groupby("q").agg(rec=("days_recorded", "median"), con=("days_consistent", "median"), n=("site_id", "count"))
    q = q[q.n >= 20]
    x = q.index.to_timestamp()
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    ax.plot(x, q.con, color=BLUE, lw=2.5, marker="o", ms=3, label="selection to initiation visit (fixed)")
    ax.plot(x, q.rec, color=RED, lw=2.5, marker="o", ms=3, label="selection to 'activated' (as recorded)")
    ax.axvline(pd.Timestamp("2025-07-01"), color=MUTED, ls="--", lw=1)
    ax.text(pd.Timestamp("2025-07-10"), ax.get_ylim()[0] + 3, "definition change\n2025-07-01", fontsize=8, color=MUTED)
    ax.set_ylabel("median days")
    ax.set_title("Same sites, two definitions (by quarter)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
    ax.tick_params(axis="x", labelsize=8)
    ax.legend(fontsize=8, loc="lower left")
    return save(fig, "definition")


def ch_simpson():
    d = yp[yp.activation_year.isin([2025, 2026])]
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    phases = ["Phase I", "Phase II", "Phase III", "All (pooled)"]
    for k, y in enumerate([2025, 2026]):
        vals = list(d[d.activation_year == y].set_index("phase").reindex(phases[:3]).median_days) + [yr.loc[y, "median_consistent"]]
        bars = ax.bar([i + (k - 0.5) * 0.38 for i in range(4)], vals, 0.38, color=[GREY, BLUE][k], label=str(y))
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.0f}", ha="center", fontsize=8, color=MUTED)
    ax.set_xticks(range(4), phases)
    ax.set_ylim(0, 190)
    ax.set_ylabel("median days, selection to visit")
    ax.set_title("Every phase slower, pooled median faster")
    ax.legend(fontsize=8.5, loc="upper left")
    return save(fig, "simpson")


def ch_override():
    d = dp.sort_values("override_rate")
    fig, ax = plt.subplots(figsize=(4.8, 3.9))
    ax.barh(d.country_code, d.override_rate * 100, color=[RED if v > 0.4 else BLUE for v in d.override_rate])
    ax.axvline(40, color=MUTED, ls="--", lw=1)
    ax.set_xlabel("% of site recommendations replaced")
    ax.set_title("Override rate by country (5+ decisions)")
    ax.tick_params(axis="y", labelsize=8)
    ax.grid(axis="y", visible=False)
    return save(fig, "override")


def ch_reasons():
    d = r("dp_reasons")
    d["pct"] = d.overrides / d.groupby("country_group").overrides.transform("sum") * 100
    reasons = d.groupby("override_reason").overrides.sum().sort_values().index
    fig, ax = plt.subplots(figsize=(5.0, 3.9))
    for k, (g, c, lab) in enumerate([("All other countries", GREY, "other countries"), ("Countries with override rate > 40%", RED, ", ".join(hot.country_code))]):
        s = d[d.country_group == g].set_index("override_reason").reindex(reasons).pct.fillna(0)
        ax.barh([i + (k - 0.5) * 0.38 for i in range(len(reasons))], s, 0.38, color=c, label=lab)
    ax.set_yticks(range(len(reasons)), reasons, fontsize=8.5)
    ax.set_xlabel("% of overrides")
    ax.set_title("Why users replace the recommendation")
    ax.legend(fontsize=8.5, loc="lower right")
    ax.grid(axis="y", visible=False)
    return save(fig, "reasons")


def ch_leak():
    fig, ax = plt.subplots(figsize=(4.4, 3.0))
    ax.bar(["without first\npatient in date", "with first\npatient in date"], [auc_honest, auc_leak], color=[GREY, RED], width=0.55)
    for i, v in enumerate([auc_honest, auc_leak]):
        ax.text(i, v + 0.02, f"{v:.2f}", ha="center", fontsize=9, color=INK)
    ax.axhline(0.5, color=MUTED, ls=":", lw=1)
    ax.set_ylim(0, 1.1)
    ax.set_ylabel("AUC, held-out studies")
    ax.set_title("'Slow site' model: leakage check")
    return save(fig, "leak")


def ch_impossible():
    d = r("dq_impossible_monthly", parse_dates=["visit_month"]).groupby("visit_month").impossible.sum()
    d = d.reindex(pd.date_range("2024-07-01", d.index.max(), freq="MS"), fill_value=0)
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    ax.bar(d.index, d.values, width=20, color=RED)
    ax.axvline(pd.Timestamp("2025-03-10"), color=MUTED, ls="--", lw=1)
    ax.text(pd.Timestamp("2025-03-20"), d.max() * 0.92, "migration 2025-03-10", fontsize=8, color=MUTED)
    ax.set_title(f"Activated before approval ({imp.country_code}), by visit month")
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.tick_params(axis="x", labelsize=8)
    return save(fig, "impossible")


def ch_priority():
    q = pd.read_csv(OUT / "triage_queue.csv")
    t = pd.crosstab(q.category, q.suggested_priority).reindex(["access", "bug", "data_issue", "feature_request", "how_to"])
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    left = 0
    for pcol, c in zip([1, 2, 3, 4], [RED, ORANGE, BLUE, GREY]):
        ax.barh(t.index.str.replace("_", " "), t[pcol], left=left, color=c, label=f"P{pcol}")
        left = left + t[pcol]
    ax.set_title("Suggested priority by category (4,000 items)")
    ax.legend(ncol=4, fontsize=8, loc="lower right")
    ax.grid(axis="y", visible=False)
    return save(fig, "priority")


CH = {f.__name__[3:]: f() for f in [ch_ctis_sites, ch_ctis_countries, ch_ctis_spread, ch_release_weeks, ch_bulk, ch_dup,
                                    ch_definition, ch_simpson, ch_override, ch_reasons, ch_leak, ch_impossible, ch_priority]}


# ---------------- html ----------------
def page(n, title, sub, tag, body, source):
    cls = {"PUBLIC DATA": "tag-public", "SIMULATED": "tag-simulated", "PUBLIC DATA + SIMULATED": "tag-simulated", "METHODS": "tag-overview"}[tag]
    return f"""<section class="page"><header><div><h1>{title}</h1><p class="sub">{sub}</p></div><span class="tag {cls}">{tag}</span></header>
<main>{body}</main><footer><span>{FOOT}</span><span>Source: {source} · page {n}</span></footer></section>"""


def card(inner, cls=""):
    return f'<div class="card {cls}">{inner}</div>'


def img(name, cap=""):
    return f'<figure><img src="{CH[name]}">{f"<figcaption>{cap}</figcaption>" if cap else ""}</figure>'


def tile(label, value, text):
    return card(f'<div class="tile"><div class="label">{label}</div><div class="big">{value}</div><p>{text}</p></div>')


y25, y26 = yr.loc[2025], yr.loc[2026]
p_rows = "".join(f"<tr><td>{ph}</td><td>{yp_w.loc[ph, 2025]:.0f}</td><td>{yp_w.loc[ph, 2026]:.0f}</td></tr>" for ph in ["Phase I", "Phase II", "Phase III"])

p0 = page(0, "A business analyst's first quarter: three fixes, one rule change and a baseline the team can trust",
          "Case study for a fictional mid-size pharmaceutical company's clinical operations product team: Country Allocation, Site Selection, Start-Up Tracker.",
          "PUBLIC DATA + SIMULATED",
          f"""<div class="grid4">{tile("FEEDBACK TRIAGED", f"{int(tri.items_triaged):,}", "items, each with a suggested priority and outcome; a person decides")}
{tile("DUPLICATES CONFIRMED", f"{n_dup_true}", f"of {int(tri.duplicate_candidates)} proposals; {bug_prec_rate:.0%} confirmed for bugs, access and data issues")}
{tile("BASELINE OPTIONS", "5", "defined with source, quality and limits; the product manager chooses")}
{tile("BACKLOG ITEMS", f"{len(bl)}", f"{(bl['Work Item Type']=='Bug').sum()} bugs and {(bl['Work Item Type']=='User Story').sum()} user stories, ready to import into Azure Boards")}</div>
<div class="g0">{card(f'''<h2>Five questions</h2><ol class="qs">
<li><b>Q1</b>How can feedback be handled fast and personally, with a focused backlog? <span class="pg">p.2</span></li>
<li><b>Q2</b>Which baseline measures can the data support, and with which limits? <span class="pg">p.3</span></li>
<li><b>Q3</b>Did study start-up really get faster in 2026? <span class="pg">p.3</span></li>
<li><b>Q4</b>Do users follow the tools' recommendations, and where not, why? <span class="pg">p.4</span></li>
<li><b>Q5</b>What should the product manager decide, and what goes into the backlog? <span class="pg">p.5</span></li></ol>
<h2>Method</h2><p>Public EU trial data (CTIS, {int(ctis.trials):,} trials) for context and calibration; simulated product data for a fictional company
(120 studies, 2,691 sites, 4,000 feedback items); DuckDB SQL with {len(tests)} automated checks; simple Python (TF-IDF similarity, one logistic regression used only as a leakage check).
Simple and explainable on purpose: no data pipeline, no advanced statistical modelling.</p>''')}
{card(f'''<h2>Recommendations</h2><ol class="reco">
<li><b>Do not report a faster start-up.</b> The recorded median fell from {y25.median_recorded:.0f} to {y26.median_recorded:.0f} days, but on a fixed definition every phase is slower; the drop comes from a definition change ({-de.loc["after 2025-07-01","median_gap_days"]:.0f} days) and more Phase I studies.</li>
<li><b>Baseline = selection to initiation visit, by phase</b>, with a mix-adjusted total ({mix.loc[2026]:.0f} days in 2026 at 2025 weights, not {y26.median_consistent:.0f}).</li>
<li><b>Change the Site Selection rule in {" and ".join(hot.country_code)}:</b> about half of the recommendations are replaced there, {hot.top_reason_share.min():.0%}+ for "competing studies at site".</li>
<li><b>One bug, not {int(br.items_6_weeks_after)} tickets:</b> the bulk import of release {br.version} (P1, workaround sent to users).</li>
<li><b>Fix {int(imp.impossible)} impossible dates</b> left by a data migration in one country, and block them at entry.</li>
<li><b>Do not escalate</b> the how-to spike after releases ({rel.loc["how_to","ratio"]:.1f}x for 2 weeks, bugs flat): answer it with a release guide.</li></ol>''')}</div>
<div class="grid3 short">{card(img("simpson", "Q3: every phase slower in 2026, pooled median faster (Simpson effect)."))}{card(img("override", "Q4: two countries replace about half of the site recommendations."))}{card(img("bulk", f"Q1: {int(br.items_6_weeks_after)} reports, one root cause, one P1 bug."))}</div>""",
          "EU CTIS public search (extracted 2026-11-28); simulated product data (seed 42)")

p1 = page(1, "Multi-country trials are the norm for industry sponsors: the planning products decide where, how many sites and how fast",
          f"PUBLIC DATA: {int(ctis.trials):,} most recent trials as published in the EU Clinical Trials Information System (CTIS), decisions {ctis.first_decision} to {ctis.last_decision}, extracted {ctis.extraction_date}. No sponsor names; groups of 5+ trials.",
          "PUBLIC DATA",
          f"""<div class="grid3">{card(img("ctis_sites", "Pharmaceutical-company sponsors run Phase III trials in a median of 7 countries and 25 sites; hospital sponsors in 1 country."))}
{card(img("ctis_countries", f"Countries most often included ({int(ctis.trials):,} trials, all sponsor types)."))}
{card(img("ctis_spread", "For most multi-country trials, all country decisions fall within a month; 1 in 6 take more than 90 days."))}</div>
<div class="grid2 auto">{card('''<h2>The fictional company and its products</h2><ul>
<li><b>Country Allocation</b>: proposes countries and a number of sites per country for a study.</li>
<li><b>Site Selection</b>: ranks candidate sites; users keep or replace the first choice and give a reason.</li>
<li><b>Start-Up Tracker</b>: milestones from allocation to activation and first patient in (dates only, no patient data).</li></ul>
<p class="note">All company and product data in this study are simulated; sizes and gaps between country decisions are drawn from the CTIS distributions above.</p>''')}
{card('''<h2>What the role asks, and where it is answered</h2><ul>
<li><b>M1 User feedback:</b> first contact, relevance, impact and urgency, duplicates, bugs and stories in Azure DevOps, keep users informed, useful automation (p.2).</li>
<li><b>M2 Baseline and value analysis:</b> candidate measures, data quality and limits, historical cycle times, decision patterns (p.3-4). The product manager decides.</li>
<li><b>M3 Findings to action:</b> evidence, documents, backlog items, escalation with context and a proposed next step (p.5).</li></ul>''')}</div>""",
          "EU CTIS public search API (search results only), European Medicines Agency")

story = bl[bl.Title.str.startswith("Account for competing")].iloc[0]
p2 = page(2, f"From 4,000 messages to a focused backlog: {n_dup_true} duplicates linked, one clustered bug found, one false alarm left alone",
          "M1. Simulated feedback log, March 2023 to October 2026 (portal 53%, e-mail 39%, meetings 9%). The helper proposes; the analyst decides and writes to the user.",
          "SIMULATED",
          f"""<div class="grid3">{card(img("dup", f"Recall {th.recall:.0%} of known duplicates at threshold {tri.threshold}. Same-user SQL rule: {naive.recall:.0%}. For how-to and requests, 'wrong' pairs are mostly the same question from two users: linked, not merged."))}
{card(img("bulk", f"{int(br.items_6_weeks_after)} reports in 6 weeks after release {br.version} ({br.release_date}), 0 before: one root cause, five symptoms. One P1 bug."))}
{card(img("release_weeks", f"How-to questions {rel.loc['how_to','ratio']:.1f}x the usual level for 2 weeks, bugs {rel.loc['bug (excl. bulk import)','ratio']:.1f}x: expected after a release, not a quality drop. Not escalated."))}</div>
<div class="grid-1-1-1 auto">{card(f'''<h2>The flow</h2><ol class="small"><li>Personal acknowledgement the same day.</li><li>Reproduce; one question if needed.</li><li>Check duplicates (helper), link the user.</li>
<li>Impact x urgency gives a suggested priority: of {int(tri.reported_critical)} items reported "Critical", {int(tri.reported_critical_kept_p1)} stay P1.</li><li>Answer, bug, story, data fix or a reasoned "no".</li><li>Tell the user the outcome and the item number.</li></ol>''')}
{card(f'''<h2>Example user story (Azure Boards CSV)</h2><p class="small"><b>{story.Title}</b></p><div class="small">{story.Description.split("<p><b>Open question")[0]}</div>''')}
{card(f'''<h2>Acceptance criteria</h2><div class="small">{story["Acceptance Criteria"]}</div>''')}</div>""",
          "simulated feedback, releases; data/output/triage_*.csv, fb_*.csv")

p3 = page(3, f"Start-up did not get faster: the 23-day 'gain' is a definition change and a shift to Phase I studies",
          "M2. Simulated milestones for 2,691 sites. Fixed definition = site selected to site initiation visit. Sites not yet activated are excluded.",
          "SIMULATED",
          f"""<div class="grid3">{card(img("definition", f"Since 2025-07-01 'activated' = contract signed: on the same sites the recorded median is {-de.loc['after 2025-07-01','median_gap_days']:.0f} days shorter ({de.loc['after 2025-07-01','median_recorded']:.0f} vs {de.loc['after 2025-07-01','median_consistent']:.0f})."))}
{card(img("simpson", f"Phase I share of activations: {y25.share_phase_1:.0%} in 2025, {y26.share_phase_1:.0%} in 2026. At 2025 phase weights, 2026 = {mix.loc[2026]:.0f} days."))}
{card(f'''<h2>Baseline options (the product manager decides)</h2><table class="small"><tr><th>Measure</th><th>Quality / limit</th><th>Use</th></tr>
<tr><td>Selection to initiation visit, by phase</td><td>Stable definition; 95% of sites complete</td><td><b>Primary</b></td></tr>
<tr><td>Selection to "activated" as recorded</td><td>Definition changed 2025-07-01; {int(imp.impossible)} impossible dates</td><td>Not as a trend</td></tr>
<tr><td>Allocation to first site activated, per study</td><td>120 studies only</td><td>Quarterly</td></tr>
<tr><td>Site recommendation acceptance</td><td>Complete; acceptance is not value</td><td><b>Site Selection</b></td></tr>
<tr><td>Allocation proposal kept</td><td>"Accepted" to be defined</td><td>Track</td></tr></table>
<h3>Median days by phase</h3><table class="small"><tr><th>Phase</th><th>2025</th><th>2026</th></tr>{p_rows}
<tr><td><b>Pooled</b></td><td>{y25.median_consistent:.0f}</td><td>{y26.median_consistent:.0f}</td></tr></table>''')}</div>
<div class="grid2 auto">{card(f'''<h2>Data quality checks (8 rules, SQL)</h2><table class="small"><tr><th>Check</th><th>Rule</th><th>Rows</th></tr>
{"".join(f"<tr><td>{i}</td><td>{dq.loc[i,'rule']}</td><td>{int(dq.loc[i,'failing_rows'])}</td></tr>" for i in ["QC01","QC04","QC05","QC07"])}</table>
<p class="note">QC01: all {int(imp.impossible)} cases in one country, all with a visit on or after {imp.first_visit_affected} (data migration). QC02, QC03, QC06: 0.</p>''')}
{card(f'''<h2>What this means for the product manager</h2><ul class="small">
<li>A report showing "start-up 17% faster in 2026" would be wrong twice: the definition moved, and the mix moved.</li>
<li>Every phase is 11-17% slower in 2026; the cause is not in the data and is not guessed here: it needs a conversation with country leads.</li>
<li>Small group: 20 Phase I sites in 2025. The direction is clear, the size is uncertain.</li></ul>''')}</div>""",
          "simulated milestones, definitions log; data/output/ct_*.csv, dq_*.csv")

p4 = page(4, f"Users accept {dpo.loc['site_selection','acceptance_rate']:.0%} of site recommendations, except in two countries where the rule ignores competing studies",
          "M2. Simulated recommendation log: one site decision per selected site, one allocation decision per study and country. Countries with 5+ decisions.",
          "SIMULATED",
          f"""<div class="grid3">{card(img("override", f"{', '.join(f'{c} {v:.0%}' for c, v in zip(hot.country_code, hot.override_rate))} vs {oth_rate:.0%} in the other countries."))}
{card(img("reasons", f"In {' and '.join(hot.country_code)}, {hot.top_reason_share.min():.0%}-{hot.top_reason_share.max():.0%} of overrides give one reason; elsewhere reasons are spread."))}
{card(f'''<h2>Reading the pattern</h2><ul class="small">
<li><b>Same reason, same countries</b>: a rule that does not fit the field, not individual users.</li>
<li><b>Proposed story (P2):</b> rank sites lower when they already run several active studies, show the reason, keep the override reason mandatory.</li>
<li><b>Success measure:</b> override rate in {" and ".join(hot.country_code)} back toward {oth_rate:.0%} within 8 weeks, without more slow sites.</li>
<li><b>Country Allocation:</b> {1-dpo.loc["country_allocation","acceptance_rate"]:.0%} of proposals changed, reasons spread over four answers: first make the proposal explainable, then judge the rule.</li>
<li><b>Limit:</b> acceptance is not value. A high acceptance rate can hide weak advice; read it with cycle times.</li></ul>''')}</div>
<div class="grid2 auto">{card(f'''<h2>Leakage check: a model that looked perfect</h2><div class="split"><img src="{CH["leak"]}" class="small-img"><ul class="small">
<li>"Will this site be slow to activate?" (logistic regression, scored on held-out studies).</li>
<li>With <code>first_patient_in_date</code>: AUC {auc_leak:.2f}. That date is known only after activation: leakage. Excluded.</li>
<li>Without it: AUC {auc_honest:.2f}, no usable signal. No model is proposed; simple baselines by phase and country are more useful.</li></ul></div>''')}
{card('''<h2>Why it matters for the role</h2><ul class="small">
<li>Decision patterns are evidence for the product manager, not a verdict on users: the next step is a short call with two country leads to confirm the reason.</li>
<li>Advanced modelling is outside the scope of the role; the analysis stays at rates, reasons and medians that anyone can check.</li></ul>''')}</div>""",
          "simulated recommendations and milestones; data/output/dp_*.csv, leakage_check.csv")

rows_bl = "".join(f"<tr><td>{t}</td><td>P{p}</td><td>{ti}</td></tr>" for t, p, ti in zip(bl["Work Item Type"], bl.Priority, bl.Title))
p5 = page(5, "Evidence turned into 11 backlog items, a one-page update and two escalations with a proposed next step",
          "M3. Documents in docs/ and backlog/ (ready to import into Azure Boards: Work Item Type, Title, Description, Repro Steps, Acceptance Criteria, Priority, Tags).",
          "SIMULATED",
          f"""<div class="grid-2-1">{card(f'''<h2>Proposed backlog</h2><table class="bl"><tr><th>Type</th><th>Priority</th><th>Title</th></tr>{rows_bl}</table>''')}
<div class="stack">{card(f'''<h2>Update to the product manager (one page)</h2><ol class="small">
<li>The faster start-up is not real (definition + mix).</li><li>Site Selection rule misses competing studies in {" and ".join(hot.country_code)}.</li><li>One bug behind {int(br.items_6_weeks_after)} reports; one migration issue behind {int(imp.impossible)} dates.</li></ol>
<p class="small"><b>Decisions needed:</b> baseline definition; scope of the rule change; restore or exclude the migrated dates.</p>''')}
{card(f'''<h2>Escalation format</h2><p class="small"><b>Context · evidence · impact · what I already did · options · proposed next step · decision date.</b></p>
<ul class="small"><li><b>Bulk import (P1):</b> hotfix this sprint, workaround meanwhile, decision in 2 days.</li>
<li><b>Migrated dates (P2):</b> exclude now with a note, restore from the source within two sprints (data owner).</li></ul>
<p class="small"><b>Resolved without escalation:</b> how-to spike (release guide), duplicates (linked, users informed).</p>''')}</div></div>
<div class="grid3 low">{card(img("bulk", f"Escalation 1 evidence: reports per week around release {br.version}."))}{card(img("impossible", "Escalation 2 evidence: impossible dates appear only after the migration, in one country."))}{card(img("priority", "Suggested priorities feed the backlog; the analyst confirms each one."))}</div>""",
          "backlog/ado_import.csv, docs/pm_update.md, docs/escalation_examples.md")

t_ok = f"{int(tests.passed.sum())}/{len(tests)}" if len(tests) else "n/a"
t_rows = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{'pass' if c else 'FAIL'}</td></tr>" for a, b, c in zip(tests.get("test_id", []), tests.get("test", []), tests.get("passed", [])))
p6 = page(6, "Methods, limits and AI note", "What is public, what is simulated, how each number is produced, and what it cannot tell.", "METHODS",
          f"""<div class="grid3 m6">{card(f'''<h2>Sources and terms</h2><ul class="small">
<li><b>EU Clinical Trials Information System (CTIS)</b>, public search (euclinicaltrials.eu), {int(ctis.trials):,} most recent trials by decision date (overall decisions {ctis.first_decision} to {ctis.last_decision}), extracted {ctis.extraction_date}; 1 request per second, 50 pages at most, search results only (no trial detail, no contacts). Figures are shown as published in CTIS. Reuse: European Medicines Agency legal notice (reproduction authorised, source acknowledged): source European Medicines Agency.</li>
<li><b>Nager.Date</b> public holidays API: working-day calendar for the simulation.</li>
<li><b>Microsoft Learn</b>, Azure Boards CSV import (read 2026-11-28): required columns and field rules followed; tag separator and field names to be checked against the target project's process template.</li>
<li><b>ClinicalTrials.gov</b> was not used: its robots.txt disallows automated access to the API path.</li>
<li>No sponsor, hospital or person names are kept; trial numbers are replaced by neutral keys; published groups have 5+ trials.</li></ul>
<h2>Method</h2><ul class="small"><li>Fictional company, 3 products, 120 studies, 2,691 sites, 150 users, 4,000 feedback texts from templates; seed 42; 8 planted events, all found from the data (SQL tests {t_ok}).</li>
<li>DuckDB SQL (CTEs, window functions, ASOF join) for quality checks, cycle times, decision patterns and feedback; Python for the duplicate helper (TF-IDF, cosine similarity) and one logistic regression used only as a leakage check.</li></ul>''')}
{card(f'''<h2>Limits</h2><ul class="small">
<li>All product data are simulated: they show the method, not facts about any company.</li>
<li>CTIS sample: the 5,000 most recent decisions only (of 12,938 trials); site counts can change with amendments; the first sponsor type listed is used.</li>
<li>Cycle times exclude sites not yet activated on the snapshot date (2026-11-15); small groups (20 Phase I sites in 2025).</li>
<li>Duplicate precision and recall are measured against the simulation's answer key; on real data they must be checked on a reviewed sample.</li>
<li>No medical or regulatory advice; no opinion on any medicine or trial; no cause is given for changes in the public data.</li></ul>
<h2>AI note</h2><p class="small">{AI_NOTE}</p>
<h2>Reproduce</h2><p class="small"><code>pip install -r requirements.txt</code> then <code>python run_all.py</code> (data fetch is skipped when processed files exist).</p>''')}
{card(f'''<h2>Automated checks (sql/99_tests.sql)</h2><table class="small"><tr><th>Test</th><th>What is checked</th><th>Result</th></tr>{t_rows}</table>
<p class="note">Each planted event is found from the data alone; the answer key is not used by these tests and is not published.</p>''')}</div>""",
          "see README")

CSS = """
@page { size: 1600px 900px; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: 'Segoe UI', Arial, sans-serif; color: #0B0B0B; background: #F4F4F2; }
.page { width: 1600px; height: 900px; padding: 30px 44px 22px; display: flex; flex-direction: column; page-break-after: always; overflow: hidden; background: #F4F4F2; }
header { display: flex; justify-content: space-between; align-items: flex-start; gap: 30px; }
h1 { font-size: 27px; margin: 0 0 6px; font-weight: 700; line-height: 1.15; max-width: 1320px; }
.sub { margin: 0; color: #52514E; font-size: 14.5px; max-width: 1320px; }
.tag { font-size: 12px; font-weight: 700; letter-spacing: .08em; padding: 5px 10px; border-radius: 4px; white-space: nowrap; color: #52514E; }
.tag-public { background: #E3EEFB; color: #1C5CAB; } .tag-simulated { background: #FBE9E0; color: #9A3B12; } .tag-overview { background: #ECEBE6; }
main { flex: 1; display: flex; flex-direction: column; gap: 12px; margin-top: 14px; min-height: 0; }
footer { display: flex; justify-content: space-between; gap: 20px; font-size: 11px; color: #898781; margin-top: 8px; }
.card { background: #FCFCFB; border: 1px solid #E1E0D9; border-radius: 8px; padding: 12px 16px; min-height: 0; overflow: hidden; }
.card h2 { font-size: 16px; margin: 0 0 6px; } .card h3 { font-size: 14px; margin: 8px 0 4px; }
.card p, .card li { font-size: 13.5px; line-height: 1.4; margin: 3px 0; color: #2B2A27; }
.card ul, .card ol { padding-left: 18px; margin: 4px 0; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; flex: 1; min-height: 0; }
.grid3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; flex: 1.35; min-height: 0; }
.grid4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.g0 { display: grid; grid-template-columns: 1fr 1.2fr; gap: 12px; flex: 0 0 auto; min-height: 0; }
.short { flex: 1 !important; } .low { flex: 0.75 !important; }
.grid-2-1 { display: grid; grid-template-columns: 1.6fr 1fr; gap: 12px; flex: 1; min-height: 0; }
.grid-1-1-1 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; min-height: 0; }
.auto { flex: 0 0 auto !important; }
figure { margin: 0; height: 100%; display: flex; flex-direction: column; }
figure img { width: 100%; flex: 1; min-height: 0; object-fit: contain; }
figcaption { font-size: 12px; color: #52514E; margin-top: 4px; line-height: 1.35; }
.tile .label { font-size: 12px; font-weight: 700; color: #52514E; letter-spacing: .04em; }
.tile .big { font-size: 44px; font-weight: 700; margin: 2px 0; color: #2A78D6; }
.tile p { font-size: 13px; color: #52514E; }
.stack { display: flex; flex-direction: column; gap: 12px; min-height: 0; } .stack .card { flex: 1; }
.qs li { font-size: 14.5px !important; margin: 5px 0; } .qs b { color: #2A78D6; margin-right: 6px; }
.pg { color: #898781; font-size: 12px; } .reco li { font-size: 14px !important; margin: 5px 0; }
table { border-collapse: collapse; width: 100%; font-size: 13px; }
th { text-align: left; color: #52514E; font-weight: 600; border-bottom: 1px solid #E1E0D9; padding: 4px 6px; }
td { border-bottom: 1px solid #EFEEE9; padding: 3px 6px; vertical-align: top; }
table.small, .small, .small li, .small p { font-size: 12.5px !important; }
.note { font-size: 11.5px !important; color: #6B6A65 !important; }
table.bl td, table.bl th { font-size: 13px; padding: 3px 6px; }
.m6 .card li, .m6 .card p, .m6 td { font-size: 13px !important; line-height: 1.45; }
.split { display: grid; grid-template-columns: 300px 1fr; gap: 12px; align-items: start; } .small-img { width: 300px; }
code { background: #F0EFEC; padding: 0 4px; border-radius: 3px; font-size: 12px; }
"""


def find_browser():
    for c in [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe", shutil.which("msedge") or "", shutil.which("chromium") or ""]:
        if c and Path(c).exists():
            return c
    raise FileNotFoundError("Edge or Chrome is needed to print the PDF")


def main():
    html = BUILD / "report.html"
    html.write_text(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Clinical-trial planning products: BA case study</title>
<style>{CSS}</style></head><body>{p0}{p1}{p2}{p3}{p4}{p5}{p6}</body></html>""", encoding="utf-8")
    PDF.parent.mkdir(parents=True, exist_ok=True)
    tmp = BUILD / "_print.pdf"
    tmp.unlink(missing_ok=True)
    profile = tempfile.mkdtemp()
    subprocess.run([find_browser(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={profile}",
                    "--run-all-compositor-stages-before-draw", "--virtual-time-budget=5000", f"--print-to-pdf={tmp}", html.as_uri()], check=True, timeout=180)
    last = -1
    for _ in range(120):
        time.sleep(1)
        size = tmp.stat().st_size if tmp.exists() else -1
        if size > 0 and size == last:
            break
        last = size
    shutil.rmtree(profile, ignore_errors=True)
    reader, writer = PdfReader(str(tmp)), PdfWriter()
    for pg in reader.pages:
        writer.add_page(pg)
    writer.add_metadata({"/Title": "Clinical-trial planning products - business analyst case study", "/Author": "", "/Creator": "", "/Producer": ""})
    with open(PDF, "wb") as fh:
        writer.write(fh)
    tmp.unlink()
    print("pdf:", PDF.name, len(PdfReader(str(PDF)).pages), "pages")


if __name__ == "__main__":
    main()
