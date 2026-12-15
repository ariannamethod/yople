# Three decisions before a change

Use [workflows.json](workflows.json) and [inputs.json](inputs.json) to work
through each fictional case and its control. Compare your worksheet with
[expected.json](expected.json) and the reasoning in [keys.json](keys.json).
These are separate practice exercises. Keep the answer files out of blind evaluations.

Run the local tests from the repository root with Python 3.

```sh
python3 -B -m unittest discover -s proposals/review-evidence -p 'test_check.py' -v
```

[check.py](check.py) exports `IDS` and `evaluate(workflow, row)`. It only
calculates from supplied values. The test harness reads the local examples.
Use exactly the fields shown and set `fictional` to `true`. IDs start with
an uppercase ASCII letter and contain up to 16 uppercase letters or digits.
Lists contain 1–64 entries. Use integers for all counts, seconds and frames.

`review` means the worksheet can go to an independent human reviewer.
`hold` keeps the original state. A bare hold means the checker could not
establish the evidence needed for a decision. Record the missing proof in
your local note. Nobody may accept their own draft. All approval gates
remain in force. No result grants permission to act.

## Dashboard replacement

Use one candidate and a different prior snapshot. The data steward supplies
a roster, a nonempty required subset and a minimum from one to the roster
size. BI counts distinct successes. An identical retry counts only toward
the duplicate total. An explicit failure adds no success. Unknown feeds,
conflicting results and receipts for another candidate stop the check.

QA checks both the numerical shortfall and the missing required IDs. Keep
the prior snapshot in place on either outcome. Its age belongs in a separate
`data-freshness-triage` review. Feed IDs cannot prove independent upstream
ownership. No feed is contacted and no snapshot is replaced.

## Copy retention

Cloud infrastructure checks a dated, isolated copy receipt. Reliability
checks an inventory with the same copy ID. QA compares the two counts.
Each item ID must occur once. A count at the cap is valid only with explicit
exhaustion. A shorter list also needs that signal. The item limit is 1–64.
Elapsed time starts at zero and must stay strictly below the supplied
limit of 1–86,400 seconds.

Use calendar dates in `YYYY-MM-DD` form. The receipt cannot postdate either
the review date or the as-of date. A complete receipt stays pending before
the review date. It is due on that date and afterward. The owner supplies
the dates. There is no default retention period. An owner may use this note to
scope a separate `disaster-recovery-drill`. Check byte integrity separately
with `preservation-transfer-check`. The exercise never accesses storage,
changes retention or authorizes deletion.

## Protected ripple edit

The editor uses a single fixed timeline of up to 1,000,000 frames at
1–120 integer frames per second. Match cut, sequence, track and rate.
The ordered clip rows are `[id, start, end]`. A range includes its first
frame and excludes its end. Gaps are allowed. Both the clip count and the
protected span count must match the supplied lists.

Replace one complete clip at its existing start. The duration change must
be nonzero and at least one clip must follow. Shift every later clip by the
same signed frame count. Leave earlier clips and protected spans fixed.
For each affected clip, check every frame from the earlier start through
the frame before the later end. This rule also catches a jump completely
across a protected span. Meeting at an endpoint is safe.

The UX reviewer checks the supplied playback and rollback evidence. QA
recomputes the moves before human review. Confirm permissions separately
with `media-provenance-brief` and use `caption-track-review` only after a
separate edit lock. The calculator trusts the supplied manifest and flags.
It cannot verify a real cut, permission, playback or rollback. No media is
opened, rendered or distributed.

## Source credits

The exercises and checks are original Yople work under
[Apache-2.0](../../LICENSE). [sources.json](sources.json) identifies the
pinned documents, SHA-256 digests, authors, terms and changes. The linked
works keep their own licenses. No endorsement is implied.

- Valtteri Melkko’s [Maintainer Runbook](https://github.com/valtterimelkko/Benchmarks/blob/6dc2e75355b6577e7611f2fa6f7b3cfbf0ae4418/docs/MAINTAINER-RUNBOOK.md#L75-L81)
  informed the idea of preserving a dashboard. The fictional roster,
  mandatory feeds and retry checks are new. The [MIT notice](https://github.com/valtterimelkko/Benchmarks/blob/6dc2e75355b6577e7611f2fa6f7b3cfbf0ae4418/LICENSE)
  below applies to the referenced project. Its feeds, data and branding are excluded.
- ZuyVladislav’s [copy-only pattern](https://github.com/ZuyVladislav/ai-workspace-blueprint/blob/ae82af81dfcca92b1ef9afca0c0ce41461465def/patterns/copy-only-backup.md#L7-L24)
  is covered by [Apache-2.0](https://github.com/ZuyVladislav/ai-workspace-blueprint/blob/ae82af81dfcca92b1ef9afca0c0ce41461465def/LICENSE).
  The new exercise checks explicit exhaustion, matched receipts and
  supplied dates. It includes no upstream commands or configuration.
- Lune (Ironspacesy), [Local revision request](https://github.com/Ironspacesy/Lune-AI-Library/blob/70a119e3ef273d8f91aaea74718f21bdb9dc0629/workflows/ai-filmmaking/revision-template.md#L3-L43),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for material
  [Lune controls](https://github.com/Ironspacesy/Lune-AI-Library/blob/70a119e3ef273d8f91aaea74718f21bdb9dc0629/README.md#L62-L66).
  The new timeline, ripple arithmetic and crossing rule are fictional.
  No form, prompt, translation, media or third-party work is reproduced.

### MIT notice for the Benchmarks reference

```text
MIT License

Copyright (c) 2026 Valtteri Melkko

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
