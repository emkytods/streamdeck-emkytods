# -*- coding: utf-8 -*-
"""English: detailed error messages (validation of steps, triggers, detections...).

Messages without a variable value are in ERRORS (key = exact French text); those containing
values are patterns in ERROR_PATTERNS. Each entry also exists with a capital first letter
(the interface hints show a warning sign followed by the message)."""
import re

import i18n

ERRORS = {
    # --- detection (image, text, colour, sound, schedules)
    "la zone doit respecter le format x,y,largeur,hauteur (ex : 100,200,800,600)":
        "the region must use the format x,y,width,height (e.g. 100,200,800,600)",
    "la largeur et la hauteur de la zone doivent être positives":
        "the region's width and height must be positive",
    "la précision doit être un nombre en % (ex : 85)": "the precision must be a percentage (e.g. 85)",
    "la couleur doit être au format #RRGGBB (ex : #FF0000) ou r,g,b":
        "the color must use the format #RRGGBB (e.g. #FF0000) or r,g,b",
    "le nombre minimal de pixels doit être un entier": "the minimum pixel count must be a whole number",
    "le nombre minimal de pixels doit valoir au moins 1": "the minimum pixel count must be at least 1",
    "l'écran choisi n'existe pas": "the chosen screen does not exist",
    "l'heure doit respecter le format HH:MM (ex : 08:30)": "the time must use the format HH:MM (e.g. 08:30)",
    "jours invalides (ex : lun-ven, sam,dim)":
        "invalid days (use the French day codes, e.g. lun-ven, sam,dim)",
    "indique un horaire (ex : 08:00-18:00 ou lun-ven 08:00-18:00)":
        "enter a time range (e.g. 08:00-18:00 or lun-ven 08:00-18:00)",
    "la sensibilité doit être un nombre en % (ex : 2)": "the sensitivity must be a percentage (e.g. 2)",
    "la sensibilité doit être comprise entre 0,1 et 100 %": "the sensitivity must be between 0.1 and 100%",
    # --- system actions
    "la commande est vide": "the command is empty",
    "l'adresse doit commencer par http:// ou https://.": "the address must start with http:// or https://.",
    "site ouvert": "website opened",
    "le titre de la fenêtre est vide": "the window title is empty",
    "l'écran sélectionné n'existe plus.": "the selected screen no longer exists.",
    "la zone doit respecter le format x,y,largeur,hauteur.": "the region must use the format x,y,width,height.",
    "nom de processus vide": "empty process name",
    "la position doit respecter le format x,y (ex : 1200,540)": "the position must use the format x,y (e.g. 1200,540)",
    "le nombre de crans doit être un nombre entier (ex : 3)": "the number of notches must be a whole number (e.g. 3)",
    "le message de la notification est vide": "the notification message is empty",
    "le texte à lire est vide": "the text to read is empty",
    "la source et la destination sont obligatoires": "the source and the destination are required",
    "indique une durée (ex : 2-5 pour 2 à 5 secondes)": "enter a duration (e.g. 2-5 for 2 to 5 seconds)",
    "la durée doit aller de 0 à 3600 s, avec minimum ≤ maximum":
        "the duration must range from 0 to 3600 s, with minimum ≤ maximum",
    "seuls les fichiers .wav sont pris en charge": "only .wav files are supported",
    "l'intervalle minimum est de 10 ms": "the minimum interval is 10 ms",
    "la distance doit être un nombre de pixels (ex : 200)": "the distance must be a number of pixels (e.g. 200)",
    "l'angle doit être un nombre de degrés (ex : 45, -90)": "the angle must be a number of degrees (e.g. 45, -90)",
    "la durée du déplacement ne peut pas dépasser 10 s": "the movement duration cannot exceed 10 s",
    "la durée du glissement ne peut pas dépasser 10 s": "the drag duration cannot exceed 10 s",
    "le glisser-déposer doit respecter le format x1,y1 > x2,y2 (ex : 400,300 > 900,300)":
        "the drag and drop must use the format x1,y1 > x2,y2 (e.g. 400,300 > 900,300)",
    # --- macro flow (variables, loops)
    "« répéter au plus » doit valoir au moins 1": "“Repeat at most” must be at least 1",
    "indique le nombre de répétitions (0 = jusqu'à l'arrêt de la macro)":
        "enter the number of repetitions (0 = until the macro is stopped)",
    "les blocs ont besoin de la séquence complète": "blocks need the full sequence",
    # --- triggers
    "la date doit respecter le format AAAA-MM-JJ (ex : 2026-12-25)":
        "the date must use the format YYYY-MM-DD (e.g. 2026-12-25)",
    "l'intervalle doit être un nombre de minutes": "the interval must be a number of minutes",
    "l'intervalle doit être compris entre 1 minute et 24 h (1440)":
        "the interval must be between 1 minute and 24 h (1440)",
    "indique le nom du programme (ex : chrome)": "enter the program name (e.g. chrome)",
    "indique une partie du titre de la fenêtre": "enter part of the window title",
    "indique le texte à surveiller": "enter the text to watch for",
    "type de déclencheur inconnu": "unknown trigger type",
    # --- knobs and sliders
    "le pas de la molette doit être un nombre entier (ex : 2)": "the knob step must be a whole number (e.g. 2)",
    "le pas de la molette doit être compris entre 1 et 100": "the knob step must be between 1 and 100",
    "mode de molette inconnu": "unknown knob mode",
    "mode de curseur inconnu": "unknown slider mode",
    "réglage de la luminosité indisponible (écran externe ou ordinateur fixe)":
        "brightness control unavailable (external screen or desktop computer)",
}

# labels inserted into messages ("{label} invalide")
LABELS = {
    "La durée": "The duration", "La durée minimale": "The minimum duration",
    "le nombre de répétitions": "the number of repetitions", "le pas de la molette": "the knob step",
    "La durée maximale": "The maximum duration",
}


def _capitalize(text):
    return text[:1].upper() + text[1:]


def _pattern(regex, template):
    """Pattern accepted with or without a capital first letter; captured values are translated."""
    first = regex[0]
    ci = f"[{first.lower()}{first.upper()}]{regex[1:]}" if first.isalpha() else regex

    def convert(match):
        groups = [i18n.tr(group) if group and i18n._FRENCH_HINT.search(group) else group
                  for group in match.groups()]
        text = template.format(*groups)
        return _capitalize(text) if match.group(0)[:1].isupper() else text
    return ci, convert


ERROR_PATTERNS = [_pattern(regex, template) for regex, template in [
    (r"la précision doit être comprise entre (\d+) et 100 %", "the precision must be between {0} and 100%"),
    (r"image illisible : (.*)", "unreadable image: {0}"),
    (r"l'image \((\d+)×(\d+)\) est plus grande que la zone recherchée \((\d+)×(\d+)\)",
     "the image ({0}×{1}) is larger than the search region ({2}×{3})"),
    (r"type de détection inconnu : (.*)", "unknown detection type: {0}"),
    (r"programme introuvable : (.*)", "program not found: {0}"),
    (r"source introuvable : (.*)", "source not found: {0}"),
    (r"fichier son introuvable : (.*)", "sound file not found: {0}"),
    (r"transformation inconnue : (.*)", "unknown transformation: {0}"),
    (r"la position (-?\d+),(-?\d+) est en dehors des écrans \(x de (-?\d+) à (-?\d+), y de (-?\d+) à (-?\d+)\)",
     "the position {0},{1} is outside the screens (x from {2} to {3}, y from {4} to {5})"),
    (r"le nombre de crans doit être compris entre 1 et (\d+)", "the number of notches must be between 1 and {0}"),
    (r"la distance doit être comprise entre 1 et (\d+) pixels", "the distance must be between 1 and {0} pixels"),
    (r"(.*) invalide \(exemples : 100 ms, 0\.5 s, 2 min\)", "{0} is invalid (examples: 100 ms, 0.5 s, 2 min)"),
    (r"la variable « (.*) » contient du texte, pas un nombre \(utilise « Variable texte > Extraire le nombre »\)",
     "the variable “{0}” contains text, not a number (use “Text variable > Extract the number”)"),
    (r"le nom de variable « (.*) » est invalide \(lettres, chiffres et _ ; ex : n, essais, chrono\)",
     "the variable name “{0}” is invalid (letters, digits and _ ; e.g. n, tries, chrono)"),
    (r"(.*) manquant", "{0} is missing"),
    (r"(.*) invalide \(nombre attendu\)", "{0} is invalid (a number is expected)"),
    (r"(.*) invalide \(numéro d'étape attendu\)", "{0} is invalid (a step number is expected)"),
    (r"(.*) doit être compris entre 1 et (\d+)", "{0} must be between 1 and {1}"),
    (r"le nombre de répétitions doit être compris entre 0 et (\d+)",
     "the number of repetitions must be between 0 and {0}"),
    (r"aucun nombre trouvé dans « (.*) »", "no number found in “{0}”"),
    (r"étape de contrôle inconnue : (.*)", "unknown control step: {0}"),
    (r"étape (\d+) : (.*)", "step {0}: {1}"),
    (r"⛓ Chaîne : (\d+) étape\(s\) — ⏺ Enregistrer, puis retouche ici", "⛓ Chain: {0} step(s) — ⏺ Record, then fine-tune here"),
    (r"(\d+) étape\(s\)", "{0} step(s)"),
    (r"(\d+) étapes sélectionnées — copier, couper, dupliquer ou supprimer agit sur toute la sélection\.",
     "{0} steps selected — copy, cut, duplicate or delete applies to the whole selection."),
    (r"GIF illisible : (.*)", "unreadable GIF: {0}"),
    (r"fichier illisible : (.*)", "unreadable file: {0}"),
    (r"Molette « (.*) » : (.*)", "Knob “{0}”: {1}"),
    (r"Curseur « (.*) » : (.*)", "Slider “{0}”: {1}"),
    (r"Luminosité à (\d+) %", "Brightness at {0}%"),
    (r"Quand le presse-papiers change et contient « (.*) »", "When the clipboard changes and contains “{0}”"),
    (r"(\d+) variable\(s\) globale\(s\) exportée\(s\)", "{0} global variable(s) exported"),
    (r"(\d+) variable\(s\) globale\(s\) importée\(s\) \((\d+) entrée\(s\) ignorée\(s\)\)",
     "{0} global variable(s) imported ({1} entry(ies) ignored)"),
    (r"(\d+) variable\(s\) globale\(s\) importée\(s\)", "{0} global variable(s) imported"),
    (r"(\d+) variable\(s\) existent déjà avec une autre valeur \((.*)\)\.\n\nLes remplacer par celles du fichier \?",
     "{0} variable(s) already exist with a different value ({1}).\n\nReplace them with the ones from the file?"),
]]


def _all_errors():
    table = dict(ERRORS)
    table.update(LABELS)
    table.update({_capitalize(fr): _capitalize(en) for fr, en in ERRORS.items()})
    # messages are often followed by a full stop
    for fr, en in list(table.items()):
        if not fr.endswith("."):
            table.setdefault(fr + ".", en + ".")
    return table


TEXTS = _all_errors()
