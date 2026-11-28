# Triage playbook: from user feedback to action (M1)

How a business analyst handles user feedback on the three planning products (Country Allocation, Site Selection,
Start-Up Tracker) of a **fictional** mid-size pharmaceutical company. Figures come from the **SIMULATED** feedback log
(4,000 items, March 2023 to October 2026).

## 1. The flow

| Step | What I do | Target | Tool support |
|---|---|---|---|
| 1. Acknowledge | Personal reply to the user: I have it, what happens next, when they will hear back | Same working day | Template below, written by a person |
| 2. Understand | Read, ask one clarifying question if needed, try to reproduce (study, country, screen, steps) | 1 working day for P1/P2 | Study and product are extracted from the text |
| 3. Check for duplicates | Is the same problem already open? If yes, link the user to the existing item and tell them | Before creating anything | Duplicate candidates (TF-IDF + cosine similarity), a person confirms |
| 4. Assess | Relevance (is it in the product's scope?), impact (how many users or studies, is work blocked?), urgency (is a study in start-up now?) | — | Suggested priority = impact x urgency |
| 5. Decide the outcome | Answer (how-to), bug (reproduced defect), user story (validated need, the PM prioritises), data fix, access request, or a "no" with the reason | — | Suggested action by category |
| 6. Write it up | Bug: steps, expected, actual, evidence. Story: As a / I want / so that, acceptance criteria in Given / When / Then | Ready for refinement | `backlog/ado_import.csv` |
| 7. Close the loop | Tell the user what was decided, the item number, and when it ships; tell them again when it ships | Every item | Status changes trigger a reminder to the analyst, not an automatic e-mail |

## 2. Impact x urgency (suggested priority, the analyst can change it)

| | Urgency 1 (no date pressure) | Urgency 2 (bug or data issue) | Urgency 3 (access, or study in start-up) |
|---|---|---|---|
| **Impact 3** (blocking words, or part of a spike) | P2 | P2 | **P1** |
| **Impact 2** (bug, data, access) | P3 | P3 | P2 |
| **Impact 1** (how-to, feature request) | P4 | P4 | P3 |

Result on the simulated log: 426 items P1, 879 P2, 531 P3, 2,164 P4. Of the 316 items users marked "Critical", 81 stay P1:
the reported severity is a useful signal, not the priority.

## 3. Automation that helps, without losing the personal contact

| Automated (proposes) | Kept personal (decides) |
|---|---|
| Duplicate candidates with a similarity score | Confirming the duplicate and telling both users |
| Spike alert when a word pair in bug reports jumps (e.g. "bulk import" 30 items in a week, usual level 0) | Deciding it is one bug and its priority |
| Suggested priority and action | Final priority, outcome and wording |
| Reminder when an item has had no update for 10 days | The update message itself |

On the simulated log the duplicate helper proposed 965 pairs and found 519 of the 600 known duplicates (87%). For bugs,
access and data issues, 95-97% of the proposals were real duplicates. For how-to questions and feature requests, most
"wrong" proposals are different users asking the same thing: these are **linked** (one answer, one story with several
requesters), not merged. The simple SQL rule (same user, other channel, within 5 days) found only 59% of the duplicates.

## 4. Message templates (short and personal)

**Acknowledgement**
> Hi [first name], thanks for flagging this on [product]. I am looking at it today and will come back to you by [day]
> with what we found. If anything blocks your study in the meantime, reply here and I will call you.

**Duplicate**
> Hi [first name], this is the same issue as [ID], reported by a colleague on [date]. I have added you to it so you get
> every update. Current status: [status]. Next step: [step, date].

**Bug confirmed**
> Hi [first name], I reproduced it: [one-line summary]. It is logged as bug [ID], priority [P], and the team plans to
> fix it in [sprint or release]. Workaround until then: [workaround].

**Not now**
> Hi [first name], thanks for the idea on [feature]. The product manager reviewed it with similar requests; it is not
> planned for the next two releases because [reason]. I have kept it in the backlog with your use case and will tell
> you if that changes.

**How-to after a release**
> Hi [first name], good question: this step moved in the last release. Here is where it is now: [link, 2 lines].
> There are open office hours on [day] if you want a quick walk-through.

## 5. Keep the backlog focused

- One item per root cause: the 74 bulk-import reports (60 originals + their duplicates) became **one** bug.
- Feature requests are grouped by need, with the number of requesters; the PM sees the group, not 30 tickets.
- Items older than 6 months with no requester follow-up are reviewed with the PM: keep, merge or close with a message.
- The spike in how-to questions after each release (3.5x the usual level for 2 weeks, bugs flat) is expected and is
  **not** escalated as a quality problem; it is answered with a release guide.
