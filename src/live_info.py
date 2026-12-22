"""Buttons with live display: tokens {heure_s}, {jour}, {cpu}, {ram}, {batterie}, {var:g_x}...

Pure logic on the text side (`expand_live`); system measures go through ctypes (Windows) and
return "--" if unavailable. No Tk dependency."""
import ctypes
import re
import time

DAYS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
MONTHS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
          "septembre", "octobre", "novembre", "décembre")
LIVE_TOKENS = ("{heure}", "{heure_s}", "{date}", "{date_heure}", "{date_iso}", "{jour}", "{mois}",
               "{cpu}", "{ram}", "{batterie}")
_VAR = re.compile(r"\{var:([A-Za-z_][A-Za-z0-9_]*)\}")
_cpu_last = None


def has_live_tokens(text):
    """True if the text contains a token that must update by itself."""
    text = str(text or "")
    return "{" in text and (any(token in text for token in LIVE_TOKENS) or bool(_VAR.search(text)))


def _cpu_percent():
    """CPU load (%) since the previous reading (None on the first one)."""
    global _cpu_last
    from ctypes import wintypes

    class FILETIME(ctypes.Structure):
        _fields_ = [("low", wintypes.DWORD), ("high", wintypes.DWORD)]

    idle, kernel, user = FILETIME(), FILETIME(), FILETIME()
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        return None
    to_int = lambda ft: (ft.high << 32) | ft.low
    sample = (to_int(idle), to_int(kernel) + to_int(user))  # kernel already includes idle time
    previous, _cpu_last = _cpu_last, sample
    if previous is None or sample[1] == previous[1]:
        return None
    return round(100 * (1 - (sample[0] - previous[0]) / (sample[1] - previous[1])))


def _ram_percent():
    from ctypes import wintypes

    class MEMORY(ctypes.Structure):
        _fields_ = [("length", wintypes.DWORD), ("load", wintypes.DWORD), ("a", ctypes.c_ulonglong),
                    ("b", ctypes.c_ulonglong), ("c", ctypes.c_ulonglong), ("d", ctypes.c_ulonglong),
                    ("e", ctypes.c_ulonglong), ("f", ctypes.c_ulonglong), ("g", ctypes.c_ulonglong)]

    info = MEMORY()
    info.length = ctypes.sizeof(MEMORY)
    return int(info.load) if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(info)) else None


def _battery():
    """(percentage, plugged in) or None without a battery."""
    from ctypes import wintypes

    class POWER(ctypes.Structure):
        _fields_ = [("ac", ctypes.c_ubyte), ("flag", ctypes.c_ubyte), ("percent", ctypes.c_ubyte),
                    ("saver", ctypes.c_ubyte), ("life", wintypes.DWORD), ("full", wintypes.DWORD)]

    status = POWER()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)) or status.percent > 100:
        return None
    return status.percent, status.ac == 1


def _safe(function, default="--"):
    try:
        value = function()
    except Exception:
        return default
    return default if value is None else value


def expand_live(text, now=None, variables=None, sensors=None):
    """Replaces the live tokens. `now`: struct_time; `variables`: name -> value;
    `sensors`: {"cpu", "ram", "batterie"} -> text (Windows measures by default, read only if the text asks)."""
    text = str(text)
    if "{" not in text:
        return text
    now = now or time.localtime()
    values = {
        "{heure}": time.strftime("%H:%M", now),
        "{heure_s}": time.strftime("%H:%M:%S", now),
        "{date}": time.strftime("%d/%m/%Y", now),
        "{date_heure}": time.strftime("%d/%m/%Y %H:%M", now),
        "{date_iso}": time.strftime("%Y-%m-%d", now),
        "{jour}": DAYS[now.tm_wday],
        "{mois}": MONTHS[now.tm_mon - 1],
    }
    for token, value in values.items():
        text = text.replace(token, value)
    sensors = sensors or {}
    if "{cpu}" in text:
        text = text.replace("{cpu}", sensors.get("cpu") or (lambda v: "--" if v is None else f"{v}%")(_safe(_cpu_percent, None)))
    if "{ram}" in text:
        text = text.replace("{ram}", sensors.get("ram") or (lambda v: "--" if v is None else f"{v}%")(_safe(_ram_percent, None)))
    if "{batterie}" in text:
        def battery_text():
            battery = _battery()
            return "--" if battery is None else f"{battery[0]}%{'⚡' if battery[1] else ''}"
        text = text.replace("{batterie}", sensors.get("batterie") or _safe(battery_text))
    if variables is not None:
        text = _VAR.sub(lambda match: str(variables.get(match.group(1).lower(), "")), text)
    return text
