"""Builds the buttons created from dropped files."""

import os

from folders import is_folder


def decode_dropped_paths(files):
    """Turns the bytes/str paths given by windnd into usable paths."""
    paths = []
    for item in files:
        if isinstance(item, bytes):
            decoded = None
            for encoding in ("utf-8", "mbcs"):
                try:
                    decoded = item.decode(encoding)
                    break
                except (UnicodeDecodeError, LookupError):
                    continue
            item = decoded
        if isinstance(item, str) and item:
            paths.append(item)
    return paths


def dropped_destination(buttons, current_path, preferred):
    """Picks the grid or the hovered folder for dropped files."""
    destination = buttons
    destination_path = list(current_path)
    if preferred is None:
        return destination, destination_path, preferred

    target = buttons.get(str(preferred))
    if is_folder(target):
        destination = target.setdefault("children", {})
        destination_path = destination_path + [str(preferred)]
        preferred = None
    elif target is not None or (current_path and preferred == 0):
        preferred = None
    return destination, destination_path, preferred


def button_from_path(path):
    """Converts a file or folder path into button data."""
    path = os.path.normpath(path)
    is_directory = os.path.isdir(path)
    name = os.path.basename(path.rstrip("\\/")) or path
    if not is_directory:
        name = os.path.splitext(name)[0] or name

    step = (
        {"action_type": "open_location", "action": path, "mode": "folder"}
        if is_directory
        else {"action_type": "program", "action": path}
    )
    step.update({"delay": 0, "continue_on_error": False})

    return {
        "name": name,
        "description": path,
        "action_type": step["action_type"],
        "action": path,
        "steps": [step],
        "hotkey": "",
        "color": "#0F766E" if is_directory else "#2563EB",
        "text_color": "#FFFFFF",
        "text_size": 14,
        "text_auto": True,
        "image": "",
        "image_full": False,
    }
