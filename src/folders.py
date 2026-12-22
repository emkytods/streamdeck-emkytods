"""Button folders: navigation and walking of the configuration tree.

Module with no Windows/Tk dependency (testable on its own). A folder is a button whose data
contains ``"folder": True`` and a ``"children"`` dictionary (same format as
``config["buttons"]``). Folders can contain other folders. A "path" is the list of keys
(slots, as text) of the folders crossed from the root. Inside a folder, slot 0 is reserved
for the "Back" button: it is never stored."""
from copy import deepcopy

MAX_DEPTH = 8


def is_folder(data):
    return isinstance(data, dict) and bool(data.get("folder"))


def first_slot(path):
    """First usable slot (0 is reserved for the Back button inside a folder)."""
    return 1 if path else 0


def resolve(root_buttons, path):
    """Button dictionary located at `path`, or None if the path no longer exists."""
    node = root_buttons
    for key in path:
        entry = node.get(str(key)) if isinstance(node, dict) else None
        if not is_folder(entry):
            return None
        node = entry.setdefault("children", {})
    return node


def resolve_current(root_buttons, path):
    """Current buttons and valid path; goes back to the root if the path is stale."""
    buttons = resolve(root_buttons, path)
    if buttons is not None:
        return buttons, list(path)
    return root_buttons, []


def grid_size(config_data, default_rows, default_columns):
    """Number of rows, columns and slots of a grid."""
    rows = config_data.get("rows", default_rows)
    columns = config_data.get("columns", default_columns)
    return rows, columns, rows * columns


def archive_restore_slot(destination, destination_path, preferred_index, total_slots):
    """Picks the original slot or a free one for a restore."""
    if (
        isinstance(preferred_index, int)
        and first_slot(destination_path) <= preferred_index < total_slots
        and str(preferred_index) not in destination
    ):
        return preferred_index
    return free_slot(destination, total_slots, destination_path)


def button_at(root_buttons, path, index):
    """Button located at `path`/`index`, or None if the path does not exist."""
    buttons = resolve(root_buttons, list(path))
    return buttons.get(str(index)) if buttons is not None else None


def movable_folders(buttons, source_index):
    """Folders other than the source slot, sorted for the menu."""
    source_key = str(source_index)
    folders = [
        (key, item)
        for key, item in buttons.items()
        if is_folder(item) and key != source_key
    ]
    return sorted(folders, key=lambda pair: int(pair[0]))


def folder_names(root_buttons, path):
    """Names of the crossed folders (for the breadcrumb). Broken path: partial list."""
    names = []
    node = root_buttons
    for key in path:
        entry = node.get(str(key)) if isinstance(node, dict) else None
        if not is_folder(entry):
            break
        names.append(entry.get("name") or "Dossier")
        node = entry.get("children", {})
    return names


def breadcrumb_parts(root_buttons, path, name_limit=24):
    """List of labels (text, depth) for the breadcrumb."""
    crumbs = [("🏠 Accueil", 0)]
    names = folder_names(root_buttons, path)
    for depth, name in enumerate(names):
        shown = name if len(name) <= name_limit else name[:name_limit - 1] + "…"
        crumbs.append((f"📁 {shown}", depth + 1))
    return crumbs


def parent_folder_name(folder_names_on_path):
    """Name shown on the Back button."""
    if len(folder_names_on_path) > 1:
        return folder_names_on_path[-2]
    return "Accueil"


def walk(buttons, path=()):
    """Yields (path, key, data) for every button, folders included."""
    if not isinstance(buttons, dict):
        return
    for key, data in list(buttons.items()):
        if not isinstance(data, dict):
            continue
        yield tuple(path), str(key), data
        if is_folder(data):
            yield from walk(data.get("children", {}), tuple(path) + (str(key),))


def count_buttons(buttons):
    """Number of action buttons (folders excluded) in the whole tree."""
    return sum(1 for _p, _k, data in walk(buttons) if not is_folder(data))


def free_slot(buttons, total_slots, path, after=None):
    """First free slot; `after` = start after that slot then loop around."""
    start = first_slot(path)
    order = list(range(start, total_slots))
    if after is not None:
        order = [i for i in order if i > after] + [i for i in order if i <= after]
    return next((i for i in order if str(i) not in buttons), None)


def depth_of_subtree(data):
    """Depth of the folders contained in `data` (0 if it is not a folder)."""
    if not is_folder(data):
        return 0
    return 1 + max((depth_of_subtree(c) for c in data.get("children", {}).values()), default=0)


def contains_path(folder_path, target_path):
    """True if `target_path` is `folder_path` or inside it (avoids a folder inside itself)."""
    return tuple(target_path[:len(folder_path)]) == tuple(folder_path)


def disable_triggers(buttons):
    """Disables every automatic trigger of the tree; returns how many were enabled."""
    count = 0
    for _path, _key, data in walk(buttons):
        for trigger in data.get("triggers") or []:
            if isinstance(trigger, dict) and trigger.get("enabled", True):
                trigger["enabled"] = False
                count += 1
    return count


def clear_hotkeys(data):
    """Deep copy without hotkeys or active triggers (a duplicate must not run the same macro twice)."""
    copy = deepcopy(data)
    for _p, _k, item in walk({"x": copy}):
        item["hotkey"] = ""
    disable_triggers({"x": copy})
    return copy


def duplicate_button_data(data):
    """Safe copy of a button, ready to be placed in the grid."""
    duplicate = clear_hotkeys(data)
    duplicate["name"] = f"{data.get('name', 'Bouton')} (copie)"
    return duplicate


def search_buttons(root_buttons, query):
    """Buttons and folders whose name, description, hotkey or a step value contains every word of
    `query`. Returns [(path, key, data)], names first."""
    words = str(query or "").casefold().split()
    if not words:
        return []
    results = []
    for path, key, data in walk(root_buttons):
        name = str(data.get("name", "")).casefold()
        parts = [name, str(data.get("description", "")), str(data.get("hotkey", ""))]
        for step in data.get("steps") or []:
            if isinstance(step, dict):
                parts.append(str(step.get("action", "")))
        haystack = " ".join(parts).casefold()
        if all(word in haystack for word in words):
            results.append((0 if all(word in name for word in words) else 1, path, key, data))
    results.sort(key=lambda item: (item[0], str(item[3].get("name", "")).casefold()))
    return [(path, key, data) for _rank, path, key, data in results]


def remap_tree(buttons, old_columns, rows, columns, overflow, path=()):
    """Recomputes the slots after a grid change, recursively.

    Returns the new dictionary; buttons that no longer fit are added to `overflow`
    as (old_index, path, data)."""
    remapped = {}
    for key, data in buttons.items():
        try:
            old_index = int(key)
        except ValueError:
            remapped[key] = data
            continue
        row, col = divmod(old_index, old_columns)
        if row < rows and col < columns:
            new_index = row * columns + col
            if is_folder(data):
                data["children"] = remap_tree(
                    data.get("children", {}), old_columns, rows, columns,
                    overflow, tuple(path) + (str(new_index),)
                )
            remapped[str(new_index)] = data
        else:
            overflow.append((old_index, tuple(path), data))
    return remapped


# ------------------------------------------------------------
# Export / import of a single folder
# ------------------------------------------------------------

FOLDER_FORMAT = "streamdeck-maison-folder"


def export_folder_payload(folder, rows, columns, app_name="StreamDeck Emkytods", version=""):
    """Content of a folder export file (the folder and everything in it)."""
    if not is_folder(folder):
        raise ValueError("Ce bouton n'est pas un dossier.")
    return {
        "format": FOLDER_FORMAT,
        "app": app_name,
        "version": version,
        "rows": rows,
        "columns": columns,
        "folder": deepcopy(folder),
    }


def prepare_import(payload, rows, columns, existing_hotkeys, normalize_hotkey, current_depth=0):
    """Validates an export file and prepares the folder to insert.

    - repositions the slots if the exported grid has a different number of columns
    - removes hotkeys already used elsewhere (or duplicated in the folder)
    Returns (folder, overflow, removed_hotkeys); `overflow` = list of (old_index,
    relative_path, data) for buttons that no longer fit. ValueError if the file is invalid
    or too deep."""
    if not isinstance(payload, dict) or payload.get("format") != FOLDER_FORMAT \
            or not is_folder(payload.get("folder")):
        raise ValueError("Ce fichier n'est pas un export de dossier StreamDeck Emkytods.")
    folder = deepcopy(payload["folder"])
    if not isinstance(folder.get("children"), dict):
        folder["children"] = {}

    if current_depth + depth_of_subtree(folder) > MAX_DEPTH:
        raise ValueError(f"Ce dossier est trop profond (maximum {MAX_DEPTH} niveaux au total).")

    def bounded(value, default):
        try:
            return max(1, min(20, int(value)))
        except (TypeError, ValueError):
            return default

    old_columns = bounded(payload.get("columns"), columns)
    overflow = []
    if old_columns != columns or bounded(payload.get("rows"), rows) > rows:
        folder["children"] = remap_tree(folder["children"], old_columns, rows, columns, overflow)

    used = set(existing_hotkeys)
    removed = 0
    for _path, _key, data in walk({"x": folder}):
        if is_folder(data):
            data["hotkey"] = ""
            continue
        hotkey = normalize_hotkey(data.get("hotkey", ""))
        if not hotkey:
            continue
        if hotkey in used:
            data["hotkey"] = ""
            removed += 1
        else:
            used.add(hotkey)
    return folder, overflow, removed


# ------------------------------------------------------------
# Folder password
# ------------------------------------------------------------

PASSWORD_ITERATIONS = 150_000


def hash_password(password, salt=None):
    """PBKDF2 hash "pbkdf2$iterations$salt$hash" (the password is never stored)."""
    import hashlib
    import os

    salt = salt if salt is not None else os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", str(password).encode("utf-8"), salt, PASSWORD_ITERATIONS)
    return f"pbkdf2${PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    import hashlib
    import hmac

    try:
        scheme, iterations, salt, digest = str(stored).split("$")
        if scheme != "pbkdf2":
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256", str(password).encode("utf-8"), bytes.fromhex(salt), int(iterations)
        )
        return hmac.compare_digest(candidate.hex(), digest)
    except (ValueError, TypeError):
        return False


def is_locked(data):
    return is_folder(data) and bool(data.get("password"))


def locked_on_path(root_buttons, path, unlocked):
    """First locked folder (path, data) along `path` that is not unlocked."""
    node = root_buttons
    walked = []
    for key in path:
        entry = node.get(str(key)) if isinstance(node, dict) else None
        if not is_folder(entry):
            return None
        walked.append(str(key))
        if is_locked(entry) and tuple(walked) not in unlocked:
            return tuple(walked), entry
        node = entry.get("children", {})
    return None
