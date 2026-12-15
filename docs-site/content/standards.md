# Workflow standards and limits

**Keep a [portable record](formats.md) for reuse.** JSON, the exported YAML
1.2 subset and Markdown with its terminal `yople-record-v1` block all recover
the same public data, dependencies, approval gates and provenance.

## Display a checklist

Use the [HowTo index](https://yople.org/exports/howto-v1/index.json) from the
same release as your records. Find the workflow ID in `records` for a JSON-LD
document and a loss report, or in `declined` for the reason it has no view.

For example, `kit-loan-window` has one sequence, `match` then `review`.
In `term-bank-reconciliation` two checks can proceed independently. A list
would impose an order the author never required. Use the full record there.

- Read the [Schema.org HowTo](https://schema.org/HowTo) steps by integer
  `position` starting at 1. [JSON-LD](https://www.w3.org/TR/2020/REC-json-ld11-20200716/#sets-and-lists)
  does not guarantee array order in RDF.
- Show the role, every approval warning and the stop condition. They are
  text for human review. The view omits timeouts and completion rules.
- Keep the report for its snapshot, provenance, checksums and field losses.
  Compare `projection_sha256` with the downloaded document. To import the
  workflow, use the complete JSON linked by `isBasedOn`.

In the snapshot starting with `9b7cd484bd7c`, 235 of 390 workflows qualified.
The converter declined 135 nonlinear briefs and 20 graphs without instructions.
[RDFLib 7.6.0](https://pypi.org/project/rdflib/7.6.0/) read all 235 documents.
This one-reader check guarantees neither full [Schema.org 30.1](https://schema.org/version/30.1/)
conformance nor search rich results.

## Review an outside workflow

The `n8n-json@1` [source adapter](formats.md) reads local files into private
review reports. A four-node marketing example yielded an incomplete draft.
A branching delivery example retained 12 connections and produced no draft.
The adapter omits runtime parameters and credentials. It never runs a node
or grants approval.

## Other standards

Yople has no import or export adapter for the following standards.

| Standard | What a conversion would need |
| --- | --- |
| [BPMN 2.0.2](https://www.omg.org/spec/BPMN/2.0.2/) | Preserve exclusive choices, parallel joins and messages across participants. |
| [Arazzo 1.1.0](https://spec.openapis.org/arazzo/v1.1.0.html) | Bind steps to API calls, response fields and failure checks. |
| [CWL 1.2.1](https://www.commonwl.org/v1.2/Workflow.html) | Define typed inputs and outputs, tools and data flow. |
| [Open Workflow 1.1.0](https://open-workflow-specification.org/schemas/1.1.0/workflow.json) ([Serverless Workflow](https://serverlessworkflow.io/)) | Specify event triggers, runtime actions, retries and failures. |

See the [source examples and reproducible checks](https://github.com/sipyourdrink-ltd/yople/blob/main/docs/standards.md)
for the tested files, expected losses and client limits.
