"""Execution log export (text or CSV)."""
import csv
import io

LEVEL_NAMES = {"info": "info", "warning": "avertissement", "error": "erreur"}


def entry_stamp(entry):
    """Full date and time if available, otherwise the time only."""
    return entry.get("datetime") or entry.get("timestamp", "")


def to_text(entries):
    lines = []
    for entry in entries:
        level = entry.get("level", "info")
        marker = "" if level == "info" else f" ({LEVEL_NAMES.get(level, level)})"
        lines.append(f"[{entry_stamp(entry)}]{marker} {entry.get('message', '')}")
    return "\n".join(lines) + ("\n" if lines else "")


def to_csv(entries):
    """Semicolon-separated CSV (opens directly in French Excel)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerow(["date_heure", "niveau", "message"])
    for entry in entries:
        writer.writerow([
            entry_stamp(entry),
            LEVEL_NAMES.get(entry.get("level", "info"), entry.get("level", "info")),
            entry.get("message", ""),
        ])
    return buffer.getvalue()


def export(entries, path):
    """Writes the log: .csv -> CSV, otherwise text. Returns the number of entries."""
    content = to_csv(entries) if str(path).lower().endswith(".csv") else to_text(entries)
    # utf-8 with BOM: Excel and Notepad display accents correctly
    with open(path, "w", encoding="utf-8-sig", newline="") as file:
        file.write(content)
    return len(entries)
