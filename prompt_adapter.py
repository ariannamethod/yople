"""Read a single flat numbered prompt outline as inert review material."""
from io import StringIO
import re


_FENCE = re.compile(r"`{3,}|~{3,}")
_NUMBERED = re.compile(r"(?:[-+(−]\s*)?\d")
_MARKER = re.compile(r"([1-9][0-9]{0,2})([.)])[ \t]+")


def numbered_prompt(raw, bounded, make_draft):
    """Project one uninterrupted list, without interpreting the prompt."""
    text = bounded(raw)
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u2028\u2029\ufeff]", text):
        raise ValueError("Expected plain text with LF, CRLF or CR line endings")

    steps = []
    fence = None
    separator = None
    # Count physical lines even in quoted examples. Bound losses by using spans
    # instead of a separate entry for each discarded line.
    for number, raw_line in enumerate(StringIO(text, newline=None), 1):
        line = raw_line.removesuffix("\n")
        visible = line.lstrip()
        delimiter = _FENCE.match(visible)
        if fence:
            if delimiter and delimiter[0].startswith(fence) and not visible[delimiter.end():].strip():
                fence = None
            continue
        if delimiter:
            fence = delimiter[0]
            continue
        if not _NUMBERED.match(visible):
            continue

        if len(steps) >= 200:
            raise ValueError("Numbered prompt exceeds 200 items")
        if steps and number != steps[-1]["source_end_line"] + 1:
            raise ValueError(f"Multiple or interrupted numbered lists at line {number} require manual review")
        marker = _MARKER.match(line)
        index = len(steps) + 1
        if not marker or marker[1] != str(index) or (separator and marker[2] != separator):
            raise ValueError(f"Expected contiguous numbering from 1 with a consistent marker at line {number}")
        separator = marker[2]
        label = line[marker.end():].strip()
        if not any(c.isprintable() and not c.isspace() for c in label) or _FENCE.match(label):
            raise ValueError(f"Expected nonempty, single-line item text at line {number}")
        steps.append({"id": f"step-{index}", "label": label, "text": line,
                      "source_type": "unclassified-numbered-item",
                      "source_pointer": f"line:{number}", "source_end_line": number,
                      "depends_on": []})

    if fence:
        raise ValueError("Unterminated prompt fence requires manual review")
    if not steps:
        raise ValueError("Expected one numbered list outside fences")

    losses = [{"path": "$", "reason": "Numbering conveys presentation order only. It establishes no procedural "
               "steps, dependencies, roles, approval gates, timeouts or completion criteria."}]
    for start, end, part in [(1, steps[0]["source_end_line"] - 1, "Preamble"),
                             (steps[-1]["source_end_line"] + 1, number, "Trailing context")]:
        if start <= end:
            path = f"line:{start}" if start == end else f"line:{start}-{end}"
            losses.append({"path": path, "reason": f"{part} outside the numbered list was omitted. "
                           "Review the original for scope, inputs, constraints and examples."})

    result = make_draft("Untitled numbered prompt", steps, source_version=None, losses=losses)
    result["manual_review"].insert(0, "Items may be output sections. Decide whether any item describes work "
                                   "before assigning dependencies or completion nodes.")
    return result
