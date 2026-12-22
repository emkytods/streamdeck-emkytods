"""Macro recorder: turns captured clicks, drags, moves and keys into steps.

`events_to_steps` is pure (testable); `Recorder` plugs in the real capture ("keyboard" library
for keys, reading the mouse state for clicks)."""
from __future__ import annotations

import hotkeys
from recorder_capture import MOVE_SAMPLE_PIXELS, Recorder, STOP_KEY

MODIFIERS = ("ctrl", "alt", "alt gr", "shift", "windows")
MIN_WAIT = 0.4           # below this, no wait is added
MAX_WAIT = 60.0
DOUBLE_CLICK_SECONDS = 0.4
DOUBLE_CLICK_PIXELS = 4
NAMED_KEYS = {"space": " "}
DRAG_PIXELS = 8            # a button released farther than this = drag and drop
MOVE_SETTLE = 0.25         # pause (s) that ends a mouse movement
MIN_MOVE_PIXELS = 6        # a smaller movement is not recorded


def _wait_step(seconds, decimal_places=1):
    seconds = min(MAX_WAIT, round(seconds, decimal_places))
    return {"action_type": "wait", "action": f"{seconds:g}", "delay": 0, "continue_on_error": False}


def _step(action_type, action, **extra):
    step = {"action_type": action_type, "action": action, "delay": 0, "continue_on_error": False}
    step.update(extra)
    return step


def _pair_drags(events):
    """Pairs each click with its release: {click index: (release, release index)} for drags
    (button released more than DRAG_PIXELS away). Other clicks remain clicks."""
    drags, used = {}, set()
    for index, event in enumerate(events):
        if event["type"] != "click":
            continue
        for later in range(index + 1, len(events)):
            other = events[later]
            if other["type"] == "release" and other["button"] == event["button"] and later not in used:
                used.add(later)
                if max(abs(other["x"] - event["x"]), abs(other["y"] - event["y"])) > DRAG_PIXELS:
                    drags[index] = (other, later)
                break
            if other["type"] == "click" and other["button"] == event["button"]:
                break  # missing release: no guessing
    return drags


def _point_distance(point, x, y):
    """Maximum distance on one axis (same as the detection used by the recorder)."""
    return max(abs(x - point[0]), abs(y - point[1]))


def _is_double_click(last_click, now, x, y, button, step, step_index):
    """True if this click must replace the previous one with a double click."""
    if not last_click or button != "left" or step_index is None:
        return False
    previous_time, previous_x, previous_y, previous_step_index = last_click
    return (
        now - previous_time <= DOUBLE_CLICK_SECONDS
        and abs(x - previous_x) <= DOUBLE_CLICK_PIXELS
        and abs(y - previous_y) <= DOUBLE_CLICK_PIXELS
        and previous_step_index == step_index
        and step.get("mode") == "left"
    )


def _move_duration(start, end):
    """Whole duration in ms, kept only from 50 ms."""
    milliseconds = int((end - start) * 1000)
    return str(min(milliseconds, 5000)) if milliseconds >= 50 else None


def _duration_extra(start, end):
    """Duration extra for a mouse step."""
    duration = _move_duration(start, end)
    return {"move_duration": duration} if duration is not None else {}


def _canonical_event_key(event, layout):
    name = hotkeys.canonical(event["name"], layout)
    return name or str(event["name"]).casefold()


def _held_hotkey(held, name, layout):
    tokens = sorted(held, key=MODIFIERS.index) + [name]
    return hotkeys.canonical("+".join(tokens), layout)


def _movement_is_large(movement, minimum_pixels=MIN_MOVE_PIXELS):
    return _point_distance(movement["from"], movement["x"], movement["y"]) >= minimum_pixels


PRECISE_MIN_WAIT = 0.005   # in precise mode, every pause of at least 5 ms is kept


def _precise_wait(seconds):
    return _wait_step(seconds, decimal_places=3)


def precise_events_to_steps(events, layout="fr", tolerance=1):
    """ "TAS" recording: EVERYTHING is reproduced, to the pixel and millisecond.

    Every move, every button press / release and every key (pressed then released) becomes a
    step, separated by the real pauses. `tolerance`: a move of less than N pixels (from the last
    kept point) is ignored (0 = keep everything)."""
    events = sorted(events, key=lambda item: item["t"])
    steps = []
    last_time = None
    last_point: tuple[int, int] | None = None
    pressed = set()
    tolerance = max(0, int(tolerance))

    def wait_until(now):
        nonlocal last_time
        if last_time is not None and now - last_time >= PRECISE_MIN_WAIT:
            steps.append(_precise_wait(now - last_time))
        last_time = now

    def goto(now, x, y):
        nonlocal last_point
        if last_point == (x, y):
            return
        wait_until(now)
        steps.append(_step("mouse_goto", f"{x},{y}"))
        last_point = (x, y)

    for event in events:
        now, kind = event["t"], event["type"]
        if kind == "move":
            if last_point is not None and tolerance and \
                    _point_distance(last_point, event["x"], event["y"]) < tolerance:
                continue
            goto(now, event["x"], event["y"])
        elif kind in ("click", "release"):
            goto(now, event["x"], event["y"])
            wait_until(now)
            steps.append(_step("mouse_down" if kind == "click" else "mouse_up", "", mode=event["button"]))
        else:
            name = _canonical_event_key(event, layout)
            if event["down"]:
                if name in pressed:
                    continue  # auto-repeat of a held key
                pressed.add(name)
            else:
                if name not in pressed:
                    continue
                pressed.discard(name)
            wait_until(now)
            steps.append(_step("key_down" if event["down"] else "key_up", name))
    # nothing must remain pressed at the end of the recording
    for name in sorted(pressed):
        steps.append(_step("key_up", name))
    return steps


def events_to_steps(events, layout="fr", min_wait=MIN_WAIT):
    """events: [{"t", "type": "click"|"release"|"move"|"key", ...}] sorted by time.

    click   : {"x", "y", "button": left|right|middle}   (button pressed)
    release : {"x", "y", "button"}                        (button released, optional)
    move    : {"x", "y"}                                  (cursor position, optional)
    key     : {"name", "down": bool}
    A click released more than DRAG_PIXELS from its start becomes a drag and drop; moves are
    grouped into one "place the mouse" step once the movement is over. Returns the list of steps
    (click, drag, text, shortcut, wait)."""
    events = sorted(events, key=lambda item: item["t"])
    drags = _pair_drags(events)
    steps = []
    held = set()                 # modifiers held
    pressed = set()              # keys already counted (ignores auto-repeat)
    text = []                    # typed characters pending
    text_started = None
    text_last = None             # time of the last typed letter
    last_time = None             # end of the last step (to measure pauses)
    last_click = None            # (t, x, y, step index)
    burst = None                 # movement in progress: {"start", "end", "x", "y", "from"}
    button_down = False          # a button is held: its moves are part of the drag

    def gap(now):
        if last_time is not None and now - last_time >= min_wait:
            steps.append(_wait_step(now - last_time))

    def flush(_now):
        nonlocal text, text_started, last_time
        if text:
            gap(text_started)
            steps.append(_step("text", "".join(text)))
            text, last_time = [], text_last
            text_started = None

    def flush_move():
        nonlocal burst, last_time
        if burst is None:
            return
        move, burst = burst, None
        if not _movement_is_large(move):
            return
        gap(move["start"])
        steps.append(_step(
            "mouse_goto",
            f"{move['x']},{move['y']}",
            **_duration_extra(move["start"], move["end"]),
        ))
        last_time = move["end"]

    cursor = None                # last known cursor position

    for index, event in enumerate(events):
        now = event["t"]
        kind = event["type"]

        if kind == "move":
            if button_down:
                cursor = (event["x"], event["y"])
                continue
            if burst is not None and now - burst["end"] >= MOVE_SETTLE:
                flush_move()
            if burst is None:
                burst = {"start": now, "end": now, "x": event["x"], "y": event["y"],
                         "from": cursor or (event["x"], event["y"])}
                if cursor is None:
                    burst["from"] = (event["x"], event["y"])  # first point: no known path
            burst.update(end=now, x=event["x"], y=event["y"])
            cursor = (event["x"], event["y"])
            continue

        if kind == "release":
            button_down = False
            cursor = (event["x"], event["y"])
            continue

        if kind == "click":
            # a move preceding the click is useless (the click carries its position),
            # except after a real pause (hovering a menu): then it is kept
            if burst is not None and now - burst["end"] >= MOVE_SETTLE:
                flush_move()
            else:
                burst = None
            flush(now)
            button_down = True
            cursor = (event["x"], event["y"])
            if index in drags:
                release, _later = drags[index]
                gap(now)
                steps.append(_step(
                    "mouse_drag", f"{event['x']},{event['y']} > {release['x']},{release['y']}",
                    mode=event["button"], **_duration_extra(now, release["t"])
                ))
                last_click = None
                last_time = release["t"]
                continue
            if (
                last_click
                and last_click[3] < len(steps)
                and _is_double_click(
                    last_click, now, event["x"], event["y"], event["button"],
                    steps[last_click[3]], last_click[3],
                )
            ):
                steps[last_click[3]]["mode"] = "double"
                last_click = None
                last_time = now
                continue
            gap(now)
            steps.append(_step("mouse_click", f"{event['x']},{event['y']}", mode=event["button"]))
            current_step_index = len(steps) - 1
            last_click = (now, event["x"], event["y"], current_step_index)
            last_time = now
            continue

        # ----- keys
        if event["down"]:
            flush_move()  # the cursor must be in the right place before typing
        name = _canonical_event_key(event, layout)
        if event["down"]:
            if name in MODIFIERS:
                held.add(name)
                continue
            if name in pressed:
                continue  # auto-repeat of a held key
            pressed.add(name)
            combo_held = held & {"ctrl", "alt", "windows"}
            char = NAMED_KEYS.get(name, name)
            if not combo_held and len(char) == 1:
                if "shift" in held and char.isalpha():
                    char = char.upper()
                if not text:
                    text_started = now
                text.append(char)
                text_last = now
                continue
            flush(now)
            combo = _held_hotkey(held, name, layout)
            gap(now)
            steps.append(_step("hotkey", combo))
            last_time = now
        else:
            pressed.discard(name)
            held.discard(name)
    flush_move()
    flush(events[-1]["t"] if events else 0)
    return steps
