# Three everyday planning exercises

Work from `workflows.json` and the independent `case` and `control` rows in
`inputs.json`. Change one assumption at a time. Check your reasoning against
`keys.json` and the six hand-calculated results in `expected.json` afterwards.

Run the checks from the repository root.

```sh
python3 -B -m unittest discover -s proposals/everyday-planning -v
```

`check.py` exposes `IDS` and `evaluate(workflow, row)`. It reads no files and
takes no external action. All examples use invented identifiers and times.
Never supply real people, schedules, household details or private records.

Every row needs `fictional: true` and distinct `preparer` and `reviewer` codes.
Use P1 through P99. The roles apply the general workflow contract, SOP-OPS-02.
The chief of staff reviews the same inputs and draft independently. The codes
alone cannot prove review occurred. A result of `review` means the draft is
ready for that check. Missing, extra, conflicting or unsupported data return
only `{"status":"hold"}`. A known deficit also returns `hold` and preserves
the calculation. Keep any explanation of missing evidence with the local draft.

Use plain JSON objects with unique keys. Counts and times must be integers.
For shifts and sessions, count the start minute and exclude the end minute.
Each interval must have positive length within one fictional day, minutes
0 through 1440. Letter codes use ASCII. Numbered codes use 1 through 99 with
no leading zeroes.

## Volunteer shifts · English

After the aggregate capacity review, the HR director checks a proposed
combination of duties. Give each of 1–6 volunteer tokens (A–Z) one availability
window. List up to 12 locked intervals and 1–6 new duties with distinct IDs
(`desk`, `sort` or a D code). Each new duty needs a nonempty list of distinct
eligible tokens from the supplied pool. A token must cover the whole interval.

Preserve every lock. Leave at least `reset_minutes` (0–1440) between any two
duties of the same token, in either order. No break is required before the
first or after the last duty. Conflicting locks invalidate the evidence.
Try all feasible alternatives, including leaving a duty open, to cover the
most duties. Compare tied drafts by start time and duty ID, then by token
alphabetically with an open duty last. For each uncovered duty, `limits`
reports the first applicable constraint on each eligible token in the chosen
draft, in order of availability, overlap and reset. The draft never confirms
staffed times for lending or assigns a person.

## Art supplies · 简体中文

The circulation coordinator prepares a list before kit staging. Give 1–12
sessions distinct S codes. Classify 1–12 items (`sheet`, `stencil` or an I code).
Every session must list every item's quantity from 0 to 100, with at least one
positive quantity. Use zero explicitly for an unused item.

Pack once. Each unit takes one slot. Sum `single_use` demand over all sessions.
For each `immediate_reuse` tool, find the most units needed at the same time.
A tool becomes available the moment a session ends. Tools with a cleaning or
transfer delay fall outside this exercise. Add the separate peaks and the
consumables, then compare with `tote_slots` (0–14400). Keep the complete list
even when it exceeds capacity. Check physical stock separately. The exercise
makes no reservation or purchase.

## File review · Русский

The circulation coordinator checks a fictional home archive index in a
paperwork exercise. Supply one F code, a planned day, and exactly one
completion record with the same file and due day plus an E evidence code.
Use day numbers from 0 to 36500, including the calculated next due day.
The completion must be on or before `today` and less than a full interval
early or late. Use an interval of 1–365 days and a nonnegative lead shorter
than the interval.

Add one interval to the planned day for `fixed` or the completion day for
`completion`. Subtract the lead. The reminder threshold is `reached` on that
day and afterwards, otherwise it is `upcoming`. Hold if a full interval has
already passed since the next due day. Never advance through missing cycles.
The local calculation creates no reminder, calendar event or notification.
It gives no maintenance, repair or financial advice.

## Source boundaries

`sources.json` identifies the English topic references, author, exact paths,
revisions, file hashes and MIT terms. The three original Yople exercises use
the repository's Apache-2.0 license. The linked prompts remain on hold and
are excluded from the package. No prompt wording, translation, template,
script or example data was imported. The links supply context only.
