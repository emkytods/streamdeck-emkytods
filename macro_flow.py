"""Macro flow control: loops, counters, stopwatch and conditions.

Module with no Windows/Tk dependency (testable on its own). Control steps:

    goto          Go to step N (option "repeat at most X times")
    counter       Change a variable (add / set / reset to 0)
    if_variable   If variable <comparison> value, go to step N (else: next or "else step M")

Blocks ("Scratch" style, simpler than goto):

    block_repeat  Repeat N times ... End of block   (0 = until the macro is stopped)
    block_while   While <condition> ... End of block
    block_if      If <condition> ... [Else ...] End of block
    block_and     And <condition>  (right after an "If" / "While" or another And / Or)
    block_or      Or <condition>   ("And" goes before "Or": A and B or C = (A and B) or C)
    block_else    Else (inside an "If")
    block_end     End of block
    block_break   Leave the current loop

A condition can be: an image / text / colour visible on screen, an open window, or a variable
(see below). "Invert" tests the opposite.

Variables: named numbers ("n" by default, initial value 0). The special variable "chrono" is
the time elapsed in seconds since the start of the macro or since its last reset."""
import re
import time

import detection
from action_catalog import action_definition

LEGACY_FLOW_TYPES = {"goto", "counter", "if_variable"}
LOOP_TYPES = {"block_repeat", "block_while"}
BLOCK_STARTERS = {"block_repeat", "block_while", "block_if"}
CONDITION_STARTERS = {"block_if", "block_while"}
CONDITION_LINKS = {"block_and": "Et", "block_or": "Ou"}
BLOCK_TYPES = BLOCK_STARTERS | set(CONDITION_LINKS) | {"block_else", "block_end", "block_break"}
CONTROL_TYPES = LEGACY_FLOW_TYPES | BLOCK_TYPES
CONDITION_KINDS = (
    "image", "text", "color", "window", "process", "sound", "clipboard", "time", "variable"
)
MAX_REPEAT = 1_000_000
CHRONO = "chrono"
DEFAULT_VARIABLE = "n"
GLOBAL_PREFIX = "g_"
TEXT_VARIABLE_MODES = ("set", "append", "clipboard", "ocr", "window_title", "extract_number")

COMPARATORS = {
    "eq": ("=", lambda a, b: abs(a - b) < 1e-9),
    "ne": ("≠", lambda a, b: abs(a - b) >= 1e-9),
    "lt": ("<", lambda a, b: a < b),
    "le": ("≤", lambda a, b: a <= b),
    "gt": (">", lambda a, b: a > b),
    "ge": ("≥", lambda a, b: a >= b),
}


def parse_duration(text, default_unit, label):
    """'250 ms', '0.5 s', '0,5s', '2 min', '1 h' -> seconds. Without a unit: default_unit."""
    cleaned = str(text).strip().lower().replace(",", ".")
    match = re.fullmatch(r"([0-9]*\.?[0-9]+)\s*(ms|sec|s|min|h)?", cleaned)
    if not match:
        raise ValueError(f"{label} invalide (exemples : 100 ms, 0.5 s, 2 min)")
    factors = {"ms": 0.001, "s": 1.0, "sec": 1.0, "min": 60.0, "h": 3600.0}
    return float(match.group(1)) * factors[match.group(2) or default_unit]


def step_delay(step, key, label, maximum=300):
    """Allowed duration of a step, in seconds."""
    raw = str(step.get(key, 0) or 0).strip()
    seconds = parse_duration(raw, "s", label)
    if seconds < 0 or seconds > maximum:
        raise ValueError(f"{label} doit être compris entre 0 et {maximum:g} secondes.")
    return seconds


def delay_error(step):
    """First delay error message, or None if both delays are valid."""
    for key, label in (("delay_before", "Le délai avant"), ("delay", "Le délai après")):
        try:
            step_delay(step, key, label)
        except ValueError as error:
            return str(error).rstrip(".")
    return None


def is_toggle_macro(data):
    """A macro stays active until a second press if it contains a toggle action."""
    if not isinstance(data, dict):
        return False
    steps = data.get("steps") or [{"action_type": data.get("action_type", "program")}]
    return any(
        action_definition(step.get("action_type", "program")).get("toggle_action", False)
        or (
            step.get("action_type") == "block_repeat"
            and str(step.get("action", "")).strip() in ("0", "00")
        )
        for step in steps
        if isinstance(step, dict)
    )


def running_macro_action(active_macro_running, active_toggle_key, requested_key):
    """Decision on a new press: stop, busy, or start allowed."""
    if not active_macro_running:
        return "start"
    if active_toggle_key == requested_key:
        return "stop_toggle"
    return "busy"


def macro_execution_outcome(error_text, stopped, deactivated):
    """Message, colour and log level for the end of a macro."""
    if deactivated:
        return "désactivé", "#4ADE80", "info"
    if stopped:
        return "Macro arrêtée par l'utilisateur", "#FBBF24", "warning"
    return str(error_text), "#F87171", "error"


def _format_value(value):
    if isinstance(value, (int, float)):
        return f"{value:g}"
    return str(value)


def serialize_globals(shared):
    """JSON-able dict of the global variables (g_...) for export."""
    return {
        "type": "streamdeck_maison_globals",
        "variables": {name: value for name, value in sorted(shared.items())
                      if name.startswith(GLOBAL_PREFIX)
                      and isinstance(value, (int, float, str)) and not isinstance(value, bool)},
    }


def parse_globals(payload):
    """Decodes a global variables export -> (valid variables, number of ignored entries).

    Accepts the application export ({"variables": {...}}) or a plain {"g_name": value} object.
    ValueError if the file does not have the right shape."""
    if not isinstance(payload, dict):
        raise ValueError("le fichier ne contient pas de variables globales")
    values = payload.get("variables") if isinstance(payload.get("variables"), dict) else payload
    imported, ignored = {}, 0
    for name, value in values.items():
        key = str(name).strip().lower()
        valid_value = isinstance(value, (int, float, str)) and not isinstance(value, bool)
        if valid_value and key.startswith(GLOBAL_PREFIX) and re.fullmatch(r"[a-z_][a-z0-9_]*", key):
            imported[key] = value
        elif key != "type":
            ignored += 1
    return imported, ignored


def format_globals_for_display(shared):
    """Readable text of the global variables for the dedicated window."""
    if not shared:
        return "Aucune variable globale pour l'instant."
    return "\n".join(
        f"{name} = {value:g}"
        if isinstance(value, (int, float)) and not isinstance(value, bool)
        else f"{name} = « {value} »"
        for name, value in sorted(shared.items())
    )


def conflicting_globals(existing, imported):
    """Names whose local value differs from the imported one."""
    return [
        name for name, value in imported.items()
        if name in existing and existing[name] != value
    ]


def remove_conflicting_globals(imported, clashes):
    """Removes the refused conflicts from the import."""
    clashes = set(clashes)
    return {name: value for name, value in imported.items() if name not in clashes}


class MacroState:
    """State of ONE macro run (variables, loop counters, stopwatch)."""

    def __init__(self, clock=time.monotonic, shared=None):
        self.clock = clock
        self.shared = shared if shared is not None else {}  # "g_..." variables (shared)
        self.shared_dirty = False
        self.variables = {}
        self.jumps = {}
        self.loops = {}  # "Repeat" step -> remaining repetitions
        self._structure = None
        self.chrono_start = clock()

    def _scope(self, name):
        """Variables whose name starts with g_ are global: shared between all macros and kept
        after a restart."""
        return self.shared if name.startswith(GLOBAL_PREFIX) else self.variables

    def structure(self, steps):
        """Block structure of the sequence (computed once per run)."""
        if self._structure is None:
            self._structure = compile_blocks(steps)
        return self._structure

    def get(self, name):
        """Numeric value of the variable (0 if it does not exist)."""
        if name == CHRONO:
            return self.clock() - self.chrono_start
        value = self._scope(name).get(name, 0.0)
        if isinstance(value, str):
            try:
                return float(value.replace(",", ".").replace(" ", "").replace("\u00a0", ""))
            except ValueError:
                raise ValueError(
                    f"la variable « {name} » contient du texte, pas un nombre "
                    "(utilise « Variable texte > Extraire le nombre »)"
                ) from None
        return value

    def get_text(self, name):
        """Value of the variable as text ('' if it does not exist)."""
        if name == CHRONO:
            return f"{self.get(name):g}"
        return _format_value(self._scope(name).get(name, ""))

    def _write(self, name, value):
        self._scope(name)[name] = value
        if name.startswith(GLOBAL_PREFIX):
            self.shared_dirty = True

    def set(self, name, value):
        if name == CHRONO:
            self.chrono_start = self.clock() - value
        else:
            self._write(name, value)

    def set_text(self, name, text):
        self._write(name, str(text))

    def text_values(self):
        """All variables as text (for the {var:name} tokens)."""
        values = {name: _format_value(value) for name, value in self.shared.items()}
        values.update({name: _format_value(value) for name, value in self.variables.items()})
        values[CHRONO] = f"{self.get(CHRONO):g}"
        return values


# Text comparisons (the variable is read as text)
TEXT_COMPARATORS = {
    "contains": ("contient", lambda a, b: b in a),
    "not_contains": ("ne contient pas", lambda a, b: b not in a),
    "equals_text": ("= (texte)", lambda a, b: a == b),
    "starts": ("commence par", lambda a, b: a.startswith(b)),
    "ends": ("finit par", lambda a, b: a.endswith(b)),
}
ALL_COMPARATORS = {**COMPARATORS, **TEXT_COMPARATORS}


def _variable_name(step):
    name = str(step.get("variable") or DEFAULT_VARIABLE).strip().lower()
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", name):
        raise ValueError(
            f"le nom de variable « {name} » est invalide "
            "(lettres, chiffres et _ ; ex : n, essais, chrono)"
        )
    return name


def _number(raw, label, name=None, default=None):
    text = str(raw if raw is not None else "").strip()
    if not text:
        if default is None:
            raise ValueError(f"{label} manquant")
        return default
    if name == CHRONO:  # the stopwatch accepts units: 120, 120 s, 2 min
        return parse_duration(text, "s", label)
    try:
        return float(text.replace(",", "."))
    except ValueError:
        raise ValueError(f"{label} invalide (nombre attendu)") from None


def _step_number(raw, label, step_count, required=True):
    text = str(raw if raw is not None else "").strip()
    if not text:
        if required:
            raise ValueError(f"{label} manquant")
        return None
    try:
        number = int(float(text.replace(",", ".")))
    except ValueError:
        raise ValueError(f"{label} invalide (numéro d'étape attendu)") from None
    if step_count is not None and not 1 <= number <= step_count:
        raise ValueError(f"{label} doit être compris entre 1 et {step_count}")
    return number


# ------------------------------------------------------------
# Blocks
# ------------------------------------------------------------

def block_errors(steps):
    """{step number: message} for malformed blocks (empty = all good)."""
    errors = {}
    stack = []  # (number, type, has_else)
    previous = None
    for number, step in enumerate(steps, start=1):
        kind = step.get("action_type")
        if kind in CONDITION_LINKS and previous not in CONDITION_STARTERS | set(CONDITION_LINKS):
            errors[number] = (
                f"« {CONDITION_LINKS[kind]} » doit suivre directement un « Si », un « Tant que » "
                "ou une autre condition « Et » / « Ou »"
            )
        previous = kind
        if kind in BLOCK_STARTERS:
            stack.append([number, kind, False])
        elif kind == "block_else":
            if not stack or stack[-1][1] != "block_if":
                errors[number] = "« Sinon » doit se trouver à l'intérieur d'un bloc « Si »"
            elif stack[-1][2]:
                errors[number] = "un bloc « Si » ne peut avoir qu'un seul « Sinon »"
            else:
                stack[-1][2] = True
        elif kind == "block_end":
            if not stack:
                errors[number] = "« Fin du bloc » ne ferme aucun bloc (ajoute « Répéter », « Si » ou « Tant que » avant)"
            else:
                stack.pop()
        elif kind == "block_break":
            if not any(item[1] in LOOP_TYPES for item in stack):
                errors[number] = "« Quitter la boucle » doit se trouver dans un bloc « Répéter » ou « Tant que »"
    for number, kind, _has_else in stack:
        errors.setdefault(
            number, "ce bloc n'est pas fermé : ajoute « Fin du bloc » après ses étapes"
        )
    return errors


def compile_blocks(steps):
    """Links each block start to its "Else" and its "End" (1-based numbers).

    Returns {"end": {start: end}, "else": {if: else}, "start_of": {end_or_else: start},
    "loop_of": {step: start_of_the_enclosing_loop}}. ValueError if malformed."""
    errors = block_errors(steps)
    if errors:
        number = min(errors)
        raise ValueError(f"étape {number} : {errors[number]}")
    end, otherwise, start_of, loop_of = {}, {}, {}, {}
    stack = []
    for number, step in enumerate(steps, start=1):
        kind = step.get("action_type")
        enclosing = next((n for n, k in reversed(stack) if k in LOOP_TYPES), None)
        loop_of[number] = enclosing
        if kind in BLOCK_STARTERS:
            stack.append((number, kind))
        elif kind == "block_else":
            otherwise[stack[-1][0]] = number
            start_of[number] = stack[-1][0]
        elif kind == "block_end":
            begin, _kind = stack.pop()
            end[begin] = number
            start_of[number] = begin
    return {"end": end, "else": otherwise, "start_of": start_of, "loop_of": loop_of}


def block_depths(steps):
    """Indentation depth of each step (for display), without raising errors."""
    depths, depth = [], 0
    for step in steps:
        kind = step.get("action_type")
        if kind in ("block_end",):
            depth = max(0, depth - 1)
            depths.append(depth)
        elif kind == "block_else" or kind in CONDITION_LINKS:
            depths.append(max(0, depth - 1))
        else:
            depths.append(depth)
            if kind in BLOCK_STARTERS:
                depth += 1
    return depths


def _parse_condition(step):
    """Validates the condition of an "If" / "While" (ValueError if invalid)."""
    kind = step.get("mode") if step.get("mode") in CONDITION_KINDS else "image"
    if kind == "variable":
        name = _variable_name(step)
        compare = step.get("compare") if step.get("compare") in ALL_COMPARATORS else "eq"
        if compare in TEXT_COMPARATORS:
            return {"kind": kind, "name": name, "compare": compare,
                    "value": str(step.get("action", ""))}
        value = _number(step.get("action", ""), "la valeur à comparer", name)
        return {"kind": kind, "name": name, "compare": compare, "value": value}
    problem = detection.validate_detection(step, kind)
    if problem:
        raise ValueError(problem)
    return {"kind": kind}


def evaluate_condition(step, state, detect=None):
    """True / false. `detect(kind, step)` -> bool for on-screen conditions."""
    condition = _parse_condition(step)
    if condition["kind"] == "variable":
        if condition["compare"] in TEXT_COMPARATORS:
            ignore_case = bool(step.get("ignore_case", True))
            left, right = state.get_text(condition["name"]), condition["value"]
            if ignore_case:
                left, right = left.casefold(), right.casefold()
            result = TEXT_COMPARATORS[condition["compare"]][1](left, right)
        else:
            result = COMPARATORS[condition["compare"]][1](
                state.get(condition["name"]), condition["value"]
            )
    else:
        detect = detect or (lambda kind, current: detection.detect(kind, current)[0])
        result = bool(detect(condition["kind"], step))
    return (not result) if step.get("negate") else result


def condition_chain(steps, number):
    """The "If" / "While" at number (1-based) followed by its "And" / "Or": [(link, step)]."""
    chain = [(None, steps[number - 1])]
    for step in steps[number:]:
        kind = step.get("action_type")
        if kind not in CONDITION_LINKS:
            break
        chain.append((kind, step))
    return chain


def evaluate_chain(chain, state, detect=None):
    """ "And" goes before "Or": A and B or C = (A and B) or C.

    A condition is evaluated only if it can change the result (screen detections are slow)."""
    group = True
    for link, step in chain:
        if link == "block_or":
            if group:
                return True
            group = True
        if group:
            group = evaluate_condition(step, state, detect)
    return group


def describe_chain(chain):
    parts = []
    for link, step in chain:
        if link:
            parts.append(CONDITION_LINKS[link].lower())
        parts.append(describe_condition(step))
    return " ".join(parts)


def describe_condition(step):
    kind = step.get("mode") if step.get("mode") in CONDITION_KINDS else "image"
    negate = bool(step.get("negate"))
    if kind == "variable":
        name = str(step.get("variable") or DEFAULT_VARIABLE)
        symbol = ALL_COMPARATORS.get(step.get("compare"), COMPARATORS["eq"])[0]
        text = f"{name} {symbol} {step.get('action', '')}"
        return f"NON ({text})" if negate else text
    phrases = {
        "image": ("l'image est visible", "l'image n'est pas visible"),
        "text": ("le texte est visible", "le texte n'est pas visible"),
        "color": ("la couleur est visible", "la couleur n'est pas visible"),
        "window": ("la fenêtre est ouverte", "la fenêtre n'est pas ouverte"),
        "process": ("le programme est lancé", "le programme n'est pas lancé"),
        "sound": ("un son est joué", "aucun son n'est joué"),
        "clipboard": ("le presse-papiers contient le texte", "le presse-papiers ne contient pas le texte"),
        "time": ("l'horaire correspond", "l'horaire ne correspond pas"),
    }
    return phrases[kind][1 if negate else 0]


def validate_text_variable(step):
    """Error message or None for the "Text variable" action."""
    try:
        _variable_name(step)
    except ValueError as error:
        return str(error)
    mode = step.get("mode", "set")
    if mode not in TEXT_VARIABLE_MODES:
        return "mode inconnu pour la variable texte"
    if mode == "append" and not str(step.get("action", "")):
        return "le texte à ajouter est vide"
    if mode == "ocr" and step.get("zone") == "region":
        try:
            detection.parse_region(step.get("region", ""))
        except ValueError as error:
            return str(error)
    return None


_NUMBER_PATTERN = re.compile(r"-?\d+(?:[ \u00a0]\d{3})*(?:[.,]\d+)?")


def apply_text_variable(step, state, env=None):
    """Runs the "Text variable" action. Returns a message."""
    problem = validate_text_variable(step)
    if problem:
        raise ValueError(problem)
    name = _variable_name(step)
    mode = step.get("mode", "set")
    value = str(step.get("action", ""))

    if mode == "set":
        state.set_text(name, value)
    elif mode == "append":
        state.set_text(name, state.get_text(name) + value)
    elif mode == "extract_number":
        text = state.get_text(name)
        match = _NUMBER_PATTERN.search(text)
        if not match:
            raise ValueError(f"aucun nombre trouvé dans « {text[:60]} »")
        number = float(match.group(0).replace(" ", "").replace("\u00a0", "").replace(",", "."))
        state.set(name, number)
        return f"Variable {name} = {number:g}"
    else:
        env = env or detection.default_env()
        if mode == "clipboard":
            state.set_text(name, env.clipboard_text())
        elif mode == "window_title":
            state.set_text(name, env.foreground_title())
        else:  # ocr
            bbox, _origin = detection.search_area(step, env.monitors(), env.virtual_screen())
            state.set_text(name, " ".join(str(env.ocr(env.grab(bbox))).split()))
    shown = state.get_text(name)
    return f"Variable {name} = « {shown[:60]}{'…' if len(shown) > 60 else ''} »"


def _parse(step, step_count):
    """Validates and decodes a control step (ValueError if invalid)."""
    action_type = step.get("action_type")
    mode = step.get("mode")
    action = step.get("action", "")

    if action_type == "goto":
        target = _step_number(action, "le numéro d'étape", step_count)
        raw_limit = str(step.get("max_jumps") or "").strip()
        limit = None
        if raw_limit:
            limit = int(_number(raw_limit, "« Répéter au plus »"))
            if limit < 1:
                raise ValueError("« Répéter au plus » doit valoir au moins 1")
        return {"target": target, "limit": limit}

    if action_type == "counter":
        name = _variable_name(step)
        mode = mode if mode in ("add", "set", "reset") else "add"
        amount = 0.0
        if mode in ("add", "set"):
            amount = _number(action, "la valeur", name, 1.0 if mode == "add" else 0.0)
        return {"name": name, "mode": mode, "amount": amount}

    if action_type == "if_variable":
        name = _variable_name(step)
        comparator = mode if mode in COMPARATORS else "eq"
        value = _number(action, "la valeur à comparer", name)
        return {
            "name": name,
            "comparator": comparator,
            "value": value,
            "then": _step_number(step.get("target"), "« Alors étape »", step_count),
            "otherwise": _step_number(step.get("else_target"), "« Sinon étape »", step_count, False),
        }

    if action_type == "block_repeat":
        raw = str(action or "").strip()
        if not raw:
            raise ValueError("indique le nombre de répétitions (0 = jusqu'à l'arrêt de la macro)")
        count = int(_number(raw, "le nombre de répétitions"))
        if not 0 <= count <= MAX_REPEAT:
            raise ValueError(f"le nombre de répétitions doit être compris entre 0 et {MAX_REPEAT}")
        return {"count": count}

    if action_type in CONDITION_STARTERS or action_type in CONDITION_LINKS:
        return _parse_condition(step)

    if action_type in ("block_else", "block_end", "block_break"):
        return {}

    raise ValueError(f"étape de contrôle inconnue : {action_type}")


def validate_control_step(step, step_count=None):
    """Error message (str) or None if the step is valid."""
    try:
        _parse(step, step_count)
    except ValueError as error:
        return str(error)
    return None


def _run_block_step(step, number, steps, state, parsed, detect):
    action_type = step["action_type"]
    structure = state.structure(steps)

    if action_type == "block_repeat":
        count = parsed["count"]
        state.loops[number] = float("inf") if count == 0 else count - 1
        return ("Répéter indéfiniment" if count == 0 else f"Répéter {count} fois"), None

    if action_type in CONDITION_STARTERS:
        chain = condition_chain(steps, number)
        text = describe_chain(chain)
        # true: skip the "And" / "Or" already evaluated
        inside = number + len(chain) if len(chain) > 1 else None
        if action_type == "block_while":
            if evaluate_chain(chain, state, detect):
                return f"Tant que {text} : on continue", inside
            return f"Tant que {text} : terminé", structure["end"][number] + 1
        if evaluate_chain(chain, state, detect):
            return f"Si {text} : oui", inside
        if number in structure["else"]:
            return f"Si {text} : non → Sinon", structure["else"][number] + 1
        return f"Si {text} : non", structure["end"][number] + 1

    if action_type in CONDITION_LINKS:
        return f"{CONDITION_LINKS[action_type]} : déjà évalué avec le bloc", None

    if action_type == "block_else":
        return "Fin du « Si » (le « Sinon » est ignoré)", structure["end"][structure["start_of"][number]] + 1

    if action_type == "block_break":
        begin = structure["loop_of"][number]
        state.loops.pop(begin, None)
        return "Boucle quittée", structure["end"][begin] + 1

    # block_end
    begin = structure["start_of"][number]
    kind = steps[begin - 1]["action_type"]
    if kind == "block_while":
        return "Retour au « Tant que »", begin
    if kind == "block_repeat":
        remaining = state.loops.get(begin, 0)
        if remaining > 0:
            state.loops[begin] = remaining - 1
            return "Répétition suivante", begin + 1
        return "Boucle terminée", None
    return "Fin du bloc", None


def run_control_step(step, step_index, step_count, state, steps=None, detect=None):
    """Runs a control step. Returns (message, next_step_or_None).

    next_step is a 1-based step number; None = go to the next step.
    `steps` (the whole sequence) is needed for blocks; `detect(kind, step)` -> bool evaluates
    on-screen conditions."""
    parsed = _parse(step, step_count)
    action_type = step["action_type"]

    if action_type in BLOCK_TYPES:
        if steps is None:
            raise ValueError("les blocs ont besoin de la séquence complète")
        return _run_block_step(step, step_index, steps, state, parsed, detect)

    if action_type == "goto":
        limit = parsed["limit"]
        if limit is not None:
            done = state.jumps.get(step_index, 0)
            if done >= limit:
                return f"Boucle terminée après {limit} retour(s)", None
            state.jumps[step_index] = done + 1
        return f"Retour à l'étape {parsed['target']}", parsed["target"]

    if action_type == "counter":
        name, mode, amount = parsed["name"], parsed["mode"], parsed["amount"]
        if mode == "reset":
            state.set(name, 0.0)
        elif mode == "set":
            state.set(name, amount)
        else:
            state.set(name, state.get(name) + amount)
        return f"{name} = {_format_value(state.get(name))}", None

    symbol, compare = COMPARATORS[parsed["comparator"]]
    current = state.get(parsed["name"])
    if compare(current, parsed["value"]):
        return (
            f"{parsed['name']} = {_format_value(current)} {symbol} {_format_value(parsed['value'])} "
            f"→ étape {parsed['then']}",
            parsed["then"]
        )
    if parsed["otherwise"] is not None:
        return (
            f"{parsed['name']} = {_format_value(current)} (condition fausse) "
            f"→ étape {parsed['otherwise']}",
            parsed["otherwise"]
        )
    return f"{parsed['name']} = {_format_value(current)} (condition fausse, on continue)", None
