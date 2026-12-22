"""Editor for a button's automatic triggers (section of the configuration window)."""
import tkinter as tk

import customtkinter as ctk

from theme import T

import i18n
import triggers as trigger_logic
from ui_widgets import pick_screen_region, set_entry_text, watch_entry

DAY_CODES = ("lun", "mar", "mer", "jeu", "ven", "sam", "dim")
DAY_LETTERS = ("L", "M", "M", "J", "V", "S", "D")
FIELD_HINTS = {
    "process": "Nom du programme (ex : chrome ou chrome.exe)",
    "window": "Partie du titre de la fenêtre (ex : Photoshop)",
}


class TriggerListEditor(ctk.CTkFrame):
    def __init__(self, parent, triggers=None, window=None):
        super().__init__(parent, fg_color="transparent")
        self.window = window
        self.triggers = [dict(item) for item in (triggers or [])]
        self.cards = []
        self.hints = {}

        ctk.CTkLabel(
            self, text="Déclencheurs automatiques (optionnel)", anchor="w",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(fill="x", padx=35, pady=(15, 0))
        ctk.CTkLabel(
            self,
            text="Lance ce bouton tout seul : à une heure, à une date, à intervalle régulier, "
                 "au démarrage, ou quand un programme / une fenêtre s'ouvre.",
            anchor="w", justify="left", wraplength=690, text_color=T("#9CA3AF", "text"),
            font=ctk.CTkFont(size=11)
        ).pack(fill="x", padx=35, pady=(0, 6))
        self.container = ctk.CTkFrame(self, fg_color="transparent", height=0)  # empty = no height (200 px by default)
        self.container.pack(fill="x", padx=35)

        self.choices = {i18n.tr(label): kind for kind, label in trigger_logic.TRIGGER_TYPES.items()}
        placeholder = i18n.tr("＋ Ajouter un déclencheur…")
        self.menu = ctk.CTkOptionMenu(
            self, values=[placeholder] + list(self.choices), width=300, height=30,
            command=self.add_trigger
        )
        self.menu.set(placeholder)
        self.menu.pack(anchor="w", padx=35, pady=(6, 0))
        self.warning = ctk.CTkLabel(
            self, text="", anchor="w", justify="left", wraplength=690, text_color=T("#FBBF24", "text"),
            font=ctk.CTkFont(size=11)
        )
        self.warning.pack(fill="x", padx=35, pady=(2, 6))
        self.rebuild()

    # ---------------------------------------------------------

    def add_trigger(self, label):
        kind = self.choices.get(label)
        self.menu.set(i18n.tr("＋ Ajouter un déclencheur…"))
        if kind:
            self.triggers.append(trigger_logic.new_trigger(kind))
            self.rebuild()

    def remove_trigger(self, index):
        self.triggers.pop(index)
        self.rebuild()

    def rebuild(self):
        for card in self.cards:
            card.destroy()
        self.cards, self.hints = [], {}
        for index in range(len(self.triggers)):
            card = ctk.CTkFrame(self.container, fg_color=T("#1F2937"), corner_radius=10)
            card.pack(fill="x", pady=4)
            self.cards.append(card)
            self.fill_card(index)
        self.warning.configure(
            text="⚠ Ce bouton se lancera sans que tu appuies dessus : vérifie que sa séquence "
                 "est sûre (programmes, fermeture, alimentation…). Les déclencheurs se coupent "
                 "tous d'un coup dans les paramètres."
            if self.triggers else ""
        )

    def _store(self, trigger, key, reset_done=False):
        def callback(text):
            trigger[key] = text.strip()
            if reset_done:
                trigger.pop("done", None)  # date changed: the trigger can fire again
            self.update_hint(trigger)
        return callback

    def fill_card(self, index):
        trigger = self.triggers[index]
        card = self.cards[index]
        kind = trigger.get("type", "daily")

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=(10, 2))
        ctk.CTkLabel(
            header, text="⏰ " + trigger_logic.TRIGGER_TYPES.get(kind, kind),
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(side="left")
        ctk.CTkButton(
            header, text="🗑", width=32, height=28, fg_color=T("#7F1D1D"), hover_color=T("#991B1B"),
            command=lambda i=index: self.remove_trigger(i)
        ).pack(side="right")
        active = tk.BooleanVar(value=bool(trigger.get("enabled", True)))
        ctk.CTkCheckBox(
            header, text="Actif", variable=active, width=60,
            command=lambda t=trigger, v=active: t.__setitem__("enabled", v.get())
        ).pack(side="right", padx=(0, 12))

        body = ctk.CTkFrame(card, fg_color="transparent", height=0)  # empty = no height
        body.pack(fill="x", padx=12)

        def entry(label, key, width, hint="", reset_done=False):
            row = ctk.CTkFrame(body, fg_color="transparent")
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=label, text_color=T("#D1D5DB", "text"), width=110, anchor="w").pack(side="left")
            field = ctk.CTkEntry(row, width=width, height=30, placeholder_text=hint)
            field.pack(side="left", fill="x" if width > 300 else None, expand=width > 300)
            set_entry_text(field, str(trigger.get(key, "")))
            watch_entry(field, self._store(trigger, key, reset_done))

        if kind == "daily":
            entry("Heure", "time", 90, "08:30")
            self.build_days(body, trigger)
        elif kind == "once":
            entry("Date", "date", 130, "2026-12-25", reset_done=True)
            entry("Heure", "time", 90, "08:30", reset_done=True)
        elif kind == "interval":
            entry("Toutes les", "minutes", 90, "30")
            ctk.CTkLabel(body, text="minutes (premier lancement après ce délai)", anchor="w",
                         text_color=T("#6B7280", "text"), font=ctk.CTkFont(size=10)).pack(fill="x")
        elif kind == "startup":
            ctk.CTkLabel(body, text="Se lance quelques secondes après l'ouverture de StreamDeck Emkytods.",
                         anchor="w", text_color=T("#9CA3AF", "text"), font=ctk.CTkFont(size=11)).pack(fill="x")
        elif kind == "process":
            entry("Programme", "name", 360, FIELD_HINTS["process"])
            ctk.CTkLabel(body, text="Se lance quand le programme s'ouvre (pas pour ceux déjà ouverts au démarrage).",
                         anchor="w", text_color=T("#6B7280", "text"), font=ctk.CTkFont(size=10)).pack(fill="x")
        elif kind == "window":
            entry("Titre", "title", 360, FIELD_HINTS["window"])
        elif kind == "sound":
            entry("Sensibilité (%)", "sensitivity", 90, "2")
            ctk.CTkLabel(body, text="Se lance quand un son démarre après un silence (haut-parleurs par défaut). "
                                    "Plus le nombre est bas, plus c'est sensible ; vide = 2.",
                         anchor="w", justify="left", wraplength=620, text_color=T("#6B7280", "text"),
                         font=ctk.CTkFont(size=10)).pack(fill="x")
        elif kind == "clipboard":
            entry("Contient", "contains", 360, "Vide = n'importe quel texte copié")
            ctk.CTkLabel(body, text="Se lance chaque fois que tu copies un nouveau texte (le contenu déjà "
                                    "présent au démarrage est ignoré). Le texte copié est lisible dans la "
                                    "macro avec {presse-papiers}.",
                         anchor="w", justify="left", wraplength=620, text_color=T("#6B7280", "text"),
                         font=ctk.CTkFont(size=10)).pack(fill="x")
        elif kind == "text":
            entry("Texte", "text", 360, "Texte à surveiller (ex : Erreur)")
            self.build_region_row(body, trigger)
            ctk.CTkLabel(body, text="L'écran est lu (OCR) toutes les 3 secondes : une zone précise est plus "
                                    "rapide et plus fiable. Nécessite Tesseract.",
                         anchor="w", justify="left", wraplength=620, text_color=T("#6B7280", "text"),
                         font=ctk.CTkFont(size=10)).pack(fill="x")

        hint = ctk.CTkLabel(card, text="", anchor="w", justify="left", wraplength=640,
                            font=ctk.CTkFont(size=11))
        hint.pack(fill="x", padx=12, pady=(2, 10))
        self.hints[index] = hint
        self.update_hint(trigger)

    def build_region_row(self, body, trigger):
        row = ctk.CTkFrame(body, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Zone", text_color=T("#D1D5DB", "text"), width=110, anchor="w").pack(side="left")
        field = ctk.CTkEntry(row, width=230, height=30, placeholder_text="vide = tout l'écran")
        field.pack(side="left")
        set_entry_text(field, str(trigger.get("region", "")))
        watch_entry(field, self._store(trigger, "region"))

        def draw():
            def done(region):
                if region:
                    text = "{},{},{},{}".format(*region)
                    set_entry_text(field, text)
                    trigger["region"] = text
                    self.update_hint(trigger)
            if self.window is not None:
                pick_screen_region(self.window, done)

        ctk.CTkButton(row, text="🎯 Dessiner", width=100, height=30, command=draw).pack(
            side="left", padx=(6, 0)
        )

    def build_days(self, body, trigger):
        selected = set()
        try:
            from detection import parse_days
            selected = parse_days(trigger.get("days", ""))
        except ValueError:
            pass
        row = ctk.CTkFrame(body, fg_color="transparent")
        row.pack(fill="x", pady=2)
        ctk.CTkLabel(row, text="Jours", text_color=T("#D1D5DB", "text"), width=110, anchor="w").pack(side="left")
        variables = []

        def update():
            chosen = [DAY_CODES[i] for i, var in enumerate(variables) if var.get()]
            # none or all days checked = every day (empty field)
            trigger["days"] = "" if len(chosen) in (0, 7) else ",".join(chosen)
            self.update_hint(trigger)

        for position, letter in enumerate(DAY_LETTERS):
            variable = tk.BooleanVar(value=(not selected) or position in selected)
            variables.append(variable)
            ctk.CTkCheckBox(
                row, text=letter, variable=variable, width=44, checkbox_width=18,
                checkbox_height=18, command=update
            ).pack(side="left")

    def update_hint(self, trigger):
        try:
            index = next(i for i, other in enumerate(self.triggers) if other is trigger)
        except StopIteration:
            return
        label = self.hints.get(index)
        if label is None:
            return
        try:
            error = trigger_logic.validate_trigger(trigger)
            if error:
                label.configure(text=f"⚠ {error[0].upper()}{error[1:]}", text_color=T("#FBBF24", "text"))
            else:
                label.configure(text=f"✔ {trigger_logic.describe(trigger)}", text_color=T("#4ADE80", "text"))
        except tk.TclError:
            pass

    def collect(self):
        """(triggers, error message or None)."""
        for number, trigger in enumerate(self.triggers, start=1):
            error = trigger_logic.validate_trigger(trigger)
            if error:
                return None, f"Déclencheur {number} : {error}."
        return [dict(trigger) for trigger in self.triggers], None
