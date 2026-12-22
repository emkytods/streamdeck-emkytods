"""Pure operations on a long sequence of steps (advanced "TAS" editor).

No Tk dependency: each function takes a list of steps and returns a NEW list (the original
steps are never modified), which makes undo trivial."""
from __future__ import annotations

import copy

from action_catalog import ACTION_DEFINITIONS
from system_actions import parse_point

MAX_WAIT = 300.0


def wait_seconds(step):
    """Duration of a "wait" step in seconds (0 if unreadable)."""
    try:
        return max(0.0, float(str(step.get("action", "0")).replace(",", ".")))
    except ValueError:
        return 0.0


def make_wait(seconds):
    return {"action_type": "wait", "action": f"{min(MAX_WAIT, round(seconds, 3)):g}",
            "delay": 0, "continue_on_error": False}


def describe(step):
    """(action, value, detail) as text for a table row."""
    kind = step.get("action_type", "")
    definition = ACTION_DEFINITIONS.get(kind, {})
    label = definition.get("label", kind or "?")
    value = str(step.get("action", ""))
    detail = ""
    mode = step.get("mode")
    if mode:
        detail = (definition.get("mode_labels") or {}).get(mode, str(mode))
    if kind == "wait":
        value = f"{wait_seconds(step):g} s"
    elif step.get("move_duration"):
        detail = (detail + " · " if detail else "") + f"{step['move_duration']} ms"
    return label, value, detail


def total_duration(steps):
    return sum(wait_seconds(step) for step in steps if step.get("action_type") == "wait")


def delete(steps, indices):
    gone = set(indices)
    return [step for number, step in enumerate(steps) if number not in gone]


def duplicate(steps, indices):
    """Copies the selected block right after its last row. Returns (steps, new indices)."""
    chosen = sorted(set(indices))
    if not chosen:
        return list(steps), []
    last = chosen[-1]
    copies = [copy.deepcopy(steps[number]) for number in chosen]
    result = list(steps[:last + 1]) + copies + list(steps[last + 1:])
    return result, list(range(last + 1, last + 1 + len(copies)))


def paste(steps, clipboard, position):
    """Inserts copies of `clipboard` before `position`. Returns (steps, new indices)."""
    position = max(0, min(len(steps), position))
    copies = [copy.deepcopy(step) for step in clipboard]
    return list(steps[:position]) + copies + list(steps[position:]), \
        list(range(position, position + len(copies)))


def move(steps, indices, direction):
    """Moves the selected block by one row (direction -1 or +1). Returns (steps, indices)."""
    chosen = sorted(set(indices))
    result = list(steps)
    if not chosen:
        return result, []
    if direction < 0:
        if chosen[0] == 0:
            return result, chosen
        for number in chosen:
            result[number - 1], result[number] = result[number], result[number - 1]
        return result, [number - 1 for number in chosen]
    if chosen[-1] >= len(result) - 1:
        return result, chosen
    for number in reversed(chosen):
        result[number + 1], result[number] = result[number], result[number + 1]
    return result, [number + 1 for number in chosen]


def set_field(steps, index, **changes):
    """Changes fields of a step (value, mode, duration...). An empty field is removed, except `action`."""
    result = [dict(step) for step in steps]
    for key, value in changes.items():
        if value in (None, "") and key != "action":
            result[index].pop(key, None)
        else:
            result[index][key] = value
    return result


def insert_wait(steps, position, seconds):
    position = max(0, min(len(steps), position))
    return list(steps[:position]) + [make_wait(seconds)] + list(steps[position:])


def merge_waits(steps):
    """Merges consecutive waits (the sum is split every 300 s)."""
    result, pending = [], 0.0

    def flush():
        nonlocal pending
        while pending > 0:
            part = min(MAX_WAIT, pending)
            result.append(make_wait(part))
            pending -= part
        pending = 0.0

    for step in steps:
        if step.get("action_type") == "wait":
            pending += wait_seconds(step)
        else:
            flush()
            result.append(step)
    flush()
    return result


def scale_waits(steps, factor):
    """Multiplies every pause by `factor` (2 = twice as slow, 0.5 = twice as fast)."""
    if factor <= 0:
        raise ValueError("le facteur doit être positif")
    result = []
    for step in steps:
        if step.get("action_type") == "wait":
            result.append(make_wait(wait_seconds(step) * factor))
        else:
            result.append(step)
    return merge_waits(result) if factor > 1 else result


def simplify_moves(steps, tolerance):
    """Removes mouse position steps less than `tolerance` px from the last kept point; the matching
    time is carried over to the next wait (total duration does not change)."""
    tolerance = max(1, int(tolerance))
    result = []
    pending = 0.0
    last_point: tuple[int, int] | None = None

    def flush():
        nonlocal pending
        if pending > 0:
            result.append(make_wait(pending))
            pending = 0.0

    for step in steps:
        kind = step.get("action_type")
        if kind == "wait":
            pending += wait_seconds(step)
            continue
        if kind == "mouse_goto":
            try:
                x, y = parse_point(step.get("action", ""))
            except ValueError:
                flush()
                result.append(step)
                last_point = None
                continue
            if last_point is not None and max(abs(x - last_point[0]), abs(y - last_point[1])) < tolerance:
                continue  # point considered useless: its wait stays in `pending`
            flush()
            result.append(step)
            last_point = (x, y)
            continue
        flush()
        result.append(step)
        last_point = None  # a click / key: the next move always counts
    flush()
    return merge_waits(result)
