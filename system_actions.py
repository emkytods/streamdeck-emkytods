import atexit
import ctypes
import base64
import re
import asyncio
import functools
import math
import os
import subprocess
import sys
import tempfile
import time
import webbrowser
import keyboard
import shutil
from contextlib import contextmanager
from ctypes import wintypes

from macro_flow import parse_duration
from build_exe import find_python


MICROPHONE_LEVELS = {}
_OCR_LANGUAGE = None


class _MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t)
    ]


class _InputUnion(ctypes.Union):
    _fields_ = [("mi", _MouseInput)]


class _Input(ctypes.Structure):
    _anonymous_ = ("data",)
    _fields_ = [
        ("type", wintypes.DWORD),
        ("data", _InputUnion)
    ]


# ------------------------------------------------------------
# COM (audio): macros run in a secondary thread,
# which must initialise COM itself for pycaw to work.
# ------------------------------------------------------------

@contextmanager
def _com_apartment():
    initialized = False
    comtypes = None
    try:
        import comtypes
        try:
            comtypes.CoInitialize()
            initialized = True
        except OSError:
            pass
    except ImportError:
        pass
    try:
        yield
    finally:
        if initialized:
            try:
                comtypes.CoUninitialize()
            except OSError:
                pass


def _with_com(function):
    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        with _com_apartment():
            return function(*args, **kwargs)
    return wrapper


# ------------------------------------------------------------
# user32: explicit prototypes (64-bit handles)
# ------------------------------------------------------------

_USER32 = None
GW_HWNDNEXT = 2
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
SHELL_WINDOW_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


def _user32():
    global _USER32
    if _USER32 is None:
        user32 = ctypes.windll.user32
        handle = ctypes.c_void_p
        user32.GetForegroundWindow.restype = handle
        user32.GetWindow.restype = handle
        user32.GetWindow.argtypes = [handle, ctypes.c_uint]
        user32.IsWindowVisible.argtypes = [handle]
        user32.IsIconic.argtypes = [handle]
        user32.IsZoomed.argtypes = [handle]
        user32.GetWindowRect.argtypes = [handle, ctypes.POINTER(ctypes.c_long * 4)]
        user32.ShowWindow.argtypes = [handle, ctypes.c_int]
        user32.SetWindowPos.argtypes = [
            handle, handle, ctypes.c_int, ctypes.c_int,
            ctypes.c_int, ctypes.c_int, ctypes.c_uint
        ]
        user32.PostMessageW.argtypes = [handle, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
        user32.SetForegroundWindow.argtypes = [handle]
        user32.GetWindowThreadProcessId.argtypes = [handle, ctypes.POINTER(wintypes.DWORD)]
        user32.GetWindowTextLengthW.argtypes = [handle]
        user32.GetWindowLongW.argtypes = [handle, ctypes.c_int]
        user32.GetClassNameW.argtypes = [handle, ctypes.c_wchar_p, ctypes.c_int]
        user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
        user32.WindowFromPoint.argtypes = [wintypes.POINT]
        user32.WindowFromPoint.restype = handle
        user32.SendInput.argtypes = [
            wintypes.UINT, ctypes.POINTER(_Input), ctypes.c_int
        ]
        user32.SendInput.restype = wintypes.UINT
        _USER32 = user32
    return _USER32


def _window_process_id(window):
    process_id = wintypes.DWORD(0)
    _user32().GetWindowThreadProcessId(window, ctypes.byref(process_id))
    return process_id.value


def _window_class(window):
    buffer = ctypes.create_unicode_buffer(256)
    _user32().GetClassNameW(window, buffer, 256)
    return buffer.value


def _is_cloaked(window):
    try:
        cloaked = ctypes.c_int(0)
        dwmapi = ctypes.windll.dwmapi
        dwmapi.DwmGetWindowAttribute.argtypes = [
            ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint
        ]
        if dwmapi.DwmGetWindowAttribute(window, 14, ctypes.byref(cloaked), 4) == 0:
            return bool(cloaked.value)
    except (OSError, AttributeError):
        pass
    return False


def _is_usable_window(window):
    user32 = _user32()
    return bool(
        user32.IsWindowVisible(window)
        and not user32.IsIconic(window)
        and _window_process_id(window) != os.getpid()
        and user32.GetWindowTextLengthW(window) > 0
        and not (user32.GetWindowLongW(window, GWL_EXSTYLE) & WS_EX_TOOLWINDOW)
        and _window_class(window) not in SHELL_WINDOW_CLASSES
        and not _is_cloaked(window)
    )


def _target_window():
    """Window targeted by the "active window" actions.

    When a button is clicked in StreamDeck Emkytods, the active window is StreamDeck Emkytods
    itself: the window just behind is targeted, as a real hardware Stream Deck would do."""
    user32 = _user32()
    window = user32.GetForegroundWindow()
    if not window:
        return None
    if _window_process_id(window) != os.getpid():
        return window
    candidate = window
    for _ in range(300):
        candidate = user32.GetWindow(candidate, GW_HWNDNEXT)
        if not candidate:
            return None
        if _is_usable_window(candidate):
            return candidate
    return None


def activate_previous_window():
    """Gives the focus back to the previous window if StreamDeck Emkytods took it.

    Required before sending keys / text: otherwise they would be typed into StreamDeck Emkytods
    instead of the intended application."""
    user32 = _user32()
    foreground = user32.GetForegroundWindow()
    if not foreground or _window_process_id(foreground) != os.getpid():
        return False
    target = _target_window()
    if not target:
        return False
    user32.SetForegroundWindow(target)
    time.sleep(0.2)
    return True


# ------------------------------------------------------------
# Launching programs
# ------------------------------------------------------------

_URI_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]+:")
_SCRIPT_EXTENSIONS = {".py", ".pyw", ".ps1", ".bat", ".cmd"}
_IMPLICIT_EXTENSIONS = (".exe", ".bat", ".cmd", ".com", ".lnk")
SHELL_EXECUTE_ERRORS = {
    0: "mémoire insuffisante",
    2: "fichier introuvable",
    3: "chemin introuvable",
    5: "accès refusé (ou élévation administrateur refusée)",
    8: "mémoire insuffisante",
    26: "violation de partage",
    27: "association de fichier incomplète",
    28: "délai dépassé",
    29: "erreur DDE",
    30: "DDE occupé",
    31: "aucun programme associé à ce type de fichier",
    32: "bibliothèque introuvable",
}


def expand_path(value):
    """Expands %VARIABLES% and ~, strips spaces and quotes around the path."""
    text = os.path.expandvars(os.path.expanduser(str(value or "").strip()))
    if len(text) >= 2 and text[0] == text[-1] == '"':
        text = text[1:-1]
    return text.strip()


def _legacy_extension(extension):
    """Old "Extension" setting: '' if Auto/Other, otherwise '.exe', '.py'..."""
    value = str(extension or "").strip().lower()
    if value in {"", "auto", "autre"}:
        return ""
    return value if value.startswith(".") else "." + value


def _existing_file(candidate, extension=""):
    """Path of an existing file for `candidate` (with implicit extension), otherwise None."""
    if not candidate:
        return None
    if os.path.isfile(candidate):
        return candidate
    if not os.path.splitext(candidate)[1] or extension:
        suffixes = [extension] if extension else list(_IMPLICIT_EXTENSIONS)
        for suffix in suffixes:
            if suffix and os.path.isfile(candidate + suffix):
                return candidate + suffix
    return None


def _registry_app_path(name):
    """Path declared in the Windows "App Paths" key (e.g. chrome, winword)."""
    try:
        import winreg
    except ImportError:
        return None
    file_name = name if name.lower().endswith(".exe") else name + ".exe"
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(
                hive,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths" + "\\" + file_name
            ) as key:
                path = os.path.expandvars(winreg.QueryValueEx(key, "")[0]).strip('"')
                if path and os.path.isfile(path):
                    return path
        except OSError:
            continue
    return None


def _find_by_name(name, extension=""):
    """Program reachable by its name alone (PATH, PATHEXT then "App Paths")."""
    if os.sep in name or "/" in name or (len(name) > 1 and name[1] == ":"):
        return None
    for candidate in ([name + extension] if extension else []) + [name]:
        found = shutil.which(candidate)
        if found:
            return found
    return _registry_app_path(name)


def _search_name_contains(fragment, extension=""):
    """Old "Contains" mode: first file in the PATH whose name contains the text."""
    fragment = fragment.casefold()
    for directory in [os.getcwd()] + os.environ.get("PATH", "").split(os.pathsep):
        if not directory or not os.path.isdir(directory):
            continue
        try:
            filenames = sorted(os.listdir(directory))
        except OSError:
            continue
        for filename in filenames:
            if fragment not in filename.casefold():
                continue
            if extension and os.path.splitext(filename)[1].casefold() != extension:
                continue
            path = os.path.join(directory, filename)
            if os.path.isfile(path):
                return path
    return None


def resolve_program(command, match_mode="exact", extension="Auto"):
    """Finds what must be launched. Returns (target, arguments_text, type).

    type: "file" (file or program), "folder" or "uri" (e.g. steam://...).
    Accepts a full path WITH spaces and no quotes, quotes, trailing arguments, a plain name
    (notepad, chrome...) and %VARIABLES%. Raises ValueError (empty command) or FileNotFoundError."""
    text = expand_path(command) if not str(command).strip().startswith('"') \
        else os.path.expandvars(os.path.expanduser(str(command).strip()))
    if not text:
        raise ValueError("La commande est vide")
    legacy_extension = _legacy_extension(extension)

    if _URI_PATTERN.match(text) and not os.path.exists(text):
        return text, "", "uri"

    candidates = []  # ("program" part, rest = arguments)
    if text.startswith('"'):
        closing = text.find('"', 1)
        if closing > 0:
            candidates.append((text[1:closing], text[closing + 1:].strip()))
        else:
            candidates.append((text[1:], ""))
    else:
        if text.lower().startswith("start "):
            text = text[6:].strip()
        candidates.append((text, ""))
        # path with spaces + unquoted arguments: shorten word by word
        for position in [i for i, char in enumerate(text) if char == " "][::-1]:
            candidates.append((text[:position].rstrip(), text[position + 1:].strip()))

    resolved = None
    arguments = ""
    for program, rest in candidates:
        program = program.strip()
        if not program:
            continue
        found = _existing_file(program, legacy_extension) or _find_by_name(program, legacy_extension)
        if not found and match_mode == "contains":
            # Old "Contains" mode: only as a last resort, never before a real path
            found = _search_name_contains(program, legacy_extension)
        if found:
            resolved, arguments = found, rest
            break
        if os.path.isdir(program):
            return program, "", "folder"

    if not resolved:
        if not any(program.strip() for program, _rest in candidates):
            raise ValueError("La commande est vide")
        raise FileNotFoundError(f"Programme introuvable : {command}")
    if legacy_extension and os.path.splitext(resolved)[1].lower() != legacy_extension:
        raise FileNotFoundError(f"Extension incompatible : {resolved}")
    return resolved, arguments, "file"


def check_program(command, fallback="", match_mode="exact", extension="Auto"):
    """None if one of the two programs is usable, otherwise a clear error message."""
    errors = []
    for candidate in (command, fallback):
        if not str(candidate or "").strip():
            continue
        try:
            resolve_program(candidate, match_mode, extension)
            return None
        except (FileNotFoundError, ValueError) as error:
            errors.append(str(error))
    if not errors:
        return "aucun programme n'est renseigné"
    if len(errors) == 2:
        return f"{errors[0]} (le programme de repli est introuvable aussi)"
    return errors[0]


def build_launch_command(target, arguments="", kind="file"):
    """(executable, parameters) to hand to ShellExecute for a given target."""
    if kind in {"uri", "folder"}:
        return target, ""
    extension = os.path.splitext(target)[1].lower()
    suffix = f" {arguments}" if arguments else ""
    if extension in {".py", ".pyw"}:
        return find_python(), f'"{target}"{suffix}'
    if extension == ".ps1":
        return "powershell.exe", f'-NoProfile -ExecutionPolicy Bypass -File "{target}"{suffix}'
    if extension in {".bat", ".cmd"}:
        return "cmd.exe", f'/c ""{target}"{suffix}"'
    return target, arguments


def _shell_execute(file, parameters, directory, verb):
    shell32 = ctypes.windll.shell32
    shell32.ShellExecuteW.argtypes = [
        ctypes.c_void_p, wintypes.LPCWSTR, wintypes.LPCWSTR,
        wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_int
    ]
    shell32.ShellExecuteW.restype = ctypes.c_void_p
    result = shell32.ShellExecuteW(
        None, verb, file, parameters or None, directory or None, 1
    ) or 0
    if result <= 32:
        reason = SHELL_EXECUTE_ERRORS.get(result, "erreur inconnue")
        raise OSError(f"Windows n'a pas pu lancer « {os.path.basename(file)} » : {reason} (code {result})")


@_with_com
def launch_program(command, match_mode="exact", extension="Auto", fallback="",
                   arguments="", workdir="", admin=False):
    """Launches a program, script, file, folder or special address. `fallback` is tried only
    if the first program cannot be found."""
    first_error = None
    for candidate in (command, fallback):
        if not str(candidate or "").strip():
            continue
        try:
            target, inline_arguments, kind = resolve_program(candidate, match_mode, extension)
        except (FileNotFoundError, ValueError) as error:
            first_error = first_error or error
            continue
        all_arguments = " ".join(
            part for part in (inline_arguments, os.path.expandvars(str(arguments or "").strip())) if part
        )
        file, parameters = build_launch_command(target, all_arguments, kind)
        directory = expand_path(workdir)
        if not directory or not os.path.isdir(directory):
            directory = os.path.dirname(os.path.abspath(target)) if kind == "file" else ""
        _shell_execute(file, parameters, directory, "runas" if admin else "open")
        name = os.path.basename(target.rstrip("\\/")) or target
        return f"Programme lancé : {name}" + (" (administrateur)" if admin else "")
    raise first_error or ValueError("La commande est vide")


def open_url(url):
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError("L'adresse doit commencer par http:// ou https://.")
    webbrowser.open(url)
    return "Site ouvert"


def get_clipboard_text():
    """Clipboard text ('' if it holds no text)."""
    kernel32 = ctypes.windll.kernel32
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    user32 = _open_clipboard()
    user32.GetClipboardData.argtypes = [ctypes.c_uint]
    user32.GetClipboardData.restype = ctypes.c_void_p
    try:
        handle = user32.GetClipboardData(13)  # CF_UNICODETEXT
        if not handle:
            return ""
        pointer = kernel32.GlobalLock(handle)
        if not pointer:
            return ""
        try:
            return ctypes.wstring_at(pointer)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_KEYUP = 0x0002
INPUT_KEYBOARD = 1


class _KeyBdInput(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_ulonglong),
    ]


class _HardwareInput(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _MouseInput(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_ulonglong),
    ]


class _InputUnion(ctypes.Union):
    _fields_ = [("mi", _MouseInput), ("ki", _KeyBdInput), ("hi", _HardwareInput)]


class _Input(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", _InputUnion)]


def _send_vk(vk, key_up=False):
    send_input = ctypes.windll.user32.SendInput
    send_input.argtypes = (wintypes.UINT, ctypes.POINTER(_Input), ctypes.c_int)
    send_input.restype = wintypes.UINT
    event = _Input(
        INPUT_KEYBOARD,
        _InputUnion(ki=_KeyBdInput(vk, 0, KEYEVENTF_KEYUP if key_up else 0, 0, 0)),
    )
    if send_input(1, ctypes.byref(event), ctypes.sizeof(_Input)) != 1:
        raise RuntimeError("Impossible d'envoyer la touche")


_NAMED_VIRTUAL_KEYS = {
    "backspace": 0x08, "tab": 0x09, "enter": 0x0D, "return": 0x0D,
    "escape": 0x1B, "esc": 0x1B, "space": 0x20,
    "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "insert": 0x2D, "delete": 0x2E,
    "shift": 0x10, "ctrl": 0x11, "control": 0x11, "alt": 0x12,
    "windows": 0x5B, "win": 0x5B,
}


def _virtual_key(key):
    name = str(key or "").strip().casefold()
    if name in _NAMED_VIRTUAL_KEYS:
        return _NAMED_VIRTUAL_KEYS[name], 0
    if re.fullmatch(r"f([1-9]|1\d|2\d)", name):
        number = int(name[1:])
        if 1 <= number <= 24:
            return 0x70 + number - 1, 0
    if len(name) == 1:
        result = ctypes.windll.user32.VkKeyScanW(ord(name))
        if result != -1:
            return result & 0xFF, (result >> 8) & 0xFF
    raise ValueError(f"touche non prise en charge : {key}")


def _send_named_key(key):
    vk, modifiers = _virtual_key(key)
    needed = (
        0x10 if modifiers & 1 else 0,
        0x11 if modifiers & 2 else 0,
        0x12 if modifiers & 4 else 0,
    )
    for modifier in needed:
        if modifier:
            _send_vk(modifier)
    _send_vk(vk)
    time.sleep(0.005)
    _send_vk(vk, key_up=True)
    for modifier in reversed(needed):
        if modifier:
            _send_vk(modifier, key_up=True)


def _press_named_key(key):
    vk, modifiers = _virtual_key(key)
    needed = (
        0x10 if modifiers & 1 else 0,
        0x11 if modifiers & 2 else 0,
        0x12 if modifiers & 4 else 0,
    )
    for modifier in needed:
        if modifier:
            _send_vk(modifier)
    _send_vk(vk)


def _release_named_key(key):
    vk, modifiers = _virtual_key(key)
    _send_vk(vk, key_up=True)
    for modifier in reversed(
        (0x10 if modifiers & 1 else 0,
         0x11 if modifiers & 2 else 0,
         0x12 if modifiers & 4 else 0)
    ):
        if modifier:
            _send_vk(modifier, key_up=True)


def send_hotkey(text):
    """Sends a shortcut while holding its modifiers with SendInput, without going through keyboard."""
    from hotkeys import split_tokens

    tokens = [token.strip().casefold() for token in split_tokens(text)]
    if not tokens:
        raise ValueError("raccourci vide")
    modifier_map = {
        "ctrl": 0x11, "control": 0x11, "shift": 0x10, "maj": 0x10,
        "alt": 0x12, "windows": 0x5B, "win": 0x5B,
    }
    modifiers = []
    main = []
    for token in tokens:
        if token in modifier_map:
            modifiers.append(modifier_map[token])
        else:
            main.append(token)
    if len(main) != 1:
        raise ValueError("un raccourci doit contenir une seule touche principale")

    vk, implicit_modifiers = _virtual_key(main[0])
    implicit_vks = [
        0x10 if implicit_modifiers & 1 else 0,
        0x11 if implicit_modifiers & 2 else 0,
        0x12 if implicit_modifiers & 4 else 0,
    ]
    all_modifiers = list(dict.fromkeys(modifiers + implicit_vks))
    for modifier in all_modifiers:
        if modifier:
            _send_vk(modifier)
    _send_vk(vk)
    _send_vk(vk, key_up=True)
    for modifier in reversed(all_modifiers):
        if modifier:
            _send_vk(modifier, key_up=True)
    time.sleep(0.03)
    return "Raccourci exécuté"


def _send_unicode(code):
    send_input = ctypes.windll.user32.SendInput
    send_input.argtypes = (wintypes.UINT, ctypes.POINTER(_Input), ctypes.c_int)
    send_input.restype = wintypes.UINT
    events = (_Input * 2)(
        _Input(INPUT_KEYBOARD, _InputUnion(ki=_KeyBdInput(0, code, KEYEVENTF_UNICODE, 0, 0))),
        _Input(INPUT_KEYBOARD, _InputUnion(ki=_KeyBdInput(0, code, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, 0, 0))),
    )
    if send_input(2, events, ctypes.sizeof(_Input)) != 2:
        raise RuntimeError("Impossible d'envoyer le texte au clavier")


def _paste_text_once(value):
    set_clipboard_text(value)
    _send_vk(0x11)
    time.sleep(0.005)
    _send_vk(0x56)
    time.sleep(0.005)
    _send_vk(0x56, True)
    time.sleep(0.005)
    _send_vk(0x11, True)
    time.sleep(0.10)


def parse_key_delay(text):
    """Delay between two keys: "50" (ms), "0.1 s", "30-120" (random). (min, max) in s or None if empty."""
    if not str(text or "").strip():
        return None
    return parse_random_range(text, default_unit="ms", maximum=5, label="Le délai entre touches")


def type_text_slowly(value, delay_range, stop_event=None, send_char=None, chooser=None):
    """Types the text character by character, with a delay (fixed or random) between two keys."""
    import random

    send_char = send_char or _type_char
    chooser = chooser or random.uniform
    low, high = delay_range
    for position, char in enumerate(value.replace("\r\n", "\n")):
        if position:
            seconds = chooser(low, high) if high > low else low
            if stop_event is not None:
                if stop_event.wait(seconds):
                    raise InterruptedError("Macro arrêtée par l'utilisateur")
            elif seconds:
                time.sleep(seconds)
        send_char(char)
    return "Texte tapé touche par touche"


def _type_char(char):
    if char in "\n\r":
        _send_vk(0x0D)
        _send_vk(0x0D, True)
    elif char == "\t":
        _send_vk(0x09)
        _send_vk(0x09, True)
    else:
        encoded = char.encode("utf-16-le")  # characters outside the BMP (emoji): two UTF-16 units
        for index in range(0, len(encoded), 2):
            _send_unicode(int.from_bytes(encoded[index:index + 2], "little"))


def type_text(text, key_delay="", stop_event=None):
    """Without delay: pastes the text in one operation (avoids the system's Unicode repeats).
    With delay: types each character, like a person."""
    value = str(text or "")
    delay_range = parse_key_delay(key_delay)
    if delay_range is not None:
        return type_text_slowly(value, delay_range, stop_event)
    previous = get_clipboard_text()
    try:
        _paste_text_once(value)
    finally:
        set_clipboard_text(previous)
    return "Texte écrit"


def expand_tokens(text, url_encode=False, clipboard_reader=None, now=None, variables=None):
    """Replaces {date}, {heure}, {date_heure}, {date_iso}, {presse-papiers} and {var:name}.

    url_encode=True encodes the values for a web address.
    `variables`: dict name -> text (variables of the running macro)."""
    from urllib.parse import quote

    text = str(text)
    if "{" not in text:
        return text
    encode = (lambda value: quote(value)) if url_encode else (lambda value: value)
    now = now or time.localtime()
    values = {
        "{date}": time.strftime("%d/%m/%Y", now),
        "{heure}": time.strftime("%H:%M", now),
        "{date_heure}": time.strftime("%d/%m/%Y %H:%M", now),
        "{date_iso}": time.strftime("%Y-%m-%d", now),
    }
    for token, value in values.items():
        text = text.replace(token, encode(value))
    if variables:
        text = re.sub(
            r"\{var:([A-Za-z_][A-Za-z0-9_]*)\}",
            lambda match: encode(str(variables.get(match.group(1).lower(), ""))),
            text
        )
    if "{presse-papiers}" in text:
        content = (clipboard_reader or get_clipboard_text)()
        text = text.replace("{presse-papiers}", encode(content))
    return text


def window_titles():
    """Titles of the visible windows (except StreamDeck Emkytods)."""
    user32 = _user32()
    titles = []
    enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, ctypes.c_void_p, ctypes.c_void_p)
    user32.GetWindowTextW.argtypes = [ctypes.c_void_p, wintypes.LPWSTR, ctypes.c_int]
    user32.EnumWindows.argtypes = [enum_proc, ctypes.c_void_p]

    def callback(window, _parameter):
        if user32.IsWindowVisible(window) and _window_process_id(window) != os.getpid():
            length = user32.GetWindowTextLengthW(window)
            if length:
                buffer = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(window, buffer, length + 1)
                titles.append(buffer.value)
        return True

    callback_reference = enum_proc(callback)
    user32.EnumWindows(callback_reference, None)
    return titles


def _find_window(fragment):
    user32 = _user32()
    needle = fragment.casefold()
    found = []
    enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, ctypes.c_void_p, ctypes.c_void_p)
    user32.GetWindowTextW.argtypes = [ctypes.c_void_p, wintypes.LPWSTR, ctypes.c_int]
    user32.EnumWindows.argtypes = [enum_proc, ctypes.c_void_p]

    def callback(window, _parameter):
        if user32.IsWindowVisible(window) and _window_process_id(window) != os.getpid():
            length = user32.GetWindowTextLengthW(window)
            if length:
                buffer = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(window, buffer, length + 1)
                if needle in buffer.value.casefold():
                    found.append((window, buffer.value))
                    return False
        return True

    callback_reference = enum_proc(callback)
    user32.EnumWindows(callback_reference, None)
    return found[0] if found else None


def focus_window(fragment):
    """Brings to the front the first window whose title contains `fragment`."""
    fragment = str(fragment).strip()
    if not fragment:
        raise ValueError("Le titre de la fenêtre est vide")
    match = _find_window(fragment)
    if not match:
        raise RuntimeError(f"Aucune fenêtre ouverte ne contient « {fragment} » dans son titre")
    window, title = match
    user32 = _user32()
    if user32.IsIconic(window):
        user32.ShowWindow(window, 9)  # SW_RESTORE
    # Windows sometimes refuses to give focus: pressing Alt lifts this lock
    user32.keybd_event(0x12, 0, 0, 0)
    user32.keybd_event(0x12, 0, 0x0002, 0)
    user32.SetForegroundWindow(window)
    return f"Fenêtre activée : {title}"


SNAP_KEYS = {"left": "windows+left", "right": "windows+right", "up": "windows+up", "down": "windows+down"}


def snap_window(mode="left"):
    keyboard.press_and_release(SNAP_KEYS.get(mode, SNAP_KEYS["left"]))
    return "Fenêtre repositionnée"


class _ScreenEnvironment:
    """Real screen access for the `detection` module."""

    def monitors(self):
        return get_monitor_rectangles()

    def virtual_screen(self):
        return get_virtual_screen()

    def grab(self, bbox):
        from PIL import ImageGrab

        return ImageGrab.grab(bbox=bbox, all_screens=True)

    def ocr(self, image):
        import pytesseract  # type: ignore[import-not-found]  # pyright: ignore[reportMissingImports]

        language = _ocr_language(pytesseract)
        if image.width < 1000:  # small text: enlarging improves reading a lot
            image = image.resize((image.width * 2, image.height * 2))
        try:
            return pytesseract.image_to_string(image, lang=language)
        except Exception as error:
            raise RuntimeError(f"Détection de texte impossible : {error}") from error

    def window_titles(self):
        return window_titles()

    def process_names(self):
        return process_names()

    def sound_peak(self):
        return sound_peak()

    def clipboard_text(self):
        return get_clipboard_text()

    def now(self):
        import datetime

        return datetime.datetime.now()

    def foreground_title(self):
        return foreground_title()


def detection_env():
    return _ScreenEnvironment()


def _ocr_language(pytesseract):
    global _OCR_LANGUAGE
    if _OCR_LANGUAGE is None:
        try:
            installed = set(pytesseract.get_languages(config=""))
            wanted = [code for code in ("fra", "eng") if code in installed]
            _OCR_LANGUAGE = "+".join(wanted)
        except Exception:
            _OCR_LANGUAGE = ""
    return _OCR_LANGUAGE or None


def run_detection_step(kind, step, timeout, stop_event=None):
    """Waits for an image / text / colour / window to appear (or disappear)."""
    import detection

    appear = step.get("mode", "appear") != "disappear"
    position, detail = detection.wait_detect(kind, step, timeout, stop_event, appear=appear)
    names = {"image": "Image", "text": "Texte", "color": "Couleur", "window": "Fenêtre",
             "process": "Programme", "sound": "Son"}
    name = names[kind]
    if not appear:
        return f"{name} disparu(e) ({detail})"
    message = f"{name} détecté(e) ({detail})"
    if kind == "window":
        focus_window(str(step.get("action", "")).strip())
        message += ", fenêtre mise au premier plan"
    if step.get("click_on_found") and position:
        mouse_click(f"{position[0]},{position[1]}", "left")
        message += f", clic en {position[0]},{position[1]}"
    return message


def wait_screen_change(step, timeout, stop_event=None):
    import detection

    return detection.wait_screen_change(step, timeout, stop_event)


def wait_screen_stable(step, timeout, stop_event=None):
    import detection

    return detection.wait_screen_stable(step, timeout, stop_event)


def wait_file(path, appear=True, timeout=30.0, stop_event=None):
    target = os.path.expandvars(os.path.expanduser(str(path or "").strip().strip('"')))
    if not target:
        raise ValueError("indique le chemin du fichier ou dossier à attendre")
    deadline = time.monotonic() + timeout
    while True:
        if stop_event is not None and stop_event.is_set():
            raise InterruptedError("Macro arrêtée par l'utilisateur")
        exists = os.path.exists(target)
        if exists == appear:
            return f"Chemin {'trouvé' if appear else 'disparu'} : {target}"
        if time.monotonic() >= deadline:
            raise TimeoutError(
                f"Chemin {'non trouvé' if appear else 'toujours présent'} après {timeout:g} s : {target}"
            )
        if stop_event is not None:
            if stop_event.wait(0.1):
                raise InterruptedError("Macro arrêtée par l'utilisateur")
        else:
            time.sleep(0.1)


def move_mouse_to_window(text, duration=0.0, stop_event=None):
    """Places the mouse at coordinates relative to a window."""
    raw = str(text or "").strip()
    if "|" not in raw:
        raise ValueError("format attendu : titre de fenêtre|x,y")
    fragment, point = (part.strip() for part in raw.rsplit("|", 1))
    match = _find_window(fragment)
    if not match:
        raise RuntimeError(f"Aucune fenêtre ouverte ne contient « {fragment} » dans son titre")
    window, title = match
    rectangle = (ctypes.c_long * 4)()
    if not _user32().GetWindowRect(window, ctypes.byref(rectangle)):
        raise RuntimeError(f"Impossible de lire la position de la fenêtre « {title} »")
    left, top, right, bottom = rectangle
    parts = [part for part in re.split(r"[,;\s]+", point) if part]
    if len(parts) != 2:
        raise ValueError("format attendu : titre de fenêtre|x,y")

    def resolve(part, size):
        part = part.strip()
        if part.endswith("%"):
            percent = float(part[:-1].replace(",", "."))
            if not 0 <= percent <= 100:
                raise ValueError("un pourcentage doit être compris entre 0 et 100")
            return round(size * percent / 100)
        return int(float(part))

    x = left + resolve(parts[0], right - left)
    y = top + resolve(parts[1], bottom - top)
    move_mouse_to(x, y, duration, stop_event)
    return f"Souris placée dans « {title} » en {x},{y}"


def run_powershell(script):
    return subprocess.Popen(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            script
        ],
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
    )


def run_powershell_sync(script, elevated=False):
    if elevated and not ctypes.windll.shell32.IsUserAnAdmin():
        output_file = tempfile.NamedTemporaryFile(delete=False)
        error_file = tempfile.NamedTemporaryFile(delete=False)
        output_file.close()
        error_file.close()
        encoded_script = base64.b64encode(
            (
                "$ErrorActionPreference = 'Stop'; "
                "try { " + script + " } "
                "catch { [Console]::Error.WriteLine($_.Exception.ToString()); exit 1 }"
            ).encode("utf-16-le")
        ).decode("ascii")

        def powershell_quote(path):
            return "'" + path.replace("'", "''") + "'"

        elevation_script = (
            "$process = Start-Process powershell.exe -Verb RunAs -Wait -PassThru "
            f"-WindowStyle Hidden -ArgumentList '-NoProfile -WindowStyle Hidden "
            f"-EncodedCommand {encoded_script}' "
            f"-RedirectStandardOutput {powershell_quote(output_file.name)} "
            f"-RedirectStandardError {powershell_quote(error_file.name)}; "
            "exit $process.ExitCode"
        )
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", elevation_script],
            capture_output=True,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        child_stdout = ""
        child_stderr = ""
        try:
            with open(output_file.name, "r", encoding="utf-8", errors="replace") as file:
                child_stdout = file.read()
            with open(error_file.name, "r", encoding="utf-8", errors="replace") as file:
                child_stderr = file.read()
        finally:
            os.unlink(output_file.name)
            os.unlink(error_file.name)
        result.stdout = child_stdout
        result.stderr = child_stderr
    else:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )

    if result.returncode != 0:
        error = (result.stderr or "").strip() or (result.stdout or "").strip()
        if not error and elevated:
            error = (
                "Windows a refusé l'élévation administrateur. "
                "Accepte la demande UAC ou lance StreamDeck Emkytods en tant qu'administrateur."
            )
        if not error:
            error = "Opération refusée par Windows."
        raise RuntimeError(error)

    return (result.stdout or "").strip()


def get_pnp_devices(device_class, name_pattern):
    script = (
        f"@(Get-PnpDevice -Class '{device_class}' | "
        f"Where-Object {{ $_.FriendlyName -match '{name_pattern}' }}) | "
        "ForEach-Object { '{0}|{1}' -f $_.InstanceId, $_.Status }"
    )
    output = run_powershell_sync(script)
    return [line.split("|", 1) for line in (output or "").splitlines() if "|" in line]


def toggle_bluetooth(mode="toggle"):
    from winsdk.windows.devices.radios import Radio, RadioAccessStatus, RadioKind, RadioState

    async def set_radio_state(bluetooth, state):
        status = await bluetooth.set_state_async(state)
        if status != RadioAccessStatus.ALLOWED:
            raise RuntimeError(
                "Windows a refusé le changement d'état du Bluetooth "
                "(vérifie Paramètres > Confidentialité > Radios)."
            )

    async def change_bluetooth():
        radios = await Radio.get_radios_async()
        bluetooth = next(
            (radio for radio in radios if radio.kind == RadioKind.BLUETOOTH),
            None
        )
        if bluetooth is None:
            raise RuntimeError("Adaptateur Bluetooth introuvable.")

        enabled = bluetooth.state == RadioState.ON
        if mode == "enable":
            if enabled:
                return "Bluetooth déjà activé"
            await set_radio_state(bluetooth, RadioState.ON)
            return "Bluetooth activé"
        if mode == "disable":
            if not enabled:
                return "Bluetooth déjà désactivé"
            await set_radio_state(bluetooth, RadioState.OFF)
            return "Bluetooth désactivé"

        await set_radio_state(bluetooth, RadioState.OFF if enabled else RadioState.ON)
        return "Bluetooth désactivé" if enabled else "Bluetooth activé"

    return asyncio.run(change_bluetooth())


def move_foreground_window_to_next_screen():
    user32 = _user32()
    window = _target_window()

    if not window:
        return "Aucune fenêtre active"

    # Stable left -> right order (EnumDisplayMonitors guarantees none)
    monitors = sorted(get_monitor_rectangles(), key=lambda monitor: (monitor[0], monitor[1]))
    if len(monitors) < 2:
        return "Un seul écran détecté"

    was_maximized = bool(user32.IsZoomed(window))
    if was_maximized:
        user32.ShowWindow(window, 9)  # SW_RESTORE, before measuring the window

    rectangle = (ctypes.c_long * 4)()
    user32.GetWindowRect(window, ctypes.byref(rectangle))
    center_x = (rectangle[0] + rectangle[2]) // 2
    center_y = (rectangle[1] + rectangle[3]) // 2

    current_index = 0
    for index, monitor in enumerate(monitors):
        if monitor[0] <= center_x < monitor[2] and monitor[1] <= center_y < monitor[3]:
            current_index = index
            break

    target = monitors[(current_index + 1) % len(monitors)]
    target_width = target[2] - target[0]
    target_height = target[3] - target[1]
    width = min(rectangle[2] - rectangle[0], target_width)
    height = min(rectangle[3] - rectangle[1], target_height)
    x = target[0] + (target_width - width) // 2
    y = target[1] + (target_height - height) // 2

    user32.SetWindowPos(window, None, x, y, width, height, 0x0040)
    if was_maximized:
        user32.ShowWindow(window, 3)  # SW_MAXIMIZE on the new screen
    return "Fenêtre déplacée vers l’écran suivant"


@_with_com
def toggle_microphones(mode="toggle"):
    from pycaw.pycaw import AudioUtilities

    microphone_volumes = []
    for device in AudioUtilities.GetAllDevices():
        is_capture_device = device.id.startswith("{0.0.1")
        state = str(device.state)
        is_present = all(value not in state for value in ("NotPresent", "Unplugged", "Disabled"))
        if is_capture_device and is_present:
            try:
                microphone_volumes.append((device.id, device.EndpointVolume))
            except Exception:
                continue

    if not microphone_volumes:
        raise RuntimeError(
            "Aucun microphone présent n'a été détecté par Windows. "
            "Vérifie que le micro USB est branché et reconnu."
        )

    try:
        muted_states = [
            volume.GetMute()
            for _device_id, volume in microphone_volumes
        ]
        if mode == "enable":
            if all(not muted for muted in muted_states):
                return "Microphones déjà activés"
            mute = False
        elif mode == "disable":
            if all(muted for muted in muted_states):
                return "Microphones déjà désactivés"
            mute = True
        else:
            mute = any(not muted for muted in muted_states)

        for _device_id, volume in microphone_volumes:
            volume.SetMute(1 if mute else 0, None)
        return "Microphones désactivés" if mute else "Microphones activés"
    except Exception as error:
        try:
            if mode == "enable" and MICROPHONE_LEVELS:
                for device_id, volume in microphone_volumes:
                    volume.SetMasterVolumeLevelScalar(
                        MICROPHONE_LEVELS.pop(device_id, 1.0),
                        None
                    )
                return "Microphones activés"

            if mode == "disable" or not MICROPHONE_LEVELS:
                for device_id, volume in microphone_volumes:
                    MICROPHONE_LEVELS[device_id] = volume.GetMasterVolumeLevelScalar()
                    volume.SetMasterVolumeLevelScalar(0.0, None)
                return "Microphones désactivés"

            for device_id, volume in microphone_volumes:
                volume.SetMasterVolumeLevelScalar(
                    MICROPHONE_LEVELS.pop(device_id, 1.0), None
                )
            return "Microphones activés"
        except Exception as fallback_error:
            raise RuntimeError(
                "Windows ne permet pas de contrôler le microphone présent : "
                + str(fallback_error)
            ) from error


def _get_system_volume():
    from pycaw.pycaw import AudioUtilities
    try:
        speakers = AudioUtilities.GetSpeakers()
        volume = getattr(speakers, "EndpointVolume", None)
        if volume is None:  # old pycaw versions
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import IAudioEndpointVolume
            interface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = ctypes.cast(interface, ctypes.POINTER(IAudioEndpointVolume))
        return volume
    except Exception as error:
        raise RuntimeError(
            "Windows ne permet pas de contrôler le volume système : "
            + str(error)
        ) from error


@_with_com
def change_system_volume(direction, amount=5):
    volume = _get_system_volume()
    if direction == "set":
        new_level = max(0.0, min(1.0, amount / 100))
        volume.SetMasterVolumeLevelScalar(new_level, None)
        return f"Volume système réglé à {round(new_level * 100)} %"
    current_level = volume.GetMasterVolumeLevelScalar()
    step = amount / 100 if direction == "up" else -amount / 100
    new_level = max(0.0, min(1.0, current_level + step))
    volume.SetMasterVolumeLevelScalar(new_level, None)
    return f"Volume système à {round(new_level * 100)} %"


@_with_com
def toggle_system_mute(mode="toggle"):
    volume = _get_system_volume()
    muted = bool(volume.GetMute())
    if mode == "enable":
        if not muted:
            return "Son système déjà activé"
        new_state = False
    elif mode == "disable":
        if muted:
            return "Son système déjà coupé"
        new_state = True
    else:
        new_state = not muted

    volume.SetMute(1 if new_state else 0, None)
    return "Son système coupé" if new_state else "Son système activé"


def lock_windows():
    if not ctypes.windll.user32.LockWorkStation():
        raise RuntimeError("Windows n'a pas pu verrouiller la session.")
    return "Session Windows verrouillée"


def open_folder(path):
    folder_path = os.path.expandvars(os.path.expanduser(path.strip()))
    if not os.path.isdir(folder_path):
        raise FileNotFoundError(f"Dossier introuvable : {folder_path}")
    os.startfile(folder_path)
    return "Dossier ouvert"


def _open_clipboard(retries=10):
    user32 = ctypes.windll.user32
    user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    user32.OpenClipboard.restype = wintypes.BOOL
    for _ in range(retries):
        if user32.OpenClipboard(None):
            return user32
        time.sleep(0.05)
    raise RuntimeError("Le presse-papiers Windows est déjà utilisé.")


def set_clipboard_text(text):
    kernel32 = ctypes.windll.kernel32
    kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    user32 = _open_clipboard()
    user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    try:
        user32.EmptyClipboard()
        encoded_text = (text + "\0").encode("utf-16-le")
        memory_handle = kernel32.GlobalAlloc(0x0042, len(encoded_text))
        if not memory_handle:
            raise MemoryError("Allocation mémoire impossible pour le presse-papiers.")
        memory_pointer = kernel32.GlobalLock(memory_handle)
        if not memory_pointer:
            kernel32.GlobalFree(memory_handle)
            raise MemoryError("Verrouillage mémoire impossible pour le presse-papiers.")
        ctypes.memmove(memory_pointer, encoded_text, len(encoded_text))
        kernel32.GlobalUnlock(memory_handle)
        if not user32.SetClipboardData(13, memory_handle):
            kernel32.GlobalFree(memory_handle)
            raise RuntimeError("Windows n'a pas accepté le contenu du presse-papiers.")
    finally:
        user32.CloseClipboard()
    return "Texte copié dans le presse-papiers"


def clear_clipboard():
    user32 = _open_clipboard()
    try:
        user32.EmptyClipboard()
    finally:
        user32.CloseClipboard()
    return "Presse-papiers vidé"


def get_monitor_rectangles():
    monitors = []
    monitor_enum = ctypes.WINFUNCTYPE(
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_long * 4),
        ctypes.c_void_p
    )

    def collect_monitor(_monitor, _device_context, rectangle, _data):
        monitors.append(tuple(rectangle.contents))
        return 1

    ctypes.windll.user32.EnumDisplayMonitors(
        None, None, monitor_enum(collect_monitor), None
    )
    return monitors


def get_screen_options():
    return ["Tous les écrans"] + [
        f"Écran {index}"
        for index in range(1, len(get_monitor_rectangles()) + 1)
    ]


def _capture_output_path(path, prefix, extensions):
    """Output file: a folder is enough (automatic name), {date} = date and time."""
    output_path = os.path.expandvars(os.path.expanduser(str(path).strip()))
    output_path = output_path.replace("{date}", time.strftime("%Y%m%d_%H%M%S"))
    if os.path.isdir(output_path):
        output_path = os.path.join(
            output_path, prefix + time.strftime("%Y%m%d_%H%M%S") + extensions[0]
        )
    if not output_path.lower().endswith(extensions):
        output_path += extensions[0]
    parent_directory = os.path.dirname(output_path)
    if parent_directory and not os.path.isdir(parent_directory):
        raise FileNotFoundError(f"Dossier de capture introuvable : {parent_directory}")
    return output_path


def _capture_bbox(capture_mode="full", screen_target="all", region=""):
    """Area to capture (left, top, right, bottom) or None for every screen."""
    if screen_target == "all":
        monitor = None
    else:
        try:
            monitor = get_monitor_rectangles()[int(screen_target)]
        except (ValueError, IndexError):
            raise ValueError("L'écran sélectionné n'existe plus.") from None

    if capture_mode == "region":
        try:
            coordinates = [int(value.strip()) for value in region.split(",")]
            if len(coordinates) != 4 or coordinates[2] <= 0 or coordinates[3] <= 0:
                raise ValueError
        except ValueError:
            raise ValueError(
                "La zone doit respecter le format x,y,largeur,hauteur."
            ) from None
        if monitor:
            coordinates[0] += monitor[0]
            coordinates[1] += monitor[1]
        left, top, width, height = coordinates
        return (left, top, left + width, top + height)
    if monitor:
        return tuple(monitor[:4])
    return None


def save_screenshot(path, capture_mode="full", screen_target="all", region=""):
    from PIL import ImageGrab

    screenshot_path = _capture_output_path(path, "capture_", (".png", ".jpg", ".jpeg"))
    bbox = _capture_bbox(capture_mode, screen_target, region)
    image = ImageGrab.grab(bbox=bbox, all_screens=True)
    image.save(screenshot_path)
    return f"Capture enregistrée : {screenshot_path}"


VIDEO_FPS = 15
MAX_VIDEO_DURATION = 4 * 3600


class _VideoWriter:
    """MP4 encoder (OpenCV) that receives PIL images."""

    def __init__(self, path, fps, size):
        import cv2

        self._cv2 = cv2
        self._writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, size)
        if not self._writer.isOpened():
            raise RuntimeError(f"Impossible de créer la vidéo : {path}")
        self._size = size

    def write(self, image):
        import numpy

        width, height = self._size
        frame = numpy.asarray(image.convert("RGB"))[:height, :width]
        self._writer.write(self._cv2.cvtColor(frame, self._cv2.COLOR_RGB2BGR))

    def release(self):
        self._writer.release()


def record_frames(grab, writer_factory, fps, duration=None, stop_event=None, clock=time.monotonic):
    """Records frames at a fixed rate until the duration or a stop; returns the frame count.

    If a capture is late, the previous frame is repeated: the video keeps the right duration."""
    image = grab()
    width, height = image.size
    writer = writer_factory(fps, (width - width % 2, height - height % 2))  # MP4: even dimensions
    start = clock()
    written = 0
    try:
        while True:
            elapsed = clock() - start
            if duration is not None and elapsed >= duration:
                due = max(1, round(duration * fps))
            else:
                due = int(elapsed * fps) + 1
            while written < due:
                writer.write(image)
                written += 1
            if duration is not None and elapsed >= duration:
                break
            pause = max(0.0, written / fps - (clock() - start))
            if stop_event is not None:
                if stop_event.wait(pause):
                    break
            elif pause:
                time.sleep(pause)
            image = grab()
    finally:
        writer.release()
    return written


def record_screen(path, capture_mode="full", screen_target="all", region="", duration=None, stop_event=None):
    """MP4 video of the screen (no sound), until the chosen duration or a second press."""
    from PIL import ImageGrab

    video_path = _capture_output_path(path, "video_", (".mp4",))
    bbox = _capture_bbox(capture_mode, screen_target, region)
    frames = record_frames(
        lambda: ImageGrab.grab(bbox=bbox, all_screens=True),
        lambda fps, size: _VideoWriter(video_path, fps, size),
        VIDEO_FPS, duration, stop_event
    )
    return f"Vidéo enregistrée ({format_elapsed(frames / VIDEO_FPS)}) : {video_path}"


def parse_video_duration(text):
    """Recording duration in seconds, or None (until a second press) if empty or 0."""
    raw = str(text or "").strip()
    if not raw:
        return None
    seconds = parse_duration(raw, "s", "La durée")
    if seconds > MAX_VIDEO_DURATION:
        raise ValueError("La durée d'enregistrement ne peut pas dépasser 4 h")
    return seconds or None


def format_elapsed(seconds):
    """ "45 s", "3 min 05 s", "2 j 4 h 12 min"."""
    seconds = int(round(seconds))
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes, secs = divmod(rest, 60)
    if days:
        return f"{days} j {hours} h {minutes:02d} min"
    if hours:
        return f"{hours} h {minutes:02d} min"
    if minutes:
        return f"{minutes} min {secs:02d} s"
    return f"{secs} s"


def format_size(size):
    """Readable size: "512 o", "3,4 Mo", "1,2 Go"."""
    for unit in ("o", "Ko", "Mo", "Go"):
        if size < 1024 or unit == "Go":
            break
        size /= 1024
    if unit == "o":
        return f"{int(size)} o"
    return f"{size:.1f} {unit}".replace(".", ",")


def _is_link(entry):
    """Symbolic link or junction: remove the link, never what it points to."""
    if entry.is_symlink():
        return True
    attributes = getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0)
    return bool(attributes & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT


def clean_folder(folder):
    """Empties a folder without deleting it; locked items are skipped.
    Returns (files deleted, bytes freed, items skipped)."""
    removed = freed = skipped = 0
    try:
        entries = list(os.scandir(folder))
    except OSError:
        return 0, 0, 1
    for entry in entries:
        try:
            if _is_link(entry):
                try:
                    os.unlink(entry.path)
                except OSError:
                    os.rmdir(entry.path)
            elif entry.is_dir(follow_symlinks=False):
                files, size, locked = clean_folder(entry.path)
                removed, freed, skipped = removed + files, freed + size, skipped + locked
                if not locked:
                    os.rmdir(entry.path)
            else:
                size = entry.stat(follow_symlinks=False).st_size
                os.remove(entry.path)
                removed, freed = removed + 1, freed + size
        except OSError:
            skipped += 1
    return removed, freed, skipped


def temp_folders(mode="user"):
    """Temporary folders to empty: the user's one, and the Windows one for "all"."""
    folders = [tempfile.gettempdir()]
    if mode == "all":
        folders.append(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "Temp"))
    # safeguard: a badly set TEMP variable must never empty another folder
    return [
        folder for folder in dict.fromkeys(os.path.normpath(path) for path in folders)
        if os.path.basename(folder).lower().endswith(("temp", "tmp"))  # not "Templates"
    ]


def clean_temp(mode="user"):
    folders = temp_folders(mode)
    if not folders:
        raise RuntimeError("Dossier temporaire introuvable ou inhabituel : rien n'a été supprimé")
    removed = freed = skipped = 0
    for folder in folders:
        files, size, locked = clean_folder(folder)
        removed, freed, skipped = removed + files, freed + size, skipped + locked
    message = f"Fichiers temporaires vidés : {removed} fichier(s), {format_size(freed)} libérés"
    if skipped:
        message += f" ({skipped} élément(s) en cours d'utilisation ignorés)"
    return message


def _defender_cli():
    candidates = [os.path.join(
        os.environ.get("ProgramFiles", r"C:\Program Files"), "Windows Defender", "MpCmdRun.exe"
    )]
    platform_dir = os.path.join(
        os.environ.get("ProgramData", r"C:\ProgramData"), "Microsoft", "Windows Defender", "Platform"
    )
    if os.path.isdir(platform_dir):
        candidates = [
            os.path.join(platform_dir, version, "MpCmdRun.exe")
            for version in sorted(os.listdir(platform_dir), reverse=True)
        ] + candidates
    for path in candidates:
        if os.path.isfile(path):
            return path
    raise FileNotFoundError(
        "Windows Defender introuvable (un autre antivirus le remplace peut-être)"
    )


DEFENDER_COMMANDS = {
    "quick": (["-Scan", "-ScanType", "1"], "Analyse rapide"),
    "full": (["-Scan", "-ScanType", "2"], "Analyse complète"),
    "update": (["-SignatureUpdate"], "Mise à jour des définitions"),
}


def defender_result_message(mode, return_code):
    """Summary shown in the final notification, from the MpCmdRun exit code."""
    label = DEFENDER_COMMANDS[mode][1]
    if return_code == 0:
        return f"{label} terminée" + (" : aucune menace détectée" if mode != "update" else "")
    if return_code == 2 and mode != "update":
        return f"{label} : menace(s) détectée(s) ! Ouvre Sécurité Windows pour les traiter."
    return f"{label} : échec (code {return_code}). Vérifie dans Sécurité Windows."


def windows_defender(mode="quick"):
    """Scan or update in the background; a notification gives the result at the end."""
    import threading

    if mode == "open":
        os.startfile("windowsdefender:")
        return "Sécurité Windows ouverte"
    arguments, label = DEFENDER_COMMANDS[mode]
    process = subprocess.Popen(
        [_defender_cli(), *arguments],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
    )
    threading.Thread(
        target=lambda: notify(defender_result_message(mode, process.wait()), "Windows Defender"),
        daemon=True
    ).start()
    return f"{label} Windows Defender lancée (notification à la fin)"


def _registry_value(path, name):
    import winreg

    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
        return winreg.QueryValueEx(key, name)[0]


def _memory_status():
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD),
            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    status = MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    used = status.ullTotalPhys - status.ullAvailPhys
    return f"{format_size(used)} utilisés sur {format_size(status.ullTotalPhys)} ({status.dwMemoryLoad} %)"


def _graphics_cards():
    class DISPLAY_DEVICEW(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD), ("DeviceName", wintypes.WCHAR * 32),
            ("DeviceString", wintypes.WCHAR * 128), ("StateFlags", wintypes.DWORD),
            ("DeviceID", wintypes.WCHAR * 128), ("DeviceKey", wintypes.WCHAR * 128),
        ]

    names = []
    index = 0
    device = DISPLAY_DEVICEW()
    device.cb = ctypes.sizeof(DISPLAY_DEVICEW)
    while ctypes.windll.user32.EnumDisplayDevicesW(None, index, ctypes.byref(device), 0):
        if device.DeviceString and device.DeviceString not in names:
            names.append(device.DeviceString)
        index += 1
    return ", ".join(names)


def _fixed_drives():
    drives = []
    bitmask = ctypes.windll.kernel32.GetLogicalDrives()
    for number in range(26):
        root = f"{chr(65 + number)}:\\"
        if bitmask & (1 << number) and ctypes.windll.kernel32.GetDriveTypeW(root) == 3:  # DRIVE_FIXED
            usage = shutil.disk_usage(root)
            drives.append(f"{root[:2]} {format_size(usage.free)} libres sur {format_size(usage.total)}")
    return " · ".join(drives)


def _local_ip():
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.connect(("8.8.8.8", 80))  # no packet sent: it only picks the interface
        return probe.getsockname()[0]


def _battery():
    class SYSTEM_POWER_STATUS(ctypes.Structure):
        _fields_ = [
            ("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
            ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
            ("BatteryLifeTime", wintypes.DWORD), ("BatteryFullLifeTime", wintypes.DWORD),
        ]

    status = SYSTEM_POWER_STATUS()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
        return ""
    if status.BatteryFlag & 128 or status.BatteryLifePercent == 255:  # no battery
        return ""
    source = "sur secteur" if status.ACLineStatus == 1 else "sur batterie"
    return f"{status.BatteryLifePercent} % ({source})"


def _windows_version():
    import platform

    build = sys.getwindowsversion().build
    name = "11" if build >= 22000 else platform.release()
    try:
        edition = _registry_value(r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", "DisplayVersion")
        return f"Windows {name} {edition} (build {build})"
    except OSError:
        return f"Windows {name} (build {build})"


def _processor():
    import platform

    try:
        name = _registry_value(
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString"
        ).strip()
    except OSError:
        name = platform.processor()
    return f"{name} ({os.cpu_count()} threads)"


def collect_system_info():
    """[(label, value)]; unavailable information is simply omitted."""
    import getpass
    import platform

    readers = [
        ("Ordinateur", platform.node),
        ("Utilisateur", getpass.getuser),
        ("Système", _windows_version),
        ("Processeur", _processor),
        ("Carte graphique", _graphics_cards),
        ("Mémoire", _memory_status),
        ("Disques", _fixed_drives),
        ("Allumé depuis", lambda: format_elapsed(ctypes.windll.kernel32.GetTickCount64() / 1000)),
        ("Adresse IP locale", _local_ip),
        ("Batterie", _battery),
    ]
    info = []
    for label, reader in readers:
        try:
            value = reader()
        except Exception:
            continue
        if value:
            info.append((label, str(value)))
    return info


def format_system_info(info):
    return "\n".join(f"{label} : {value}" for label, value in info)


def system_info(mode="show"):
    if mode == "open":
        os.startfile("msinfo32.exe")
        return "Informations système ouvertes"
    text = format_system_info(collect_system_info())
    if mode == "copy":
        set_clipboard_text(text)
        return "Informations de l'ordinateur copiées"
    _message_box(text, "Informations de l'ordinateur", 0x40)
    return "Informations de l'ordinateur affichées"


def network_action(mode="flush_dns"):
    if mode == "settings":
        os.startfile("ms-settings:network")
        return "Paramètres réseau ouverts"
    commands = {
        "flush_dns": ([["ipconfig", "/flushdns"]], "Cache DNS vidé"),
        "renew_ip": ([["ipconfig", "/renew"]], "Adresse IP renouvelée"),
    }
    steps, message = commands[mode]
    for command in steps:
        result = subprocess.run(
            command, capture_output=True, text=True, errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        if result.returncode:
            details = (result.stdout or result.stderr).strip().splitlines()
            raise RuntimeError(details[-1] if details else f"{command[0]} a échoué")
    return message


WINDOWS_TOOLS = {
    "task_manager": ("taskmgr.exe", "Gestionnaire des tâches ouvert"),
    "settings": ("ms-settings:", "Paramètres Windows ouverts"),
    "control_panel": ("control.exe", "Panneau de configuration ouvert"),
    "device_manager": ("devmgmt.msc", "Gestionnaire de périphériques ouvert"),
    "disk_cleanup": ("cleanmgr.exe", "Nettoyage de disque ouvert"),
    "services": ("services.msc", "Services ouverts"),
    "event_viewer": ("eventvwr.msc", "Observateur d'événements ouvert"),
    "resource_monitor": ("resmon.exe", "Moniteur de ressources ouvert"),
    "sound": ("mmsys.cpl", "Réglages du son ouverts"),
    "apps": ("ms-settings:appsfeatures", "Applications installées ouvertes"),
}


def open_windows_tool(mode="task_manager"):
    if mode == "update":
        return check_windows_updates()
    target, message = WINDOWS_TOOLS.get(mode, WINDOWS_TOOLS["task_manager"])
    os.startfile(target)
    return message


def open_task_manager():
    subprocess.Popen(["taskmgr.exe"])
    return "Gestionnaire des tâches ouvert"


def open_windows_settings():
    os.startfile("ms-settings:")
    return "Paramètres Windows ouverts"


def send_media_key(key):
    keyboard.press_and_release(key)
    messages = {
        "play/pause media": "Lecture/pause envoyée",
        "next track": "Piste suivante demandée",
        "previous track": "Piste précédente demandée"
    }
    return messages.get(key, "Touche multimédia envoyée")


def control_active_window(mode="minimize"):
    user32 = _user32()
    window = _target_window()
    if not window:
        return "Aucune fenêtre active"
    if mode == "close":
        user32.PostMessageW(window, 0x0010, 0, 0)  # WM_CLOSE
        return "Fenêtre active fermée"
    if mode == "maximize":
        user32.ShowWindow(window, 3)
        return "Fenêtre active agrandie"
    if mode == "topmost":
        is_topmost = bool(user32.GetWindowLongW(window, GWL_EXSTYLE) & 0x00000008)
        # HWND_TOPMOST = -1, HWND_NOTOPMOST = -2 ; NOMOVE | NOSIZE | NOACTIVATE
        user32.SetWindowPos(
            window, ctypes.c_void_p(-2 if is_topmost else -1), 0, 0, 0, 0, 0x0013
        )
        return "Fenêtre active détachée du premier plan" if is_topmost else "Fenêtre active épinglée au premier plan"
    if mode.startswith("tile_"):
        rectangle = (ctypes.c_long * 4)()
        user32.GetWindowRect(window, ctypes.byref(rectangle))
        center_x = (rectangle[0] + rectangle[2]) // 2
        center_y = (rectangle[1] + rectangle[3]) // 2
        target = None
        for monitor in get_monitor_rectangles():
            if monitor[0] <= center_x < monitor[2] and monitor[1] <= center_y < monitor[3]:
                target = monitor
                break
        if target is None:
            raise RuntimeError("Impossible de déterminer l'écran de la fenêtre active")
        left, top, right, bottom = target
        width, height = right - left, bottom - top
        tile = mode.removeprefix("tile_")
        positions = {
            "left": (left, top, width // 2, height),
            "right": (left + width // 2, top, width - width // 2, height),
            "top": (left, top, width, height // 2),
            "bottom": (left, top + height // 2, width, height - height // 2),
        }
        if tile not in positions:
            raise ValueError("position de mosaïque inconnue")
        x, y, tile_width, tile_height = positions[tile]
        user32.SetWindowPos(window, None, x, y, tile_width, tile_height, 0x0040)
        return f"Fenêtre active placée dans la moitié {tile}"
    commands = {"minimize": 6, "restore": 9}
    user32.ShowWindow(window, commands.get(mode, 6))
    return "Fenêtre active réduite" if mode == "minimize" else "Fenêtre active restaurée"


def open_windows_folder(folder_name):
    shell_locations = {"Documents": "shell:Personal", "Downloads": "shell:Downloads"}
    if folder_name in shell_locations:
        os.startfile(shell_locations[folder_name])
        return f"Dossier {folder_name} ouvert"
    folder_path = os.path.join(os.path.expanduser("~"), folder_name)
    if not os.path.isdir(folder_path):
        raise FileNotFoundError(f"Dossier Windows introuvable : {folder_path}")
    os.startfile(folder_path)
    return f"Dossier {folder_name} ouvert"


def open_recycle_bin():
    os.startfile("shell:RecycleBinFolder")
    return "Corbeille ouverte"


def check_windows_updates():
    os.startfile("ms-settings:windowsupdate")
    run_powershell("Start-Process -FilePath 'UsoClient.exe' -ArgumentList 'StartScan'")
    return "Recherche Windows Update lancée"


# ------------------------------------------------------------
# New actions
# ------------------------------------------------------------

def _message_box(text, title, flags):
    return ctypes.windll.user32.MessageBoxW(None, text, title, flags | 0x00040000)  # TOPMOST


def show_message(text, title="StreamDeck Emkytods"):
    _message_box(text, title, 0x40)  # information icon
    return "Message affiché"


def confirm_action(text, title="StreamDeck Emkytods"):
    """Yes / No in the foreground. Returns True if the user answers Yes."""
    return _message_box(text, title, 0x04 | 0x30) == 6  # MB_YESNO | warning icon


def kill_process(name):
    name = name.strip().strip('"')
    if not name:
        raise ValueError("Nom de processus vide")
    if not name.lower().endswith(".exe"):
        name += ".exe"
    result = subprocess.run(
        ["taskkill", "/IM", name, "/F"],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
    )
    if result.returncode != 0:
        output = (result.stderr or result.stdout or b"").decode("oem", errors="replace").strip()
        raise RuntimeError(output or f"Impossible de fermer {name}")
    return f"{name} fermé"


def parse_point(text):
    """'x,y' (or 'x;y', 'x y') -> (x, y) in virtual desktop pixels. ValueError otherwise."""
    parts = [part for part in re.split(r"[,;\s]+", str(text or "").strip()) if part]
    try:
        if len(parts) != 2:
            raise ValueError
        return int(float(parts[0])), int(float(parts[1]))
    except ValueError:
        raise ValueError("la position doit respecter le format x,y (ex : 1200,540)") from None


def get_cursor_position():
    point = wintypes.POINT()
    _user32().GetCursorPos(ctypes.byref(point))
    return point.x, point.y


def get_virtual_screen():
    """(x, y, width, height) of the virtual desktop: all screens together."""
    user32 = ctypes.windll.user32
    return (
        user32.GetSystemMetrics(76), user32.GetSystemMetrics(77),
        user32.GetSystemMetrics(78), user32.GetSystemMetrics(79)
    )


def move_mouse_to(x, y, duration=0.0, stop_event=None):
    """Places the cursor at an absolute position (optional glide of `duration` s)."""
    user32 = _user32()
    left, top, width, height = get_virtual_screen()
    if not (left <= x < left + width and top <= y < top + height):
        raise ValueError(
            f"la position {x},{y} est en dehors des écrans "
            f"(x de {left} à {left + width - 1}, y de {top} à {top + height - 1})"
        )
    if duration > 0:
        start_x, start_y = get_cursor_position()
        steps = max(2, int(duration / 0.01))
        for number in range(1, steps + 1):
            user32.SetCursorPos(
                round(start_x + (x - start_x) * number / steps),
                round(start_y + (y - start_y) * number / steps)
            )
            if stop_event is not None and stop_event.wait(duration / steps):
                raise InterruptedError("Macro arrêtée par l'utilisateur")
    else:
        user32.SetCursorPos(x, y)
    return f"Souris placée en {x},{y}"


def mouse_click(position="", mode="left"):
    user32 = ctypes.windll.user32
    position = (position or "").strip()
    if position:
        x, y = parse_point(position)
        user32.SetCursorPos(x, y)
        time.sleep(0.05)
    button_flags = {
        "left": (0x0002, 0x0004),
        "double": (0x0002, 0x0004),
        "right": (0x0008, 0x0010),
        "middle": (0x0020, 0x0040)
    }
    down, up = button_flags.get(mode, button_flags["left"])
    for _ in range(2 if mode == "double" else 1):
        user32.mouse_event(down, 0, 0, 0, 0)
        user32.mouse_event(up, 0, 0, 0, 0)
        time.sleep(0.05)
    return "Double-clic envoyé" if mode == "double" else "Clic envoyé"


def parse_drag(text):
    """'x1,y1 > x2,y2' -> (x1, y1, x2, y2). ValueError if the format is invalid."""
    parts = [part for part in re.split(r"\s*(?:->|→|>)\s*", str(text or "").strip()) if part]
    if len(parts) != 2:
        raise ValueError("le glisser-déposer doit respecter le format x1,y1 > x2,y2 (ex : 400,300 > 900,300)")
    (x1, y1), (x2, y2) = parse_point(parts[0]), parse_point(parts[1])
    return x1, y1, x2, y2


def mouse_drag(text, mode="left", duration=0.0, stop_event=None):
    """Drag and drop: presses the button at the start, glides to the end, releases."""
    x1, y1, x2, y2 = parse_drag(text)
    flags = {"left": (0x0002, 0x0004), "right": (0x0008, 0x0010), "middle": (0x0020, 0x0040)}
    down, up = flags.get(mode, flags["left"])
    user32 = ctypes.windll.user32
    move_mouse_to(x1, y1)
    time.sleep(0.08)
    user32.mouse_event(down, 0, 0, 0, 0)
    try:
        time.sleep(0.08)
        move_mouse_to(x2, y2, max(duration, 0.15), stop_event)  # a glide that is too abrupt is ignored
        time.sleep(0.08)
    finally:
        user32.mouse_event(up, 0, 0, 0, 0)  # the button is always released, even if the macro is stopped
    return f"Glisser-déposer de {x1},{y1} vers {x2},{y2}"


MAX_SCROLL_NOTCHES = 100


def parse_scroll(text):
    """Number of wheel notches (empty = 3). ValueError if invalid."""
    raw = str(text or "").strip().replace(",", ".")
    if not raw:
        return 3
    try:
        notches = int(float(raw))
    except ValueError:
        raise ValueError("le nombre de crans doit être un nombre entier (ex : 3)") from None
    if not 1 <= notches <= MAX_SCROLL_NOTCHES:
        raise ValueError(f"le nombre de crans doit être compris entre 1 et {MAX_SCROLL_NOTCHES}")
    return notches


def scroll_mouse(text, direction="down", stop_event=None):
    notches = parse_scroll(text)
    user32 = ctypes.windll.user32
    delta = ctypes.c_ulong((120 if direction == "up" else -120) & 0xFFFFFFFF)
    for _ in range(notches):
        user32.mouse_event(0x0800, 0, 0, delta, 0)
        if stop_event is not None and stop_event.wait(0.02):
            raise InterruptedError("Macro arrêtée par l'utilisateur")
    return f"Molette : {notches} cran(s) vers le {'haut' if direction == 'up' else 'bas'}"


_PROCESS_CACHE = {"time": 0.0, "names": []}


def process_names():
    """Names of the running programs (cached 2 s: the call is expensive)."""
    import csv
    import io

    if time.monotonic() - _PROCESS_CACHE["time"] < 2.0:
        return list(_PROCESS_CACHE["names"])
    result = subprocess.run(
        ["tasklist", "/FO", "CSV", "/NH"],
        capture_output=True, timeout=15, creationflags=0x08000000
    )
    try:
        output = result.stdout.decode("mbcs", errors="replace")
    except LookupError:
        output = result.stdout.decode("utf-8", errors="replace")
    names = [row[0] for row in csv.reader(io.StringIO(output)) if row]
    _PROCESS_CACHE.update(time=time.monotonic(), names=names)
    return list(names)


@_with_com
def sound_peak():
    """Sound level (0 to 1) currently played by the default output device."""
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioMeterInformation

    try:
        speakers = AudioUtilities.GetSpeakers()
        device = getattr(speakers, "_dev", speakers)  # recent pycaw: wrapper around the device
        interface = device.Activate(IAudioMeterInformation._iid_, CLSCTX_ALL, None)
        meter = ctypes.cast(interface, ctypes.POINTER(IAudioMeterInformation))
        peak = 0.0
        for _ in range(3):  # a brief peak must not go unnoticed
            peak = max(peak, float(meter.GetPeakValue()))
            time.sleep(0.03)
        return peak
    except Exception as error:
        raise RuntimeError(f"Impossible de mesurer le son joué : {error}") from error


def foreground_title():
    user32 = _user32()
    user32.GetWindowTextW.argtypes = [ctypes.c_void_p, wintypes.LPWSTR, ctypes.c_int]
    window = user32.GetForegroundWindow()
    length = user32.GetWindowTextLengthW(window) if window else 0
    if not length:
        return ""
    buffer = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(window, buffer, length + 1)
    return buffer.value


def _ps_quote(text):
    return "'" + str(text).replace("'", "''") + "'"


def notify(message, title="StreamDeck Emkytods"):
    """Windows notification (notification area balloon)."""
    message = str(message).strip()
    if not message:
        raise ValueError("Le message de la notification est vide")
    run_powershell(
        "Add-Type -AssemblyName System.Windows.Forms; Add-Type -AssemblyName System.Drawing; "
        "$n = New-Object System.Windows.Forms.NotifyIcon; "
        "$n.Icon = [System.Drawing.SystemIcons]::Information; "
        f"$n.BalloonTipTitle = {_ps_quote(title or 'StreamDeck Emkytods')}; "
        f"$n.BalloonTipText = {_ps_quote(message)}; "
        "$n.Visible = $true; $n.ShowBalloonTip(5000); Start-Sleep -Seconds 6; $n.Dispose()"
    )
    return "Notification envoyée"


def speak(text, wait=False, stop_event=None):
    """Reads a text aloud (Windows speech synthesis)."""
    text = str(text).strip()
    if not text:
        raise ValueError("Le texte à lire est vide")
    run_command(
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.Speak({_ps_quote(text)})",
        wait=wait, timeout=120, stop_event=stop_event
    )
    return "Texte lu à voix haute"


def close_window(fragment):
    """Asks to close (like the X button) the first window whose title matches."""
    fragment = str(fragment).strip()
    if not fragment:
        raise ValueError("Le titre de la fenêtre est vide")
    match = _find_window(fragment)
    if not match:
        raise RuntimeError(f"Aucune fenêtre ouverte ne contient « {fragment} » dans son titre")
    window, title = match
    _user32().PostMessageW(window, 0x0010, 0, 0)  # WM_CLOSE
    return f"Fermeture demandée : {title}"


def show_desktop():
    keyboard.press_and_release("windows+d")
    return "Bureau affiché"


CLIPBOARD_TRANSFORMS = {
    "upper": str.upper,
    "lower": str.lower,
    "title": str.title,
    "trim": lambda text: text.strip(),
    "one_line": lambda text: " ".join(text.split()),
    "plain": lambda text: text,  # copied back as is: removes the formatting
}


def clipboard_transform(mode):
    function = CLIPBOARD_TRANSFORMS.get(mode)
    if function is None:
        raise ValueError(f"Transformation inconnue : {mode}")
    text = get_clipboard_text()
    if not text:
        raise RuntimeError("Le presse-papiers ne contient pas de texte")
    set_clipboard_text(function(text))
    return "Presse-papiers transformé"


def file_operation(mode, source, destination):
    """Copies or moves a file / folder. Never overwrites an existing item."""
    source = os.path.expandvars(os.path.expanduser(str(source).strip().strip('"')))
    destination = os.path.expandvars(os.path.expanduser(str(destination).strip().strip('"')))
    if not source or not destination:
        raise ValueError("La source et la destination sont obligatoires")
    if not os.path.exists(source):
        raise FileNotFoundError(f"Source introuvable : {source}")
    if os.path.isdir(destination) or destination.endswith(("\\", "/")):
        destination = os.path.join(destination, os.path.basename(source.rstrip("\\/")))
    if os.path.exists(destination):
        raise FileExistsError(f"La destination existe déjà : {destination}")
    parent = os.path.dirname(destination)
    if parent:
        os.makedirs(parent, exist_ok=True)
    if mode == "move":
        shutil.move(source, destination)
        return f"Déplacé vers {destination}"
    if os.path.isdir(source):
        shutil.copytree(source, destination)
    else:
        shutil.copy2(source, destination)
    return f"Copié vers {destination}"


def parse_random_range(text, default_unit="s", maximum=3600, label="la durée"):
    """ "2-5", "500 ms - 2 s", "3" -> (min, max) in seconds. ValueError otherwise."""
    from macro_flow import parse_duration

    raw = str(text or "").strip()
    if not raw:
        raise ValueError("indique une durée (ex : 2-5 pour 2 à 5 secondes)")
    parts = re.split(r"(?<=\S)\s*-\s*(?=[\d.,])", raw, maxsplit=1)
    low = parse_duration(parts[0], default_unit, "La durée minimale")
    high = parse_duration(parts[1], default_unit, "La durée maximale") if len(parts) == 2 else low
    if low < 0 or high < low or high > maximum:
        raise ValueError(f"{label[0].lower()}{label[1:]} doit aller de 0 à {maximum:g} s, avec minimum ≤ maximum")
    return low, high


def wait_random(text, stop_event=None, chooser=None):
    import random

    low, high = parse_random_range(text)
    seconds = (chooser or random.uniform)(low, high)
    if stop_event is not None:
        if stop_event.wait(seconds):
            raise InterruptedError("Macro arrêtée par l'utilisateur")
    else:
        time.sleep(seconds)
    return f"Attente de {seconds:.1f} s"


def seconds_until(text, now=None):
    """Seconds before the next occurrence of the time "HH:MM" (today or tomorrow)."""
    import datetime
    import detection

    minutes = detection.parse_clock(text)
    now = now or datetime.datetime.now()
    target = now.replace(hour=minutes // 60, minute=minutes % 60, second=0, microsecond=0)
    if target < now:
        target += datetime.timedelta(days=1)
    return (target - now).total_seconds()


def wait_until(text, stop_event=None):
    remaining = seconds_until(text)
    deadline = time.monotonic() + remaining
    while True:
        left = deadline - time.monotonic()
        if left <= 0:
            return f"Il est {text.strip()}"
        if stop_event is not None:
            if stop_event.wait(min(left, 1.0)):
                raise InterruptedError("Macro arrêtée par l'utilisateur")
        else:
            time.sleep(min(left, 1.0))


def icon_cache_path(program_path, folder):
    """Path of the cached icon PNG for a file (changes if the file changes)."""
    import hashlib

    try:
        stamp = os.path.getmtime(program_path)
    except OSError:
        stamp = 0
    key = hashlib.sha1(f"{os.path.abspath(program_path)}|{stamp}".encode("utf-8")).hexdigest()[:16]
    return os.path.join(folder, f"icone_{key}.png")


def extract_icon(program_path, folder, runner=None):
    """Extracts the icon of an .exe / shortcut / file as PNG. Returns the path or raises OSError."""
    program_path = os.path.expandvars(os.path.expanduser(str(program_path).strip().strip('"')))
    if not os.path.exists(program_path):
        raise FileNotFoundError(f"Fichier introuvable : {program_path}")
    output = icon_cache_path(program_path, folder)
    if os.path.isfile(output):
        return output
    os.makedirs(folder, exist_ok=True)
    script = (
        "Add-Type -AssemblyName System.Drawing; "
        f"$icon = [System.Drawing.Icon]::ExtractAssociatedIcon({_ps_quote(program_path)}); "
        f"$icon.ToBitmap().Save({_ps_quote(output)}, [System.Drawing.Imaging.ImageFormat]::Png)"
    )
    command = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script]
    if runner is None:
        subprocess.run(command, capture_output=True, timeout=20, creationflags=0x08000000)
    else:
        runner(command)
    if not os.path.isfile(output):
        raise OSError("Impossible d'extraire l'icône de ce fichier")
    return output


def run_command(script, wait=False, timeout=60, stop_event=None):
    """Runs a PowerShell command (hidden), optionally waiting for it to finish."""
    script = str(script).strip()
    if not script:
        raise ValueError("La commande est vide")
    process = run_powershell(script)
    if not wait:
        return "Commande lancée"
    deadline = time.monotonic() + timeout
    while process.poll() is None:
        if stop_event is not None and stop_event.is_set():
            process.kill()
            raise InterruptedError("Macro arrêtée par l'utilisateur")
        if time.monotonic() > deadline:
            process.kill()
            raise TimeoutError(f"La commande n'a pas terminé après {timeout:g} s")
        time.sleep(0.1)
    if process.returncode:
        raise RuntimeError(f"La commande a échoué (code {process.returncode})")
    return "Commande terminée"


def set_dark_mode(mode="toggle"):
    """Windows light / dark theme (applications and system)."""
    import winreg

    path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0,
                        winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
        if mode == "toggle":
            light = winreg.QueryValueEx(key, "AppsUseLightTheme")[0]
            use_light = 0 if light else 1
        else:
            use_light = 0 if mode == "dark" else 1
        for name in ("AppsUseLightTheme", "SystemUsesLightTheme"):
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, use_light)
    ctypes.windll.user32.SendMessageTimeoutW(
        0xFFFF, 0x001A, 0, "ImmersiveColorSet", 0x0002, 1000, None
    )
    return "Thème clair activé" if use_light else "Thème sombre activé"


def empty_recycle_bin():
    # SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND
    result = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x7)
    if result not in (0, -2147418113):  # S_OK ; E_UNEXPECTED = recycle bin already empty
        raise RuntimeError(f"Impossible de vider la corbeille (code {result & 0xFFFFFFFF:#x})")
    return "Corbeille vidée"


def screen_off():
    # WM_SYSCOMMAND / SC_MONITORPOWER, 2 = turn the screens off
    ctypes.windll.user32.SendMessageW(0xFFFF, 0x0112, 0xF170, 2)
    return "Écrans éteints"


def play_sound(path=""):
    import winsound

    path = os.path.expandvars(os.path.expanduser(str(path).strip().strip('"')))
    if not path:
        winsound.MessageBeep(winsound.MB_ICONASTERISK)
        return "Son joué"
    if not path.lower().endswith(".wav"):
        raise ValueError("Seuls les fichiers .wav sont pris en charge")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Fichier son introuvable : {path}")
    winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
    return "Son joué"


POWER_ACTIONS = {
    "sleep": ("Mettre l'ordinateur en veille ?", "Mise en veille"),
    "restart": ("Redémarrer l'ordinateur ?", "Redémarrage lancé"),
    "shutdown": ("Éteindre l'ordinateur ?", "Arrêt lancé"),
    "logoff": ("Fermer la session Windows ?", "Fermeture de session lancée")
}


def power_action(mode="sleep"):
    question, result_message = POWER_ACTIONS.get(mode, POWER_ACTIONS["sleep"])
    if not confirm_action(question):
        raise InterruptedError("Action annulée par l'utilisateur")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    if mode == "sleep":
        ctypes.windll.powrprof.SetSuspendState(0, 0, 0)
    elif mode == "restart":
        subprocess.Popen(["shutdown", "/r", "/t", "0"], creationflags=flags)
    elif mode == "logoff":
        subprocess.Popen(["shutdown", "/l"], creationflags=flags)
    else:
        subprocess.Popen(["shutdown", "/s", "/t", "0"], creationflags=flags)
    return result_message


# ------------------------------------------------------------
# Automatic start with Windows
# ------------------------------------------------------------

AUTOSTART_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
AUTOSTART_NAME = "StreamDeckEmkytods"
LEGACY_AUTOSTART_NAME = "StreamDeckMaison"  # name used before the rename


def _autostart_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    python = sys.executable
    pythonw = os.path.join(os.path.dirname(python), "pythonw.exe")
    if os.path.isfile(pythonw):
        python = pythonw  # no black console at startup
    return f'"{python}" "{os.path.abspath(sys.argv[0])}"'


def is_autostart_enabled():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTOSTART_KEY) as key:
            for name in (AUTOSTART_NAME, LEGACY_AUTOSTART_NAME):
                try:
                    winreg.QueryValueEx(key, name)
                    return True
                except FileNotFoundError:
                    pass
    except OSError:
        pass
    return False


def set_autostart(enabled):
    import winreg
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, AUTOSTART_KEY, 0, winreg.KEY_SET_VALUE
    ) as key:
        try:
            winreg.DeleteValue(key, LEGACY_AUTOSTART_NAME)
        except FileNotFoundError:
            pass
        if enabled:
            winreg.SetValueEx(key, AUTOSTART_NAME, 0, winreg.REG_SZ, _autostart_command())
        else:
            try:
                winreg.DeleteValue(key, AUTOSTART_NAME)
            except FileNotFoundError:
                pass


# ------------------------------------------------------------
# "Toggle" actions: hold a click / auto click
# They stay active until the button is pressed again
# (stop_event) or until the chosen duration.
# ------------------------------------------------------------

MOUSE_BUTTON_FLAGS = {
    "left": (0x0002, 0x0004),
    "right": (0x0008, 0x0010),
    "middle": (0x0020, 0x0040)
}
DEFAULT_CLICK_INTERVAL = "100 ms"
MIN_CLICK_INTERVAL = 0.01  # 10 ms: below this, Windows saturates and the PC becomes unusable
_HELD_BUTTONS = set()


def parse_click_timing(action_type, step):
    """Returns {'start_delay', 'interval', 'duration'} in seconds.

    duration None = until the button is pressed again."""
    timing = {"start_delay": 0.0, "interval": None, "duration": None}

    raw_start = str(step.get("start_delay") or "").strip()
    if raw_start:
        timing["start_delay"] = parse_duration(raw_start, "s", "Le délai de départ")

    if action_type == "auto_click":
        interval = parse_duration(
            step.get("interval") or DEFAULT_CLICK_INTERVAL, "ms", "L'intervalle"
        )
        if interval < MIN_CLICK_INTERVAL:
            raise ValueError("L'intervalle minimum est de 10 ms")
        timing["interval"] = interval

    raw_duration = str(step.get("duration") or "").strip()
    if raw_duration:
        duration = parse_duration(raw_duration, "s", "La durée")
        timing["duration"] = duration if duration > 0 else None  # 0 = unlimited

    return timing


def cursor_over_own_window():
    """True if the cursor is over a StreamDeck Emkytods window.

    Prevents auto clicks from hitting the app itself (and disabling them) when the button
    was clicked with the mouse."""
    try:
        user32 = _user32()
        point = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(point))
        window = user32.WindowFromPoint(point)
        return bool(window) and _window_process_id(window) == os.getpid()
    except (OSError, AttributeError):
        return False


def _send_mouse(button, press):
    down, up = MOUSE_BUTTON_FLAGS.get(button, MOUSE_BUTTON_FLAGS["left"])
    ctypes.windll.user32.mouse_event(down if press else up, 0, 0, 0, 0)


_HELD_KEYS = set()


def release_held_mouse_buttons():
    """Safety net: never leave a mouse button or a key stuck."""
    for button in list(_HELD_BUTTONS):
        try:
            _send_mouse(button, False)
        except Exception:
            pass
        _HELD_BUTTONS.discard(button)
    for key in list(_HELD_KEYS):
        try:
            keyboard.release(key)
        except Exception:
            pass
        _HELD_KEYS.discard(key)


def mouse_button_event(mode, press):
    """Presses (press=True) or releases a mouse button, without a full click (precise recording)."""
    if mode not in MOUSE_BUTTON_FLAGS:
        raise ValueError("le bouton de souris doit être gauche, droit ou molette")
    _send_mouse(mode, press)
    if press:
        _HELD_BUTTONS.add(mode)
    else:
        _HELD_BUTTONS.discard(mode)
    return f"Bouton {mode} {'enfoncé' if press else 'relâché'}"


def key_event(name, press):
    """Holds (press=True) or releases ONE key (e.g. "a", "shift", "f5")."""
    key = str(name or "").strip().casefold()
    if not key:
        raise ValueError("indique la touche (ex : a, shift, f5)")
    if press:
        keyboard.press(key)
        _HELD_KEYS.add(key)
    else:
        keyboard.release(key)
        _HELD_KEYS.discard(key)
    return f"Touche {key} {'enfoncée' if press else 'relâchée'}"


atexit.register(release_held_mouse_buttons)


def hold_mouse_button(mode, timing, stop_event):
    if timing["start_delay"] and stop_event.wait(timing["start_delay"]):
        return "Annulé"
    # No pressing while the cursor is over StreamDeck Emkytods itself
    while cursor_over_own_window():
        if stop_event.wait(0.1):
            return "Annulé"
    _send_mouse(mode, True)
    _HELD_BUTTONS.add(mode)
    try:
        stop_event.wait(timing["duration"])  # None = until disabled
    finally:
        _send_mouse(mode, False)
        _HELD_BUTTONS.discard(mode)
    return "Clic relâché"


def auto_click(mode, timing, stop_event):
    if timing["start_delay"] and stop_event.wait(timing["start_delay"]):
        return "Annulé"
    interval = timing["interval"]
    duration = timing["duration"]
    deadline = time.monotonic() + duration if duration else None
    next_click = time.monotonic()
    count = 0
    while not stop_event.is_set():
        now = time.monotonic()
        if deadline is not None and now >= deadline:
            break
        if not cursor_over_own_window():
            _send_mouse(mode, True)
            _send_mouse(mode, False)
            count += 1
        next_click += interval
        wait = next_click - time.monotonic()
        if wait <= 0:
            next_click = time.monotonic()  # late: missed clicks are not caught up
            continue
        if deadline is not None:
            wait = min(wait, max(0.0, deadline - time.monotonic()))
        if stop_event.wait(wait):
            break
    return f"{count} clic(s) envoyé(s)"


# ------------------------------------------------------------
# Mouse movement (n pixels in a direction)
# Convention: 0 = right, 90 = up, 180 = left, 270 (= -90) = down (degrees)
# ------------------------------------------------------------

MOUSE_DIRECTION_ANGLES = {"right": 0.0, "up": 90.0, "left": 180.0, "down": 270.0}
MAX_MOVE_DISTANCE = 20000
MAX_MOVE_DURATION = 10.0


def mouse_move_vector(distance, angle):
    """(dx, dy) in screen pixels (y downwards) for a trigonometric angle."""
    radians = math.radians(angle)
    return round(distance * math.cos(radians)), -round(distance * math.sin(radians))


def parse_mouse_move(step):
    """Returns (distance_px, angle_degrees, duration_s) or raises ValueError."""
    raw_distance = str(step.get("action") or "").strip().lower().replace(",", ".")
    raw_distance = re.sub(r"\s*px$", "", raw_distance)
    try:
        distance = float(raw_distance)
    except ValueError:
        raise ValueError("la distance doit être un nombre de pixels (ex : 200)") from None
    if not 0 < distance <= MAX_MOVE_DISTANCE:
        raise ValueError(f"la distance doit être comprise entre 1 et {MAX_MOVE_DISTANCE} pixels")

    mode = step.get("mode", "right")
    if mode == "angle":
        raw_angle = str(step.get("angle") or "").strip().lower().replace(",", ".")
        raw_angle = raw_angle.rstrip("°").strip()
        try:
            angle = float(raw_angle)
        except ValueError:
            raise ValueError("l'angle doit être un nombre de degrés (ex : 45, -90)") from None
    else:
        angle = MOUSE_DIRECTION_ANGLES.get(mode, 0.0)

    raw_duration = str(step.get("move_duration") or "").strip()
    duration = 0.0
    if raw_duration:
        duration = parse_duration(raw_duration, "ms", "La durée du déplacement")
        if duration > MAX_MOVE_DURATION:
            raise ValueError("la durée du déplacement ne peut pas dépasser 10 s")
    return distance, angle % 360.0, duration


def _send_relative_mouse_move(user32, delta_x, delta_y):
    if not delta_x and not delta_y:
        return
    event = _Input()
    event.type = 0
    event.mi = _MouseInput(delta_x, delta_y, 0, 0x0001, 0, 0)
    if user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(_Input)) != 1:
        error = ctypes.get_last_error()
        if error:
            raise ctypes.WinError(error)
        raise RuntimeError("Windows n'a pas accepté le mouvement relatif de la souris.")


def move_mouse(distance, angle, duration=0.0, stop_event=None, relative=False):
    user32 = _user32()
    start = None
    if not relative:
        start = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(start))
    delta_x, delta_y = mouse_move_vector(distance, angle)

    steps = max(1, int(duration / 0.01)) if duration > 0 else 1
    previous_x = previous_y = 0
    for step_number in range(1, steps + 1):
        current_x = round(delta_x * step_number / steps)
        current_y = round(delta_y * step_number / steps)
        if relative:
            _send_relative_mouse_move(
                user32, current_x - previous_x, current_y - previous_y
            )
        else:
            user32.SetCursorPos(start.x + current_x, start.y + current_y)
        previous_x, previous_y = current_x, current_y
        if steps > 1 and stop_event is not None and stop_event.wait(duration / steps):
            raise InterruptedError("Macro arrêtée par l'utilisateur")
    if relative:
        return f"Mouvement relatif envoyé de {delta_x:+d} px (x) et {delta_y:+d} px (y)"
    return f"Souris déplacée de {delta_x:+d} px (x) et {delta_y:+d} px (y)"

def change_brightness(direction, amount=10):
    """Brightness of the built-in screen (laptops, through WMI): +/- `amount` %, or exact value with direction="set"."""
    sign = 1 if direction == "up" else -1
    base = "0" if direction == "set" else "$cur"
    delta = int(amount) if direction == "set" else sign * int(amount)
    script = (
        "$m = Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness -ErrorAction Stop;"
        "$cur = [int]$m.CurrentBrightness;"
        f"$new = [Math]::Max(0, [Math]::Min(100, {base} + ({delta})));"
        "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods)"
        ".WmiSetBrightness(1, $new) | Out-Null; $new"
    )
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", script],
        capture_output=True, text=True, timeout=10, creationflags=0x08000000
    )
    if result.returncode != 0 or not result.stdout.strip():
        raise RuntimeError("réglage de la luminosité indisponible (écran externe ou ordinateur fixe)")
    return f"Luminosité à {result.stdout.strip()} %"


@_with_com
def get_system_volume_percent():
    """Current system volume (0-100)."""
    return round(_get_system_volume().GetMasterVolumeLevelScalar() * 100)


# ------------------------------------------------------------
# Actions useful for precise sequences (TAS, games) and for organisation
# ------------------------------------------------------------

DEFAULT_FPS = 60.0
VIRTUAL_DESKTOP_KEYS = {
    "next": "ctrl+windows+right", "previous": "ctrl+windows+left",
    "new": "ctrl+windows+d", "close": "ctrl+windows+f4", "overview": "windows+tab",
}


def parse_frames(text):
    """'3' or '3@60' or '90@144' -> seconds (frames / frames per second). ValueError if invalid."""
    match = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*(?:@\s*(\d+(?:[.,]\d+)?))?\s*", str(text or ""))
    if not match:
        raise ValueError("indique un nombre d'images (ex : 3, ou 3@60 pour 60 images par seconde)")
    frames = float(match.group(1).replace(",", "."))
    fps = float((match.group(2) or str(DEFAULT_FPS)).replace(",", "."))
    if not 1 <= fps <= 1000:
        raise ValueError("les images par seconde doivent aller de 1 à 1000")
    if not 0 < frames <= 360000:
        raise ValueError("le nombre d'images doit aller de 1 à 360 000")
    return frames / fps


def wait_frames(text, stop_event=None):
    seconds = parse_frames(text)
    if stop_event is not None:
        if stop_event.wait(seconds):
            raise InterruptedError("Macro arrêtée par l'utilisateur")
    else:
        time.sleep(seconds)
    return f"Attente de {text.strip()} image(s) ({seconds * 1000:.1f} ms)"


def _split_args(text, minimum, maximum, example):
    parts = [part.strip() for part in str(text or "").split(",")]
    if not minimum <= len(parts) <= maximum or not parts[0]:
        raise ValueError(f"format attendu : {example}")
    return parts


def parse_key_hold(text):
    """'space, 250 ms' -> ('space', 0.25). The duration is in ms by default ("0.5 s" accepted)."""
    parts = _split_args(text, 2, 2, "touche, durée (ex : space, 250 ms)")
    duration = parse_duration(parts[1], "ms", "La durée")
    if not 0 < duration <= 60:
        raise ValueError("la durée de maintien doit aller de 1 ms à 60 s")
    return parts[0].casefold(), duration


def key_hold(text, stop_event=None):
    """Holds a key down for the requested time, then releases it (always, even on stop)."""
    key, duration = parse_key_hold(text)
    _press_named_key(key)
    try:
        if stop_event is not None and stop_event.wait(duration):
            raise InterruptedError("Macro arrêtée par l'utilisateur")
        if stop_event is None:
            time.sleep(duration)
    finally:
        _release_named_key(key)
    return f"Touche {key} maintenue {duration * 1000:.0f} ms"


def parse_key_repeat(text):
    """'a, 10, 50 ms' -> ('a', 10, 0.05)."""
    parts = _split_args(text, 2, 3, "touche, nombre, intervalle (ex : a, 10, 50 ms)")
    try:
        count = int(parts[1])
    except ValueError:
        raise ValueError("le nombre de répétitions doit être un entier (ex : 10)") from None
    if not 1 <= count <= 10000:
        raise ValueError("le nombre de répétitions doit aller de 1 à 10 000")
    interval = parse_duration(parts[2], "ms", "L'intervalle") if len(parts) == 3 else 0.05
    if interval < 0.01:
        raise ValueError("L'intervalle minimum est de 10 ms")
    return parts[0].casefold(), count, interval


def key_repeat(text, stop_event=None):
    key, count, interval = parse_key_repeat(text)
    if len(key) == 1:
        previous = get_clipboard_text()
        try:
            _paste_text_once(key * count)
        finally:
            set_clipboard_text(previous)
        return f"Touche {key} pressée {count} fois"

    for number in range(count):
        if stop_event is not None and stop_event.is_set():
            raise InterruptedError("Macro arrêtée par l'utilisateur")
        _send_named_key(key)
        if number < count - 1:
            pause = max(interval, 0.03)
            if stop_event is not None:
                if stop_event.wait(pause):
                    raise InterruptedError("Macro arrêtée par l'utilisateur")
            else:
                time.sleep(pause)
    return f"Touche {key} pressée {count} fois"


def virtual_desktop(mode="next"):
    keys = VIRTUAL_DESKTOP_KEYS.get(mode)
    if keys is None:
        raise ValueError("action de bureau virtuel inconnue")
    keyboard.send(keys)
    return {"next": "Bureau suivant", "previous": "Bureau précédent", "new": "Nouveau bureau",
            "close": "Bureau fermé", "overview": "Vue des tâches"}[mode]
