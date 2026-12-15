"""Static projections of specific source formats into reviewable workflow drafts.

These readers do not execute nodes, fetch references, or infer permission from a
source. They keep source locations and deliberately omit runtime payloads.
"""
import json
import re

from portable_record import MAX_DEPTH, MAX_NODES, unique_object


class DecimalToken(str):
    """An exact JSON decimal lexeme, never a binary float or executable value."""


def source_json(text):
    try:
        value = json.loads(text, object_pairs_hook=unique_object, parse_float=DecimalToken,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Non-finite number")))
    except RecursionError as exc:
        raise ValueError("Source JSON exceeds the depth limit") from exc
    pending, count = [(value, 0)], 0
    while pending:
        item, depth = pending.pop()
        count += 1
        if count > MAX_NODES or depth > MAX_DEPTH:
            raise ValueError("Source JSON exceeds the depth or node limit")
        if isinstance(item, str) and any(0xD800 <= ord(c) <= 0xDFFF for c in item):
            raise ValueError("Unpaired surrogate in source JSON")
        if type(item) is int and abs(item) > 9007199254740991:
            raise ValueError("Source integer exceeds the safe range")
        if isinstance(item, dict):
            pending.extend((child, depth + 1) for pair in item.items() for child in pair)
        elif isinstance(item, list):
            pending.extend((child, depth + 1) for child in item)
    return value


def pointer(value):
    return str(value).replace("~", "~0").replace("/", "~1")


def n8n_json(raw, bounded, make_draft):
    data = source_json(bounded(raw))
    if not isinstance(data, dict) or not isinstance(data.get("nodes"), list) or not 1 <= len(data["nodes"]) <= 200:
        raise ValueError("Expected one n8n workflow with 1–200 nodes")
    connections = data.get("connections")
    if not isinstance(connections, dict):
        raise ValueError("Expected an explicit n8n connections object")
    losses, steps, names, ids, ambiguous = [], [], {}, set(), []

    def loss(path, reason):
        losses.append({"path": path, "reason": reason})

    for field in data:
        if field not in ("name", "versionId", "nodes", "connections"):
            loss("/" + pointer(field), "Runtime metadata and payloads are not copied or executed.")
    for index, node in enumerate(data["nodes"]):
        path = "/nodes/" + str(index)
        if not isinstance(node, dict):
            raise ValueError("Expected n8n node objects")
        name, node_type, version = node.get("name"), node.get("type"), node.get("typeVersion")
        if type(name) is not str or not name or len(name) > 200 or name in names:
            raise ValueError("n8n node names must be nonempty and unique (at most 200 characters)")
        if type(node_type) is not str or not node_type or len(node_type) > 200:
            raise ValueError("Expected a bounded n8n node type")
        if not (type(version) is int and version >= 0 or isinstance(version, DecimalToken)):
            raise ValueError("Expected an explicit numeric n8n node version")
        if str(version).startswith("-"):
            raise ValueError("n8n node version cannot be negative")
        source_id = node.get("id")
        if type(source_id) is not str or not source_id or source_id in ids:
            raise ValueError("Expected unique explicit n8n node IDs")
        ids.add(source_id)
        step_id = "step-" + str(index + 1)
        names[name] = step_id
        steps.append({"id": step_id, "label": name, "text": name + " (" + node_type + ")",
                      "source_pointer": path, "source_type": node_type, "source_version": str(version),
                      "depends_on": []})
        if node_type.endswith((".if", ".switch", ".merge", ".splitInBatches", ".stickyNote")) or node.get("disabled"):
            ambiguous.append(path + ": conditional, control, note or disabled node requires manual mapping")
        for field in node:
            if field in ("name", "type", "typeVersion"):
                continue
            reason = ("Parameters, code, expressions, URLs and prompts are omitted; no values are executed or copied."
                      if field == "parameters" else "Node metadata is not mapped to Yople authority or execution.")
            value = node[field]
            if field == "parameters" and isinstance(value, dict) and value:
                for parameter in value:
                    loss(path + "/parameters/" + pointer(parameter), reason)
            else:
                loss(path + "/" + pointer(field), reason)
    edges = []
    for name, channels in connections.items():
        if name not in names or not isinstance(channels, dict):
            raise ValueError("Unknown n8n connection origin or invalid channels")
        for channel, outputs in channels.items():
            if not isinstance(outputs, list):
                raise ValueError("Expected ordered n8n output ports")
            for slot, targets in enumerate(outputs):
                if not isinstance(targets, list):
                    raise ValueError("Expected a list of n8n connection targets")
                for position, target in enumerate(targets):
                    if not isinstance(target, dict) or set(target) != {"node", "type", "index"}:
                        raise ValueError("Unexpected n8n connection target fields")
                    if target["node"] not in names or type(target["type"]) is not str or type(target["index"]) is not int or target["index"] < 0:
                        raise ValueError("Unknown n8n target or invalid input port")
                    edge = {"source": names[name], "target": names[target["node"]], "channel": channel,
                            "output": slot, "input_channel": target["type"], "input": target["index"],
                            "source_pointer": f"/connections/{pointer(name)}/{pointer(channel)}/{slot}/{position}"}
                    edges.append(edge)
                    if len(edges) > 2000:
                        raise ValueError("n8n edge limit exceeded")
                    if channel != "main" or slot != 0 or target["type"] != "main" or target["index"] != 0:
                        ambiguous.append(edge["source_pointer"] + ": non-linear or specialized port")
    incoming = {step["id"]: [] for step in steps}
    outgoing = {step["id"]: [] for step in steps}
    for edge in edges:
        incoming[edge["target"]].append(edge["source"])
        outgoing[edge["source"]].append(edge["target"])
    starts = [key for key in incoming if not incoming[key]]
    visited = set()
    current = starts[0] if len(starts) == 1 else None
    while current is not None and current not in visited:
        visited.add(current)
        children = outgoing[current]
        current = children[0] if len(children) == 1 else None
    linear = (not ambiguous and len(starts) == 1 and len(visited) == len(steps) and len(edges) == len(steps) - 1
              and all(len(v) <= 1 for v in incoming.values()) and all(len(v) <= 1 for v in outgoing.values()))
    if linear:
        for step in steps:
            step["depends_on"] = incoming[step["id"]]
    title = data.get("name", "Untitled n8n source")
    version = data.get("versionId")
    if type(title) is not str or len(title) > 500 or version is not None and (type(version) is not str or len(version) > 200):
        raise ValueError("Invalid n8n title or version ID")
    loss("$", "Execution, credentials, retries, outputs, approvals and runtime expressions require independent manual interpretation.")
    result = make_draft(title, steps, source_version=version, losses=losses)
    result["ir"].update({"family": "n8n", "edges": edges, "linear": linear, "mapping_holds": ambiguous})
    if not linear:
        result["draft"] = None
        loss("/connections", "Branches, joins, cycles, multiple roots, alternative terminals or specialized nodes cannot become unconditional completion nodes.")
        result["validation"]["errors"].insert(0, "Only a single unambiguous linear graph can produce a draft; map this graph manually.")
    return result


def agent_sop_markdown(raw, bounded, make_draft):
    lines = bounded(raw).splitlines()
    visible, fence = [], None
    for number, line in enumerate(lines, 1):
        delimiter = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if delimiter and delimiter[1][0] == fence[0] and len(delimiter[1]) >= fence[1] and not delimiter[2].strip():
                fence = None
            continue
        if delimiter:
            fence = (delimiter[1][0], len(delimiter[1]))
            continue
        visible.append((number, line))
    if fence:
        raise ValueError("Unterminated Markdown fence; manual extraction required")
    sections = [(n, line) for n, line in visible if re.fullmatch(r"##\s+Steps\s*", line, re.I)]
    if len(sections) != 1:
        raise ValueError("Expected exactly one level-two Steps section")
    start = sections[0][0]
    end = next((n for n, line in visible if n > start and line.startswith("## ")), len(lines) + 1)
    headings = [(n, re.fullmatch(r"###\s+([1-9][0-9]*)[.)]\s+(.+)", line))
                for n, line in visible if start < n < end and line.startswith("### ")]
    if not 1 <= len(headings) <= 200 or any(match is None or int(match[1]) != i for i, (_, match) in enumerate(headings, 1)):
        raise ValueError("Expected contiguous numbered level-three steps starting at 1")
    steps = []
    for i, (line_number, match) in enumerate(headings):
        if not match[2].strip():
            raise ValueError("Expected a nonempty numbered SOP step label")
        stop = headings[i + 1][0] if i + 1 < len(headings) else end
        steps.append({"id": "step-" + str(i + 1), "label": match[2].strip(),
                      "text": match[2].strip() + "\n\n" + "\n".join(lines[line_number:stop - 1]).strip(),
                      "source_pointer": "line:" + str(line_number), "source_end_line": stop - 1, "depends_on": []})
    title = next((line[2:].strip() for _, line in visible if line.startswith("# ")), "Untitled SOP source")
    version = None
    if lines and lines[0] == "---" and "---" in lines[1:]:
        front_end = lines.index("---", 1)
        versions = [re.fullmatch(r"version:\s*([0-9]+)\s*", line) for line in lines[1:front_end] if line.startswith("version:")]
        if len(versions) == 1 and versions[0]:
            version = versions[0][1]
    return make_draft(title, steps, source_version=version, losses=[
        {"path": "$", "reason": "Numbered presentation order is preserved; dependencies, roles and authority must be reviewed."},
        {"path": "frontmatter", "reason": "Only a literal source version is retained; owner, lifecycle, permissions and parameters grant no authority."},
        {"path": "outside:Steps", "reason": "Overview, parameters and other sections are not mapped to the workflow fields."},
        {"path": "Steps", "reason": "Constraints and expected outputs remain inert step text. Time estimates are not Yople timeouts; conditions are not automatic gates."}])
