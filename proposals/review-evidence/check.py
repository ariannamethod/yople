"""Calculate local review evidence from bounded fictional records only."""
from datetime import date


IDS = (
    "dashboard-replacement-quorum",
    "copy-retention-completeness",
    "protected-ripple-edit-review",
)


def _fields(value, names):
    keys = names.split()
    return type(value) is dict and len(value) == len(keys) and all(k in value for k in keys)


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def _id(value):
    return (type(value) is str and 1 <= len(value) <= 16 and "A" <= value[0] <= "Z"
            and all("A" <= ch <= "Z" or "0" <= ch <= "9" for ch in value))


def _rows(value):
    return type(value) is list and 1 <= len(value) <= 64


def _ids(value):
    return _rows(value) and all(_id(v) for v in value) and len(set(value)) == len(value)


def _dashboard(row):
    if not _fields(row, "fictional prior candidate roster required minimum receipts"):
        return {"status": "hold"}
    roster, required = row["roster"], row["required"]
    prior, candidate = row["prior"], row["candidate"]
    if (not _id(prior) or not _id(candidate) or prior == candidate
            or not _ids(roster) or not _ids(required) or not set(required) <= set(roster)
            or not _integer(row["minimum"], 1, len(roster)) or not _rows(row["receipts"])):
        return {"status": "hold"}

    states = {}
    for receipt in row["receipts"]:
        if (not _fields(receipt, "snapshot feed state") or receipt["snapshot"] != candidate
                or receipt["feed"] not in roster or receipt["state"] not in ("success", "failed")):
            return {"status": "hold"}
        feed, state = receipt["feed"], receipt["state"]
        if feed in states and states[feed] != state:
            return {"status": "hold"}
        states[feed] = state
    successful = sorted(feed for feed, state in states.items() if state == "success")
    missing = sorted(set(required) - set(successful))
    shortfall = max(0, row["minimum"] - len(successful))
    return {
        "status": "hold" if missing or shortfall else "review",
        "preserve": prior, "candidate": candidate, "successful": successful,
        "duplicates": len(row["receipts"]) - len(states),
        "missing_required": missing, "shortfall": shortfall,
    }


def _day(value):
    if type(value) is not str or len(value) != 10:
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def _retention(row):
    if not _fields(row, "fictional copy due_on as_of item_limit time_limit_seconds receipt inventory"):
        return {"status": "hold"}
    receipt, inventory = row["receipt"], row["inventory"]
    if (not _fields(receipt, "copy dated mode source destination isolated followed_links exclusions_checked count")
            or not _id(row["copy"]) or receipt["copy"] != row["copy"]
            or not _id(receipt["source"]) or not _id(receipt["destination"])
            or receipt["source"] == receipt["destination"] or receipt["mode"] != "copy-only"
            or receipt["isolated"] is not True or receipt["followed_links"] is not False
            or receipt["exclusions_checked"] is not True):
        return {"status": "hold"}

    if (not _fields(inventory, "copy items exhausted elapsed_seconds")
            or inventory["copy"] != row["copy"] or not _ids(inventory["items"])
            or not _integer(row["item_limit"], 1, 64)
            or not _integer(receipt["count"], 1, row["item_limit"])
            or receipt["count"] != len(inventory["items"])
            or not _integer(row["time_limit_seconds"], 1, 86400)
            or not _integer(inventory["elapsed_seconds"], 0, row["time_limit_seconds"] - 1)):
        return {"status": "hold"}
    # Neither the cap nor an exact match to the receipt proves the scan ended.
    if inventory["exhausted"] is not True:
        return {"status": "hold"}
    dated, due, today = receipt["dated"], row["due_on"], row["as_of"]
    if not all(_day(d) for d in (dated, due, today)) or dated > min(due, today):
        return {"status": "hold"}
    return {
        "status": "review" if today >= due else "hold",
        "timing": "due" if today >= due else "pending",
        "copy": row["copy"], "dated": dated, "due_on": due, "as_of": today,
        "count": receipt["count"],
    }


def _range_valid(start, end, frames):
    return _integer(start, 0, frames - 1) and _integer(end, start + 1, frames)


def _ripple(row):
    if not _fields(row, "fictional timeline proposal"):
        return {"status": "hold"}
    base, edit = row["timeline"], row["proposal"]
    if (not _fields(base, "cut sequence track fps frames clip_count clips protected_count protected")
            or not _fields(edit, "cut sequence track fps coordinates clip duration permitted playback_checked rollback_cut")
            or any(not _id(base[k]) or base[k] != edit[k] for k in ("cut", "sequence", "track"))
            or not _integer(base["fps"], 1, 120) or not _integer(edit["fps"], 1, 120)
            or base["fps"] != edit["fps"] or edit["coordinates"] != "timeline"
            or edit["permitted"] is not True or edit["playback_checked"] is not True
            or edit["rollback_cut"] != base["cut"] or not _id(edit["clip"])):
        return {"status": "hold"}

    frames, clips, protected = base["frames"], base["clips"], base["protected"]
    if (not _integer(frames, 1, 1_000_000) or not _integer(edit["duration"], 1, frames)
            or not _rows(clips) or not _integer(base["clip_count"], 2, 64)
            or len(clips) != base["clip_count"] or not _rows(protected)
            or not _integer(base["protected_count"], 1, 64) or len(protected) != base["protected_count"]):
        return {"status": "hold"}
    for span in protected:
        if type(span) is not list or len(span) != 2 or not _range_valid(*span, frames):
            return {"status": "hold"}

    seen, previous_end = set(), 0
    delta = None
    projected, conflicts = [], []
    for clip in clips:
        if type(clip) is not list or len(clip) != 3:
            return {"status": "hold"}
        key, start, end = clip
        if (not _id(key) or key in seen or not _range_valid(start, end, frames)
                or start < previous_end):
            return {"status": "hold"}
        seen.add(key)
        previous_end = end
        if key == edit["clip"]:
            delta = edit["duration"] - (end - start)
            left = start
        elif delta is not None:
            left = start + delta
        else:
            continue
        right = end + delta
        if not _range_valid(left, right, frames):
            return {"status": "hold"}
        projected.append([key, left, right])
        # A pinned span must also remain untouched during a move across it.
        if any(min(start, left) < stop and begin < max(end, right) for begin, stop in protected):
            conflicts.append(key)

    if not delta or len(projected) < 2:
        return {"status": "hold"}
    return {
        "status": "hold" if conflicts else "review",
        "cut": base["cut"], "sequence": base["sequence"], "track": base["track"], "fps": base["fps"],
        "delta_frames": delta, "projected": projected, "conflicts": conflicts,
    }


def evaluate(workflow, row):
    """Return a local worksheet, or a bare hold on unknown or malformed evidence."""
    if type(workflow) is str and type(row) is dict and row.get("fictional") is True:
        if workflow == IDS[0]:
            return _dashboard(row)
        if workflow == IDS[1]:
            return _retention(row)
        if workflow == IDS[2]:
            return _ripple(row)
    return {"status": "hold"}
