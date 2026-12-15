# Community lending and onboarding review package

Four reference workflows distinguish evidence that often looks interchangeable:
returned versus complete, an open calendar versus an available kit, prepared
versus collected, and a requested alias versus a registered alias.

| Workflow | Content language | Decision and output |
| --- | --- | --- |
| `kit-return-readiness` | Russian | Match all pieces and the actual return event before calculating ready-at. |
| `kit-loan-window` | English | Compare physical readiness, separately staffed pickup and return events, and unchanged reservation buffers. |
| `kit-handoff-review` | Simplified Chinese | Require the complete correct kit, matching request and due time, witnessed collection and a different reviewer. |
| `onboarding-alias-state-review` | English | Reconcile a synthetic reservation receipt, confirmation and approval without creating accounts or sending messages. |

The package reuses the existing entity schemas. Its circulation role and lending
SOP define the handoffs. The Story Kit Library company produces a graph through
the existing organization builder. No new entity category or workflow executor
is introduced. Existing enterprise records remain usable with all export formats.

The company's two first drafts can be prepared independently. Matching consumes
the desk-capacity note and unit readiness table, plus the separately supplied
staffed events, request and reservations. The final review is held until the
proposed window and witnessed collection evidence agree. The proposed receipt
retains its request, kit and preparer IDs, pickup and due time. Both the reviewer
and the collection witness must differ from the preparer; the reviewer may also
be the witness, or may check a third person's witness record. Aggregate capacity
cannot substitute for actual staffed times.

## Provenance and rights

The three lending exercises, cases, role and SOP are original fictional Yople
material. Evergreen's [booking documentation](https://github.com/evergreen-library-system/Evergreen/blob/3b7ed019b16dc9b4ef770d3c5afee9d9dfeb51d6/docs/modules/circulation/pages/booking.adoc)
is contextual reading under its [CC BY-SA 3.0 documentation terms](https://github.com/evergreen-library-system/Evergreen/blob/3b7ed019b16dc9b4ef770d3c5afee9d9dfeb51d6/docs/modules/shared/pages/licensing.adoc).
Its prose, templates, screenshots and translations are not redistributed.

The alias exercise adapts the state distinctions in Amazon's
[employee onboarding SOP](https://github.com/aws-samples/sample-sop-mcp/blob/e012469e52180068f0ff3ad0d2ef3cd8bf499e8a/src/sop_mcp/resources/employee_onboarding_setup/employee_onboarding_setup.sop.md),
covered by the repository's [MIT-0 license](https://github.com/aws-samples/sample-sop-mcp/blob/e012469e52180068f0ff3ad0d2ef3cd8bf499e8a/LICENSE).
The adaptation uses synthetic IDs, omits requests for personal details, alias
registration, email and hardware selection, and adds request-bound receipts and independent
review. The original authors do not endorse this adaptation.

[`community/sources.json`](../community/sources.json) records the revisions,
file identity, terms and changes. The Yople records and original controls use
the repository's existing Apache-2.0 license. A linked reference does not change
its own license or supply permission to republish its contents.

## Practice and limitations

The [case inputs](../community/inputs.json) and separate expected outputs support
local replay with `python3 static/check_community.py`. All names and events are
fictional. Times belong to one supplied day; no calendar, timezone, renewal,
payments or real inventory integration is claimed. A calculation cannot verify
that physical collection or account creation happened.

The individual case pairs are independent exercises. The separately specified
[`composition.json`](../community/composition.json) compares an actual fictional
readiness result with the proposed window and handoff receipt. It rejects a
different request or preparer even when the last receipt would pass by itself.
This is a receipt comparison, not an execution of the company graph.

Original-language terms and explicit English task terms are included in search.
Selecting a site language does not translate the record. JSON, YAML and Markdown
exports preserve each record's `locale` and exact source-file digest.
