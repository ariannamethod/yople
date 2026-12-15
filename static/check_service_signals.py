"""Pure calculations over bounded fictional feature and support records."""
from datetime import date
import re


IDS = ("observed-feature-demand", "support-cumulative-deadline-capacity")


def _fields(value, names):
    return type(value) is dict and value.keys() == set(names.split())


def _token(value, prefix):
    return (type(value) is str and 2 <= len(value) <= 4 and value[0] == prefix
            and re.fullmatch(r"[1-9][0-9]{0,2}", value[1:]) is not None)


def _day(value):
    if type(value) is not str or len(value) != 10:
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def _tokens(items, prefix, limit):
    return type(items) is list and len(items) <= limit and all(_token(v, prefix) for v in items)


def _feature(row):
    hold = {"status": "hold"}
    if not _fields(row, "fictional board as_of label proposal snapshot"):
        return hold
    proposal, snapshot = row["proposal"], row["snapshot"]
    if (not _token(row["board"], "B") or not _token(row["label"], "F") or not _day(row["as_of"])
            or not _fields(proposal, "source board date label issues")
            or not _fields(snapshot, "source board date independent complete issues")
            or snapshot["independent"] is not True or snapshot["complete"] is not True
            or not _token(proposal["source"], "D") or not _token(snapshot["source"], "D")
            or proposal["source"] == snapshot["source"]
            or proposal["board"] != row["board"] or snapshot["board"] != row["board"]
            or proposal["label"] != row["label"] or snapshot["date"] != row["as_of"]
            or not _day(proposal["date"]) or proposal["date"] > row["as_of"]
            or not _tokens(proposal["issues"], "I", 100)
            or type(snapshot["issues"]) is not list or len(snapshot["issues"]) > 100):
        return hold

    labels = {}
    for issue in snapshot["issues"]:
        if (not _fields(issue, "id labels") or not _token(issue["id"], "I")
                or not _tokens(issue["labels"], "F", 12)):
            return hold
        issue_id, applied = issue["id"], set(issue["labels"])
        if issue_id in labels and labels[issue_id] != applied:
            return hold
        labels[issue_id] = applied

    observed = {key for key, applied in labels.items() if row["label"] in applied}
    proposed = set(proposal["issues"])
    return {
        "status": "review", "board": row["board"], "as_of": row["as_of"], "label": row["label"],
        "proposal_source": proposal["source"], "snapshot_source": snapshot["source"],
        "observed_count": len(observed), "observed_ids": sorted(observed),
        "proposal_only": sorted(proposed - observed), "observed_only": sorted(observed - proposed),
    }


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def _support(row):
    hold = {"status": "hold"}
    if (not _fields(row, "fictional complete available_now divisible slots tickets capacity")
            or row["complete"] is not True or row["available_now"] is not True or row["divisible"] is not True
            or not _integer(row["slots"], 1, 8)
            or any(type(row[k]) is not list or not 1 <= len(row[k]) <= 100 for k in ("tickets", "capacity"))):
        return hold

    ids, work, capacity = set(), {}, {}
    for ticket in row["tickets"]:
        if (not _fields(ticket, "id minutes due") or not _token(ticket["id"], "T") or ticket["id"] in ids
                or not _integer(ticket["due"], 1, 1440) or not _integer(ticket["minutes"], 1, 1440)):
            return hold
        ids.add(ticket["id"])
        due = ticket["due"]
        work[due] = work.get(due, 0) + ticket["minutes"]

    for reading in row["capacity"]:
        if (not _fields(reading, "by cumulative_minutes") or not _integer(reading["by"], 1, 1440)
                or reading["by"] in capacity or not _integer(reading["cumulative_minutes"], 0, 1440 * row["slots"])):
            return hold
        capacity[reading["by"]] = reading["cumulative_minutes"]
    if work.keys() != capacity.keys():
        return hold

    previous = available = demand = 0
    first = None
    deadlines = []
    for by in sorted(work):
        # A later reading cannot recover capacity lost during an earlier break.
        if not 0 <= capacity[by] - available <= (by - previous) * row["slots"]:
            return hold
        previous, available = by, capacity[by]
        demand += work[by]
        shortfall = max(0, demand - available)
        deadlines.append({"by": by, "due_minutes": demand, "capacity_minutes": available, "shortfall": shortfall})
        if shortfall and first is None:
            first = {"by": by, "minutes": shortfall}
    return {"status": "hold" if first else "review", "first_deficit": first, "deadlines": deadlines}


def evaluate(workflow, row):
    """Return a local review note or a hold. Invalid evidence yields no partial figures."""
    if type(workflow) is str and type(row) is dict and row.get("fictional") is True:
        if workflow == IDS[0]:
            return _feature(row)
        if workflow == IDS[1]:
            return _support(row)
    return {"status": "hold"}
