# -*- coding: utf-8 -*-
"""English: texts (i18n_en_texts), action catalog (i18n_en_catalog) and message patterns."""
import i18n
from i18n_en_catalog import CATALOG
from i18n_en_errors import ERROR_PATTERNS, TEXTS as ERROR_TEXTS
from i18n_en_texts import TEXTS

TEXTS = {**TEXTS, **{key: value for key, value in ERROR_TEXTS.items() if key not in TEXTS}}

CONDITIONS = {
    "l'image est visible": "the image is visible", "l'image n'est pas visible": "the image is not visible",
    "le texte est visible": "the text is visible", "le texte n'est pas visible": "the text is not visible",
    "la couleur est visible": "the color is visible", "la couleur n'est pas visible": "the color is not visible",
    "la fenêtre est ouverte": "the window is open", "la fenêtre n'est pas ouverte": "the window is not open",
    "le programme est lancé": "the program is running", "le programme n'est pas lancé": "the program is not running",
    "un son est joué": "a sound is playing", "aucun son n'est joué": "no sound is playing",
    "le presse-papiers contient le texte": "the clipboard contains the text",
    "le presse-papiers ne contient pas le texte": "the clipboard does not contain the text",
    "l'horaire correspond": "the time matches", "l'horaire ne correspond pas": "the time does not match",
}
TEXT_COMPARE = {"contient": "contains", "ne contient pas": "does not contain", "commence par": "starts with",
                "finit par": "ends with", "= (texte)": "= (text)"}


def _status(match):
    buttons, folders, where, dirty, total = match.groups()
    text = f"● System ready  |  {buttons} button(s)"
    if folders:
        text += f", {folders} folder(s)"
    text += " here" if where == "ici" else " configured"
    if dirty:
        text += "  |  ⚠ profile not saved"
    if total:
        text += f"  ({total} in total)"
    return text


def _slot(match):
    number, where = match.groups()
    return f"Slot #{number}  •  " + where.replace("Accueil", "Home")


def _condition(prefix_fr, prefix_en):
    def convert(match):
        condition = match.group(1)
        for fr, en in list(CONDITIONS.items()) + list(TEXT_COMPARE.items()):
            condition = condition.replace(fr, en)
        return f"✔ {prefix_en} {condition}"
    return convert


def _import_done(match):
    name, notes = match.groups()
    text = f"● Folder “{name}” imported"
    if notes:
        parts = []
        for note in notes.split(", "):
            note = note.replace("raccourci(s) déjà utilisé(s) retiré(s)", "shortcut(s) already in use removed")
            note = note.replace("déclencheur(s) automatique(s) désactivé(s)", "automatic trigger(s) disabled")
            note = note.replace("bouton(s) archivé(s) faute de place", "button(s) archived for lack of space")
            parts.append(note)
        text += " (" + ", ".join(parts) + ")"
    return text


PATTERNS = [
    (r"● Système prêt  \|  (\d+) bouton\(s\)(?:, (\d+) dossier\(s\))? (ici|configuré\(s\))(  \|  ⚠ profil non sauvegardé)?(?:  \((\d+) au total\))?", _status),
    (r"Emplacement #(\d+)  •  (.*)", _slot),
    (r"● Profil « (.*) » chargé", "● Profile “{0}” loaded"),
    (r"● Profil « (.*) » exporté", "● Profile “{0}” exported"),
    (r"● Profil renommé en « (.*) »", "● Profile renamed to “{0}”"),
    (r"Supprimer « (.*) » \?", "Delete “{0}”?"),
    (r"Supprimer le profil « (.*) » \?(.*)", "Delete the profile “{0}”?{1}"),
    (r"Supprimer définitivement « (.*) » des archives \?", "Permanently delete “{0}” from the archives?"),
    (r"Supprimer le dossier « (.*) » et les (\d+) bouton\(s\) qu'il contient \?\n\n\(Tu peux aussi l'archiver pour le garder de côté\.\)",
     "Delete the folder “{0}” and the {1} button(s) it contains?\n\n(You can also archive it to keep it aside.)"),
    (r"● Dossier « (.*) » exporté \((\d+) bouton\(s\)\)", "● Folder “{0}” exported ({1} button(s))"),
    (r"● Dossier « (.*) » importé(?: \((.*)\))?", _import_done),
    (r"● (\d+) bouton\(s\) créé\(s\) à partir des fichiers déposés", "● {0} button(s) created from the dropped files"),
    (r"● « (.*) » rangé dans « (.*) »", "● “{0}” moved into “{1}”"),
    (r"● « (.*) » déplacé vers le dossier parent", "● “{0}” moved to the parent folder"),
    (r"● Bouton dupliqué à l'emplacement #(\d+)", "● Button duplicated at slot #{0}"),
    (r"Mot de passe du dossier « (.*) » :", "Password of the folder “{0}”:"),
    (r"Mot de passe pour modifier « (.*) » :", "Password to edit “{0}”:"),
    (r"⚠ Le profil « (.*) » a des modifications non sauvegardées\. Clique sur « Sauvegarder les profils » pour les garder\.",
     "⚠ The profile “{0}” has unsaved changes. Click “Save profiles” to keep them."),
    (r"✔ Le profil « (.*) » est à jour \(tout est sauvegardé\)\.", "✔ The profile “{0}” is up to date (everything is saved)."),
    (r"Nom de la copie de « (.*) » :", "Name of the copy of “{0}”:"),
    (r"Nouveau nom pour « (.*) » :", "New name for “{0}”:"),
    (r"Les dossiers ne peuvent pas dépasser (\d+) niveaux\.", "Folders cannot go deeper than {0} levels."),
    (r"Le dossier « (.*) » n'a plus d'emplacement libre\.", "The folder “{0}” has no free slot left."),
    (r"Retour vers : (.*)", "Back to: {0}"),
    (r"✔ Répète (\d+) fois", "✔ Repeats {0} times"),
    (r"✔ Si (.*)", _condition("Si", "If")),
    (r"✔ Tant que (.*)", _condition("Tant que", "While")),
    (r"✔ Chaque jour à (\S+)", "✔ Every day at {0}"),
    (r"✔ Le (\S+) à (\S+)", "✔ On {0} at {1}"),
    (r"✔ Toutes les (\S+) min", "✔ Every {0} min"),
    (r"✔ Au démarrage", "✔ At startup"),
    (r"✔ Quand « (.*) » se lance", "✔ When “{0}” starts"),
    (r"✔ Quand un son est joué", "✔ When a sound plays"),
    (r"✔ Quand le texte « (.*) » apparaît à l'écran", "✔ When the text “{0}” appears on screen"),
    (r"✔ Quand une fenêtre « (.*) » s'ouvre", "✔ When a window “{0}” opens"),
    (r"Début de la macro « (.*) »", "Macro “{0}” started"),
    (r"Fin de la macro « (.*) »(.*)", "Macro “{0}” finished{1}"),
    (r"Exécuté : (.*)", "Executed: {0}"),
    (r"Macro « (.*) » interrompue : (.*)", "Macro “{0}” interrupted: {1}"),
    (r"Déclencheur automatique : « (.*) » \((.*)\)", "Automatic trigger: “{0}” ({1})"),
    (r"(\d+) entrée\(s\) enregistrée\(s\) dans :\n(.*)", "{0} entry(ies) saved to:\n{1}"),
    (r"Déclencheur (\d+) : (.*)", "Trigger {0}: {1}"),
    *ERROR_PATTERNS,
    (r"(✔|⚠|●|•) (.+)", lambda match: f"{match.group(1)} {i18n.tr(match.group(2))}"),
]
