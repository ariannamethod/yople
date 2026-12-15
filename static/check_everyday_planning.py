"""Pure checks for three small fictional drafts. No scheduling or external actions."""

IDS = (
    "volunteer-shift-reset-coverage",
    "reusable-session-packing",
    "reminder-anchor-review",
)


def _fields(row, names):
    keys = names.split()
    return type(row) is dict and len(row) == len(keys) and all(k in row for k in keys)


def _number(value, low, high):
    return type(value) is int and low <= value <= high


def _code(value, prefix):
    """One prefix and one or two ASCII digits, without leading zeroes."""
    return (type(value) is str and 2 <= len(value) <= 3 and value[0] == prefix
            and value[1] != "0" and value[1:].isascii() and value[1:].isdigit())


def _token(value):
    return type(value) is str and len(value) == 1 and "A" <= value <= "Z"


def _interval(row):
    return (_number(row["start"], 0, 1439) and _number(row["end"], 1, 1440)
            and row["start"] < row["end"])


def _block(duty, window, other_duties, reset):
    if duty["start"] < window["start"] or duty["end"] > window["end"]:
        return "availability"
    short_break = False
    for other in other_duties:
        distance = max(duty["start"] - other["end"], other["start"] - duty["end"])
        if distance < 0:
            return "overlap"
        if distance < reset:
            short_break = True
    return "reset" if short_break else None


def _coverage(row):
    reset = row["reset_minutes"]
    volunteers, locks, duties = row["volunteers"], row["locked"], row["duties"]
    if (not _number(reset, 0, 1440)
            or type(volunteers) is not list or not 1 <= len(volunteers) <= 6
            or type(locks) is not list or len(locks) > 12
            or type(duties) is not list or not 1 <= len(duties) <= 6):
        return None

    windows = {}
    for record in volunteers:
        if (not _fields(record, "token start end") or not _interval(record)
                or not _token(record["token"]) or record["token"] in windows):
            return None
        windows[record["token"]] = record
    busy = {token: [] for token in windows}
    for lock in locks:
        if (not _fields(lock, "token start end") or not _interval(lock)
                or not _token(lock["token"]) or lock["token"] not in windows):
            return None
        token = lock["token"]
        if _block(lock, windows[token], busy[token], reset):
            return None
        busy[token].append(lock)

    seen = set()
    for duty in duties:
        if not _fields(duty, "duty start end eligible") or not _interval(duty):
            return None
        label, eligible = duty["duty"], duty["eligible"]
        if (not (label in ("desk", "sort") or _code(label, "D")) or label in seen
                or type(eligible) is not list or not 1 <= len(eligible) <= len(windows)
                or not all(_token(t) and t in windows for t in eligible)
                or len(set(eligible)) != len(eligible)):
            return None
        seen.add(label)

    ordered = sorted(duties, key=lambda d: (d["start"], d["duty"]))
    draft, best = {}, {}

    def search(index):
        nonlocal best
        # First maximum wins. Try tokens in order, then an uncovered duty.
        if len(draft) + len(ordered) - index <= len(best):
            return
        if index == len(ordered):
            best = draft.copy()
            return
        duty = ordered[index]
        for token in sorted(duty["eligible"]):
            if _block(duty, windows[token], busy[token], reset):
                continue
            draft[duty["duty"]] = token
            busy[token].append(duty)
            search(index + 1)
            busy[token].pop()
            del draft[duty["duty"]]
        search(index + 1)

    search(0)
    for duty in ordered:
        if duty["duty"] in best:
            busy[best[duty["duty"]]].append(duty)
    limits = {}
    for duty in ordered:
        if duty["duty"] not in best:
            limits[duty["duty"]] = {
                t: _block(duty, windows[t], busy[t], reset) for t in sorted(duty["eligible"])
            }
    return {"status": "hold" if limits else "review", "draft": best,
            "uncovered": list(limits), "limits": limits}


def _packing(row):
    items, sessions, capacity = row["items"], row["sessions"], row["tote_slots"]
    if (not _number(capacity, 0, 14400)
            or type(items) is not dict or not 1 <= len(items) <= 12
            or type(sessions) is not list or not 1 <= len(sessions) <= 12):
        return None
    for item, rule in items.items():
        if (not (item in ("sheet", "stencil") or _code(item, "I"))
                or rule not in ("single_use", "immediate_reuse")):
            return None
    seen = set()
    for session in sessions:
        if (not _fields(session, "session start end needs") or not _interval(session)
                or not _code(session["session"], "S") or session["session"] in seen):
            return None
        seen.add(session["session"])
        needs = session["needs"]
        if (type(needs) is not dict or len(needs) != len(items)
                or not all(_number(needs.get(item), 0, 100) for item in items)
                or not any(needs.values())):
            return None

    packing = {}
    # With immediate release, demand can only rise at a session start.
    starts = {session["start"] for session in sessions}
    for item, rule in items.items():
        if rule == "single_use":
            packing[item] = sum(s["needs"][item] for s in sessions)
        else:
            packing[item] = max(sum(s["needs"][item] for s in sessions
                                    if s["start"] <= t < s["end"]) for t in starts)
    slots = sum(packing.values())
    shortfall = max(0, slots - capacity)
    return {"status": "hold" if shortfall else "review", "packing": packing,
            "slots": slots, "shortfall": shortfall}


def _reminder(row):
    due, today, anchor = row["due_day"], row["today"], row["anchor"]
    interval, lead = row["interval_days"], row["lead_days"]
    log = row["completions"]
    if (not _code(row["file"], "F") or anchor not in ("fixed", "completion")
            or not _number(due, 0, 36500) or not _number(today, 0, 36500)
            or not _number(interval, 1, 365) or not _number(lead, 0, interval - 1)
            or type(log) is not list or len(log) != 1):
        return None
    event = log[0]
    if (not _fields(event, "evidence file due_day completed_day")
            or not _code(event["evidence"], "E") or event["file"] != row["file"]
            or not _number(event["due_day"], 0, 36500) or event["due_day"] != due
            or not _number(event["completed_day"], 0, today)
            or abs(event["completed_day"] - due) >= interval):
        return None
    next_due = (due if anchor == "fixed" else event["completed_day"]) + interval
    if next_due > 36500 or today >= next_due + interval:
        return None
    reminder = next_due - lead
    return {"status": "review", "evidence": event["evidence"], "next_due_day": next_due,
            "reminder_day": reminder, "threshold": "reached" if today >= reminder else "upcoming"}


def evaluate(workflow, row):
    """Return a local draft, retaining known deficits. Invalid evidence holds without a draft."""
    hold = {"status": "hold"}
    if (type(workflow) is not str or workflow not in IDS
            or type(row) is not dict or row.get("fictional") is not True
            or not _code(row.get("preparer"), "P") or not _code(row.get("reviewer"), "P")
            or row["preparer"] == row["reviewer"]):
        return hold
    common = "fictional preparer reviewer "
    if workflow == IDS[0] and _fields(row, common + "reset_minutes volunteers locked duties"):
        return _coverage(row) or hold
    if workflow == IDS[1] and _fields(row, common + "items sessions tote_slots"):
        return _packing(row) or hold
    if workflow == IDS[2] and _fields(row, common + "file due_day anchor interval_days lead_days today completions"):
        return _reminder(row) or hold
    return hold
