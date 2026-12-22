"""Programmable knobs: round buttons that react to the mouse wheel.
Pure logic (no Windows / Tk dependency): available modes, step per notch, next profile."""
from text_fit import MAX_MANUAL_SIZE, MIN_SIZE

KNOB_MODES = {
    "volume": "Volume système (± % par cran)",
    "brightness": "Luminosité de l'écran (± % par cran, portable)",
    "media": "Piste suivante / précédente",
    "profile": "Changer de profil (page)",
}
SLIDER_MODES = {"volume": "Volume système (0-100 %)", "brightness": "Luminosité de l'écran (0-100 %)"}
KNOB_DEFAULT_STEP = {"volume": 2, "brightness": 10, "media": 1, "profile": 1}
KNOB_MIN_DELAY = {"volume": 0.0, "brightness": 0.1, "media": 0.4, "profile": 0.4}


def parse_step(text, mode):
    """Step per notch (integer 1-100), mode default if empty. ValueError if invalid."""
    raw = str(text or "").strip()
    if not raw:
        return KNOB_DEFAULT_STEP.get(mode, 1)
    try:
        step = int(float(raw.replace(",", ".")))
    except ValueError:
        raise ValueError("le pas de la molette doit être un nombre entier (ex : 2)") from None
    if not 1 <= step <= 100:
        raise ValueError("le pas de la molette doit être compris entre 1 et 100")
    return step


def validate_knob(data):
    """Error message or None (for a button marked "knob" or "slider")."""
    mode = data.get("knob_mode", "volume")
    if data.get("slider"):
        return None if mode in SLIDER_MODES else "mode de curseur inconnu"
    if mode not in KNOB_MODES:
        return "mode de molette inconnu"
    try:
        parse_step(data.get("knob_step", ""), mode)
    except ValueError as error:
        return str(error)
    return None


def next_profile(names, current, direction):
    """Next (direction > 0) or previous profile, looping. None if there is nothing to change."""
    names = list(names)
    if len(names) < 2 or current not in names:
        return None
    return names[(names.index(current) + (1 if direction > 0 else -1)) % len(names)]


def manual_text_size(data):
    """Manually chosen text size (8-48), or None if the size is automatic."""
    if data.get("text_auto", True):
        return None
    try:
        size = int(data.get("text_size", 14))
    except (TypeError, ValueError):
        size = 14
    return max(MIN_SIZE, min(MAX_MANUAL_SIZE, size))
