"""Automatic triggers of a button: time, date, interval, startup, program, window.

Pure logic (no Windows / Tk dependency): `is_due` receives the time and the state of the world
(programs, windows) and says whether the trigger must fire now. The state of each trigger
(last run, previous presence...) is a simple dict kept in memory by the application."""
import datetime

import detection
from folders import is_folder, walk

TRIGGER_TYPES = {
    "daily": "Chaque jour à une heure",
    "once": "Une seule fois (date et heure)",
    "interval": "Toutes les N minutes",
    "startup": "Au démarrage de l'application",
    "process": "Quand un programme se lance",
    "window": "Quand une fenêtre s'ouvre",
    "sound": "Quand un son est joué",
    "text": "Quand un texte apparaît à l'écran",
    "clipboard": "Quand le presse-papiers change",
}
ONCE_GRACE_SECONDS = 600  # a "once" trigger missed by a little still fires
STARTUP_DELAY_SECONDS = 3


def collect_trigger_entries(root_buttons):
    """Lists the valid triggers attached to buttons."""
    entries = []
    for path, key, data in walk(root_buttons):
        if is_folder(data) or not str(key).isdigit():
            continue
        for number, trigger in enumerate(data.get("triggers") or []):
            if isinstance(trigger, dict):
                entries.append((path, key, data, number, trigger))
    return entries


def signal_targets(entries):
    """Targets that need a sound / screen measure."""
    return [
        ((tuple(path), key, number), trigger)
        for path, key, _data, number, trigger in entries
        if needs_signal(trigger) and not validate_trigger(trigger)
    ]


def prune_pending(pending, now, patience_seconds=30):
    """Keeps the deferred triggers still within the patience window."""
    return [
        item for item in pending
        if now - item[0] < patience_seconds
    ]


def can_start_pending(pending, macro_running):
    """True when a non-empty queue can be run without conflict."""
    return bool(pending) and not macro_running


def new_trigger(kind="daily"):
    templates = {
        "daily": {"type": "daily", "time": "08:00", "days": ""},
        "once": {"type": "once", "date": datetime.date.today().isoformat(), "time": "08:00"},
        "interval": {"type": "interval", "minutes": "30"},
        "startup": {"type": "startup"},
        "process": {"type": "process", "name": ""},
        "window": {"type": "window", "title": ""},
        "sound": {"type": "sound", "sensitivity": ""},
        "text": {"type": "text", "text": "", "region": ""},
        "clipboard": {"type": "clipboard", "contains": ""},
    }
    trigger = dict(templates[kind])
    trigger["enabled"] = True
    return trigger


def parse_once(trigger):
    """Trigger datetime of a "once" trigger. ValueError if invalid."""
    try:
        day = datetime.date.fromisoformat(str(trigger.get("date", "")).strip())
    except ValueError:
        raise ValueError("la date doit respecter le format AAAA-MM-JJ (ex : 2026-12-25)") from None
    minutes = detection.parse_clock(trigger.get("time", ""))
    return datetime.datetime.combine(day, datetime.time(minutes // 60, minutes % 60))


def parse_interval(trigger):
    try:
        minutes = float(str(trigger.get("minutes", "")).strip().replace(",", "."))
    except ValueError:
        raise ValueError("l'intervalle doit être un nombre de minutes") from None
    if not 1 <= minutes <= 1440:
        raise ValueError("l'intervalle doit être compris entre 1 minute et 24 h (1440)")
    return minutes


def validate_trigger(trigger):
    """Error message or None."""
    kind = trigger.get("type")
    try:
        if kind == "daily":
            detection.parse_clock(trigger.get("time", ""))
            detection.parse_days(trigger.get("days", ""))
        elif kind == "once":
            parse_once(trigger)
        elif kind == "interval":
            parse_interval(trigger)
        elif kind == "startup":
            pass
        elif kind == "process":
            if not str(trigger.get("name", "")).strip():
                return "indique le nom du programme (ex : chrome)"
        elif kind == "window":
            if not str(trigger.get("title", "")).strip():
                return "indique une partie du titre de la fenêtre"
        elif kind == "sound":
            detection.parse_sound_threshold(sound_step(trigger))
        elif kind == "text":
            if not str(trigger.get("text", "")).strip():
                return "indique le texte à surveiller"
            if str(trigger.get("region", "")).strip():
                detection.parse_region(trigger["region"])
        elif kind == "clipboard":
            pass  # "contains" is optional: empty = any change
        else:
            return "type de déclencheur inconnu"
    except ValueError as error:
        return str(error)
    return None


def describe(trigger):
    kind = trigger.get("type")
    if kind == "daily":
        days = str(trigger.get("days", "")).strip()
        return f"Chaque jour à {trigger.get('time', '')}" if not days \
            else f"{days} à {trigger.get('time', '')}"
    if kind == "once":
        return f"Le {trigger.get('date', '')} à {trigger.get('time', '')}"
    if kind == "interval":
        return f"Toutes les {trigger.get('minutes', '')} min"
    if kind == "startup":
        return "Au démarrage"
    if kind == "process":
        return f"Quand « {trigger.get('name', '')} » se lance"
    if kind == "sound":
        return "Quand un son est joué"
    if kind == "text":
        return f"Quand le texte « {trigger.get('text', '')} » apparaît à l'écran"
    if kind == "clipboard":
        needle = str(trigger.get("contains", "")).strip()
        return f"Quand le presse-papiers change et contient « {needle} »" if needle \
            else "Quand le presse-papiers change"
    return f"Quand une fenêtre « {trigger.get('title', '')} » s'ouvre"


def sound_step(trigger):
    """Equivalent detection step (to reuse the `detection` module)."""
    return {"action": trigger.get("sensitivity", "")}


def text_step(trigger):
    region = str(trigger.get("region", "")).strip()
    return {
        "action": trigger.get("text", ""),
        "zone": "region" if region else "all",
        "region": region,
        "ignore_case": True,
    }


def needs_signal(trigger):
    """Triggers that need a regular measure (sound, on-screen text, clipboard)."""
    return trigger.get("type") in ("sound", "text", "clipboard") and trigger.get("enabled", True)


QUIET_CHECKS = 3  # silent measures required before a new sound can trigger


def needs_processes(trigger):
    return trigger.get("type") == "process" and trigger.get("enabled", True)


def needs_windows(trigger):
    return trigger.get("type") == "window" and trigger.get("enabled", True)


def is_due(trigger, state, now, uptime, processes=None, titles=None, signal=None):
    """True if the trigger must fire now.

    now current datetime
    uptime seconds elapsed since the application started
    processes / titles current program names / window titles (None = unknown)
    signal True / False / None: result of the last measure (sound played, text visible);
    for "clipboard": the clipboard text (str) or None if unreadable
    state dict specific to this trigger, modified here (last run, presence...)"""
    if not trigger.get("enabled", True) or validate_trigger(trigger):
        return False
    kind = trigger["type"]

    if kind == "daily":
        minutes = detection.parse_clock(trigger["time"])
        days = detection.parse_days(trigger.get("days", ""))
        if days and now.weekday() not in days:
            return False
        if now.hour * 60 + now.minute != minutes:
            return False
        stamp = (now.date(), minutes)
        if state.get("last") == stamp:
            return False
        state["last"] = stamp
        return True

    if kind == "once":
        if trigger.get("done"):
            return False
        moment = parse_once(trigger)
        late = (now - moment).total_seconds()
        return 0 <= late <= ONCE_GRACE_SECONDS

    if kind == "interval":
        every = parse_interval(trigger) * 60
        last = state.get("last", 0.0)  # uptime of the last run (the first one counts from startup)
        if uptime - last >= every:
            state["last"] = uptime
            return True
        return False

    if kind == "startup":
        if state.get("fired") or uptime < STARTUP_DELAY_SECONDS:
            return False
        state["fired"] = True
        return True

    if kind == "sound":
        # a sound resuming after a short gap does not fire again: real silence is needed
        if signal is None:
            return False
        if state.get("quiet") is None:
            state["quiet"] = 0 if signal else QUIET_CHECKS  # sound already playing at startup: nothing
            return False
        if signal:
            fire = state["quiet"] >= QUIET_CHECKS
            state["quiet"] = 0
            return fire
        state["quiet"] += 1
        return False

    if kind == "text":
        if signal is None:
            return False
        previous = state.get("present")
        state["present"] = bool(signal)
        return previous is False and bool(signal)

    if kind == "clipboard":
        # The first reading is a silent reference: content already copied at
        # startup triggers nothing. After that, each new non-empty content triggers
        # (the same copy repeated identically does not fire again).
        if signal is None:
            return False
        text = str(signal)
        if "seen" not in state:
            state["seen"] = text
            return False
        if text == state["seen"]:
            return False
        state["seen"] = text
        if not text.strip():
            return False  # clipboard emptied or non-text content: wait for the next text
        needle = str(trigger.get("contains", "")).strip().casefold()
        return not needle or needle in text.casefold()

    # program / window: rising edge. The first measure is a silent reference
    # (a program already open at startup triggers nothing).
    values = processes if kind == "process" else titles
    if values is None:
        return False
    needle = str(trigger.get("name" if kind == "process" else "title", "")).strip().casefold()
    present = any(needle in str(value).casefold() for value in values)
    previous = state.get("present")
    state["present"] = present
    return previous is False and present
