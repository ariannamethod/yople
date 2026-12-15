"""Stage untrusted local documents for review. Never execute or publish a source.

Built-in adapters have explicit names and versions. A portable record preserves
the existing Record contract. Other adapters produce a draft of the existing
workflow data plus an intermediate mapping and an explicit loss report; they do
not invent approval, provenance, or a catalog snapshot.
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import stat
import sys

from portable_record import (MAX_BYTES, MAX_DEPTH, MAX_NODES, canonical,
                             parse_json, parse_markdown, validate)
from source_adapters import n8n_json, agent_sop_markdown
from prompt_adapter import numbered_prompt

CONVERTER_VERSION = 1


def bounded(raw):
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError("Expected at most 1048576 bytes")
    try:
        return raw.decode("utf-8")
    except UnicodeError as exc:
        raise ValueError("Expected UTF-8 text; binary documents require extraction and review") from exc


def parse_yaml(raw):
    """Read the portable YAML subset, without tags, aliases or implicit dates.

All strings must be quoted, as in Yople exports. Only true, false, null and
decimal integers may be plain. This intentionally does not accept arbitrary
YAML configuration files or silently apply YAML 1.1 boolean conversions.
    """
    text = bounded(raw)
    if any(char in text for char in ("\u0085", "\u2028", "\u2029")):
        raise ValueError("Escape literal Unicode line breaks (NEL, LS, PS) in portable YAML")
    try:
        import yaml
    except ImportError as exc:
        raise ValueError("YAML needs the explicitly installed requirements-import.txt dependency") from exc
    if yaml.__version__ != "6.0.4":
        raise ValueError("This YAML adapter is tested with PyYAML 6.0.4; install requirements-import.txt explicitly")
    depth, count, documents = 0, 0, 0
    try:
        for event in yaml.parse(text, Loader=yaml.BaseLoader):
            count += 1
            if count > MAX_NODES * 2:
                raise ValueError("YAML node limit exceeded")
            if isinstance(event, yaml.events.AliasEvent) or getattr(event, "anchor", None) or getattr(event, "tag", None):
                raise ValueError("YAML aliases, anchors and tags are not supported")
            if isinstance(event, yaml.events.DocumentStartEvent):
                documents += 1
                if documents > 1 or event.version not in (None, (1, 2)) or event.tags:
                    raise ValueError("Expected one YAML 1.2 document without tag directives")
            if isinstance(event, (yaml.events.SequenceStartEvent, yaml.events.MappingStartEvent)):
                depth += 1
                if depth > MAX_DEPTH:
                    raise ValueError("YAML depth limit exceeded")
            elif isinstance(event, (yaml.events.SequenceEndEvent, yaml.events.MappingEndEvent)):
                depth -= 1
        root = yaml.compose(text, Loader=yaml.BaseLoader)
        def visit(node):
            if isinstance(node, yaml.nodes.MappingNode):
                result = {}
                for key, value in node.value:
                    key = visit(key)
                    if not isinstance(key, str) or key in result or key == "<<":
                        raise ValueError("YAML keys must be unique strings without merge keys")
                    result[key] = visit(value)
                return result
            if isinstance(node, yaml.nodes.SequenceNode):
                return [visit(child) for child in node.value]
            if not isinstance(node, yaml.nodes.ScalarNode):
                raise ValueError("Empty or unsupported YAML document")
            if node.style in ('"', "'", "|", ">"):
                return node.value
            if node.value in ("true", "false", "null") or re.fullmatch(r"-?(?:0|[1-9][0-9]*)", node.value):
                return parse_json(node.value)
            raise ValueError("Quote YAML strings; implicit booleans, dates and numbers are ambiguous")
        return parse_json(canonical(visit(root)))
    except (yaml.YAMLError, RecursionError) as exc:
        raise ValueError("Invalid or excessively nested YAML") from exc


def portable(raw, parser):
    record = validate(parser(raw))
    steps = record["data"].get("stages", record["data"].get("nodes", []))
    if not isinstance(steps, list) or any(not isinstance(step, dict) for step in steps):
        raise ValueError("Portable stages or nodes must be an array of objects for review mapping")
    return {"record": record, "draft": None,
            "ir": {"version": 1, "steps": [{"id": step.get("id"),
                    "source_pointer": "/data/" + ("stages" if "stages" in record["data"] else "nodes") + "/" + str(i)}
                   for i, step in enumerate(steps)]},
            "source_version": record["schema_version"], "losses": [],
            "validation": {"scope": "portable-envelope", "valid": True, "errors": [],
                           "catalog_admission": "not-run"},
            "manual_review": ["Verify the source file digest against the original catalog; the envelope alone is not that file.",
                              "Confirm provenance, rights, references and current catalog admission before any publication."]}


def workflow_draft(title, steps, *, source_version=None, losses=None):
    """Use the current workflow fields, leaving unknown decisions visibly empty."""
    draft = {"id": "", "version": 1, "kind": "brief", "mode": "reference-only",
             "brief": {"inputs": "", "deliverable": "", "blocked_if": "Manual review is required."},
             "scenarios": [], "references": [], "stages": [], "completion_nodes": []}
    for step in steps:
        draft["stages"].append({"id": step["id"], "role": "", "depends_on": step.get("depends_on", []),
                                "instruction": step.get("text", ""), "timeout_seconds": 0, "approval_gates": []})
    parents = {p for step in steps for p in step.get("depends_on", [])}
    draft["completion_nodes"] = [step["id"] for step in steps if step["id"] not in parents]
    return {"record": None, "draft": {"kind": "workflow", "data": draft},
            "ir": {"version": 1, "title": title, "steps": steps}, "source_version": source_version,
            "losses": losses or [], "validation": {"scope": "workflow-draft", "valid": False,
                "errors": ["Set a stable ID, scenario, department, SOP, inputs and deliverable.",
                           "Assign existing roles, required approval gates and timeouts; review every dependency.",
                           "Provide permitted provenance and references, and run the catalog admission checks."],
                "catalog_admission": "not-run"},
            "manual_review": ["This incomplete draft cannot be admitted to the catalog.",
                              "Source text, links, code and instructions remain inert data; verify each step manually."]}


def markdown_headings(raw):
    text = bounded(raw)
    if "<!-- yople-record-v1 -->" in text:
        raise ValueError("Use portable-md@1 for a Yople record, not the headings adapter")
    lines = text.splitlines()
    title = None
    steps, current = [], None
    fence = None
    ignored = []
    for i, line in enumerate(lines, 1):
        delimiter = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence is not None:
            if current is not None:
                current["text"] += line + "\n"
            elif line.strip():
                ignored.append(f"line:{i}")
            if delimiter and delimiter[1][0] == fence[0] and len(delimiter[1]) >= fence[1] and not delimiter[2].strip():
                fence = None
            continue
        if delimiter:
            fence = (delimiter[1][0], len(delimiter[1]))
        if fence is None and line.startswith("# "):
            if title is not None or steps or not line[2:].strip():
                raise ValueError("Expected at most one nonempty title before the step headings")
            title = line[2:].strip()
            continue
        if fence is None and line.startswith("## "):
            if not line[3:].strip():
                raise ValueError("Step headings must have nonblank labels")
            current = {"id": f"step-{len(steps) + 1}", "label": line[3:].strip(), "text": "",
                       "source_pointer": f"line:{i}", "depends_on": []}
            steps.append(current)
        elif current is not None:
            current["text"] += line + "\n"
        elif line.strip() and not line.startswith("# "):
            ignored.append(f"line:{i}")
    if fence is not None:
        raise ValueError("Unterminated Markdown code fence; manual extraction is required")
    if not steps or len(steps) > 200:
        raise ValueError("Expected 1–200 level-two headings; ambiguous prose requires manual extraction")
    for step in steps:
        step["text"] = step["label"] + "\n\n" + step["text"].strip()
    return workflow_draft(title or "Untitled source", steps, losses=[
        {"path": "$", "reason": "Heading order does not establish dependencies, branch conditions, roles or approval."},
        *([] if title else [{"path": "$", "reason": "No explicit document title was supplied."}]),
        *[{"path": line, "reason": "Preamble is not mapped to a workflow field."} for line in ignored]])


ADAPTERS = {
    "portable-json@1": lambda raw: portable(raw, parse_json),
    "portable-yaml@1": lambda raw: portable(raw, parse_yaml),
    "portable-md@1": lambda raw: portable(raw, parse_markdown),
    "markdown-headings@1": markdown_headings,
    "agent-sop-markdown@1": lambda raw: agent_sop_markdown(raw, bounded, workflow_draft),
    "n8n-json@1": lambda raw: n8n_json(raw, bounded, workflow_draft),
    "numbered-prompt@1": lambda raw: numbered_prompt(raw, bounded, workflow_draft),
}


def convert(raw, adapter):
    bounded(raw)
    if adapter not in ADAPTERS:
        raise ValueError("Unknown adapter or version")
    result = ADAPTERS[adapter](raw)
    report = {"converter_version": CONVERTER_VERSION, "adapter": adapter,
              "source": {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                         "version": result.pop("source_version", None)},
              "publication": "disabled", **result}
    # The same bounded JSON contract applies to the report; pathological source
    # metadata cannot turn a small input into an unbounded staging artifact.
    encode_report(report)
    return report


def encode_report(report):
    """Bound the exact bytes written to a report, including its final newline."""
    encoded = (canonical(report) + "\n").encode()
    parse_json(encoded)
    return encoded


def stage(report, directory):
    """Content-addressed, idempotent staging; never replace another report."""
    encoded = encode_report(report)
    folder = Path(directory).absolute()
    if any(p.is_symlink() for p in (folder, *folder.parents)):
        raise ValueError("Staging directory must not contain symlinks")
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name == "posix" and stat.S_IMODE(folder.stat().st_mode) & 0o077:
        raise ValueError("Use a private staging directory without group or other access")
    dest = folder / (hashlib.sha256(encoded).hexdigest() + ".json")
    try:
        fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        if dest.is_symlink() or not dest.is_file() or dest.read_bytes() != encoded:
            raise ValueError("Staging conflict; existing output was not replaced")
        if os.name == "posix" and stat.S_IMODE(dest.stat().st_mode) & 0o077:
            raise ValueError("Existing staging report is not private; permissions were not changed")
    else:
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded)
    return dest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="One local regular UTF-8 file; no URLs")
    parser.add_argument("--adapter", required=True, choices=ADAPTERS)
    parser.add_argument("--staging", type=Path, help="Optional private directory; otherwise write the report to stdout")
    args = parser.parse_args()
    try:
        path = args.source.absolute()
        if path.is_symlink() or not path.is_file() or path.resolve() != path or path.stat().st_size > MAX_BYTES:
            raise ValueError("Expected a regular local file no larger than 1048576 bytes")
        with path.open("rb") as stream:
            report = convert(stream.read(MAX_BYTES + 1), args.adapter)
        if args.staging:
            print(stage(report, args.staging))
        else:
            sys.stdout.buffer.write(encode_report(report))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, "Import failed: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
