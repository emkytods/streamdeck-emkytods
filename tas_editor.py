"""Advanced editor for long sequences ("precise" recording, thousands of steps).
Tk virtualised table (ttk.Treeview): smooth even with 10,000 rows. The underlying operations
are in tas_ops (pure, tested); this window only handles display and input dialogs."""
import copy
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

import customtkinter as ctk

from theme import T

import i18n
import tas_ops
from action_catalog import ACTION_DEFINITIONS

UNDO_LIMIT = 40


class TasEditor(ctk.CTkToplevel):
    """Modal window: `steps` is copied; `on_apply(new_steps)` is called on "Apply"."""

    def __init__(self, parent, steps, on_apply):
        super().__init__(parent)
        self.title(i18n.tr("Éditeur avancé de séquence"))
        self.geometry("980x640")
        self.minsize(760, 420)
        self.transient(parent)
        self.on_apply = on_apply
        self.steps = [copy.deepcopy(step) for step in steps]
        self.clipboard = []
        self.undo_stack = []
        self.after(150, lambda: self.winfo_exists() and self._grab())

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=12, pady=(10, 4))
        for text, command in (
            ("▲", lambda: self.move(-1)), ("▼", lambda: self.move(1)),
            ("Dupliquer", self.duplicate), ("Couper", lambda: self.copy(cut=True)),
            ("Copier", self.copy), ("Coller", self.paste), ("Supprimer", self.delete),
            ("＋ Attente", self.add_wait), ("Modifier…", self.edit),
        ):
            ctk.CTkButton(bar, text=i18n.tr(text), width=44 if len(text) == 1 else 86, height=30,
                          fg_color=T("#374151"), hover_color=T("#4B5563"), command=command).pack(side="left", padx=(0, 5))
        tools = ctk.CTkFrame(self, fg_color="transparent")
        tools.pack(fill="x", padx=12, pady=(0, 6))
        for text, command in (
            ("Simplifier les déplacements…", self.simplify), ("Vitesse des pauses…", self.scale),
            ("Fusionner les pauses", self.merge), ("Aller à l'étape…", self.goto), ("↶ Annuler", self.undo),
        ):
            ctk.CTkButton(tools, text=i18n.tr(text), height=28, fg_color=T("#1F2937"), hover_color=T("#374151"),
                          command=command).pack(side="left", padx=(0, 5))

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Tas.Treeview", background="#111827", fieldbackground="#111827",
                        foreground="#E5E7EB", rowheight=24, borderwidth=0)
        style.configure("Tas.Treeview.Heading", background="#1F2937", foreground="#D1D5DB", relief="flat")
        style.map("Tas.Treeview.Heading", background=[("active", "#1F2937")],
                  foreground=[("active", "#D1D5DB")])
        style.map("Tas.Treeview", background=[("selected", "#2563EB")], foreground=[("selected", "#FFFFFF")])
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=12)
        self.tree = ttk.Treeview(frame, style="Tas.Treeview", columns=("n", "action", "value", "detail"),
                                 show="headings", selectmode="extended")
        for column, title, width, anchor in (
            ("n", "#", 70, "e"), ("action", i18n.tr("Action"), 260, "w"),
            ("value", i18n.tr("Valeur"), 300, "w"), ("detail", i18n.tr("Mode / durée"), 200, "w"),
        ):
            self.tree.heading(column, text=title)
            self.tree.column(column, width=width, anchor=anchor, stretch=column in ("value", "detail"))
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _e: self.edit())
        self.tree.bind("<Delete>", lambda _e: self.delete())
        self.tree.bind("<Control-c>", lambda _e: self.copy())
        self.tree.bind("<Control-x>", lambda _e: self.copy(cut=True))
        self.tree.bind("<Control-v>", lambda _e: self.paste())
        self.tree.bind("<Control-d>", lambda _e: self.duplicate())
        self.bind("<Control-z>", lambda _e: self.undo())

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=12, pady=10)
        self.status = ctk.CTkLabel(bottom, text="", anchor="w", text_color=T("#9CA3AF", "text"))
        self.status.pack(side="left")
        ctk.CTkButton(bottom, text=i18n.tr("Appliquer"), width=110, command=self.apply).pack(side="right")
        ctk.CTkButton(bottom, text=i18n.tr("Annuler"), width=90, fg_color=T("#374151"), hover_color=T("#4B5563"),
                      command=self.destroy).pack(side="right", padx=8)
        self.refresh()

    def _grab(self):
        try:
            self.grab_set()
        except tk.TclError:
            pass

    # ---------------------------------------------------------
    def refresh(self, select=None, see=None):
        self.tree.delete(*self.tree.get_children())
        for number, step in enumerate(self.steps):
            action, value, detail = tas_ops.describe(step)
            self.tree.insert("", "end", iid=str(number), values=(number + 1, action, value, detail))
        if select:
            self.tree.selection_set([str(number) for number in select if 0 <= number < len(self.steps)])
            see = select[0] if see is None else see
        if see is not None and 0 <= see < len(self.steps):
            self.tree.see(str(see))
        self.status.configure(text=i18n.tr(
            f"{len(self.steps)} étape(s) — durée des pauses ≈ {tas_ops.total_duration(self.steps):.1f} s"
        ))

    def selected(self):
        return sorted(int(item) for item in self.tree.selection())

    def snapshot(self):
        self.undo_stack.append([copy.deepcopy(step) for step in self.steps])
        del self.undo_stack[:-UNDO_LIMIT]

    def undo(self):
        if self.undo_stack:
            self.steps = self.undo_stack.pop()
            self.refresh()

    def _need_selection(self):
        chosen = self.selected()
        if not chosen:
            messagebox.showinfo(i18n.tr("Sélection"), i18n.tr("Sélectionne d'abord une ou plusieurs lignes."),
                                parent=self)
        return chosen

    # --------------------------------------------------------- actions
    def move(self, direction):
        chosen = self.selected()
        if chosen:
            self.snapshot()
            self.steps, chosen = tas_ops.move(self.steps, chosen, direction)
            self.refresh(select=chosen)

    def duplicate(self):
        chosen = self._need_selection()
        if chosen:
            self.snapshot()
            self.steps, new = tas_ops.duplicate(self.steps, chosen)
            self.refresh(select=new)

    def copy(self, cut=False):
        chosen = self._need_selection()
        if not chosen:
            return
        self.clipboard = [copy.deepcopy(self.steps[number]) for number in chosen]
        if cut:
            self.snapshot()
            self.steps = tas_ops.delete(self.steps, chosen)
            self.refresh(see=min(chosen[0], len(self.steps) - 1))

    def paste(self):
        if not self.clipboard:
            return
        chosen = self.selected()
        self.snapshot()
        self.steps, new = tas_ops.paste(self.steps, self.clipboard, (chosen[-1] + 1) if chosen else len(self.steps))
        self.refresh(select=new)

    def delete(self):
        chosen = self._need_selection()
        if chosen:
            self.snapshot()
            self.steps = tas_ops.delete(self.steps, chosen)
            self.refresh(see=min(chosen[0], len(self.steps) - 1))

    def add_wait(self):
        seconds = simpledialog.askfloat(i18n.tr("Attente"), i18n.tr("Durée de la pause (secondes) :"),
                                        initialvalue=0.1, minvalue=0.001, maxvalue=300, parent=self)
        if seconds is None:
            return
        chosen = self.selected()
        position = (chosen[-1] + 1) if chosen else len(self.steps)
        self.snapshot()
        self.steps = tas_ops.insert_wait(self.steps, position, seconds)
        self.refresh(select=[position])

    def edit(self):
        chosen = self.selected()
        if len(chosen) != 1:
            return
        number = chosen[0]
        step = self.steps[number]
        kind = step.get("action_type", "")
        definition = ACTION_DEFINITIONS.get(kind, {})
        if kind == "wait":
            seconds = simpledialog.askfloat(
                i18n.tr("Attente"), i18n.tr("Durée de la pause (secondes) :"),
                initialvalue=tas_ops.wait_seconds(step), minvalue=0.0, maxvalue=300, parent=self)
            if seconds is None:
                return
            self.snapshot()
            self.steps = tas_ops.set_field(self.steps, number, action=f"{seconds:g}")
        elif definition.get("needs_value", True):
            value = simpledialog.askstring(
                i18n.tr("Valeur"), i18n.tr(definition.get("placeholder", "Valeur de l'étape")),
                initialvalue=str(step.get("action", "")), parent=self)
            if value is None:
                return
            self.snapshot()
            self.steps = tas_ops.set_field(self.steps, number, action=value.strip())
        elif definition.get("modes"):
            labels = definition.get("mode_labels", {})
            current = labels.get(step.get("mode", "left"), "")
            raw = simpledialog.askstring(
                i18n.tr("Mode"), i18n.tr("Bouton (gauche / droit / molette) :"),
                initialvalue={"Bouton gauche": "gauche", "Bouton droit": "droit"}.get(current, "molette"
                              if "molette" in current.casefold() else "gauche"), parent=self)
            if raw is None:
                return
            mode = {"gauche": "left", "droit": "right", "molette": "middle"}.get(raw.strip().casefold())
            if mode is None:
                messagebox.showwarning(i18n.tr("Mode"), i18n.tr("Réponse attendue : gauche, droit ou molette."),
                                       parent=self)
                return
            self.snapshot()
            self.steps = tas_ops.set_field(self.steps, number, mode=mode)
        else:
            return
        self.refresh(select=[number])

    def simplify(self):
        tolerance = simpledialog.askinteger(
            i18n.tr("Simplifier"), i18n.tr("Ignorer les déplacements de moins de N pixels (N) :"),
            initialvalue=3, minvalue=1, maxvalue=500, parent=self)
        if tolerance is None:
            return
        before = len(self.steps)
        self.snapshot()
        self.steps = tas_ops.simplify_moves(self.steps, tolerance)
        self.refresh()
        messagebox.showinfo(i18n.tr("Simplifier"), i18n.tr(f"{before} → {len(self.steps)} étape(s)."), parent=self)

    def scale(self):
        factor = simpledialog.askfloat(
            i18n.tr("Vitesse des pauses"),
            i18n.tr("Multiplier toutes les pauses par (2 = deux fois plus lent, 0,5 = deux fois plus rapide) :"),
            initialvalue=1.0, minvalue=0.01, maxvalue=100, parent=self)
        if factor is None:
            return
        self.snapshot()
        self.steps = tas_ops.scale_waits(self.steps, factor)
        self.refresh()

    def merge(self):
        self.snapshot()
        self.steps = tas_ops.merge_waits(self.steps)
        self.refresh()

    def goto(self):
        number = simpledialog.askinteger(i18n.tr("Aller à"), i18n.tr("Numéro d'étape :"), minvalue=1,
                                         maxvalue=max(1, len(self.steps)), parent=self)
        if number:
            self.refresh(select=[number - 1])

    def apply(self):
        self.on_apply([copy.deepcopy(step) for step in self.steps])
        self.destroy()
