"""Interface translation (French by default, English available).

Principle: the UI strings are written in French. When the language is not "fr", every displayed
text (label, button, window title, dialog, menu...) goes through `tr()`, which looks for an exact
translation first, then a pattern (for messages containing values). A text without translation
stays in French and is noted in `traductions_manquantes.txt` so it can be completed.

To add a language: create `i18n_<code>.py` with TEXTS, PATTERNS and CATALOG (see i18n_en.py)
and add its code to LANGUAGES."""
import importlib
import os
import re

LANGUAGES = {"fr": "Français", "en": "English"}
_language = "fr"
_texts = {}
_patterns = []
_missing = {}
_installed = False
_MISSING_FILE = "traductions_manquantes.txt"
_FRENCH_HINT = re.compile(r"[À-ÿ]|\b(le|la|les|un|une|des|du|de|ce|cette|pour|avec|sans|est|sont|ou|et)\b", re.I)


def get_language():
    return _language


def available_languages():
    return dict(LANGUAGES)


def set_language(code, install_hooks=True):
    """Changes the language (call before building the interface)."""
    global _language, _texts, _patterns
    code = code if code in LANGUAGES else "fr"
    _language = code
    _texts, _patterns = {}, []
    if code != "fr":
        module = importlib.import_module(f"i18n_{code}")
        _texts = dict(module.TEXTS)
        _texts.update(module.CATALOG)
        _patterns = [(re.compile(pattern, re.S), template) for pattern, template in module.PATTERNS]
        localize_catalog(module.CATALOG)
        if install_hooks:
            install()
    else:
        restore_catalog()


def tr(text):
    """Translates `text` (unchanged in French, or if there is no translation)."""
    if _language == "fr" or not isinstance(text, str) or not text.strip():
        return text
    stripped = text.strip()
    if stripped != text:  # drop-down menus pad values with spaces
        found = _texts.get(text)
        if found is not None:
            return found
        start = text.index(stripped)
        return text[:start] + tr(stripped) + text[start + len(stripped):]
    found = _texts.get(text)
    if found is not None:
        return found
    for pattern, template in _patterns:
        match = pattern.fullmatch(text)
        if match:
            groups = [tr(group) if group and _FRENCH_HINT.search(group) else group
                      for group in match.groups()]
            try:
                return template(match) if callable(template) else template.format(*groups)
            except (IndexError, KeyError):
                break
    # multi-line text: translate line by line
    if "\n" in text:
        parts = text.split("\n")
        translated = [tr(part) for part in parts]
        if translated != parts:
            return "\n".join(translated)
    if _FRENCH_HINT.search(text) and len(text) < 400:
        _missing[text] = _missing.get(text, 0) + 1
    return text


def tr_list(values):
    return [tr(value) for value in values]


def missing_texts():
    return dict(_missing)


def save_missing(folder):
    """Writes the texts displayed without a translation (to complete them in i18n_<language>.py)."""
    if _language == "fr" or not _missing:
        return None
    path = os.path.join(folder, _MISSING_FILE)
    with open(path, "w", encoding="utf-8") as file:
        for text, count in sorted(_missing.items(), key=lambda item: -item[1]):
            file.write(f"{count}\t{text!r}\n")
    return path


# ------------------------------------------------------------
# Action catalog (labels, descriptions, modes...)
# ------------------------------------------------------------

_ORIGINAL_CATALOG = {}


def _translate_definition(definition, table):
    for key in ("label", "description", "placeholder", "examples", "timing_hint"):
        if isinstance(definition.get(key), str):
            definition[key] = table.get(definition[key], definition[key])
    if definition.get("mode_labels"):
        definition["mode_labels"] = {
            mode: table.get(label, label) for mode, label in definition["mode_labels"].items()
        }
    if definition.get("extra_fields"):
        definition["extra_fields"] = tuple(
            (key, table.get(label, label), widget, table.get(hint, hint))
            for key, label, widget, hint in definition["extra_fields"]
        )


def localize_catalog(table):
    from copy import deepcopy

    import action_catalog

    if not _ORIGINAL_CATALOG:
        _ORIGINAL_CATALOG.update(deepcopy(action_catalog.ACTION_DEFINITIONS))
    for action_type, original in _ORIGINAL_CATALOG.items():
        definition = deepcopy(original)
        _translate_definition(definition, table)
        action_catalog.ACTION_DEFINITIONS[action_type].clear()
        action_catalog.ACTION_DEFINITIONS[action_type].update(definition)


def restore_catalog():
    from copy import deepcopy

    import action_catalog

    for action_type, original in _ORIGINAL_CATALOG.items():
        action_catalog.ACTION_DEFINITIONS[action_type].clear()
        action_catalog.ACTION_DEFINITIONS[action_type].update(deepcopy(original))


# ------------------------------------------------------------
# Hooks into the interface components
# ------------------------------------------------------------

def _wrap_init_and_configure(cls, keys):
    original_init, original_configure = cls.__init__, cls.configure

    def init(self, *args, **kwargs):
        for key in keys:
            if isinstance(kwargs.get(key), str):
                kwargs[key] = tr(kwargs[key])
        original_init(self, *args, **kwargs)

    def configure(self, *args, **kwargs):
        for key in keys:
            if isinstance(kwargs.get(key), str):
                kwargs[key] = tr(kwargs[key])
        return original_configure(self, *args, **kwargs)

    init._i18n_wrapped = configure._i18n_wrapped = True
    cls.__init__, cls.configure = init, configure


def install():
    """Patches the components (once) to translate their texts automatically."""
    global _installed
    if _installed:
        return
    _installed = True
    import tkinter as tk
    from tkinter import filedialog, messagebox, simpledialog

    import customtkinter as ctk

    for name in ("CTkLabel", "CTkButton", "CTkCheckBox", "CTkSwitch", "CTkRadioButton"):
        cls = getattr(ctk, name, None)
        if cls is not None:
            _wrap_init_and_configure(cls, ("text",))
    if hasattr(ctk, "CTkEntry"):
        _wrap_init_and_configure(ctk.CTkEntry, ("placeholder_text",))

    for name in ("CTk", "CTkToplevel"):
        cls = getattr(ctk, name, None)
        if cls is not None and hasattr(cls, "title"):
            original_title = cls.title

            def title(self, string=None, _original=original_title):
                return _original(self, tr(string) if isinstance(string, str) else string)

            cls.title = title

    if hasattr(tk.Menu, "add_command") and hasattr(tk.Menu, "add_cascade"):
        original_add_command, original_add_cascade = tk.Menu.add_command, tk.Menu.add_cascade

        def add_command(self, cnf={}, **kw):
            if isinstance(kw.get("label"), str):
                kw["label"] = tr(kw["label"])
            return original_add_command(self, cnf, **kw)

        def add_cascade(self, cnf={}, **kw):
            if isinstance(kw.get("label"), str):
                kw["label"] = tr(kw["label"])
            return original_add_cascade(self, cnf, **kw)

        tk.Menu.add_command, tk.Menu.add_cascade = add_command, add_cascade

    for name in ("showinfo", "showwarning", "showerror", "askyesno", "askyesnocancel",
                 "askokcancel", "askretrycancel"):
        original = getattr(messagebox, name, None)
        if original is None:
            continue

        def dialog(title=None, message=None, *args, _original=original, **kwargs):
            return _original(
                tr(title) if isinstance(title, str) else title,
                tr(message) if isinstance(message, str) else message,
                *args, **kwargs
            )

        setattr(messagebox, name, dialog)

    if hasattr(simpledialog, "askstring"):
        original_askstring = simpledialog.askstring

        def askstring(title, prompt, **kwargs):
            return original_askstring(tr(title), tr(prompt), **kwargs)

        simpledialog.askstring = askstring

    for name in ("askopenfilename", "asksaveasfilename", "askdirectory"):
        original = getattr(filedialog, name, None)
        if original is None:
            continue

        def chooser(*args, _original=original, **kwargs):
            if isinstance(kwargs.get("title"), str):
                kwargs["title"] = tr(kwargs["title"])
            if kwargs.get("filetypes"):
                kwargs["filetypes"] = [(tr(label), pattern) for label, pattern in kwargs["filetypes"]]
            return _original(*args, **kwargs)

        setattr(filedialog, name, chooser)
