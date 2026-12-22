"""Pure data functions used by the main window."""

import json


def history_snapshot(config_data, default_rows, default_columns):
    """Returns a stable JSON representation of the state relevant to history."""
    return json.dumps({
        "buttons": config_data.get("buttons", {}),
        "archive": config_data.get("archive", []),
        "rows": config_data.get("rows", default_rows),
        "columns": config_data.get("columns", default_columns),
    }, sort_keys=True, ensure_ascii=False)


def profile_menu_state(config_data):
    """Displayed profile names and active profile, with fallback."""
    profiles = config_data.get("profiles", {})
    names = list(profiles) or [""]
    active = config_data.get("active_profile", names[0])
    if active not in names:
        active = names[0]
    return names, active


def profile_switch_action(config_data, requested_name):
    """Pure decision made before showing the save dialog."""
    if requested_name == config_data.get("active_profile"):
        return "none"
    return "confirm"


def parse_grid_size(rows_raw, columns_raw, maximum_rows=8, maximum_columns=10):
    """Validates a grid size and returns (rows, columns) or an error code."""
    try:
        rows = int(rows_raw)
        columns = int(columns_raw)
    except (TypeError, ValueError):
        return None, "numbers"
    if rows < 1 or columns < 1:
        return None, "positive"
    if rows > maximum_rows or columns > maximum_columns:
        return None, "limit"
    return (rows, columns), None


def option_code(names, label, default):
    """Turns a displayed menu value back into a configuration code."""
    return next((code for code, shown in names.items() if shown == label), default)


def settings_status(config_data, profile_dirty=False):
    """Simple boolean data to apply from the settings window."""
    return {
        "show_hotkeys": bool(config_data.get("show_hotkeys_on_buttons", True)),
        "hotkeys_enabled": bool(config_data.get("hotkeys_enabled", True)),
        "triggers_enabled": bool(config_data.get("triggers_enabled", True)),
        "fullscreen": bool(config_data.get("fullscreen", False)),
        "profile_dirty": bool(profile_dirty),
    }


def button_editor_defaults(as_folder=False):
    """Initial values of a new button or folder in the editor."""
    return {
        "name": "",
        "description": "",
        "action_type": "program",
        "action": "",
        "hotkey": "",
        "color": "#B45309" if as_folder else "#2563EB",
        "text_color": "#FFFFFF",
        "text_size": 14,
        "text_auto": True,
        "image": "",
    }


def button_editor_common_data(name, description, color, text_color, text_size,
                              text_auto, image, image_full):
    """Common fields saved by the button/folder editor."""
    return {
        "name": name,
        "description": description,
        "color": color,
        "text_color": text_color,
        "text_size": text_size,
        "text_auto": text_auto,
        "image": image,
        "image_full": image_full,
    }


def editor_text_size(raw_value, text_auto):
    """Valid size 8-48, or 14 if auto-sizing is on."""
    try:
        return max(8, min(48, int(raw_value)))
    except (TypeError, ValueError):
        return 14 if text_auto else None


def apply_editor_control_type(data, editor_type, slider_mode, knob_mode, knob_step):
    """Adds the fields specific to the slider or knob."""
    updated = dict(data)
    if editor_type == "slider":
        updated.update({"slider": True, "knob_mode": slider_mode})
    elif editor_type == "knob":
        updated.update({"knob": True, "knob_mode": knob_mode, "knob_step": knob_step})
    return updated


def apply_editor_folder_action(data, folder_now, existing, is_folder_existing,
                              password=None, keep_existing_password=False):
    """Adds folder or sequence/action fields to an editor data dict."""
    updated = dict(data)
    if folder_now:
        updated["folder"] = True
        updated["children"] = (existing or {}).get("children", {}) if is_folder_existing else {}
        updated["hotkey"] = ""
        if password:
            updated["password"] = password
        elif keep_existing_password and existing:
            updated["password"] = existing["password"]
    return updated


def apply_editor_action_data(data, steps, hotkey, triggers=None):
    """Adds sequence/button data to the common payload."""
    updated = dict(data)
    updated.update({
        "action_type": steps[0].get("action_type") or "program",
        "action": steps[0].get("action", ""),
        "steps": steps,
        "hotkey": hotkey,
    })
    if triggers:
        updated["triggers"] = triggers
    return updated


def button_editor_kind(data, is_folder_button):
    """Logical type shown in the editor."""
    if is_folder_button:
        return "folder"
    if data.get("slider"):
        return "slider"
    if data.get("knob"):
        return "knob"
    return "button"


def registerable_button_hotkeys(root_buttons, total_slots, normalize_hotkey):
    """Grid buttons that have a registrable hotkey."""
    from folders import is_folder, walk

    entries = []
    for path, index, data in walk(root_buttons):
        if is_folder(data) or not str(index).isdigit() or int(index) >= total_slots:
            continue
        hotkey = normalize_hotkey(data.get("hotkey", ""))
        if hotkey:
            entries.append((tuple(path), int(index), hotkey))
    return entries


def hotkey_conflict_names(root_buttons, edit_path, edit_index, hotkey,
                          normalize_hotkey, conflicts_with):
    """Names of the other buttons using the same hotkey."""
    from folders import is_folder, walk

    names = []
    for path, key, data in walk(root_buttons):
        if is_folder(data):
            continue
        if tuple(path) == tuple(edit_path) and str(key) == str(edit_index):
            continue
        if conflicts_with(normalize_hotkey(data.get("hotkey", "")), hotkey):
            names.append(data.get("name", "Bouton"))
    return names


def context_menu_actions(is_folder_button, in_folder):
    """Main context menu commands, with no Tkinter dependency."""
    actions = ["Ouvrir le dossier" if is_folder_button else "Tester", "Modifier", "Dupliquer"]
    if in_folder:
        actions.append("Ranger dans…")
    if is_folder_button:
        actions.append("Exporter ce dossier…")
    actions.extend(["Archiver", "Supprimer"])
    return actions


def button_editor_title(is_new, is_folder_button):
    """Form title and window title of the editor."""
    kind = "dossier" if is_folder_button else "bouton"
    action = "Nouveau" if is_new else "Modifier le"
    if is_new:
        action = "Nouveau"
        form_title = f"Nouveau {kind}"
    else:
        form_title = f"Modifier le {kind}"
    window_title = f"Configuration du {kind}"
    return form_title, window_title


def button_editor_name_placeholder(is_folder_button):
    """Placeholder of the name field, depending on the type."""
    return "Ex : Jeux, Bureau, Montage…" if is_folder_button else "Ex : Photoshop, Arduino IDE..."


def editor_location_text(index, root_buttons, path):
    from folders import folder_names
    names = ["Accueil"] + folder_names(root_buttons, path)
    return f"Emplacement #{index + 1}  •  {' › '.join(names)}"


def append_history(history, position, snapshot, limit=60):
    """Adds a step and returns (history, position, changed)."""
    if history and history[position] == snapshot:
        return history, position, False

    updated = list(history[:position + 1])
    updated.append(snapshot)
    if len(updated) > limit:
        del updated[0:len(updated) - limit]
    return updated, len(updated) - 1, True


def history_restore_state(snapshot):
    """Decodes the configuration fields restored from a history step."""
    data = json.loads(snapshot)
    return {
        "buttons": data["buttons"],
        "archive": data["archive"],
        "rows": data["rows"],
        "columns": data["columns"],
    }


def append_execution_entry(log, message, level, timestamp, datetime_value, limit=1000):
    """Adds a log entry without keeping more than the set limit."""
    updated = list(log)
    updated.append({
        "timestamp": timestamp,
        "datetime": datetime_value,
        "message": message,
        "level": level,
    })
    return updated[-limit:]


def execution_log_text(log):
    """Text copied from the log entries."""
    return "\n".join(
        f"[{item['timestamp']}] {item['message']}"
        for item in log
    )


def execution_log_status(log):
    """Empty / non-empty text for the execution log."""
    return "Aucune exécution enregistrée." if not log else None


def execution_log_export_message(count, path):
    """Message shown after exporting the log."""
    return f"{count} entrée(s) enregistrée(s) dans :\n{path}"
