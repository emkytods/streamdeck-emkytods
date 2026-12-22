"""Editor of the step sequence of a button.

One "card" per step:  [no.] [Action] [mode]            [up] [down] [Test] [delete]
                      short description
                      value (with "Browse..." / "Pick on screen" when useful)
                      extra fields, advanced options folded
                      live check

Only the modified card is rebuilt (not the whole list): smoother."""
import copy
import os
import re
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

import customtkinter as ctk

from theme import T

import i18n
import tas_ops
import user_actions
import user_actions_dialog

from action_catalog import (
    FIELD_DEFINITIONS,
    action_definition,
    action_has_modes,
    action_label,
    action_needs_value,
    action_value_optional,
)
from detection import parse_color
from macro_flow import (
    BLOCK_STARTERS,
    BLOCK_TYPES,
    ALL_COMPARATORS,
    CONDITION_KINDS,
    CONDITION_LINKS,
    CONDITION_STARTERS,
    CONTROL_TYPES,
    block_depths,
    block_errors,
    condition_chain,
    describe_chain,
    describe_condition,
    parse_duration,
)
from ui_widgets import (
    Collapsible,
    PathField,
    capture_cursor_after,
    capture_screen_image,
    identify_screens,
    open_action_picker,
    DurationField,
    split_duration,
    pick_screen_color,
    pick_screen_point,
    pick_screen_region,
    record_actions,
    set_entry_text,
    watch_entry,
)

DEFAULT_MODE_LABELS = {"enable": "Activer", "disable": "Désactiver", "toggle": "Basculer"}

# Detection types (image, text, colour, window): "Wait..." steps and block conditions
DETECT_TYPES = {
    "wait_image": "image", "wait_text": "text", "wait_color": "color", "wait_window": "window",
    "wait_process": "process", "wait_sound": "sound",
}
SCREEN_KINDS = ("image", "text", "color")  # search in the screen image (area + precision)
# kind -> (field label, hint, browse)
DETECT_VALUE_SPECS = {
    "image": ("Image à rechercher", "Chemin de l'image (.png, .jpg…)", "image"),
    "text": ("Texte à rechercher", "Exemple : Connexion réussie", None),
    "color": ("Couleur à rechercher", "#RRGGBB (ex : #00FF00)", None),
    "window": ("Titre de la fenêtre (une partie suffit)", "Exemple : Photoshop", None),
    "process": ("Nom du programme (une partie suffit)", "Exemple : chrome", None),
    "sound": ("Sensibilité en % (vide = 2)", "Plus le nombre est bas, plus c'est sensible", None),
    "clipboard": ("Texte à chercher dans le presse-papiers", "Exemple : http", None),
    "time": ("Horaire et / ou jours", "08:00-18:00  ou  lun-ven 08:00-18:00  ou  sam,dim", None),
    "variable": ("Valeur à comparer", "Nombre ou texte (ex : 3)", None),
}
PRECISION_HELP = {
    "image": [
        (95, "Très stricte : l'image doit être presque identique (même thème, même taille)."),
        (85, "Équilibrée (conseillée) : tolère de petites différences de couleur ou de lissage."),
        (70, "Souple : accepte des différences nettes, risque de fausses détections."),
        (0, "Très souple : à réserver à des cas particuliers."),
    ],
    "text": [
        (100, "Exacte : le texte doit être lu parfaitement par l'OCR."),
        (85, "Équilibrée (conseillée) : tolère 1 ou 2 fautes de lecture (« Valdier » = « Valider »)."),
        (70, "Souple : accepte des mots assez différents, risque de fausses détections."),
        (0, "Très souple : à réserver à des cas particuliers."),
    ],
    "color": [
        (100, "Exacte : seulement cette couleur précise."),
        (90, "Équilibrée (conseillée) : accepte de légères nuances (±10 %)."),
        (75, "Large : accepte des nuances franches de la même couleur."),
        (0, "Très large : presque toutes les teintes proches."),
    ],
}
STRIPE_COLORS = {"block": "#F59E0B", "detect": "#06B6D4"}
COMPACT_TYPES = {"block_else", "block_end", "block_break"}
BLOCK_INDENT = 26
DURATION_FIELD_UNITS = {"move_duration": "ms", "start_delay": "s", "interval": "ms", "duration": "s"}
RANGE_FIELD_UNITS = {"key_delay": "ms"}
LARGE_SEQUENCE = 120  # beyond this, the card view would be too slow: advanced editor required
TEXT_COMPARATOR_KEYS = ("contains", "not_contains", "equals_text", "starts", "ends")

VALUE_LABELS = {
    "wait": "Durée de l'attente",
    "comment": "Texte du repère",
    "wait_frames": "Images (ex : 3 ou 3@60)",
    "key_hold": "Touche, durée (ex : space, 250 ms)",
    "key_repeat": "Touche, nombre, intervalle (ex : a, 10, 50 ms)",
    "notify": "Message de la notification",
    "speak": "Texte à lire",
    "close_window": "Titre de la fenêtre (une partie suffit)",
    "file_operation": "Fichier ou dossier source",
    "wait_until": "Heure (HH:MM)",
    "text_variable": "Texte",
    "program": "Programme ou fichier à lancer",
    "powershell_command": "Commande PowerShell",
    "focus_window": "Titre de la fenêtre (une partie suffit)",
    "play_sound": "Fichier son .wav (vide = bip système)",
    "block_repeat": "Nombre de répétitions (0 = jusqu'à l'arrêt)",
    "open_url": "Adresse du site",
    "hotkey": "Raccourci clavier",
    "text": "Texte à écrire",
    "copy_text": "Texte à copier",
    "wait_image": "Image à attendre",
    "wait_text": "Texte à attendre",
    "wait_screen_change": "Pourcentage minimum changé",
    "wait_screen_stable": "Tolérance de changement %",
    "wait_file": "Fichier ou dossier à attendre",
    "kill_process": "Nom du programme à fermer",
    "mouse_click": "Position du clic",
    "mouse_goto": "Position de la souris",
    "mouse_goto_window": "Fenêtre et position relative",
    "mouse_drag": "Glisser-déposer (x1,y1 > x2,y2)",
    "key_down": "Touche enfoncée", "key_up": "Touche relâchée",
    "mouse_down": "Bouton de souris enfoncé", "mouse_up": "Bouton de souris relâché",
    "mouse_move": "Distance (pixels)",
    "mouse_move_game": "Distance (pixels)",
    "mouse_scroll": "Nombre de crans",
    "screenshot": "Où enregistrer la capture",
    "screen_record": "Où enregistrer la vidéo",
    "wait_sound_file": "Son à reconnaître (.wav)",
    "open_location": "Dossier à ouvrir",
    "message": "Message à afficher",
    "system_volume": "Pourcentage",
    "goto": "Numéro de l'étape",
    "counter": "Valeur",
    "if_variable": "Valeur à comparer",
}

DELAY_MAX = 300.0
PROGRAM_EXTRAS = ("arguments", "workdir", "admin", "fallback")


def default_mode(action_type):
    labels = action_definition(action_type).get("mode_labels", DEFAULT_MODE_LABELS)
    return next(iter(labels))


def new_step(action_type="program"):
    step = {"action_type": action_type, "action": "", "delay": 0, "continue_on_error": False}
    if action_has_modes(action_type):
        step["mode"] = default_mode(action_type)
    return step


def _format_number(value):
    try:
        return f"{float(str(value).replace(',', '.')):g}"
    except (TypeError, ValueError):
        return str(value or "0")


class StepListEditor(ctk.CTkFrame):
    """Editable list of steps. `steps` is copied; get the result with collect()."""

    def __init__(self, parent, app, window, steps, on_first_path=None):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.window = window
        self.on_first_path = on_first_path
        self.steps = [dict(step) for step in (steps or [])]
        for step in self.steps:
            _upgrade_legacy_step(step)
        self.cards = []
        self.hint_labels = {}
        self.hint_jobs = {}
        self.open_sections = {}  # (id(step), section) -> bool
        self.tall = False        # "Action chain" type: large list, always visible
        self.selected = 0        # step shown in the detail panel ("List" view)
        self.tree = None
        self.undo_stack = []

        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="x")
        self.bottom = ctk.CTkFrame(self, fg_color="transparent")
        self.bottom.pack(fill="x", pady=(6, 0))
        self.bottom.grid_columnconfigure(0, weight=1)
        self.bottom_add = ctk.CTkButton(
            self.bottom, text="＋  Ajouter une étape", height=36, command=self.add_step
        )
        self.bottom_add.grid(row=0, column=0, sticky="ew")
        self.record_button = ctk.CTkButton(
            self.bottom, text="⏺  Enregistrer des actions", height=36, width=220,
            fg_color=T("#7F1D1D"), hover_color=T("#991B1B"), command=self.record_steps
        )
        self.record_button.grid(row=0, column=1, padx=(8, 0))
        library = ctk.CTkFrame(self.bottom, fg_color="transparent")
        library.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        for text, command in (("📚  Insérer une action perso", self.insert_user_action),
                              ("💾  Enregistrer comme action perso", self.save_as_user_action)):
            ctk.CTkButton(library, text=text, height=30, fg_color=T("#374151"),
                          hover_color=T("#4B5563"), command=command).pack(
                              side="left", fill="x", expand=True, padx=2)
        self.build_all()

    # --------------------------------------------------------
    # BUILD
    # --------------------------------------------------------

    def build_all(self):
        for job in self.hint_jobs.values():
            try:
                self.after_cancel(job)
            except (ValueError, tk.TclError):
                pass
        self.hint_jobs.clear()
        for child in self.container.winfo_children():
            child.destroy()
        self.cards = []
        self.hint_labels = {}
        self.tree = None
        self.selected = max(0, min(self.selected, len(self.steps) - 1))
        list_layout = (StepListEditor.view_mode == "list" or len(self.steps) > LARGE_SEQUENCE)
        if list_layout:
            self.bottom_add.grid_remove()
            self.record_button.grid(row=0, column=0, sticky="ew", padx=0)
        else:
            self.bottom_add.grid(row=0, column=0, sticky="ew")
            self.record_button.grid(row=0, column=1, padx=(8, 0))
        if len(self.steps) >= 2 or self.tall:
            self._build_view_switch()
        if len(self.steps) < 2 and not self.tall:  # a single step: just its detail, no table
            self.detail = ctk.CTkFrame(self.container, fg_color=T("#1F2937"), corner_radius=10)
            self.detail.pack(fill="x")
            self.show_detail(0)
            return
        if StepListEditor.view_mode == "list" or len(self.steps) > LARGE_SEQUENCE:
            self._build_list_view()
            return
        depths = block_depths(self.steps)
        for index, step in enumerate(self.steps):
            card = ctk.CTkFrame(self.container, fg_color=T("#1F2937"), corner_radius=10)
            card.pack(fill="x", pady=4, padx=(depths[index] * BLOCK_INDENT, 0))
            self.cards.append(card)
            self.fill_card(index)

    # --------------------------------------------------------
    # "LIST" VIEW: compact table + detail of the chosen step
    # --------------------------------------------------------

    view_mode = "list"        # "list" or "cards" (shared by all windows)
    clipboard = []            # copy / paste between buttons

    def _build_view_switch(self):
        bar = ctk.CTkFrame(self.container, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 4))
        chain_hint = " — glisse une ligne pour réorganiser" if self.tall else ""
        ctk.CTkLabel(
            bar, text=((f"⛓ Chaîne : {len(self.steps)} étape(s) — ⏺ Enregistrer, puis retouche ici"
                       f"{chain_hint}")
                       if self.tall else f"{len(self.steps)} étape(s)"),
            anchor="w", text_color=T("#9CA3AF", "text")
        ).pack(side="left")
        switch = ctk.CTkSegmentedButton(
            bar, values=["Liste", "Cartes"], width=150, height=26,
            command=self._switch_view
        )
        switch.set("Liste" if StepListEditor.view_mode == "list" or len(self.steps) > LARGE_SEQUENCE
                   else "Cartes")
        if len(self.steps) > LARGE_SEQUENCE:
            switch.configure(state="disabled")
        switch.pack(side="right")

    def set_tall(self, tall):
        """ "Action chain" type: the list is always shown, large."""
        if bool(tall) != self.tall:
            self.tall = bool(tall)
            self.build_all()

    def _switch_view(self, value):
        StepListEditor.view_mode = "list" if value == "Liste" else "cards"
        self.build_all()

    @staticmethod
    def _palette():
        dark = ctk.get_appearance_mode() == "Dark"
        return {
            "bg": "#111827" if dark else "#FFFFFF", "fg": "#E5E7EB" if dark else "#111827",
            "head": "#1F2937" if dark else "#E5E7EB", "headfg": "#D1D5DB" if dark else "#374151",
            "block": "#A78BFA" if dark else "#6D28D9", "detect": "#38BDF8" if dark else "#0369A1",
            "warn": "#FBBF24" if dark else "#B45309",
        }

    def _row_values(self, index, depths, problems):
        step = self.steps[index]
        if not step.get("action_type"):
            return ("⋮⋮", index + 1, "    " * depths[index] + i18n.tr("À choisir"), "", "⚠" if index in problems else "")
        label, value, detail = tas_ops.describe(step)
        summary = value if not detail else (f"{value}  ·  {detail}" if value else detail)
        if len(summary) > 90:
            summary = summary[:87] + "…"
        return ("⋮⋮", index + 1, "    " * depths[index] + label, summary, "⚠" if index in problems else "")

    def _row_tag(self, step, index, problems):
        kind = step.get("action_type", "")
        if index in problems:
            return "warn"
        return "block" if kind in BLOCK_TYPES else "detect" if kind in DETECT_TYPES else ""

    def _problem_rows(self):
        if len(self.steps) > 300:  # too many rows: validation happens on save
            return set()
        structure = block_errors(self.steps)
        found = set()
        for number, step in enumerate(self.steps, start=1):
            if structure.get(number) or self.app.validate_action_step(step, step_count=len(self.steps)):
                found.add(number - 1)
        return found

    def _build_list_view(self):
        palette = self._palette()
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Steps.Treeview", background=palette["bg"], fieldbackground=palette["bg"],
                        foreground=palette["fg"], rowheight=26, borderwidth=0)
        style.configure("Steps.Treeview.Heading", background=palette["head"],
                        foreground=palette["headfg"], relief="flat")
        style.map("Steps.Treeview.Heading", background=[("active", palette["head"])],
                  foreground=[("active", palette["headfg"])])
        style.map("Steps.Treeview", background=[("selected", "#2563EB")],
                  foreground=[("selected", "#FFFFFF")])

        toolbar = ctk.CTkFrame(self.container, fg_color="transparent")
        toolbar.pack(fill="x", pady=(0, 4))
        small = {"height": 26, "fg_color": T("#374151"), "hover_color": T("#4B5563")}
        ctk.CTkButton(
            toolbar, text="＋ Ajouter une étape", width=126, fg_color=T("#2563EB"),
            hover_color=T("#1D4ED8"), command=self.add_step, height=26
        ).pack(side="left", padx=(0, 4))
        for text, command, width in (
            ("⧉ Dupliquer", self.duplicate_selected, 92), ("✂ Couper", lambda: self.copy_selected(True), 76),
            ("⎘ Copier", self.copy_selected, 76), ("📋 Coller", self.paste_clipboard, 78),
            ("↶ Annuler", self.undo_last, 82),
        ):
            ctk.CTkButton(toolbar, text=text, width=width, command=command, **small).pack(side="left", padx=(0, 4))
        self.tools_button = ctk.CTkButton(toolbar, text="Outils ▾", width=78, command=self.show_tools_menu, **small)
        self.tools_button.pack(side="left", padx=(0, 4))

        frame = ctk.CTkFrame(self.container, fg_color="transparent")
        frame.pack(fill="x")
        if self.tall:
            limit = 7 if getattr(self.app, "compact", False) else 15
            rows = max(min(8, limit), min(limit, len(self.steps)))
        else:
            rows = max(4, min(9, len(self.steps)))
        self.tree = ttk.Treeview(
            frame, style="Steps.Treeview", columns=("drag", "n", "action", "summary", "state"),
            show="headings", selectmode="extended", height=rows
        )
        for column, title, width, anchor, stretch in (
            ("drag", "⋮", 30, "center", False), ("n", "#", 46, "e", False),
            ("action", i18n.tr("Action"), 280, "w", False),
            ("summary", i18n.tr("Valeur / réglage"), 300, "w", True), ("state", "", 28, "center", False),
        ):
            self.tree.heading(column, text=title)
            self.tree.column(column, width=width, anchor=anchor, stretch=stretch)
        self.tree.tag_configure("block", foreground=palette["block"])
        self.tree.tag_configure("detect", foreground=palette["detect"])
        self.tree.tag_configure("warn", foreground=palette["warn"])
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="x", expand=True)
        scroll.pack(side="right", fill="y")

        depths = block_depths(self.steps)
        problems = self._problem_rows()
        for index, step in enumerate(self.steps):
            self.tree.insert("", "end", iid=str(index), values=self._row_values(index, depths, problems),
                             tags=(self._row_tag(step, index, problems),))
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.tree.bind("<Delete>", lambda _e: self.delete_selected())
        self.tree.bind("<Control-c>", lambda _e: self.copy_selected())
        self.tree.bind("<Control-x>", lambda _e: self.copy_selected(True))
        self.tree.bind("<Control-v>", lambda _e: self.paste_clipboard())
        self.tree.bind("<Control-d>", lambda _e: self.duplicate_selected())
        self.tree.bind("<Control-z>", lambda _e: self.undo_last())
        if self.tall:
            self.tree.bind("<ButtonPress-1>", self._start_chain_drag, add="+")
            self.tree.bind("<B1-Motion>", self._chain_drag_motion, add="+")
            self.tree.bind("<ButtonRelease-1>", self._finish_chain_drag, add="+")
        # mouse wheel: scrolls the list (not the whole form)
        self.tree.bind("<MouseWheel>", lambda e: (self.tree.yview_scroll(-1 if e.delta > 0 else 1, "units"), "break")[1])

        self.detail = ctk.CTkFrame(self.container, fg_color=T("#1F2937"), corner_radius=10)
        self.detail.pack(fill="x", pady=(6, 0))
        if not self.steps:
            ctk.CTkLabel(
                self.detail, text=i18n.tr("Aucune étape. Ajoute une étape pour construire la chaîne."),
                text_color=T("#9CA3AF", "text")
            ).pack(padx=14, pady=14)
            return
        self.tree.selection_set(str(self.selected))
        self.tree.see(str(self.selected))
        self.show_detail(self.selected)

    def _start_chain_drag(self, event):
        if self.tree.identify_column(event.x) != "#1":
            return
        item = self.tree.identify_row(event.y)
        if not item:
            return
        self._chain_drag_source = int(item)
        self._chain_drag_target = int(item)
        self._chain_drag_original = list(self.steps)

    def _chain_drag_motion(self, event):
        if not hasattr(self, "_chain_drag_source"):
            return
        item = self.tree.identify_row(event.y)
        if item:
            self._chain_drag_target = int(item)

    def _finish_chain_drag(self, _event=None):
        source = getattr(self, "_chain_drag_source", None)
        target = getattr(self, "_chain_drag_target", None)
        original = getattr(self, "_chain_drag_original", None)
        for name in ("_chain_drag_source", "_chain_drag_target", "_chain_drag_original"):
            if hasattr(self, name):
                delattr(self, name)
        if source is None or target is None or original is None or source == target:
            return
        self._snapshot()
        moved = self.steps.pop(source)
        self.steps.insert(target, moved)
        mapping = {}
        for old_index, step in enumerate(original):
            new_index = next(i for i, current in enumerate(self.steps) if current is step)
            mapping[old_index + 1] = new_index + 1
        self.renumber(mapping)
        self.selected = target
        self.build_all()

    def _on_tree_select(self, _event=None):
        chosen = self._selected_indices()
        if len(chosen) == 1 and chosen[0] != getattr(self, "_shown", None):
            self.selected = chosen[0]
            self.show_detail(chosen[0])
        elif len(chosen) > 1:
            self._shown = None
            for child in self.detail.winfo_children():
                child.destroy()
            self.cards = []
            ctk.CTkLabel(
                self.detail, text=f"{len(chosen)} étapes sélectionnées — copier, couper, dupliquer ou supprimer "
                                  "agit sur toute la sélection.", text_color=T("#9CA3AF", "text")
            ).pack(padx=14, pady=14)

    def show_detail(self, index):
        for job in self.hint_jobs.values():
            try:
                self.after_cancel(job)
            except (ValueError, tk.TclError):
                pass
        self.hint_jobs.clear()
        for child in self.detail.winfo_children():
            child.destroy()
        if not self.steps or not 0 <= index < len(self.steps):
            ctk.CTkLabel(
                self.detail, text=i18n.tr("Aucune étape. Ajoute une étape pour construire la chaîne."),
                text_color=T("#9CA3AF", "text")
            ).pack(padx=14, pady=14)
            return
        self.hint_labels = {}
        self.cards = [None] * len(self.steps)
        self.cards[index] = self.detail
        self._shown = index
        self.fill_card(index)

    def refresh_row(self, index):
        """Updates a table row after a change in the detail panel."""
        if self.tree is None or index >= len(self.steps) or not self.tree.exists(str(index)):
            return
        depths = block_depths(self.steps)
        problems = set()
        step = self.steps[index]
        structure = block_errors(self.steps)
        if structure.get(index + 1) or self.app.validate_action_step(step, step_count=len(self.steps)):
            if str(step.get("action", "")).strip() or not action_needs_value(
                    step.get("action_type", "program"), step.get("mode")):
                problems.add(index)
        self.tree.item(str(index), values=self._row_values(index, depths, problems),
                       tags=(self._row_tag(step, index, problems),))

    def _selected_indices(self):
        if self.tree is None:
            return []
        return sorted(int(item) for item in self.tree.selection())

    def _snapshot(self):
        self.undo_stack.append(copy.deepcopy(self.steps))
        del self.undo_stack[:-40]

    def undo_last(self):
        if self.undo_stack:
            self.steps = self.undo_stack.pop()
            self.selected = min(self.selected, len(self.steps) - 1)
            self.build_all()

    def _reselect(self, indices):
        self.selected = indices[0] if indices else self.selected
        self.build_all()
        if self.tree is not None and len(indices) > 1:
            self.tree.selection_set([str(i) for i in indices if i < len(self.steps)])

    def duplicate_selected(self):
        chosen = self._selected_indices() or [self.selected]
        self._snapshot()
        self.steps, new = tas_ops.duplicate(self.steps, chosen)
        self._reselect(new)

    def copy_selected(self, cut=False):
        chosen = self._selected_indices() or [self.selected]
        StepListEditor.clipboard = [copy.deepcopy(self.steps[i]) for i in chosen]
        if cut:
            self.delete_selected(confirm=False)

    def paste_clipboard(self):
        if not StepListEditor.clipboard:
            return
        chosen = self._selected_indices() or [self.selected]
        self._snapshot()
        self.steps, new = tas_ops.paste(self.steps, StepListEditor.clipboard, chosen[-1] + 1)
        self._reselect(new)

    def delete_selected(self, confirm=True):
        chosen = self._selected_indices() or [self.selected]
        if len(chosen) >= len(self.steps):
            messagebox.showwarning(
                "Séquence vide", "Un bouton doit garder au moins une étape.", parent=self.window
            )
            return
        self._snapshot()
        self.steps = tas_ops.delete(self.steps, chosen)
        self._reselect([min(chosen[0], len(self.steps) - 1)])

    def show_tools_menu(self):
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label=i18n.tr("Simplifier les déplacements de souris…"), command=self.tool_simplify)
        menu.add_command(label=i18n.tr("Vitesse des pauses…"), command=self.tool_scale)
        menu.add_command(label=i18n.tr("Fusionner les pauses"), command=self.tool_merge)
        menu.add_separator()
        menu.add_command(label=i18n.tr("Ouvrir en grand (tableau)…"), command=self.open_advanced)
        x = self.tools_button.winfo_rootx()
        y = self.tools_button.winfo_rooty() + self.tools_button.winfo_height()
        menu.tk_popup(x, y)

    def tool_simplify(self):
        tolerance = simpledialog.askinteger(
            i18n.tr("Simplifier"), i18n.tr("Ignorer les déplacements de moins de N pixels (N) :"),
            initialvalue=3, minvalue=1, maxvalue=500, parent=self.window)
        if tolerance is None:
            return
        self._snapshot()
        self.steps = tas_ops.simplify_moves(self.steps, tolerance)
        self.build_all()

    def tool_scale(self):
        factor = simpledialog.askfloat(
            i18n.tr("Vitesse des pauses"),
            i18n.tr("Multiplier toutes les pauses par (2 = deux fois plus lent, 0,5 = deux fois plus rapide) :"),
            initialvalue=1.0, minvalue=0.01, maxvalue=100, parent=self.window)
        if factor is None:
            return
        self._snapshot()
        self.steps = tas_ops.scale_waits(self.steps, factor)
        self.build_all()

    def tool_merge(self):
        self._snapshot()
        self.steps = tas_ops.merge_waits(self.steps)
        self.build_all()

    def rebuild_card(self, index):
        card = self.cards[index] if index < len(self.cards) else None
        if card is None:
            return
        for child in card.winfo_children():
            child.destroy()
        self.fill_card(index)

    def _section_open(self, step, name, default):
        return self.open_sections.get((id(step), name), default)

    def _remember_section(self, step, name):
        return lambda opened: self.open_sections.__setitem__((id(step), name), opened)

    def fill_card(self, index):
        step = self.steps[index]
        card = self.cards[index]
        action_type = step.get("action_type", "program")
        if not action_type:
            for child in card.winfo_children():
                child.destroy()
            ctk.CTkButton(
                card, text=i18n.tr("Choisir une action…"), height=36, fg_color=T("#2563EB"),
                hover_color=T("#1D4ED8"), command=lambda i=index: self.choose_action(i)
            ).pack(fill="x", padx=12, pady=12)
            return
        definition = action_definition(action_type)
        mode = step.get("mode")
        compact = action_type in COMPACT_TYPES
        kind = self.detect_kind(step)

        stripe_color = (
            STRIPE_COLORS["block"] if action_type in BLOCK_TYPES
            else STRIPE_COLORS["detect"] if action_type in DETECT_TYPES else None
        )
        if stripe_color:
            ctk.CTkFrame(card, width=5, corner_radius=3, fg_color=stripe_color).place(
                x=0, y=6, relheight=0.94
            )

        # ---- header: number, action, mode, buttons ----
        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(10, 2))
        header.grid_columnconfigure(2, weight=1)

        ctk.CTkLabel(
            header, text=str(index + 1), width=26, height=26, corner_radius=13,
            fg_color=STRIPE_COLORS["block"] if action_type in BLOCK_TYPES else "#2563EB",
            font=ctk.CTkFont(size=12, weight="bold")
        ).grid(row=0, column=0, padx=(0, 8))

        ctk.CTkButton(
            header,
            text=f"{action_label(action_type)}  ▾",
            anchor="w",
            height=30,
            width=200 if compact else 250,
            fg_color=T("#111827"),
            hover_color=T("#374151"),
            font=ctk.CTkFont(size=13, weight="bold"),
            command=lambda i=index: self.choose_action(i)
        ).grid(row=0, column=1, sticky="w")

        column = 2
        if action_has_modes(action_type):
            labels = definition.get("mode_labels", DEFAULT_MODE_LABELS)
            menu = ctk.CTkOptionMenu(
                header, values=list(labels.values()), width=150, height=30,
                command=lambda label, i=index: self.change_mode(i, label)
            )
            menu.set(labels.get(mode, next(iter(labels.values()))))
            menu.grid(row=0, column=column, sticky="w", padx=(8, 0))
            column += 1
        header.grid_columnconfigure(column, weight=1)
        column += 1

        buttons = ctk.CTkFrame(header, fg_color="transparent")
        buttons.grid(row=0, column=column, sticky="e")
        small = {"width": 32, "height": 30, "fg_color": "#374151", "hover_color": "#4B5563"}
        ctk.CTkButton(buttons, text="↑", command=lambda i=index: self.move_step(i, -1), **small).pack(side="left", padx=1)
        ctk.CTkButton(buttons, text="↓", command=lambda i=index: self.move_step(i, 1), **small).pack(side="left", padx=1)
        ctk.CTkButton(
            buttons, text="＋", command=lambda i=index: self.insert_step_after(i), **small
        ).pack(side="left", padx=1)
        if action_type not in CONTROL_TYPES:
            ctk.CTkButton(
                buttons, text="▶ Tester", width=76, height=30,
                command=lambda i=index: self.test_step(i)
            ).pack(side="left", padx=(6, 1))
        ctk.CTkButton(
            buttons, text="🗑", width=32, height=30, fg_color=T("#7F1D1D"),
            hover_color=T("#991B1B"), command=lambda i=index: self.remove_step(i)
        ).pack(side="left", padx=(6, 0))

        if not compact:
            ctk.CTkLabel(
                card, text=definition["description"], anchor="w", justify="left",
                wraplength=640, text_color=T("#9CA3AF", "text"), font=ctk.CTkFont(size=11)
            ).pack(fill="x", padx=14, pady=(0, 6))

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="x", padx=14)

        # ---- main value ----
        if action_needs_value(action_type, mode):
            self.build_value(body, index, step, action_type, definition)

        if kind or action_type in ("wait_screen_change", "wait_screen_stable"):
            extra_kind = "screen_change" if action_type == "wait_screen_change" else \
                "screen_stable" if action_type == "wait_screen_stable" else kind
            self.build_detection_extras(body, index, step, action_type, extra_kind)
        if definition.get("extra_fields"):
            self.build_extra_fields(body, step, definition["extra_fields"])
        if action_type == "text_variable" and mode == "ocr":
            self.build_zone_selector(body, index, step)

        if action_type == "program":
            self.build_program_extras(body, index, step)
        if action_type in ("screenshot", "screen_record"):
            self.build_screenshot_extras(body, index, step)
        if definition.get("timeout"):
            self.build_timeout(body, step)
        if definition.get("timing_fields"):
            self.build_timing_fields(body, step, action_type, definition)

        # ---- common options ----
        if not compact:
            self.build_step_options(card, index, step)

        hint = ctk.CTkLabel(card, text="", anchor="w", justify="left", wraplength=640,
                            font=ctk.CTkFont(size=11))
        hint.pack(fill="x", padx=14, pady=(2, 8 if compact else 10))
        self.hint_labels[index] = hint
        self.schedule_hint(index, immediate=True)

    # ---- fields ----

    def _label(self, parent, text):
        ctk.CTkLabel(
            parent, text=text, anchor="w", text_color=T("#D1D5DB", "text"),
            font=ctk.CTkFont(size=12)
        ).pack(fill="x", pady=(4, 2))

    def _store(self, step, key, transform=None):
        def callback(text):
            step[key] = transform(text) if transform else text
            self.schedule_hint_for(step)
        return callback

    def schedule_hint_for(self, step):
        for index, other in enumerate(self.steps):
            if other is step:
                self.schedule_hint(index)
                return

    @staticmethod
    def detect_kind(step):
        """Detection type of a step: image / text / color / window / variable, otherwise None."""
        action_type = step.get("action_type")
        if action_type in DETECT_TYPES:
            return DETECT_TYPES[action_type]
        if action_type in CONDITION_STARTERS or action_type in CONDITION_LINKS:
            return step.get("mode") if step.get("mode") in CONDITION_KINDS else "image"
        return None

    def build_range_fields(self, parent, value, default_unit, on_change, placeholder="1"):
        """Two durations "min to max" (the second optional); on_change("min - max" or "min")."""
        parts = re.split(r"(?<=\S)\s*-\s*(?=[\d.,])", str(value or "").strip(), maxsplit=1)
        row = ctk.CTkFrame(parent, fg_color="transparent")
        fields = {}

        def changed(_text=None):
            low, high = fields["low"].get(), fields["high"].get()
            on_change(f"{low} - {high}" if low and high else low or high)

        fields["low"] = DurationField(row, value=parts[0], default_unit=default_unit, on_change=changed,
                                      placeholder=placeholder)
        fields["low"].pack(side="left")
        ctk.CTkLabel(row, text="à", text_color=T("#D1D5DB", "text")).pack(side="left", padx=10)
        fields["high"] = DurationField(row, value=parts[1] if len(parts) > 1 else "", default_unit=default_unit,
                                       on_change=changed, placeholder="—")
        fields["high"].pack(side="left")
        return row

    def build_wait_value(self, body, index, step, value):
        """Duration with a unit menu; the optional second field gives a random time between the two."""
        def changed(text):
            step["action"] = text
            self.schedule_hint(index)

        self.build_range_fields(body, value, "s", changed).pack(fill="x")
        ctk.CTkLabel(
            body, anchor="w", text_color=T("#6B7280", "text"), font=ctk.CTkFont(size=10),
            text="Le second champ est facultatif : rempli, l'attente dure un temps aléatoire entre les deux valeurs."
        ).pack(fill="x", pady=(2, 0))

    def build_value(self, body, index, step, action_type, definition):
        kind = self.detect_kind(step)
        label_text = VALUE_LABELS.get(action_type, "Valeur")
        placeholder = definition["placeholder"]
        browse = definition.get("browse")
        if kind:
            label_text, placeholder, browse = DETECT_VALUE_SPECS[kind]
        self._label(body, label_text)
        value = step.get("action", "")
        mode = step.get("mode")

        if action_type == "wait":
            self.build_wait_value(body, index, step, value)
            return

        if browse:
            with_capture = browse == "image"
            container = body
            if with_capture:
                container = ctk.CTkFrame(body, fg_color="transparent")
                container.pack(fill="x")
                container.grid_columnconfigure(0, weight=1)
            field = PathField(
                container, kind=browse, placeholder=placeholder, initial=value,
                on_change=self._store(step, "action"),
                on_picked=(lambda path, i=index: self.path_picked(i, path)),
                button_text="📁 Dossier…" if browse == "folder" else "📁 Parcourir…"
            )
            if with_capture:
                field.grid(row=0, column=0, sticky="ew")
                ctk.CTkButton(
                    container, text="✂ Capturer à l'écran", width=160, height=32,
                    command=lambda f=field, s=step: self.capture_image(f, s)
                ).grid(row=0, column=1, padx=(6, 0))
            else:
                field.pack(fill="x")
            return

        row = ctk.CTkFrame(body, fg_color="transparent")
        row.pack(fill="x")
        row.grid_columnconfigure(0, weight=1)
        entry = ctk.CTkEntry(row, placeholder_text=placeholder, height=32)
        entry.grid(row=0, column=0, sticky="ew")
        set_entry_text(entry, value)
        watch_entry(entry, self._store(step, "action"))

        column = 1
        if action_type == "hotkey":
            ctk.CTkButton(
                row, text="⌨ Capturer", width=112, height=32,
                command=lambda e=entry, s=step: self.capture_hotkey(e, s)
            ).grid(row=0, column=column, padx=(6, 0))
            column += 1
        if definition.get("pick") == "point":
            ctk.CTkButton(
                row, text="🎯 Choisir à l'écran", width=148, height=32,
                command=lambda e=entry, s=step: self.pick_point(e, s)
            ).grid(row=0, column=column, padx=(6, 0))
            column += 1
            ctk.CTkButton(
                row, text="⏱ Dans 3 s", width=92, height=32,
                fg_color=T("#374151"), hover_color=T("#4B5563"),
                command=lambda e=entry, s=step: self.pick_point_delayed(e, s)
            ).grid(row=0, column=column, padx=(6, 0))
            column += 1
        if kind == "color":
            swatch = ctk.CTkFrame(
                row, width=32, height=32, corner_radius=6, fg_color=_swatch_color(value)
            )
            swatch.grid(row=0, column=column, padx=(6, 0))
            column += 1
            watch_entry(entry, lambda text, w=swatch: w.configure(fg_color=_swatch_color(text)))
            ctk.CTkButton(
                row, text="💧 Pipette", width=100, height=32,
                command=lambda e=entry, s=step, w=swatch: self.pick_color(e, s, w)
            ).grid(row=0, column=column, padx=(6, 0))

    # ---- detection settings (area, precision, options) ----

    def build_detection_extras(self, body, index, step, action_type, kind):
        if kind in ("screen_change", "screen_stable"):
            self.build_zone_selector(body, index, step)
            row = ctk.CTkFrame(body, fg_color="transparent")
            row.pack(fill="x", pady=(8, 0))
            ctk.CTkLabel(row, text="Stabilité (secondes, optionnel)", text_color=T("#D1D5DB", "text")).pack(side="left")
            stable = ctk.CTkEntry(row, width=80, height=30, placeholder_text="0")
            stable.pack(side="left", padx=8)
            set_entry_text(stable, str(step.get("stable", "")))
            watch_entry(stable, self._store(step, "stable", str.strip))
            ctk.CTkLabel(
                row, text="attendre que l'image reste stable après la modification",
                text_color=T("#6B7280", "text"), font=ctk.CTkFont(size=10)
            ).pack(side="left")
            return
        if kind == "variable":
            row = ctk.CTkFrame(body, fg_color="transparent")
            row.pack(fill="x", pady=(8, 0))
            ctk.CTkLabel(row, text="Variable", text_color=T("#D1D5DB", "text")).pack(side="left")
            name = ctk.CTkEntry(row, width=110, height=30, placeholder_text="n")
            name.pack(side="left", padx=(8, 14))
            set_entry_text(name, str(step.get("variable", "")))
            watch_entry(name, self._store(step, "variable", str.strip))
            symbols = {key: i18n.tr(symbol) for key, (symbol, _function) in ALL_COMPARATORS.items()}
            menu = ctk.CTkOptionMenu(
                row, values=list(symbols.values()), width=80, height=30,
                command=lambda label: self._set_compare(step, symbols, label)
            )
            menu.set(symbols.get(step.get("compare"), symbols["eq"]))
            menu.pack(side="left")
            if step.get("compare") in TEXT_COMPARATOR_KEYS:
                self._checkbox(body, "Ignorer les majuscules / minuscules", step, "ignore_case", True)
            ctk.CTkLabel(
                body, text="Les variables se modifient avec « Variable / compteur / chrono » (nombres) "
                           "ou « Variable texte ». « chrono » = temps écoulé depuis le début.",
                anchor="w", justify="left", wraplength=620, text_color=T("#6B7280", "text"),
                font=ctk.CTkFont(size=10)
            ).pack(fill="x", pady=(2, 0))
        elif kind in ("sound",):
            ctk.CTkLabel(
                body, text="Le son mesuré est celui des haut-parleurs par défaut. "
                           "Ajuste la sensibilité si le bruit de fond déclenche la détection.",
                anchor="w", justify="left", wraplength=620, text_color=T("#6B7280", "text"),
                font=ctk.CTkFont(size=10)
            ).pack(fill="x", pady=(2, 0))
        elif kind == "clipboard":
            self._checkbox(body, "Ignorer les majuscules / minuscules", step, "ignore_case", True)
        elif kind in SCREEN_KINDS:
            self.build_zone_selector(body, index, step)
            self.build_precision(body, step, kind)
            if kind == "text":
                self._checkbox(body, "Ignorer les majuscules / minuscules", step, "ignore_case", True)
            if kind == "color":
                row = ctk.CTkFrame(body, fg_color="transparent")
                row.pack(fill="x", pady=(8, 0))
                ctk.CTkLabel(row, text="Au moins", text_color=T("#D1D5DB", "text")).pack(side="left")
                pixels = ctk.CTkEntry(row, width=80, height=30, placeholder_text="1")
                pixels.pack(side="left", padx=8)
                set_entry_text(pixels, str(step.get("min_pixels", "")))
                watch_entry(pixels, self._store(step, "min_pixels", str.strip))
                ctk.CTkLabel(
                    row, text="pixel(s) de cette couleur (évite les faux positifs sur 1 pixel)",
                    text_color=T("#6B7280", "text"), font=ctk.CTkFont(size=10)
                ).pack(side="left")
            if action_type in ("wait_image", "wait_color") and step.get("mode") != "disappear":
                self._checkbox(
                    body, "Cliquer au centre de l'élément trouvé", step, "click_on_found", False
                )
        if action_type in CONDITION_STARTERS or action_type in CONDITION_LINKS:
            self._checkbox(
                body, "Inverser : la condition est vraie quand ce n'est PAS le cas", step, "negate", False
            )
            row = ctk.CTkFrame(body, fg_color="transparent")
            row.pack(fill="x", pady=(8, 0))
            for kind, text in (("block_and", "＋ Et…"), ("block_or", "＋ Ou…")):
                ctk.CTkButton(
                    row, text=text, width=90, height=28, fg_color=T("#92400E"), hover_color=T("#B45309"),
                    command=lambda k=kind, i=index: self.add_condition(i, k)
                ).pack(side="left", padx=(0, 6))
            ctk.CTkLabel(
                row, text="Combine plusieurs conditions (« Et » passe avant « Ou »).",
                text_color=T("#6B7280", "text"), font=ctk.CTkFont(size=10)
            ).pack(side="left", padx=4)

    def build_extra_fields(self, body, step, fields):
        """Fields declared in the catalog: (key, label, kind, hint)."""
        for key, label, widget, hint in fields:
            self._label(body, label)
            if widget == "path":
                PathField(
                    body, kind="folder",
                    placeholder=hint, initial=str(step.get(key, "")),
                    on_change=self._store(step, key)
                ).pack(fill="x")
                continue
            entry = ctk.CTkEntry(body, height=32, placeholder_text=hint)
            entry.pack(fill="x")
            set_entry_text(entry, str(step.get(key, "")))
            watch_entry(entry, self._store(step, key, str.strip if widget == "name" else None))

    def _set_compare(self, step, symbols, label):
        step["compare"] = next(key for key, symbol in symbols.items() if symbol == label)
        self.schedule_hint_for(step)
        index = next((i for i, other in enumerate(self.steps) if other is step), None)
        if index is not None:
            self.rebuild_card(index)  # the "ignore case" box depends on the comparator

    def _checkbox(self, body, text, step, key, default):
        variable = tk.BooleanVar(value=bool(step.get(key, default)))

        def toggle():
            step[key] = variable.get()
            self.schedule_hint_for(step)

        ctk.CTkCheckBox(body, text=text, variable=variable, command=toggle).pack(
            anchor="w", pady=(8, 0)
        )

    def build_zone_selector(self, body, index, step):
        from system_actions import get_screen_options

        try:
            options = list(get_screen_options())
        except Exception:
            options = ["Tous les écrans"]
        values = [i18n.tr(option) for option in options] + [i18n.tr("Une zone précise (dessinée à l'écran)")]
        zone = step.get("zone", "all")
        target = str(step.get("screen_target", "0"))
        if zone == "region":
            current = values[-1]
        elif zone == "monitor" and target.isdigit():
            current = values[min(int(target) + 1, len(options) - 1)]
        else:
            current = values[0]

        row = ctk.CTkFrame(body, fg_color="transparent")
        row.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(row, text="Où chercher ?", text_color=T("#D1D5DB", "text")).pack(side="left")
        menu = ctk.CTkOptionMenu(
            row, values=values, width=250, height=30,
            command=lambda label, v=values, i=index: self.change_zone(i, v, label)
        )
        menu.set(current)
        menu.pack(side="left", padx=(8, 0))
        if len(options) > 2:  # "All screens" + at least two screens
            ctk.CTkButton(row, text="🖥 Identifier", width=100, height=30, fg_color=T("#374151"),
                          hover_color=T("#4B5563"),
                          command=lambda: identify_screens(self.window)).pack(side="left", padx=(8, 0))

        if zone == "region":
            region_row = ctk.CTkFrame(body, fg_color="transparent")
            region_row.pack(fill="x", pady=(6, 0))
            region_row.grid_columnconfigure(0, weight=1)
            entry = ctk.CTkEntry(
                region_row, height=32, placeholder_text="x, y, largeur, hauteur (ex : 100,200,800,600)"
            )
            entry.grid(row=0, column=0, sticky="ew")
            set_entry_text(entry, step.get("region", ""))
            watch_entry(entry, self._store(step, "region", str.strip))
            ctk.CTkButton(
                region_row, text="🎯 Dessiner la zone", width=160, height=32,
                command=lambda e=entry, s=step: self.pick_detection_region(e, s)
            ).grid(row=0, column=1, padx=(6, 0))
            ctk.CTkLabel(
                body, text="Une zone petite rend la recherche plus rapide et plus fiable.",
                anchor="w", text_color=T("#6B7280", "text"), font=ctk.CTkFont(size=10)
            ).pack(fill="x")

    def change_zone(self, index, values, label):
        step = self.steps[index]
        position = values.index(label)
        if position == len(values) - 1:
            step["zone"] = "region"
        elif position == 0:
            step["zone"] = "all"
        else:
            step["zone"] = "monitor"
            step["screen_target"] = str(position - 1)
        self.rebuild_card(index)

    @staticmethod
    def precision_help(kind, value):
        for threshold, text in PRECISION_HELP.get(kind, []):
            if value >= threshold:
                return text
        return ""

    def build_precision(self, body, step, kind):
        from detection import DEFAULT_PRECISION, MIN_PRECISION

        try:
            value = int(float(str(step.get("confidence") or DEFAULT_PRECISION[kind]).rstrip("%")))
        except ValueError:
            value = DEFAULT_PRECISION[kind]
        value = max(MIN_PRECISION, min(100, value))

        row = ctk.CTkFrame(body, fg_color="transparent")
        row.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(row, text="Précision", text_color=T("#D1D5DB", "text")).pack(side="left")
        value_label = ctk.CTkLabel(
            row, text=f"{value} %", width=52, text_color=T("#60A5FA", "text"),
            font=ctk.CTkFont(size=12, weight="bold")
        )
        help_label = ctk.CTkLabel(
            body, text=self.precision_help(kind, value), anchor="w", justify="left",
            wraplength=620, text_color=T("#9CA3AF", "text"), font=ctk.CTkFont(size=11)
        )

        def on_slide(raw):
            number = int(round(float(raw)))
            step["confidence"] = str(number)
            value_label.configure(text=f"{number} %")
            help_label.configure(text=self.precision_help(kind, number))
            self.schedule_hint_for(step)

        slider = ctk.CTkSlider(
            row, from_=MIN_PRECISION, to=100, number_of_steps=100 - MIN_PRECISION,
            width=260, command=on_slide
        )
        slider.set(value)
        slider.pack(side="left", padx=(10, 6))
        value_label.pack(side="left")
        help_label.pack(fill="x")

    def build_program_extras(self, body, index, step):
        self._label(body, "Arguments (optionnel)")
        arguments = ctk.CTkEntry(
            body, height=32, placeholder_text='Exemple : --mode rapide "mon fichier.txt"'
        )
        arguments.pack(fill="x")
        set_entry_text(arguments, step.get("arguments", ""))
        watch_entry(arguments, self._store(step, "arguments"))

        has_extras = any(step.get(key) for key in PROGRAM_EXTRAS)
        section = Collapsible(
            body, "Options avancées du lancement",
            opened=self._section_open(step, "program", has_extras),
            on_toggle=self._remember_section(step, "program")
        )
        section.pack(fill="x", pady=(6, 0))

        ctk.CTkLabel(section.body, text="Dossier de travail (par défaut : celui du programme)",
                     anchor="w", text_color=T("#D1D5DB", "text"), font=ctk.CTkFont(size=12)
                     ).pack(fill="x", pady=(4, 2))
        PathField(
            section.body, kind="folder", initial=step.get("workdir", ""),
            placeholder="Vide = dossier du programme", button_text="📁 Dossier…",
            on_change=self._store(step, "workdir")
        ).pack(fill="x")

        admin_var = tk.BooleanVar(value=bool(step.get("admin", False)))

        def toggle_admin():
            step["admin"] = admin_var.get()

        ctk.CTkCheckBox(
            section.body, text="Exécuter en tant qu'administrateur (Windows demandera confirmation)",
            variable=admin_var, command=toggle_admin
        ).pack(anchor="w", pady=(10, 2))

        ctk.CTkLabel(section.body, text="Programme de repli : lancé seulement si le premier est introuvable",
                     anchor="w", text_color=T("#D1D5DB", "text"), font=ctk.CTkFont(size=12)
                     ).pack(fill="x", pady=(10, 2))
        PathField(
            section.body, kind="program", initial=step.get("fallback", ""),
            placeholder="Optionnel : chemin complet d'un autre programme",
            on_change=self._store(step, "fallback")
        ).pack(fill="x", pady=(0, 6))

    def build_screenshot_extras(self, body, index, step):
        from system_actions import get_screen_options

        try:
            options = get_screen_options()
        except Exception:
            options = ["Tous les écrans"]
        target = str(step.get("screen_target", "all"))
        selected = 0 if target == "all" else (int(target) + 1 if target.isdigit() else 0)
        selected = max(0, min(selected, len(options) - 1))

        row = ctk.CTkFrame(body, fg_color="transparent")
        row.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(row, text="Écran", text_color=T("#D1D5DB", "text")).pack(side="left")
        menu = ctk.CTkOptionMenu(
            row, values=options, width=150, height=30,
            command=lambda label, o=options: step.__setitem__(
                "screen_target", "all" if o.index(label) == 0 else str(o.index(label) - 1)
            )
        )
        menu.set(options[selected])
        menu.pack(side="left", padx=(8, 0))
        if len(options) > 2:  # "All screens" + at least two screens
            ctk.CTkButton(row, text="🖥 Identifier", width=100, height=30, fg_color=T("#374151"),
                          hover_color=T("#4B5563"),
                          command=lambda: identify_screens(self.window)).pack(side="left", padx=(8, 0))

        if step.get("mode", "full") == "region":
            self._label(body, "Zone à capturer (x, y, largeur, hauteur)")
            region_row = ctk.CTkFrame(body, fg_color="transparent")
            region_row.pack(fill="x")
            region_row.grid_columnconfigure(0, weight=1)
            entry = ctk.CTkEntry(region_row, height=32, placeholder_text="0,0,800,600")
            entry.grid(row=0, column=0, sticky="ew")
            set_entry_text(entry, step.get("region", ""))
            watch_entry(entry, self._store(step, "region", str.strip))
            ctk.CTkButton(
                region_row, text="🎯 Dessiner à l'écran", width=160, height=32,
                command=lambda e=entry, s=step: self.pick_region(e, s)
            ).grid(row=0, column=1, padx=(6, 0))
            ctk.CTkLabel(
                body, text="La zone est relative à l'écran choisi ci-dessus.",
                anchor="w", text_color=T("#6B7280", "text"), font=ctk.CTkFont(size=10)
            ).pack(fill="x")

    def build_timeout(self, body, step):
        row = ctk.CTkFrame(body, fg_color="transparent")
        row.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(row, text="Abandonner après (secondes)", text_color=T("#D1D5DB", "text")).pack(side="left")
        entry = ctk.CTkEntry(row, width=80, height=30, placeholder_text="30")
        entry.pack(side="left", padx=(8, 0))
        set_entry_text(entry, str(step.get("timeout", 30)))
        watch_entry(entry, self._store(step, "timeout", lambda text: text.strip() or "30"))
        ctk.CTkLabel(
            row, text="(1 à 300 s)", text_color=T("#6B7280", "text"), font=ctk.CTkFont(size=10)
        ).pack(side="left", padx=8)

    def build_timing_fields(self, body, step, action_type, definition):
        grid = ctk.CTkFrame(body, fg_color="transparent")
        grid.pack(fill="x", pady=(8, 0))
        row_number = 0
        for key in definition["timing_fields"]:
            if key == "angle" and step.get("mode") != "angle":
                continue
            label, width, hint = FIELD_DEFINITIONS[key]
            if key == "duration" and action_type == "auto_click":
                label = "Durée du clic"
            ctk.CTkLabel(grid, text=label, text_color=T("#D1D5DB", "text")).grid(
                row=row_number, column=0, sticky="w", padx=(0, 10), pady=2
            )
            initial = step.get(key, "100 ms" if key == "interval" else "")
            if key in RANGE_FIELD_UNITS:  # fixed or random duration (min to max)
                self.build_range_fields(
                    grid, initial, RANGE_FIELD_UNITS[key], self._store(step, key, str.strip), placeholder="—"
                ).grid(row=row_number, column=1, sticky="w", pady=2)
            elif key in DURATION_FIELD_UNITS:  # number + unit menu (ms / s / min / h)
                field = DurationField(
                    grid, value=str(initial) if initial else "", default_unit=DURATION_FIELD_UNITS[key],
                    on_change=self._store(step, key, str.strip), placeholder="—"
                )
                field.grid(row=row_number, column=1, sticky="w", pady=2)
            else:
                entry = ctk.CTkEntry(grid, width=width + 20, height=30, placeholder_text=hint)
                entry.grid(row=row_number, column=1, sticky="w", pady=2)
                set_entry_text(entry, str(initial) if initial else "")
                watch_entry(entry, self._store(step, key, str.strip))
            row_number += 1
        hint_text = definition.get("timing_hint") or (
            "Choisis l'unité dans le menu (ms, s, min, h). Un second appui sur le bouton arrête."
            if definition.get("toggle_action")
            else "Vide ou 0 = instantané."
        )
        ctk.CTkLabel(
            body, text=hint_text, anchor="w", justify="left", wraplength=620,
            text_color=T("#6B7280", "text"), font=ctk.CTkFont(size=10)
        ).pack(fill="x", pady=(2, 0))

    def build_step_options(self, card, index, step):
        has_options = (
            _nonzero(step.get("delay")) or _nonzero(step.get("delay_before"))
            or bool(step.get("continue_on_error"))
        )
        section = Collapsible(
            card, "Délais et options de l'étape",
            opened=self._section_open(step, "options", has_options),
            on_toggle=self._remember_section(step, "options")
        )
        section.pack(fill="x", padx=14, pady=(6, 0))

        for key, title in (("delay_before", "Attendre avant"), ("delay", "Attendre après")):
            row = ctk.CTkFrame(section.body, fg_color="transparent")
            row.pack(fill="x", pady=(2, 2))
            ctk.CTkLabel(row, text=title, width=110, anchor="w", text_color=T("#D1D5DB", "text")).pack(side="left")
            raw = step.get(key, 0)
            DurationField(
                row, value="" if not _nonzero(raw) else (
                    _format_number(raw) if isinstance(raw, (int, float)) else str(raw)),
                default_unit="s", on_change=self._store(step, key, lambda t: t.strip() or "0"),
                placeholder="0"
            ).pack(side="left")

        if index > 0:
            continue_var = tk.BooleanVar(value=bool(step.get("continue_on_error", False)))
            ctk.CTkCheckBox(
                section.body, text="Continuer la séquence même si cette étape échoue",
                variable=continue_var,
                command=lambda: step.__setitem__("continue_on_error", continue_var.get())
            ).pack(anchor="w", pady=(0, 6))

    # --------------------------------------------------------
    # LIVE CHECK
    # --------------------------------------------------------

    def schedule_hint(self, index, immediate=False):
        job = self.hint_jobs.pop(index, None)
        if job is not None:
            try:
                self.after_cancel(job)
            except (ValueError, tk.TclError):
                pass
        if immediate:
            self.update_hint(index)
        else:
            self.hint_jobs[index] = self.after(350, lambda i=index: self.update_hint(i))

    def update_hint(self, index):
        self.hint_jobs.pop(index, None)
        self._update_hint_label(index)
        self.refresh_row(index)

    def _update_hint_label(self, index):
        label = self.hint_labels.get(index)
        if label is None or index >= len(self.steps):
            return
        try:
            if not label.winfo_exists():
                return
            step = self.steps[index]
            action_type = step.get("action_type", "program")
            needs_value = action_needs_value(action_type, step.get("mode"))
            has_value = bool(str(step.get("action", "")).strip())
            if needs_value and not has_value and not action_value_optional(action_type):
                label.configure(text="")
                return
            error = (
                (block_errors(self.steps).get(index + 1) if action_type in BLOCK_TYPES else None)
                or self.app.validate_action_step(step, step_count=len(self.steps))
            )
            if error:
                label.configure(text=f"⚠ {error[0].upper()}{error[1:]}", text_color=T("#FBBF24", "text"))
            elif action_type in CONDITION_STARTERS:
                prefix = "Si" if action_type == "block_if" else "Tant que"
                label.configure(
                    text=f"✔ {prefix} {describe_chain(condition_chain(self.steps, index + 1))}",
                    text_color=T("#4ADE80", "text")
                )
            elif action_type in CONDITION_LINKS:
                label.configure(
                    text=f"✔ {CONDITION_LINKS[action_type]} {describe_condition(step)}",
                    text_color=T("#4ADE80", "text")
                )
            elif action_type == "block_repeat":
                count = str(step.get("action", "")).strip()
                label.configure(
                    text="✔ Répète sans fin (jusqu'à l'arrêt)" if count in ("0", "00")
                    else f"✔ Répète {count} fois", text_color=T("#4ADE80", "text")
                )
            elif action_type in COMPACT_TYPES:
                label.configure(text="")
            elif needs_value or action_type in CONTROL_TYPES:
                label.configure(text="✔ Étape valide", text_color=T("#4ADE80", "text"))
            else:
                label.configure(text="")
        except tk.TclError:
            pass

    # --------------------------------------------------------
    # BUTTON ACTIONS
    # --------------------------------------------------------

    def choose_action(self, index):
        current = self.steps[index].get("action_type", "program")
        open_action_picker(
            self.window, current, lambda selected, i=index: self.set_action_type(i, selected)
        )

    def set_action_type(self, index, selected_type):
        step = self.steps[index]
        previous_type = step.get("action_type")
        if selected_type == previous_type:
            return
        step["action_type"] = selected_type
        step["action"] = ""
        if action_has_modes(selected_type):
            labels = action_definition(selected_type).get("mode_labels", DEFAULT_MODE_LABELS)
            if step.get("mode") not in labels:
                step["mode"] = next(iter(labels))
        else:
            step.pop("mode", None)
        definition = action_definition(selected_type)
        if definition.get("timeout"):
            step.setdefault("timeout", 30)
        else:
            step.pop("timeout", None)
        if "interval" in (definition.get("timing_fields") or ()):
            step.setdefault("interval", "100 ms")
        if selected_type in BLOCK_STARTERS:
            self.ensure_closed(index)
        # blocks shift the steps (indentation): redraw the whole list
        if previous_type in BLOCK_TYPES or selected_type in BLOCK_TYPES:
            self.build_all()
        else:
            self.rebuild_card(index)

    def ensure_closed(self, index):
        """A new "Repeat / If / While" immediately gets its "End of block" (unless the sequence already
        has enough "End of block" steps for all its blocks)."""
        starters = sum(1 for step in self.steps if step.get("action_type") in BLOCK_STARTERS)
        ends = sum(1 for step in self.steps if step.get("action_type") == "block_end")
        if starters > ends:
            self.steps.insert(index + 1, {"action_type": "block_end", "action": "", "delay": 0})

    def change_mode(self, index, label):
        step = self.steps[index]
        labels = action_definition(step.get("action_type", "program")).get(
            "mode_labels", DEFAULT_MODE_LABELS
        )
        step["mode"] = next(mode for mode, text in labels.items() if text == label)
        # the card content depends on the mode (folder / area / angle / browse)
        if step.get("action_type") in {
            "screenshot", "screen_record", "open_location", "mouse_move", "mouse_move_game",
            "block_if", "block_while", "block_and", "block_or", "wait_image", "text_variable",
        }:
            self.rebuild_card(index)
        else:
            self.schedule_hint(index)

    def renumber(self, mapping):
        """Keeps the "go to step N" targets consistent when a step is moved or removed."""
        target_keys = {"goto": ("action",), "if_variable": ("target", "else_target")}
        for other in self.steps:
            for key in target_keys.get(other.get("action_type"), ()):
                raw = str(other.get(key, "")).strip()
                if raw.isdigit() and int(raw) in mapping:
                    new_number = mapping[int(raw)]
                    other[key] = "" if new_number is None else str(new_number)

    def open_advanced(self):
        """Table to edit / reorder / simplify hundreds of steps at once."""
        from tas_editor import TasEditor

        def apply(steps):
            self.steps = steps or [new_step()]
            for step in self.steps:
                _upgrade_legacy_step(step)
            self.build_all()

        TasEditor(self.window, self.steps, apply)

    def add_step(self):
        self._snapshot()
        self.steps.append(new_step(""))
        index = len(self.steps) - 1
        self.selected = index
        self.build_all()

    def record_steps(self):
        """Records real clicks and keys and turns them into steps."""
        layout = self.app.keyboard_layout() if hasattr(self.app, "keyboard_layout") else "fr"
        self.app.unregister_all_hotkeys()  # no macro must start during the recording
        try:
            record_actions(self.window, layout, self.insert_recorded,
                           on_done=self.app.register_all_hotkeys)
        except Exception:
            self.app.register_all_hotkeys()
            raise

    def _flash(self, text):
        """Short message on the record button (no blocking modal box)."""
        self.record_button.configure(text=text)
        self.after(3000, lambda: self.record_button.winfo_exists()
                   and self.record_button.configure(text="⏺  Enregistrer des actions"))

    def _only_empty(self):
        return (len(self.steps) == 1 and self.steps[0].get("action_type") in ("program", "")
                and not str(self.steps[0].get("action", "")).strip())

    def insert_recorded(self, steps):
        if not steps:
            self._flash("Aucune action enregistrée")
            return
        self._snapshot()
        if self._only_empty():
            self.steps = steps
        else:
            self.steps.extend(steps)
        self.build_all()
        self._flash(f"✓ {len(steps)} étape(s) ajoutée(s)")

    def save_as_user_action(self):
        chosen = self._selected_indices() if self.tree is not None else []
        user_actions_dialog.open_save(self.window, self.steps, chosen)

    def insert_user_action(self):
        def apply(block):
            self._snapshot()
            if self._only_empty():
                self.steps = user_actions.insert([], block, 0)
            else:
                position = self.selected + 1 if self.tree is not None else len(self.steps)
                self.steps = user_actions.insert(self.steps, block, position)
            for step in self.steps:
                _upgrade_legacy_step(step)
            self.build_all()

        user_actions_dialog.open_library(self.window, apply)

    def insert_step_after(self, index):
        """Adds a step just below: inside the block if the step opens one."""
        while index + 1 < len(self.steps) and self.steps[index + 1].get("action_type") in CONDITION_LINKS:
            index += 1  # after the condition's "And" / "Or", so the chain is not cut
        self.renumber({
            number: number + 1 for number in range(index + 2, len(self.steps) + 1)
        })
        self._snapshot()
        self.steps.insert(index + 1, new_step(""))
        self.selected = index + 1
        self.build_all()

    def add_condition(self, index, kind):
        """ "And" / "Or" inserted right under the condition (same detection type, to be completed)."""
        self.renumber({
            number: number + 1 for number in range(index + 2, len(self.steps) + 1)
        })
        self._snapshot()
        self.steps.insert(index + 1, new_step(kind))
        self.selected = index + 1
        self.build_all()

    def move_step(self, index, direction):
        target = index + direction
        if not 0 <= target < len(self.steps):
            return
        self.renumber({index + 1: target + 1, target + 1: index + 1})
        self._snapshot()
        self.steps[index], self.steps[target] = self.steps[target], self.steps[index]
        self.selected = target
        self.build_all()

    def remove_step(self, index):
        if len(self.steps) == 1 and not self.tall:
            messagebox.showwarning(
                "Séquence vide", "Un bouton doit garder au moins une étape.", parent=self.window
            )
            return
        removed = index + 1
        self.renumber({
            number: None if number == removed else number - 1 if number > removed else number
            for number in range(1, len(self.steps) + 1)
        })
        self._snapshot()
        self.steps.pop(index)
        self.selected = min(index, len(self.steps) - 1)
        self.build_all()

    def test_step(self, index):
        self.app.test_action_step(dict(self.steps[index]), index + 1)

    def path_picked(self, index, path):
        if index == 0 and self.on_first_path:
            self.on_first_path(path)
        self.schedule_hint(index)

    def capture_hotkey(self, entry, step):
        def apply(result):
            set_entry_text(entry, result)
            step["action"] = result
            self.schedule_hint_for(step)

        self.app.capture_hotkey_dialog(self.window, apply)

    def pick_point(self, entry, step):
        def done(point):
            if point:
                text = f"{point[0]},{point[1]}"
                set_entry_text(entry, text)
                step["action"] = text
                self.schedule_hint_for(step)

        pick_screen_point(self.window, done)

    def pick_point_delayed(self, entry, step):
        def done(point):
            if point:
                text = f"{point[0]},{point[1]}"
                set_entry_text(entry, text)
                step["action"] = text
                self.schedule_hint_for(step)

        capture_cursor_after(self.window, 3, done)

    def capture_image(self, field, step):
        folder = self.app.detection_images_dir()

        def done(path, _region):
            field.set(path)
            step["action"] = path
            self.schedule_hint_for(step)

        capture_screen_image(self.window, folder, done)

    def pick_color(self, entry, step, swatch):
        def done(color, _point):
            set_entry_text(entry, color)
            step["action"] = color
            swatch.configure(fg_color=color)
            self.schedule_hint_for(step)

        pick_screen_color(self.window, done)

    def pick_detection_region(self, entry, step):
        def done(region):
            if region:
                text = "{},{},{},{}".format(*region)
                set_entry_text(entry, text)
                step["region"] = text
                self.schedule_hint_for(step)

        pick_screen_region(self.window, done)

    def pick_region(self, entry, step):
        def done(region):
            if not region:
                return
            x, y, width, height = region
            # the area is relative to the chosen screen: remove its origin
            target = str(step.get("screen_target", "all"))
            if target.isdigit():
                try:
                    from system_actions import get_monitor_rectangles
                    left, top = get_monitor_rectangles()[int(target)][:2]
                    x, y = x - left, y - top
                except Exception:
                    pass
            text = f"{x},{y},{width},{height}"
            set_entry_text(entry, text)
            step["region"] = text
            self.schedule_hint_for(step)

        pick_screen_region(self.window, done)

    # --------------------------------------------------------
    # RESULT
    # --------------------------------------------------------

    def collect(self):
        """Validates the delays and returns the steps ready to be saved.
        Returns (steps, error_message_or_None)."""
        steps = []
        for number, step in enumerate(self.steps, start=1):
            result = dict(step)
            for key, label in (("delay_before", "Attendre avant"), ("delay", "Attendre après")):
                raw = str(result.get(key, 0) or "0").strip()
                try:
                    seconds = parse_duration(raw, "s", label)
                    if seconds < 0 or seconds > DELAY_MAX:
                        raise ValueError
                except ValueError:
                    return None, (
                        f"« {label} » de l'étape {number} doit être une durée entre 0 et "
                        f"{DELAY_MAX:g} secondes (ex : 2, 500 ms, 1 min)."
                    )
                result[key] = seconds
            if not result["delay_before"]:
                result.pop("delay_before")
            for key in ("admin",):
                if not result.get(key):
                    result.pop(key, None)
            for key in ("arguments", "workdir", "fallback"):
                if not str(result.get(key, "")).strip():
                    result.pop(key, None)
            # old settings that are no longer used
            if result.get("action_type") == "program":
                result.pop("extension", None)
                result.pop("custom_extension", None)
            steps.append(result)
        return steps, None

    def problems(self):
        """List of the invalid steps: [(number, message)]."""
        found = []
        structure = block_errors(self.steps)
        for number, step in enumerate(self.steps, start=1):
            error = structure.get(number) or self.app.validate_action_step(
                step, step_count=len(self.steps)
            )
            if error:
                found.append((number, error))
        return found


def _swatch_color(text):
    try:
        red, green, blue = parse_color(text)
        return "#%02X%02X%02X" % (red, green, blue)
    except ValueError:
        return "#374151"


def _nonzero(value):
    try:
        return parse_duration(str(value or 0), "s", "") != 0
    except ValueError:
        return True  # unreadable text: open the section so it is visible


def _upgrade_legacy_step(step):
    """Old "Extension" setting of the launcher: add it to the name, then forget it."""
    if step.get("action_type") != "program":
        return
    step.pop("mode", None)  # the old "Contains" mode no longer exists (it prevented full paths)
    extension = step.pop("custom_extension", None) if step.get("extension") == "Autre" \
        else step.get("extension")
    step.pop("extension", None)
    action = str(step.get("action", "")).strip()
    extension = str(extension or "").strip().lower()
    if extension and extension not in {"auto", "autre"} and action and not action.startswith('"'):
        extension = extension if extension.startswith(".") else "." + extension
        if not os.path.splitext(action)[1]:
            step["action"] = action + extension
