import json
import os
import sys
import tempfile
from copy import deepcopy

from folders import walk


APP_NAME = "StreamDeck Emkytods"
APP_VERSION = "0.18.0"
APP_CREATOR = "Emkytods"
# Project folder: the one of the exe, or the parent of src/.
# (As an .exe, __file__ points to a temporary folder: stay next to the exe.)
BASE_DIR = (os.path.dirname(os.path.abspath(sys.executable)) if getattr(sys, "frozen", False)
            else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Everything personal is written here (ignored by git).
DATA_DIR = os.path.join(BASE_DIR, "data")
CONFIG_FILE = os.path.join(DATA_DIR, "streamdeck_config.json")
_PERSONAL = ("streamdeck_config.json", "streamdeck_config.json.bak", "actions_perso.json",
             "icones", "images_detection")


def prepare_data_folder(base=BASE_DIR, data=DATA_DIR):
    """Creates data/ and moves there what older versions wrote next to the program."""
    os.makedirs(data, exist_ok=True)
    for name in _PERSONAL:
        old, new = os.path.join(base, name), os.path.join(data, name)
        if os.path.exists(old) and not os.path.exists(new):
            os.replace(old, new)

DEFAULT_ROWS = 3
DEFAULT_COLUMNS = 5
BUTTON_WIDTH = 145
BUTTON_HEIGHT = 125
PROFILE_KEYS = ("rows", "columns", "hotkeys_enabled", "buttons", "archive")

SIDEBAR_DEFAULT_WIDTH = 220
SIDEBAR_MIN_WIDTH = 170
SIDEBAR_MAX_WIDTH = 380
ZOOM_STEPS = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5, 1.75, 2.0, 2.5)


def create_default_config():
    return {
        "rows": DEFAULT_ROWS,
        "columns": DEFAULT_COLUMNS,
        "hotkeys_enabled": True,
        "buttons": {
            "0": {
                "name": "Bluetooth",
                "description": "Activer ou désactiver le Bluetooth",
                "action_type": "bluetooth",
                "action": "",
                "hotkey": "",
                "color": "#2563EB",
                "image": ""
            },
            "1": {
                "name": "Écran suivant",
                "description": "Déplacer la fenêtre active vers l’écran suivant",
                "action_type": "active_window",
                "mode": "next_screen",
                "action": "",
                "hotkey": "",
                "color": "#7C3AED",
                "image": ""
            },
            "2": {
                "name": "Microphones",
                "description": "Activer ou désactiver les entrées micro",
                "action_type": "microphone",
                "action": "",
                "hotkey": "",
                "color": "#DC2626",
                "image": ""
            },
            "3": {
                "name": "Mises à jour Windows",
                "description": "Rechercher les mises à jour Windows",
                "action_type": "windows_tool",
                "action": "",
                "mode": "update",
                "hotkey": "",
                "color": "#16A34A",
                "image": ""
            }
        }
    }


def _profile_state(config):
    return deepcopy({
        key: config.get(key)
        for key in PROFILE_KEYS
    })


def profile_is_dirty(config):
    ensure_profiles(config)
    active_profile = config["active_profile"]
    return _profile_state(config) != config["profiles"].get(active_profile, {})


def ensure_profiles(config):
    profiles = config.get("profiles")
    if not isinstance(profiles, dict) or not profiles:
        profiles = {"Profil 1": _profile_state(config)}
    elif "Maison" in profiles and "Profil 1" not in profiles:
        profiles["Profil 1"] = profiles.pop("Maison")
    active_profile = config.get("active_profile", "Profil 1")
    if active_profile == "Maison" and "Profil 1" in profiles:
        active_profile = "Profil 1"
    if active_profile not in profiles:
        active_profile = next(iter(profiles))
    config["profiles"] = profiles
    config["active_profile"] = active_profile
    return config


def create_profile(config, name):
    ensure_profiles(config)
    config["profiles"][name] = {
        "rows": config.get("rows", DEFAULT_ROWS),
        "columns": config.get("columns", DEFAULT_COLUMNS),
        "hotkeys_enabled": config.get("hotkeys_enabled", True),
        "buttons": {},
        "archive": []
    }
    return config


def duplicate_profile(config, source_name, name):
    ensure_profiles(config)
    if source_name not in config["profiles"]:
        raise KeyError(source_name)
    config["profiles"][name] = deepcopy(config["profiles"][source_name])
    return config


def rename_profile(config, old_name, new_name):
    """Renames a profile, keeping its position; updates the active profile if needed."""
    ensure_profiles(config)
    new_name = str(new_name or "").strip()
    if old_name not in config["profiles"]:
        raise KeyError(old_name)
    if not new_name:
        raise ValueError("Le nom du profil ne peut pas être vide.")
    if new_name == old_name:
        return config
    if new_name in config["profiles"]:
        raise ValueError("Un profil porte déjà ce nom.")
    config["profiles"] = {
        (new_name if name == old_name else name): state
        for name, state in config["profiles"].items()
    }
    if config.get("active_profile") == old_name:
        config["active_profile"] = new_name
    return config


def export_profile(config, name):
    ensure_profiles(config)
    if name not in config["profiles"]:
        raise KeyError(name)
    save_active_profile(config)
    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "name": name,
        "profile": deepcopy(config["profiles"][name])
    }


def import_profile(config, payload, name):
    profile = payload.get("profile", payload) if isinstance(payload, dict) else None
    if not isinstance(profile, dict) or not isinstance(profile.get("buttons"), dict):
        raise ValueError("Ce fichier n'est pas un profil StreamDeck Emkytods valide.")

    def bounded(value, default):
        try:
            return max(1, min(20, int(value)))
        except (TypeError, ValueError):
            return default

    state = {
        "rows": bounded(profile.get("rows"), DEFAULT_ROWS),
        "columns": bounded(profile.get("columns"), DEFAULT_COLUMNS),
        "hotkeys_enabled": bool(profile.get("hotkeys_enabled", True)),
        "buttons": deepcopy(profile["buttons"]),
        "archive": deepcopy(profile["archive"]) if isinstance(profile.get("archive"), list) else []
    }
    _run_migrations(state)
    ensure_profiles(config)
    config["profiles"][name] = state
    return config


def save_active_profile(config):
    ensure_profiles(config)
    config["profiles"][config["active_profile"]] = _profile_state(config)
    return config


def activate_profile(config, name, save_current=True):
    ensure_profiles(config)
    if name not in config["profiles"]:
        raise KeyError(name)
    if save_current:
        save_active_profile(config)
    selected_state = deepcopy(config["profiles"][name])
    for key in PROFILE_KEYS:
        config[key] = selected_state.get(key)
    config["active_profile"] = name
    return config


def delete_profile(config, name):
    ensure_profiles(config)
    if name not in config["profiles"]:
        return config
    if len(config["profiles"]) <= 1:
        raise ValueError("Le dernier profil ne peut pas être supprimé.")
    del config["profiles"][name]
    if config["active_profile"] == name:
        config["active_profile"] = next(iter(config["profiles"]))
        selected_state = deepcopy(config["profiles"][config["active_profile"]])
        for key in PROFILE_KEYS:
            config[key] = selected_state.get(key)
    return config


def _all_buttons(config):
    """All buttons, including those inside folders (folders themselves are skipped)."""
    return [data for _path, _key, data in walk(config.get("buttons", {}))]


def _convert_script_step(step):
    """The "Run a script" action no longer exists: "Launch a program" already handles .py and .ps1,
    and a hand-written PowerShell command becomes "Run a command"."""
    if not isinstance(step, dict) or step.get("action_type") != "script":
        return
    value = str(step.get("action", "")).strip().strip('"')
    expanded = os.path.expandvars(os.path.expanduser(value))
    if step.get("mode") == "powershell" and not expanded.lower().endswith(".ps1"):
        step["action_type"] = "powershell_command"
        step["mode"] = "async"
    else:
        step["action_type"] = "program"
        step.pop("mode", None)


def _migrate_legacy_script_actions(config):
    buttons = _all_buttons(config)
    for item in config.get("archive", []) or []:
        if isinstance(item, dict) and isinstance(item.get("data"), dict):
            buttons.extend(data for _p, _k, data in walk({"x": item["data"]}))
    for button in buttons:
        _convert_script_step(button)
        for step in button.get("steps") or []:
            _convert_script_step(step)


def _run_migrations(config):
    _migrate_legacy_volume_actions(config)
    _migrate_legacy_media_actions(config)
    _migrate_legacy_family_actions(config)
    _migrate_legacy_script_actions(config)
    _migrate_merged_actions(config)


def _migrate_legacy_volume_actions(config):
    legacy_modes = {
        "volume_up": "up",
        "volume_down": "down"
    }

    def migrate_button(button):
        if not isinstance(button, dict):
            return

        action_type = button.get("action_type")
        if action_type in legacy_modes:
            button["action_type"] = "system_volume"
            button["mode"] = legacy_modes[action_type]

        for step in button.get("steps", []):
            if not isinstance(step, dict):
                continue
            step_type = step.get("action_type")
            if step_type in legacy_modes:
                step["action_type"] = "system_volume"
                step["mode"] = legacy_modes[step_type]

    for button in _all_buttons(config):
        migrate_button(button)
    for item in config.get("archive", []):
        migrate_button(item.get("data", {}))


def _migrate_legacy_media_actions(config):
    legacy_modes = {
        "media_next": "next",
        "media_previous": "previous"
    }

    def migrate_button(button):
        if not isinstance(button, dict):
            return
        old_type = button.get("action_type")
        if old_type in legacy_modes:
            button["action_type"] = "media_track"
            button["mode"] = legacy_modes[old_type]
        for step in button.get("steps", []):
            if not isinstance(step, dict):
                continue
            old_type = step.get("action_type")
            if old_type in legacy_modes:
                step["action_type"] = "media_track"
                step["mode"] = legacy_modes[old_type]

    for button in _all_buttons(config):
        migrate_button(button)
    for item in config.get("archive", []):
        migrate_button(item.get("data", {}))


def _migrate_merged_actions(config):
    """Merged actions (media, active window, volume, clipboard, wait): old
    configurations are converted once and for all."""
    from action_catalog import upgrade_action

    def migrate_button(button):
        if not isinstance(button, dict):
            return
        upgrade_action(button)
        for step in button.get("steps", []):
            upgrade_action(step)

    for button in _all_buttons(config):
        migrate_button(button)
    for item in config.get("archive", []):
        migrate_button(item.get("data", {}))


def _migrate_legacy_family_actions(config):
    legacy_types = {
        "powershell": ("script", "powershell"),
        "python": ("script", "python"),
        "open_folder": ("open_location", "folder"),
        "open_documents": ("open_location", "documents"),
        "open_downloads": ("open_location", "downloads"),
        "open_recycle_bin": ("open_location", "recycle_bin"),
        "task_manager": ("windows_tool", "task_manager"),
        "windows_settings": ("windows_tool", "settings"),
        "windows_update": ("windows_tool", "update")
    }

    def migrate_button(button):
        if not isinstance(button, dict):
            return

        def migrate_step(step):
            if not isinstance(step, dict):
                return
            old_type = step.get("action_type")
            if old_type in legacy_types:
                new_type, mode = legacy_types[old_type]
                step["action_type"] = new_type
                step["mode"] = mode

        old_type = button.get("action_type")
        if old_type in legacy_types:
            new_type, mode = legacy_types[old_type]
            button["action_type"] = new_type
            button["mode"] = mode
        for step in button.get("steps", []):
            migrate_step(step)

    for button in _all_buttons(config):
        migrate_button(button)
    for item in config.get("archive", []):
        migrate_button(item.get("data", {}))


def _normalize_loaded_config(config):
    if not isinstance(config, dict):
        raise TypeError("Configuration invalide")
    config.setdefault("rows", DEFAULT_ROWS)
    config.setdefault("columns", DEFAULT_COLUMNS)
    config.setdefault("hotkeys_enabled", True)
    if not isinstance(config.get("buttons"), dict):
        config["buttons"] = {}
    if not isinstance(config.get("archive"), list):
        config["archive"] = []
    _run_migrations(config)
    # Stored profiles must be migrated too
    for profile in (config.get("profiles") or {}).values():
        if isinstance(profile, dict):
            _run_migrations(profile)
    return ensure_profiles(config)


def _read_config_file(path):
    with open(path, "r", encoding="utf-8") as file:
        return _normalize_loaded_config(json.load(file))


def load_config():
    if not os.path.exists(CONFIG_FILE):
        return ensure_profiles(create_default_config())

    for path in (CONFIG_FILE, f"{CONFIG_FILE}.bak"):
        try:
            return _read_config_file(path)
        except (OSError, ValueError, TypeError, AttributeError):
            continue
    return ensure_profiles(create_default_config())


def save_config(config):
    save_active_profile(config)
    config_directory = os.path.dirname(CONFIG_FILE)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=config_directory,
            prefix=".streamdeck_config_",
            suffix=".tmp",
            delete=False
        ) as file:
            json.dump(config, file, indent=4, ensure_ascii=False)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
            temporary_path = file.name

        if os.path.exists(CONFIG_FILE):
            backup_path = f"{CONFIG_FILE}.bak"
            try:
                with open(CONFIG_FILE, "rb") as source:
                    previous_content = source.read()
                json.loads(previous_content.decode("utf-8"))
            except (OSError, ValueError):
                previous_content = None  # current file is corrupted: keep the previous .bak
            if previous_content is not None:
                with open(backup_path, "wb") as backup:
                    backup.write(previous_content)

        os.replace(temporary_path, CONFIG_FILE)
        temporary_path = None
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)
