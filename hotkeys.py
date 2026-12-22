"""Keyboard shortcuts: canonical form, variants and display.

Goals
- Input order does not matter: "Ctrl+Maj+X", "x+shift+ctrl" and "Maj + Ctrl + x" give the same
  canonical form "ctrl+shift+x".
- Upper / lower case and the "with Shift" variants of a character are equivalent
  (AZERTY and QWERTY pairs).
- French key names (Maj, Contrôle, Windows...) are understood."""
import re

MODIFIER_ORDER = ("ctrl", "alt", "alt gr", "shift", "windows")

MODIFIER_ALIASES = {
    "ctrl": "ctrl", "control": "ctrl", "contrôle": "ctrl", "controle": "ctrl", "ctl": "ctrl",
    "left ctrl": "ctrl", "right ctrl": "ctrl", "control_l": "ctrl", "control_r": "ctrl",
    "ctrl_l": "ctrl", "ctrl_r": "ctrl", "lctrl": "ctrl", "rctrl": "ctrl",
    "alt": "alt", "left alt": "alt", "right alt": "alt", "alt_l": "alt", "alt_r": "alt",
    "lalt": "alt", "ralt": "alt", "menu": "alt",
    "alt gr": "alt gr", "altgr": "alt gr", "alt_gr": "alt gr",
    "shift": "shift", "maj": "shift", "majuscule": "shift", "left shift": "shift",
    "right shift": "shift", "shift_l": "shift", "shift_r": "shift", "lshift": "shift",
    "rshift": "shift",
    "windows": "windows", "win": "windows", "left windows": "windows", "right windows": "windows",
    "win_l": "windows", "win_r": "windows", "meta": "windows", "cmd": "windows", "super": "windows",
}

KEY_ALIASES = {
    "ampersand": "&", "asterisk": "*", "slash": "/", "minus": "-", "equal": "=",
    "quotedbl": '"', "apostrophe": "'", "parenleft": "(", "parenright": ")",
    "eacute": "é", "egrave": "è", "agrave": "à", "ccedilla": "ç", "ugrave": "ù",
    "esc": "esc", "escape": "esc", "échap": "esc", "echap": "esc",
    "return": "enter", "entrée": "enter", "entree": "enter",
    "espace": "space", "spacebar": "space",
    "suppr": "delete", "del": "delete", "inser": "insert", "ins": "insert",
    "tabulation": "tab", "retour arrière": "backspace",
    "page up": "page up", "pageup": "page up", "pgup": "page up",
    "page down": "page down", "pagedown": "page down", "pgdn": "page down",
}

# Character obtained WITH Shift -> base key (same physical key)
SHIFTED_TO_BASE = {
    "fr": {">": "<", "%": "ù", "£": "$", "µ": "*", "?": ",", "§": "!", "°": ")", "¨": "^"},
    "us": {
        "!": "1", "@": "2", "#": "3", "$": "4", "%": "5", "^": "6", "&": "7", "*": "8",
        "(": "9", ")": "0", "_": "-", "+": "=", ":": ";", '"': "'", "<": ",", ">": ".",
        "?": "/", "~": "`", "{": "[", "}": "]", "|": "\\",
    },
}

MACRO_ALIASES = {
    "m1": "ctrl+alt+&", "m2": "ctrl+alt+é", "m3": 'ctrl+alt+"', "m4": "ctrl+alt+'",
    "m5": "ctrl+alt+(",
}

FRENCH_NAMES = {"shift": "Maj", "windows": "Win", "alt gr": "Alt Gr", "ctrl": "Ctrl", "alt": "Alt"}


EVENT_KEY_ALIASES = {
    "control_l": "ctrl",
    "control_r": "ctrl",
    "shift_l": "shift",
    "shift_r": "shift",
    "alt_l": "alt",
    "alt_r": "alt",
    "win_l": "win",
    "win_r": "win",
    "ampersand": "&",
    "eacute": "é",
    "quotedbl": "\"",
    "apostrophe": "'",
    "parenleft": "(",
    "asterisk": "*",
    "slash": "/",
    "minus": "-",
    "plus": "+",
    "equal": "+",
}


def normalize_event_key(key):
    """Normalises the key name produced by the keyboard capture box."""
    key = str(key or "").casefold()
    return EVENT_KEY_ALIASES.get(key, key)


def split_tokens(text):
    """Splits on "+" while keeping the "+" key itself ("ctrl++", "+")."""
    text = str(text or "").strip()
    if not text:
        return []
    if text == "+":
        return ["+"]
    tokens = []
    if text.endswith("++"):
        text, tokens_tail = text[:-2], ["+"]
    else:
        tokens_tail = []
    tokens = [part.strip() for part in text.split("+")] + tokens_tail
    return [token for token in tokens if token]


def _normalize_key(token, layout):
    key = token.strip().casefold()
    if key in MODIFIER_ALIASES:
        return MODIFIER_ALIASES[key]
    key = KEY_ALIASES.get(key, key)
    return SHIFTED_TO_BASE.get(layout, {}).get(key, key)


def canonical(text, layout="fr"):
    """Canonical form: modifiers in a fixed order, then the other keys sorted."""
    raw = str(text or "").strip()
    if not raw:
        return ""
    if raw.casefold() in MACRO_ALIASES:
        raw = MACRO_ALIASES[raw.casefold()]
    modifiers, keys = [], []
    for token in split_tokens(raw):
        key = _normalize_key(token, layout)
        if key in MODIFIER_ORDER:
            if key not in modifiers:
                modifiers.append(key)
        elif key not in keys:
            keys.append(key)
    modifiers.sort(key=MODIFIER_ORDER.index)
    keys.sort()
    # the "keyboard" library reads "+" as a separator: the name "plus" is used
    keys = ["plus" if key == "+" else key for key in keys]
    return "+".join(modifiers + keys)


def _is_symbol_key(key):
    """Key whose "with Shift" state is ignored: a single non-alphabetic character."""
    return len(key) == 1 and not key.isalpha()


def variants(text, layout="fr"):
    """Forms to register so that "with or without Shift" triggers the same on symbols."""
    base = canonical(text, layout)
    if not base:
        return []
    parts = base.split("+") if "++" not in base else base.replace("++", "+plus").split("+")
    keys = [part for part in parts if part not in MODIFIER_ORDER]
    if len(keys) != 1 or not _is_symbol_key(keys[0]):
        return [base]
    modifiers = [part for part in parts if part in MODIFIER_ORDER]
    with_shift = sorted(set(modifiers) | {"shift"}, key=MODIFIER_ORDER.index)
    without_shift = [m for m in modifiers if m != "shift"]
    forms = {base,
             "+".join(with_shift + keys),
             "+".join(without_shift + keys)}
    return sorted(forms, key=lambda form: (form != base, form))


def conflicts(first, second, layout="fr"):
    """True if both shortcuts would be triggered by the same combination."""
    a, b = set(variants(first, layout)), set(variants(second, layout))
    return bool(a and b and (a & b))


def pretty(text, language="fr", layout="fr"):
    """Readable display: "ctrl+shift+x" -> "Ctrl+Maj+X"."""
    base = canonical(text, layout)
    if not base:
        return ""
    shown = []
    for part in (base.replace("++", "+plus").split("+") if "++" in base else base.split("+")):
        if part in MODIFIER_ORDER:
            shown.append(FRENCH_NAMES.get(part, part.title()) if language == "fr"
                         else {"windows": "Win", "alt gr": "Alt Gr"}.get(part, part.title()))
        elif part == "plus":
            shown.append("+")
        else:
            shown.append(part.upper() if len(part) == 1 else part.title())
    return "+".join(shown)


def detect_layout(language_id):
    """'fr' for AZERTY keyboards (France 0x040C, Belgium 0x080C), otherwise 'us'."""
    return "fr" if (language_id & 0xFFFF) in (0x040C, 0x080C) else "us"
