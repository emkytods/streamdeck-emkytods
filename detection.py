"""On-screen detection: image, text (OCR), colour, window.

The logic (areas, comparisons, tolerances) is here and does not depend on Windows: screen
access goes through an "env" object (see `default_env`), so it can be tested with fake captures.

Common parameters of a detection step:
    zone          "all" (every screen) | "monitor" (one screen) | "region" (drawn area)
    screen_target screen number (0 = first) when zone = monitor
    region        "x,y,width,height" in desktop pixels when zone = region
    confidence    precision in % (image: similarity threshold; text: 100 = exact;
                  colour: 100 = exactly that colour)
    min_pixels    colour: minimum number of matching pixels
    ignore_case   text: ignore upper / lower case"""
import difflib
import os
import re
import time

DEFAULT_PRECISION = {"image": 85, "text": 85, "color": 90}
MIN_PRECISION = 30
POLL_SECONDS = 0.3

KIND_LABELS = {
    "image": "Image",
    "text": "Texte",
    "color": "Couleur",
    "window": "Fenêtre",
    "process": "Programme",
    "sound": "Son",
    "clipboard": "Presse-papiers",
    "time": "Horaire",
}

DAY_NAMES = {"lun": 0, "mar": 1, "mer": 2, "jeu": 3, "ven": 4, "sam": 5, "dim": 6}
DEFAULT_SOUND_THRESHOLD = 2  # % of the maximum level


# ------------------------------------------------------------
# Parameters
# ------------------------------------------------------------

def parse_region(text):
    """ "x,y,w,h" -> (x, y, w, h). ValueError if invalid."""
    parts = [part for part in re.split(r"[,;\s]+", str(text or "").strip()) if part]
    try:
        if len(parts) != 4:
            raise ValueError
        x, y, width, height = (int(float(part)) for part in parts)
    except ValueError:
        raise ValueError(
            "la zone doit respecter le format x,y,largeur,hauteur (ex : 100,200,800,600)"
        ) from None
    if width < 1 or height < 1:
        raise ValueError("la largeur et la hauteur de la zone doivent être positives")
    return x, y, width, height


def parse_precision(step, kind):
    raw = str(step.get("confidence", "") or "").strip().replace(",", ".").rstrip("%").strip()
    if not raw:
        return DEFAULT_PRECISION.get(kind, 85)
    try:
        value = int(float(raw))
    except ValueError:
        raise ValueError("la précision doit être un nombre en % (ex : 85)") from None
    if not MIN_PRECISION <= value <= 100:
        raise ValueError(f"la précision doit être comprise entre {MIN_PRECISION} et 100 %")
    return value


def parse_color(text):
    """'#RRGGBB', 'RRGGBB', '#RGB' or 'r,g,b' -> (r, g, b)."""
    raw = str(text or "").strip()
    if re.fullmatch(r"\d{1,3}\s*[,;]\s*\d{1,3}\s*[,;]\s*\d{1,3}", raw):
        values = tuple(int(part) for part in re.split(r"\s*[,;]\s*", raw))
        if all(0 <= value <= 255 for value in values):
            return values
    else:
        match = re.fullmatch(r"#?([0-9a-fA-F]{6}|[0-9a-fA-F]{3})", raw)
        if match:
            digits = match.group(1)
            if len(digits) == 3:
                digits = "".join(char * 2 for char in digits)
            return tuple(int(digits[i:i + 2], 16) for i in (0, 2, 4))
    raise ValueError("la couleur doit être au format #RRGGBB (ex : #FF0000) ou r,g,b")


def parse_min_pixels(step):
    raw = str(step.get("min_pixels", "") or "").strip()
    if not raw:
        return 1
    try:
        value = int(float(raw.replace(",", ".")))
    except ValueError:
        raise ValueError("le nombre minimal de pixels doit être un entier") from None
    if value < 1:
        raise ValueError("le nombre minimal de pixels doit valoir au moins 1")
    return value


def step_zone(step):
    """Area requested by the step: "all", "monitor" or "region"."""
    zone = step.get("zone", "all")
    return zone if zone in ("all", "monitor", "region") else "all"


def search_area(step, monitors, virtual):
    """(bbox, origin). bbox = absolute (left, top, right, bottom), or None = whole desktop.
    origin = top-left corner of the captured image, in desktop coordinates."""
    zone = step_zone(step)
    if zone == "region":
        x, y, width, height = parse_region(step.get("region", ""))
        return (x, y, x + width, y + height), (x, y)
    if zone == "monitor":
        target = str(step.get("screen_target", "0"))
        if not target.isdigit() or int(target) >= len(monitors):
            raise ValueError("l'écran choisi n'existe pas")
        left, top, right, bottom = monitors[int(target)]
        return (left, top, right, bottom), (left, top)
    return None, (virtual[0], virtual[1])


def parse_clock(text):
    """'8:30', '08h30' or '08:30' -> minutes since midnight. ValueError otherwise."""
    match = re.fullmatch(r"\s*(\d{1,2})\s*[:hH]\s*(\d{2})\s*", str(text or ""))
    if not match or int(match.group(1)) > 23 or int(match.group(2)) > 59:
        raise ValueError("l'heure doit respecter le format HH:MM (ex : 08:30)")
    return int(match.group(1)) * 60 + int(match.group(2))


def parse_days(text):
    """'lun-ven', 'sam,dim', '0,1,2' -> {0..6} (0 = Monday). ValueError otherwise."""
    days = set()
    for part in re.split(r"[,;\s]+", str(text or "").strip().casefold()):
        if not part:
            continue
        bounds = [item.strip()[:3] for item in part.split("-")]
        try:
            values = [DAY_NAMES[b] if b in DAY_NAMES else int(b) for b in bounds]
        except (KeyError, ValueError):
            raise ValueError("jours invalides (ex : lun-ven, sam,dim)") from None
        if not all(0 <= value <= 6 for value in values) or len(values) > 2:
            raise ValueError("jours invalides (ex : lun-ven, sam,dim)")
        if len(values) == 1:
            days.add(values[0])
        else:
            first, last = values
            days.update(range(first, last + 1) if first <= last
                        else list(range(first, 7)) + list(range(0, last + 1)))
    return days


def parse_time_condition(text):
    """ "lun-ven 08:00-18:00", "22:00-06:00" or "sam,dim" -> (days, start, end).
    Empty days = every day; start/end None = all day."""
    raw = str(text or "").strip()
    if not raw:
        raise ValueError("indique un horaire (ex : 08:00-18:00 ou lun-ven 08:00-18:00)")
    match = re.search(r"(\d{1,2}\s*[:hH]\s*\d{2})\s*-\s*(\d{1,2}\s*[:hH]\s*\d{2})", raw)
    start = end = None
    days_text = raw
    if match:
        start, end = parse_clock(match.group(1)), parse_clock(match.group(2))
        days_text = (raw[:match.start()] + " " + raw[match.end():]).strip()
    return parse_days(days_text), start, end


def time_matches(text, moment):
    """True if `moment` (datetime) matches the schedule described by `text`."""
    days, start, end = parse_time_condition(text)
    if days and moment.weekday() not in days:
        return False
    if start is None:
        return True
    current = moment.hour * 60 + moment.minute
    if start <= end:
        return start <= current < end
    return current >= start or current < end  # range crossing midnight


def parse_sound_threshold(step):
    """Sound detection threshold as a fraction (0..1). ValueError if invalid."""
    raw = str(step.get("action", "") or "").strip().replace(",", ".").rstrip("%").strip()
    if not raw:
        return DEFAULT_SOUND_THRESHOLD / 100
    try:
        value = float(raw)
    except ValueError:
        raise ValueError("la sensibilité doit être un nombre en % (ex : 2)") from None
    if not 0.1 <= value <= 100:
        raise ValueError("la sensibilité doit être comprise entre 0,1 et 100 %")
    return value / 100


def validate_detection(step, kind):
    """Error message (str) or None. `kind`: image | text | color | window."""
    value = str(step.get("action", "")).strip()
    try:
        if kind == "image":
            path = os.path.expandvars(os.path.expanduser(value.strip('"')))
            if not path:
                return "choisis l'image à rechercher"
            if not os.path.isfile(path):
                return f"image introuvable : {path}"
        elif kind == "text":
            if not value:
                return "le texte à rechercher est vide"
        elif kind == "color":
            parse_color(value)
        elif kind == "window":
            if not value:
                return "le titre (ou une partie du titre) de la fenêtre est vide"
        elif kind == "process":
            if not value:
                return "le nom du programme est vide (ex : chrome)"
        elif kind == "sound":
            parse_sound_threshold(step)
        elif kind == "clipboard":
            if not value:
                return "le texte à chercher dans le presse-papiers est vide"
        elif kind == "time":
            parse_time_condition(value)
        if kind in ("image", "text", "color"):
            parse_precision(step, kind)
        if kind == "color":
            parse_min_pixels(step)
        if step_zone(step) == "region":
            parse_region(step.get("region", ""))
    except ValueError as error:
        return str(error)
    return None


# ------------------------------------------------------------
# Comparisons (testable)
# ------------------------------------------------------------

def normalize_text(text, ignore_case=True):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text.casefold() if ignore_case else text


def text_matches(visible, expected, ignore_case=True, precision=85):
    """(found, similarity 0..1). Exact substring, otherwise tolerance to OCR errors."""
    haystack = normalize_text(visible, ignore_case)
    needle = normalize_text(expected, ignore_case)
    if not needle:
        return False, 0.0
    if needle in haystack:
        return True, 1.0
    if precision >= 100:
        return False, 0.0
    threshold = precision / 100
    words = haystack.split()
    needle_words = max(1, len(needle.split()))
    best = 0.0
    for size in sorted({max(1, needle_words - 1), needle_words, needle_words + 1}):
        for start in range(0, len(words) - size + 1):
            candidate = " ".join(words[start:start + size])
            matcher = difflib.SequenceMatcher(None, needle, candidate)
            if matcher.real_quick_ratio() < best or matcher.quick_ratio() < best:
                continue
            best = max(best, matcher.ratio())
            if best >= threshold:
                return True, best
    return best >= threshold, best


def match_image(image, needle_path):
    """(score 0..1, (x, y, w, h) relative to `image`). OpenCV required."""
    try:
        import cv2  # type: ignore[import-not-found]  # pyright: ignore[reportMissingImports]
        import numpy as np
    except ImportError as error:
        raise RuntimeError(
            "La recherche d'image demande OpenCV : pip install opencv-python"
        ) from error
    data = np.fromfile(needle_path, dtype=np.uint8)  # also reads paths with accents
    needle = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
    if needle is None:
        raise ValueError(f"image illisible : {needle_path}")
    haystack = cv2.cvtColor(np.asarray(image.convert("RGB")), cv2.COLOR_RGB2BGR)
    needle_height, needle_width = needle.shape[:2]
    if needle_height > haystack.shape[0] or needle_width > haystack.shape[1]:
        raise ValueError(
            f"l'image ({needle_width}×{needle_height}) est plus grande que la zone "
            f"recherchée ({haystack.shape[1]}×{haystack.shape[0]})"
        )
    result = cv2.matchTemplate(haystack, needle, cv2.TM_CCOEFF_NORMED)
    result = np.nan_to_num(result, nan=0.0, posinf=0.0, neginf=0.0)
    _min, score, _min_loc, location = cv2.minMaxLoc(result)
    return float(score), (location[0], location[1], needle_width, needle_height)


def match_color(image, color, precision, min_pixels=1):
    """(pixel count, center (x, y) relative to `image` or None)."""
    try:
        import numpy as np
    except ImportError as error:
        raise RuntimeError("La recherche de couleur demande NumPy : pip install numpy") from error
    pixels = np.asarray(image.convert("RGB"), dtype=np.int16)
    tolerance = round((100 - precision) / 100 * 255)
    close = (np.abs(pixels - np.array(color, dtype=np.int16)).max(axis=2) <= tolerance)
    count = int(close.sum())
    if count < min_pixels:
        return count, None
    ys, xs = np.nonzero(close)
    return count, (int(xs.mean()), int(ys.mean()))


# ------------------------------------------------------------
# Full detection
# ------------------------------------------------------------

def default_env():
    """Real screen access (Windows). Imported here to avoid a circular import."""
    import system_actions

    return system_actions.detection_env()


def detect(kind, step, env=None):
    """Searches once. Returns (found, detail, center_position_or_None)."""
    env = env or default_env()
    value = str(step.get("action", "")).strip()

    if kind == "process":
        needle = value.casefold()
        for name in env.process_names():
            if needle in name.casefold():
                return True, f"programme « {name} »", None
        return False, "aucun programme ne correspond", None

    if kind == "sound":
        threshold = parse_sound_threshold(step)
        peak = env.sound_peak()
        return peak >= threshold, \
            f"niveau sonore {peak * 100:.0f} % (seuil {threshold * 100:.1f} %)", None

    if kind == "clipboard":
        ignore_case = bool(step.get("ignore_case", True))
        content = str(env.clipboard_text() or "")
        found = (value.casefold() in content.casefold()) if ignore_case else (value in content)
        return found, "le presse-papiers contient ce texte" if found else \
            "le presse-papiers ne contient pas ce texte", None

    if kind == "time":
        moment = env.now()
        return time_matches(value, moment), f"il est {moment.strftime('%H:%M')}", None

    if kind == "window":
        needle = value.casefold()
        for title in env.window_titles():
            if needle in title.casefold():
                return True, f"fenêtre « {title} »", None
        return False, "aucune fenêtre ne correspond", None

    bbox, origin = search_area(step, env.monitors(), env.virtual_screen())
    image = env.grab(bbox)

    if kind == "image":
        precision = parse_precision(step, "image")
        path = os.path.expandvars(os.path.expanduser(value.strip('"')))
        if not os.path.isfile(path):
            raise FileNotFoundError(f"Image introuvable : {path}")
        score, (x, y, width, height) = match_image(image, path)
        found = score >= precision / 100
        center = (origin[0] + x + width // 2, origin[1] + y + height // 2)
        return found, f"correspondance {score * 100:.0f} % (seuil {precision} %)", \
            center if found else None

    if kind == "text":
        precision = parse_precision(step, "text")
        visible = env.ocr(image)
        found, ratio = text_matches(
            visible, value, bool(step.get("ignore_case", True)), precision
        )
        return found, f"ressemblance {ratio * 100:.0f} % (seuil {precision} %)", None

    if kind == "color":
        precision = parse_precision(step, "color")
        count, center = match_color(
            image, parse_color(value), precision, parse_min_pixels(step)
        )
        if center is None:
            return False, f"{count} pixel(s) de cette couleur trouvé(s)", None
        return True, f"{count} pixel(s) trouvé(s)", (origin[0] + center[0], origin[1] + center[1])

    raise ValueError(f"type de détection inconnu : {kind}")


def wait_detect(kind, step, timeout, stop_event=None, env=None, appear=True,
                clock=time.monotonic, poll=POLL_SECONDS):
    """Waits for the item to appear (or disappear). Returns (position, detail)."""
    env = env or default_env()
    deadline = clock() + timeout
    label = KIND_LABELS.get(kind, "Élément")
    while True:
        if stop_event is not None and stop_event.is_set():
            raise InterruptedError("Macro arrêtée par l'utilisateur")
        found, detail, position = detect(kind, step, env)
        if found == appear:
            return position, detail
        if clock() >= deadline:
            if appear:
                raise TimeoutError(f"{label} non détecté(e) après {timeout:g} s ({detail})")
            raise TimeoutError(f"{label} toujours présent(e) après {timeout:g} s ({detail})")
        if stop_event is not None:
            if stop_event.wait(poll):
                raise InterruptedError("Macro arrêtée par l'utilisateur")
        else:
            time.sleep(poll)


def wait_screen_change(step, timeout, stop_event=None, env=None, clock=time.monotonic,
                       poll=0.1):
    """Waits for a significant change in the captured area."""
    env = env or default_env()
    bbox, _origin = search_area(step, env.monitors(), env.virtual_screen())
    try:
        threshold = float(str(step.get("action", "") or "2").replace(",", "."))
    except (TypeError, ValueError):
        raise ValueError("le pourcentage de changement doit être un nombre") from None
    if not 0 < threshold <= 100:
        raise ValueError("le pourcentage de changement doit être compris entre 0 et 100")

    baseline = env.grab(bbox).convert("RGB")
    deadline = clock() + timeout
    changed_at = None
    try:
        stable_seconds = float(str(step.get("stable", "") or "0").replace(",", "."))
    except (TypeError, ValueError):
        raise ValueError("la stabilité doit être une durée en secondes") from None
    if stable_seconds < 0:
        raise ValueError("la stabilité ne peut pas être négative")

    while True:
        if stop_event is not None and stop_event.is_set():
            raise InterruptedError("Macro arrêtée par l'utilisateur")
        current = env.grab(bbox).convert("RGB")
        if current.size != baseline.size:
            baseline = current.copy()
        diff = sum(1 for before, after in zip(baseline.getdata(), current.getdata())
                   if max(abs(before[channel] - after[channel]) for channel in range(3)) >= 20)
        ratio = diff * 100 / max(1, baseline.width * baseline.height)
        if ratio >= threshold:
            if stable_seconds <= 0:
                return f"écran changé ({ratio:.1f} %)"
            if changed_at is None:
                changed_at = clock()
            elif clock() - changed_at >= stable_seconds:
                return f"écran changé et stable ({ratio:.1f} %)"
        else:
            changed_at = None
        if clock() >= deadline:
            raise TimeoutError(f"changement d'écran non détecté après {timeout:g} s")
        if stop_event is not None:
            if stop_event.wait(poll):
                raise InterruptedError("Macro arrêtée par l'utilisateur")
        else:
            time.sleep(poll)


def wait_screen_stable(step, timeout, stop_event=None, env=None, clock=time.monotonic,
                       poll=0.1):
    """Waits until the area stays below the change threshold for `stable` seconds."""
    env = env or default_env()
    bbox, _origin = search_area(step, env.monitors(), env.virtual_screen())
    try:
        threshold = float(str(step.get("action", "") or "2").replace(",", "."))
        stable_seconds = float(str(step.get("stable", "") or "0.5").replace(",", "."))
    except (TypeError, ValueError):
        raise ValueError("la tolérance et la stabilité doivent être des nombres") from None
    if not 0 < threshold <= 100:
        raise ValueError("la tolérance doit être comprise entre 0 et 100")
    if stable_seconds < 0:
        raise ValueError("la stabilité ne peut pas être négative")

    previous = env.grab(bbox).convert("RGB")
    deadline = clock() + timeout
    stable_since = None
    while True:
        if stop_event is not None and stop_event.is_set():
            raise InterruptedError("Macro arrêtée par l'utilisateur")
        current = env.grab(bbox).convert("RGB")
        diff = sum(1 for before, after in zip(previous.getdata(), current.getdata())
                   if max(abs(before[channel] - after[channel]) for channel in range(3)) >= 20)
        ratio = diff * 100 / max(1, previous.width * previous.height)
        now = clock()
        if ratio <= threshold:
            if stable_since is None:
                stable_since = now
            elif now - stable_since >= stable_seconds:
                return f"zone stable ({ratio:.1f} % de variation)"
        else:
            stable_since = None
        previous = current
        if now >= deadline:
            raise TimeoutError(f"zone non stable après {timeout:g} s")
        if stop_event is not None:
            if stop_event.wait(poll):
                raise InterruptedError("Macro arrêtée par l'utilisateur")
        else:
            time.sleep(poll)
