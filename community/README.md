# Community decision controls

These fictional examples cover a complete kit's readiness, a staffed lending
window, witnessed collection, and an onboarding alias's recorded state. They
exercise reference workflows in English, Russian and Simplified Chinese.
Additional case pairs cover exact observed demand, every support deadline,
mandatory snapshot feeds, explicit copy inventory completion, protected edit
ranges, volunteer reset gaps, reusable packing and recurrence anchors.

Open `inputs.json`, compare `case` and `control`, then run:

```sh
python3 check_community.py
```

In the source checkout use `python3 static/check_community.py`. The released
archive puts the checker at its root and the expected results under
`answers/community.json`. The checker evaluates supplied mock values only. It
does not reserve inventory, create accounts, contact people or run a workflow.

`stdio.json` records the legacy workflow search ordering on this enlarged corpus.
All original pilot hits remain covered. The historical Atlas ordering and
original-corpus checks remain separate; shared `search_library` is the parity
contract for the website, API and both MCP transports.

Minute-based cases use integer minutes within one fictional day. Date and
recurrence cases use their explicit bounds. All timestamps and required facts
must be supplied. A ready or review result is a local calculation, not
proof of a real-world collection or permission to perform an action.

The Story Kit Library company joins an aggregate desk-capacity note with a
separately supplied list of staffed events and a physical readiness table.
Capacity does not imply that a particular pickup or return is staffed. Its final
review waits for the proposed window and a witnessed collection record. The
author cannot accept their own handoff.
The reviewer and collection witness must both differ from the preparer. They
may be the same person or two people. Request and preparer IDs remain attached
to the proposed window. The case pairs are independent examples;
`composition.json` separately checks the readiness, window and handoff bindings
with a third witness and mismatched-receipt controls. It does not run the graph.

See `sources.json` for exact source revisions, content licenses, scope and changes.
Contextual references retain their own licenses. The lending exercises are
original Yople examples. The alias exercise adapts one AWS Samples SOP under
MIT-0 and omits requests for personal details, alias registration, email and
hardware selection.

The supplemental controls use bounded fictional data and independently written
rules. Raw contextual prompts are not distributed. Full source notices and
change descriptions travel in the shared `ATTRIBUTION.md`; each file's pin,
language and rights scope are in `sources.json`. Volunteer drafts cannot prove
staffed events. An exhausted item count cannot attest item identity or bytes.
Every `review` result still needs an independent human decision.
