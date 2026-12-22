"""Builds the status text shown in the main window."""


def status_text(count, folders, in_folder, total, profile_dirty=False):
    """Main status text of the grid."""
    details = f"{count} bouton(s)"
    if folders:
        details += f", {folders} dossier(s)"
    where = "ici" if in_folder else "configuré(s)"
    text = f"● Système prêt  |  {details} {where}"
    if profile_dirty:
        text += "  |  ⚠ profil non sauvegardé"
    if in_folder or folders:
        text += f"  ({total} au total)"
    return text
