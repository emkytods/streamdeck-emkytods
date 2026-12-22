"""Custom actions: saved parts of a sequence, meant to be reused (no Tkinter)."""
import copy
import json
import os

from config import CONFIG_FILE
from macro_flow import block_errors

LIBRARY_FILE = os.path.join(os.path.dirname(os.path.abspath(CONFIG_FILE)), "actions_perso.json")
TARGET_KEYS = {"goto": ("action",), "if_variable": ("target", "else_target")}


def parse_lines(text, total, empty_is_all=True):
    """"3-7, 10" -> {3, 4, 5, 6, 7, 10}. Empty or "tout" = every line (if empty_is_all)."""
    text = str(text).strip().lower()
    if text in ("", "tout"):
        return set(range(1, total + 1)) if empty_is_all or text == "tout" else set()
    lines = set()
    for part in text.replace(";", ",").split(","):
        if not part.strip():
            continue
        start, dash, end = part.partition("-")
        try:
            first = int(start)
            last = int(end) if dash else first
        except ValueError:
            raise ValueError(f"« {part.strip()} » n'est pas une ligne ou un intervalle (ex : 3-7)")
        if not 1 <= first <= last <= total:
            raise ValueError(f"« {part.strip()} » sort de la séquence (lignes 1 à {total})")
        lines.update(range(first, last + 1))
    return lines


def _retarget(steps, convert):
    lost = []
    for number, step in enumerate(steps, start=1):
        for key in TARGET_KEYS.get(step.get("action_type"), ()):
            raw = str(step.get(key, "")).strip()
            if raw.isdigit():
                new = convert(int(raw))
                step[key] = "" if new is None else str(new)
                if new is None:
                    lost.append(number)
    return lost


def extract(steps, keep="", exclude=""):
    """(copy of the chosen lines, warnings). "Go to" targets are renumbered."""
    chosen = sorted(parse_lines(keep, len(steps)) - parse_lines(exclude, len(steps), False))
    if not chosen:
        raise ValueError("Aucune ligne sélectionnée")
    block = [copy.deepcopy(steps[number - 1]) for number in chosen]
    mapping = {old: new for new, old in enumerate(chosen, start=1)}
    warnings = [f"Ligne {n} : le saut visait une ligne exclue, à redéfinir"
                for n in _retarget(block, mapping.get)]
    warnings += [f"Ligne {n} : {message}" for n, message in sorted(block_errors(block).items())]
    return block, warnings


def insert(steps, block, position):
    """New list with a copy of `block` at index `position`, jumps adjusted."""
    head, tail = copy.deepcopy(steps[:position]), copy.deepcopy(steps[position:])
    block = copy.deepcopy(block)
    _retarget(head + tail, lambda n: n + len(block) if n > len(head) else n)
    _retarget(block, lambda n: n + len(head))
    return head + block + tail


def load(path=LIBRARY_FILE):
    """{name: steps}. Missing file = empty library; damaged file = error (never overwritten)."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("format de bibliothèque inattendu")
    return data


def save(library, path=LIBRARY_FILE):
    temporary = path + ".tmp"
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(library, handle, ensure_ascii=False, indent=2)
    os.replace(temporary, path)
