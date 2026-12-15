# Service signals

These two independent fictional exercises produce local notes for a human
reviewer. Read the cases in `workflows.json` alongside `inputs.json`. Compare
your answers with `keys.json` and the exact results in `expected.json`.

Run the checks from the source checkout with Python 3.

```sh
python3 -B proposals/service-signals/test_check.py
```

`check.py` exports `IDS` and `evaluate(workflow, row)`. Supply the exact fields
shown in the examples. The checker requires `fictional: true` and accepts no
free text. Tokens consist of one uppercase prefix followed by a number from
1 to 999 in ASCII without leading zeros. Missing, extra, malformed or
inconsistent evidence returns only `{"status": "hold"}`. A `review` result
is a draft for independent human checking. Neither result grants permission.

## Observed feature demand

The product manager counts distinct issues (I) carrying one label (F) on a
board (B). The VP of Product compares the count and both ID differences with
the original records. Use two distinct source IDs (D). Supply a complete
snapshot for the requested calendar day and a proposal dated no later than
that day. Dates use YYYY-MM-DD. Independence and completeness are explicit
claims in the exercise. Source IDs alone cannot establish either fact.

Allow up to 100 entries in each issue list and up to 12 labels per observation.
Collapse repeated IDs when their label sets agree. A complete empty snapshot
gives a known zero. An issue absent from that snapshot supplies no observed
demand. The note lists differences in lexical ID order even when counts match.
A discrepancy warrants review and does not invalidate a supported count.
The count describes labelled issues only. It cannot establish customer impact,
priority or remaining work.

## Support deadline capacity

The technical duty officer groups unique tickets (T) by deadline. The technical
supervisor independently checks each cumulative sum. All work is ready now
and can be divided across interchangeable slots without overhead. Use one
closed queue, 1–8 slots, 1–100 tickets, and integer durations and deadlines of
1–1440 minutes. Every deadline is measured from the same time origin.

Supply one cumulative capacity reading per distinct deadline. Start at zero.
Capacity may stay flat or grow by at most the slot count times elapsed minutes.
Earlier spare capacity can serve later work. At each deadline, subtract
capacity from all work due so far and record any positive excess. A known
shortfall returns `hold` with the earliest deficit and the whole table.
The model excludes later arrivals, skill constraints and indivisible work.

Keep both notes separate. A feature count cannot supply support durations,
and available minutes cannot prove staffing. No live lookups, label edits,
assignments, scheduling, messages or commitments follow from these drafts.

## Source notice

`sources.json` identifies the two contextual prompts and their exact hashes.
The fictional examples and checks are independently written. Preserve the
following notice with any reused source portions.

```text
MIT License

Copyright (c) 2026 Othmane BLIAL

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
