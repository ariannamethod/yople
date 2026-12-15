# Choose a workflow format

Keep [portable Record v1](portable-clients.md) when another tool must recover
the whole procedure. Use [HowTo](howto.md) for a reader that needs an ordered
checklist. Use the [source adapters](../docs-site/content/formats.md) to inspect
outside material privately. None of these paths executes instructions or
authorizes an action.

| Path | What survives | What the client must do |
| --- | --- | --- |
| Record v1 JSON, YAML or Markdown, both directions | Same public data, dependencies, approvals, locale, snapshot and provenance across all six record kinds | Read canonical JSON, the exported YAML 1.2 subset or the intact terminal `yople-record-v1` block in Markdown. Edits to the prose do not update the block. |
| [Schema.org 30.1](https://schema.org/version/30.1/) [HowTo](https://schema.org/HowTo), export only | One chain of instructions. The title, language and stage IDs survive. Roles, stops and gates become text. Timeouts and completion rules disappear. | Order steps by integer `position`, display every warning and keep the loss report with the JSON-LD. Use `isBasedOn` for the portable JSON. |
| `n8n-json@1`, import for review only | Node labels, types, version strings, source locations and ordered connection ports | Review omitted parameters, code, credentials and runtime behavior. A supported chain yields an incomplete draft. Branches and joins retain edges without a draft. |

## Check the built catalog

In the snapshot starting with `9b7cd484bd7c`, 235 of 390 workflows qualified.
The builder declined 135 nonlinear briefs and 20 graphs without instructions.
These counts describe one snapshot. Use `exports/howto-v1/index.json` from
your own build for the applicable IDs, reasons and file hashes.

In `kit-loan-window`, `match` precedes `review`. In `term-bank-reconciliation`,
`isolate-fixed-text` and `locate-variants` both depend on `bind-concepts`.
Putting either first would invent a dependency. Keep the full record for
that workflow.

From a checkout with [the test dependencies](../requirements-howto-test.txt)
installed, reproduce the reader and batch checks offline.

```sh
python3 -B scripts/build.py
python3 -B -m unittest discover -s tests -p 'test_howto_projection*.py' -v
python3 -B -m unittest discover -s tests -p 'test_packaged_formats.py' -v
```

[RDFLib 7.6.0](https://pypi.org/project/rdflib/7.6.0/) read all 235 documents.
Reversing every [JSON-LD array of steps](https://www.w3.org/TR/2020/REC-json-ld11-20200716/#sets-and-lists)
preserved the same RDF graphs, 568 positions and 1,683 approval warnings.
This tests one reader. It establishes neither full vocabulary conformance
nor search rich-result eligibility.

Compare the report's `snapshot` and `provenance` to the Record. Check
`source_file_sha256` against the raw workflow, `envelope_sha256` against the
portable JSON and `projection_sha256` against the exact JSON-LD bytes.
A mismatched digest stops the build even for an otherwise unsupported
workflow. Matching bytes cannot establish upstream authenticity.

## Check outside sources

These pinned files were read as data. For a local copy you have permission to
review, run `python3 -B import_record.py FILE --adapter ADAPTER --staging ../private-review`
from the checkout. Use a private directory outside the published tree. Check
`source.sha256` against your file, then inspect `ir`, `losses`, `validation` and
`draft`. Catalog admission was outside this test.

| Source | Adapter | Observed result |
| --- | --- | --- |
| [YuriCrystal marketing workflow](https://github.com/YuriCrystal/n8n-marketing-flows/blob/46c8e2535430ebe1e9bb4d8b6b335465c4702ffb/templates/03-sensitive-word-checker.local-ollama.json) | `n8n-json@1` | 4 nodes, 3 edges, 24 losses. Incomplete draft. |
| [Lorenz Espinosa delivery workflow](https://github.com/lorenzespinosa/n8n-legal-ops-templates/blob/602586529275804ac013d92e9625f3ec814a42fb/runtime/demo/workflows/approved-delivery.json) | `n8n-json@1` | 15 nodes, 12 edges, 78 losses. Alternative outcomes prevented a draft. |
| [AWS onboarding procedure](https://github.com/aws-samples/sample-sop-mcp/blob/e012469e52180068f0ff3ad0d2ef3cd8bf499e8a/src/sop_mcp/resources/employee_onboarding_setup/employee_onboarding_setup.sop.md) | `agent-sop-markdown@1` | 4 numbered steps, 4 losses. Dependencies and authority still require review. |

A loss counts a report entry. The totals do not measure quality or the
fraction of behavior preserved. Retain the source license and notices.

## Standards without adapters

The following costs estimate implementation and testing scope. The clients
are candidates for future checks. None was run against a Yople conversion.

| Standard | Missing semantics and implementation cost | First useful client check |
| --- | --- | --- |
| [BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/PDF) | High. Preserve typed flows, messages and gateways. An exclusive choice cannot become a join that waits for all parents. A lane alone grants no approval. | Open a diagram in [bpmn-js](https://bpmn.io/toolkit/bpmn-js/walkthrough/) and compare an exclusive split with a parallel join. |
| [Arazzo 1.1.0](https://spec.openapis.org/arazzo/v1.1.0.html) | Moderate for two read-only API calls. Bind a department response to a workflow request and check errors. Human steps lack those API bindings. | Check `getDepartment` then `getWorkflow` against a local fixture, including a missing ID. [Redocly Respect](https://redocly.com/docs/cli/commands/respect) supports only selected 1.1 features. |
| [CWL 1.2.1](https://www.commonwl.org/v1.2/Workflow.html) (`cwlVersion: v1.2`) | High. Human deliverables do not specify typed ports, tool bindings or scatter behavior. | Use [cwltool](https://cwltool.readthedocs.io/en/latest/cli.html) validation with matching and mismatched port types. |
| [Open Workflow 1.1.0](https://open-workflow-specification.org/schemas/1.1.0/workflow.json) ([Serverless Workflow](https://serverlessworkflow.io/)) | High. Event listeners, runtime calls, retries and failure transitions need explicit definitions. | Check valid and invalid event tasks against the schema and a matching SDK. The [TypeScript 1.1.0-alpha2 release](https://github.com/open-workflow-specification/sdk-typescript/releases) is a prerelease. |
