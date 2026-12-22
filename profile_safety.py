"""Simple tools to assess profiles before some operations."""

from folders import is_folder, walk


RISKY_ACTION_TYPES = {
    "program",
    "script",
    "powershell_command",
    "kill_process",
    "power",
}


def count_risky_steps(profile):
    """Counts the steps that run code or act on the system."""
    if not isinstance(profile, dict):
        return 0

    total = 0
    for _path, _key, data in walk(profile.get("buttons", {})):
        if is_folder(data):
            continue
        for step in data.get("steps") or [data]:
            if isinstance(step, dict) and step.get("action_type") in RISKY_ACTION_TYPES:
                total += 1
    return total
