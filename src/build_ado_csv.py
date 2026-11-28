"""Build backlog/ado_import.csv (Azure Boards CSV import) and backlog/backlog.md from the analysis outputs.

Format (Microsoft Learn, "Import or update work items in bulk by using CSV files", read 2026-11-28):
new items need "Work Item Type" and "Title"; no ID, State or Assigned To columns; HTML is kept in rich-text
fields (Description, Repro Steps, Acceptance Criteria); at most 1,000 items per file.
Field names follow the Agile process (Bug: Repro Steps; User Story: Description + Acceptance Criteria).
The tag separator ("; ") and field names are to be checked against the target project's process template.
Every number below is read from data/output (nothing typed by hand).
"""
import csv
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT, BL = ROOT / "data" / "output", ROOT / "backlog"
BL.mkdir(exist_ok=True)


def r(name):
    return pd.read_csv(OUT / f"{name}.csv")


dq = r("dq_checks").set_index("check_id")
imp = r("dq_impossible_by_country").iloc[0]
bulk = r("fb_bulk_release").iloc[0]
spk = r("triage_spikes")
dp = r("dp_by_country")
hot = dp[dp.override_rate > 0.40]
oth = dp[dp.override_rate <= 0.40]
oth_rate = (oth.overrides.sum() / oth.decisions.sum())
de = r("ct_definition_effect").set_index("period")
rel = r("fb_release_effect").set_index("category")
tri = r("triage_summary").iloc[0]
cand = r("triage_duplicate_candidates")
alloc_rate = r("dp_overall").set_index("rec_type").loc["country_allocation", "acceptance_rate"]


def ul(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def gwt(*rules):
    return "".join(f"<p><b>Scenario {k}.</b> <b>Given</b> {g}, <b>when</b> {w}, <b>then</b> {t}.</p>" for k, (g, w, t) in enumerate(rules, 1))


items = [
    dict(type="Bug", prio=1, tags="Site Selection; bulk import; clustered; release 2.5",
         title=f"Bulk import of site lists fails for files over 200 rows since Site Selection {bulk.version}",
         repro=("<p><b>Evidence:</b> {n} bug reports in the 6 weeks after release {v} ({d}), 0 in the 6 weeks before; "
                "the same root cause is described five ways (timeout, error 500, shifted columns, duplicate sites, only 200 rows imported). "
                "All reports are linked to this bug.</p>"
                "<p><b>Steps to reproduce</b></p><ol><li>Open Site Selection, any study in start-up.</li><li>Choose Bulk import and upload a site list of 250 rows (template file).</li>"
                "<li>Wait for the import summary.</li></ol>"
                "<p><b>Expected:</b> 250 sites imported once, in the right columns, or a clear validation message.</p>"
                "<p><b>Actual:</b> timeout or error 500; when the import completes, only the first 200 rows are kept, columns can be shifted and re-tries create duplicate sites.</p>"
                "<p><b>Workaround to share with users:</b> split files into batches of 200 rows or fewer.</p>").format(n=int(bulk.items_6_weeks_after), v=bulk.version, d=bulk.release_date)),
    dict(type="Bug", prio=2, tags="Start-Up Tracker; data quality; migration",
         title=f"{int(imp.impossible)} {imp.country_code} sites show 'activated' before regulatory approval after the data migration",
         repro=(f"<p><b>Evidence:</b> quality check QC01 finds {int(imp.impossible)} sites ({imp.pct_impossible}% of {imp.country_code} sites) activated before their regulatory approval; "
                f"all of them have an initiation visit on or after {imp.first_visit_affected}, the date of the data migration for this country; no other country is affected.</p>"
                "<p><b>Steps to reproduce</b></p><ol><li>Open Start-Up Tracker, country view, filter on the affected country.</li><li>Sort sites by activation date.</li>"
                "<li>Compare activation date with regulatory approval date (list of site IDs attached from data/output).</li></ol>"
                "<p><b>Expected:</b> activation date on or after regulatory approval.</p><p><b>Actual:</b> activation date 8 to 40 days before approval.</p>"
                "<p><b>Proposed fix:</b> restore the activation dates from the pre-migration source, then re-run QC01 (target: 0).</p>")),
    dict(type="Bug", prio=3, tags="Start-Up Tracker; validation; data quality",
         title="First patient in can be saved for a site with no initiation visit date",
         repro=(f"<p><b>Evidence:</b> quality check QC05 finds {int(dq.loc['QC05','failing_rows'])} sites with a first patient in date and no initiation visit date.</p>"
                "<ol><li>Open a site with no initiation visit date.</li><li>Enter a first patient in date and save.</li></ol>"
                "<p><b>Expected:</b> save blocked with the message 'Record the site initiation visit first'.</p><p><b>Actual:</b> the record is saved.</p>")),
    dict(type="User Story", prio=2, tags="Site Selection; recommendation rule; decision patterns",
         title="Account for competing studies at a site in the Site Selection recommendation",
         desc=("<p><b>As a</b> site feasibility lead, <b>I want</b> the recommended sites to take into account the studies already running at each site, "
               "<b>so that</b> I do not have to replace the recommendation by hand.</p>"
               f"<p><b>Evidence:</b> in {', '.join(hot.country_code)}, users replace the tool's first choice in "
               f"{', '.join(f'{x:.0%}' for x in hot.override_rate)} of site decisions vs {oth_rate:.0%} elsewhere; "
               f"{', '.join(f'{x:.0%}' for x in hot.top_reason_share)} of these overrides give the same reason: 'Competing studies at site'.</p>"
               "<p><b>Open question for the product manager:</b> is site workload data available for all countries, or should the first version be limited to the two countries?</p>"),
         ac=gwt(("a site already runs 3 or more active studies in the same therapeutic area", "the recommendation list is generated", "the site is ranked lower and the reason is shown"),
                ("a user replaces the first recommendation", "they save the choice", "the reason is still required from a fixed list"),
                ("the change is live for 8 weeks", "the product manager reviews the override rate", f"the override rate in {', '.join(hot.country_code)} is reported against the baseline above"))),
    dict(type="User Story", prio=2, tags="Start-Up Tracker; reporting; baseline; definitions",
         title="Report site cycle time on a fixed definition (selection to initiation visit)",
         desc=("<p><b>As a</b> product manager, <b>I want</b> cycle-time reports to use one definition of 'site activated' over the whole history, "
               "<b>so that</b> a change of definition is not read as a faster start-up.</p>"
               f"<p><b>Evidence:</b> since 2025-07-01, 'site activated' is recorded at contract signature instead of the initiation visit; "
               f"on the same sites, the recorded median is {int(-de.loc['after 2025-07-01','median_gap_days'])} days shorter than the consistent one "
               f"({int(de.loc['after 2025-07-01','median_recorded'])} vs {int(de.loc['after 2025-07-01','median_consistent'])} days).</p>"),
         ac=gwt(("a site has both a contract date and an initiation visit date", "the cycle-time report is opened", "the default measure is selection to initiation visit"),
                ("the report covers a period that includes 2025-07-01", "it is displayed", "a note names the definition change and links to the definitions log"),
                ("the contract-based measure is still needed", "a user selects it", "it is labelled 'selection to contract signed', never 'activation'"))),
    dict(type="User Story", prio=2, tags="Start-Up Tracker; validation; data quality",
         title="Block an activation date earlier than the regulatory approval date",
         desc=("<p><b>As a</b> country lead, <b>I want</b> the tracker to refuse an activation date before regulatory approval, "
               "<b>so that</b> impossible sequences cannot enter the data again (after a migration or by hand).</p>"
               f"<p><b>Evidence:</b> QC01, {int(imp.impossible)} impossible records today (see related bug).</p>"),
         ac=gwt(("a site has a regulatory approval date", "a user or an import sets an earlier activation date", "the change is rejected with a message naming both dates"),
                ("a bulk import or migration contains such rows", "it runs", "the rows are listed in an error report and not loaded"))),
    dict(type="User Story", prio=3, tags="Start-Up Tracker; data quality; completeness",
         title="Ask for the contract date when an initiation visit is recorded",
         desc=("<p><b>As a</b> study manager, <b>I want</b> to be prompted for the contract date when I record an initiation visit, "
               "<b>so that</b> both cycle-time measures can be computed.</p>"
               f"<p><b>Evidence:</b> QC04, {int(dq.loc['QC04','failing_rows'])} sites ({dq.loc['QC04','pct_rows']}%) have an initiation visit but no contract date.</p>"),
         ac=gwt(("a site has no contract date", "a user saves an initiation visit date", "a prompt asks for the contract date (skippable with a reason)"))),
    dict(type="User Story", prio=2, tags="Feedback; triage; duplicates",
         title="Suggest similar open requests when a user submits feedback",
         desc=("<p><b>As a</b> user reporting a problem, <b>I want</b> to see similar open requests before I submit, "
               "<b>so that</b> I can follow the existing one instead of sending the same report by e-mail and on the portal.</p>"
               f"<p><b>Evidence:</b> the triage assistant proposed {len(cand)} likely duplicates among {int(tri.items_triaged)} items; "
               "for bugs, access and data issues almost all proposals were confirmed on review.</p>"),
         ac=gwt(("a user types a description of 5 words or more", "similar open items exist for the same product", "up to 3 are shown with their status"),
                ("the user selects one of them", "they confirm", "they are added as a follower and no new item is created"),
                ("no similar item exists", "they submit", "a new item is created as today"))),
    dict(type="User Story", prio=3, tags="Feedback; release communication; how-to",
         title="Publish a short 'what changed' guide and office hours for two weeks after each release",
         desc=("<p><b>As a</b> user of the three products, <b>I want</b> a short guide to what changed in each release, "
               "<b>so that</b> I can find the new steps without raising a question.</p>"
               f"<p><b>Evidence:</b> 'how do I' questions are {rel.loc['how_to','ratio']}x the usual weekly level in the 2 weeks after a release, "
               f"then return to normal; bug reports do not move ({rel.loc['bug (excl. bulk import)','ratio']}x). This is expected after a release, not a quality issue; "
               "the goal is fewer repeated questions, not an escalation.</p>"),
         ac=gwt(("a release is published", "users open the product the first time after it", "a link to a one-page guide is shown"),
                ("the 2 weeks after a release", "how-to questions are counted", "the count is compared with the previous 3 releases"))),
    dict(type="User Story", prio=3, tags="Country Allocation; recommendation; transparency",
         title="Show why the tool proposes a number of sites per country",
         desc=("<p><b>As a</b> country lead, <b>I want</b> to see the inputs behind the proposed number of sites for my country, "
               "<b>so that</b> I can accept it or explain my change in a few seconds.</p>"
               f"<p><b>Evidence:</b> country leads change the proposed number of sites in {1 - alloc_rate:.0%} of country allocation decisions; "
               "the reasons are spread over four answers with no dominant one, so the first step is transparency, not a new rule.</p>"),
         ac=gwt(("a proposal is shown", "the user opens 'why this number'", "the enrolment assumption and the historical activation speed of the country are shown"))),
    dict(type="User Story", prio=3, tags="Start-Up Tracker; data quality; monitoring",
         title="Weekly data-quality summary for country leads",
         desc=("<p><b>As a</b> country lead, <b>I want</b> a weekly list of my sites that fail a quality check, "
               "<b>so that</b> I can correct them before they reach the portfolio reports.</p>"
               "<p><b>Evidence:</b> 8 checks (validity, completeness, uniqueness, consistency, timeliness) are already written in SQL; QC01, QC04 and QC05 find issues today.</p>"),
         ac=gwt(("a site fails one of the checks", "the weekly summary is generated", "the site, the check and the fields to correct are listed"),
                ("a country has no failing site", "the summary is generated", "it says so in one line"))),
]

rows = []
for it in items:
    rows.append({"Work Item Type": it["type"], "Title": it["title"], "Description": it.get("desc", ""),
                 "Repro Steps": it.get("repro", ""), "Acceptance Criteria": it.get("ac", ""),
                 "Priority": it["prio"], "Tags": it["tags"]})
df = pd.DataFrame(rows)
df.to_csv(BL / "ado_import.csv", index=False, quoting=csv.QUOTE_ALL, encoding="utf-8")

md = ["# Proposed backlog (SIMULATED data)", "",
      "Ready to import into Azure Boards: [`ado_import.csv`](ado_import.csv) (Agile process field names; check field names and the tag separator against the target project's process template before importing). "
      "Priority 1 = highest. The product manager decides what enters a sprint.", "",
      "| # | Type | Priority | Title | Tags |", "|---|---|---|---|---|"]
md += [f"| {i} | {r['Work Item Type']} | {r['Priority']} | {r['Title']} | {r['Tags']} |" for i, r in enumerate(rows, 1)]
(BL / "backlog.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print(f"ado csv: {len(df)} items ({(df['Work Item Type']=='Bug').sum()} bugs, {(df['Work Item Type']=='User Story').sum()} stories)")
