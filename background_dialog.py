""" "Wallpaper" window: type (colour, gradient, changing gradient, image, GIF, video), colours,
image fit (fill, fit, stretch, tile, center), loop, darkening.
The preview is applied live to the grid; "Cancel" restores the previous background. """
import copy
import tkinter as tk
from tkinter import colorchooser, filedialog

import customtkinter as ctk

import background as bg
import i18n
from theme import T

TYPE_LABELS = {
    "none": "Aucun (couleur du thème)", "color": "Couleur unie", "gradient": "Dégradé",
    "cycle": "Dégradé qui change de couleur", "image": "Image", "gif": "GIF animé", "video": "Vidéo courte",
}
FIT_LABELS = {
    "cover": "Remplir (recadrer)", "contain": "Ajuster (bandes de couleur)", "stretch": "Étirer",
    "tile": "Mosaïque (répéter)", "center": "Centrer (taille d'origine)",
}
FILE_TYPES = {
    "image": [("Images", "*.png *.jpg *.jpeg *.bmp *.webp"), ("Tous les fichiers", "*.*")],
    "gif": [("GIF animé", "*.gif"), ("Tous les fichiers", "*.*")],
    "video": [("Vidéos", "*.mp4 *.avi *.mov *.mkv *.webm"), ("Tous les fichiers", "*.*")],
}


class BackgroundDialog(ctk.CTkToplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title(i18n.tr("Fond d'écran de la grille"))
        self.geometry("560x760")
        self.minsize(420, 420)
        self.transient(app)
        self.original = bg.normalize(app.config_data.get("background"))
        self.cfg = copy.deepcopy(self.original)
        self._job = None
        self.after(150, lambda: self.winfo_exists() and self.grab_set())

        body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=(10, 0))
        ctk.CTkLabel(body, text=i18n.tr("Fond d'écran de la grille"),
                     font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(4, 2))
        ctk.CTkLabel(body, text=i18n.tr("Visible entre les boutons. L'aperçu est appliqué en direct."),
                     text_color=T("#9CA3AF", "text"), font=ctk.CTkFont(size=11)).pack(pady=(0, 10))

        self.type_var = tk.StringVar(value=i18n.tr(TYPE_LABELS[self.cfg["type"]]))
        ctk.CTkOptionMenu(body, values=[i18n.tr(v) for v in TYPE_LABELS.values()], variable=self.type_var,
                          command=self._type_changed, width=320).pack(anchor="w", padx=14)

        # --- colours / gradients ---
        self.color_frame = ctk.CTkFrame(body, fg_color="transparent")
        ctk.CTkLabel(self.color_frame, text=i18n.tr("Préréglages"), anchor="w",
                     text_color=T("#D1D5DB", "text")).pack(fill="x", pady=(8, 2))
        presets = ctk.CTkFrame(self.color_frame, fg_color="transparent")
        presets.pack(fill="x")
        for name, (c1, c2) in bg.PRESETS.items():
            ctk.CTkButton(presets, text=i18n.tr(name), width=64, height=30, fg_color=c2, hover_color=c1,
                          text_color="#FFFFFF", font=ctk.CTkFont(size=11),
                          command=lambda a=c1, b=c2: self._preset(a, b)).pack(side="left", padx=(0, 4), pady=2)
        self.color1 = self._color_row(self.color_frame, "Couleur", "color")
        self.color2_row = self._color_row(self.color_frame, "Seconde couleur", "color2")
        self.angle_frame = ctk.CTkFrame(self.color_frame, fg_color="transparent")
        ctk.CTkLabel(self.angle_frame, text=i18n.tr("Direction du dégradé"), anchor="w",
                     text_color=T("#D1D5DB", "text")).pack(side="left")
        self.angle_slider = ctk.CTkSlider(self.angle_frame, from_=0, to=360, number_of_steps=72, width=200,
                                          command=lambda v: self._set("angle", v))
        self.angle_slider.set(self.cfg["angle"])
        self.angle_slider.pack(side="left", padx=10)

        # --- changing gradient ---
        self.cycle_frame = ctk.CTkFrame(body, fg_color="transparent")
        ctk.CTkLabel(self.cycle_frame, text=i18n.tr("Couleurs du cycle (cliquer pour changer)"), anchor="w",
                     text_color=T("#D1D5DB", "text")).pack(fill="x", pady=(8, 2))
        self.swatches = ctk.CTkFrame(self.cycle_frame, fg_color="transparent")
        self.swatches.pack(fill="x")
        row = ctk.CTkFrame(self.cycle_frame, fg_color="transparent")
        row.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(row, text=i18n.tr("Un cycle complet dure (secondes)"), text_color=T("#D1D5DB", "text")).pack(side="left")
        self.cycle_entry = ctk.CTkEntry(row, width=70)
        self.cycle_entry.insert(0, str(int(self.cfg["cycle_seconds"])))
        self.cycle_entry.pack(side="left", padx=10)
        self.cycle_entry.bind("<KeyRelease>", lambda _e: self._set("cycle_seconds", self.cycle_entry.get()))
        self._build_swatches()

        # --- file ---
        self.file_frame = ctk.CTkFrame(body, fg_color="transparent")
        ctk.CTkLabel(self.file_frame, text=i18n.tr("Fichier"), anchor="w", text_color=T("#D1D5DB", "text")).pack(fill="x", pady=(8, 2))
        line = ctk.CTkFrame(self.file_frame, fg_color="transparent")
        line.pack(fill="x")
        self.path_entry = ctk.CTkEntry(line)
        self.path_entry.pack(side="left", fill="x", expand=True)
        self.path_entry.insert(0, self.cfg["path"])
        self.path_entry.bind("<KeyRelease>", lambda _e: self._set("path", self.path_entry.get().strip()))
        ctk.CTkButton(line, text=i18n.tr("Parcourir…"), width=100, command=self._browse).pack(side="left", padx=(8, 0))
        ctk.CTkLabel(self.file_frame, text=i18n.tr("Ajustement de l'image"), anchor="w",
                     text_color=T("#D1D5DB", "text")).pack(fill="x", pady=(10, 2))
        self.fit_var = tk.StringVar(value=i18n.tr(FIT_LABELS[self.cfg["fit"]]))
        ctk.CTkOptionMenu(self.file_frame, values=[i18n.tr(v) for v in FIT_LABELS.values()], variable=self.fit_var,
                          command=self._fit_changed, width=300).pack(anchor="w")
        self.loop_var = tk.BooleanVar(value=self.cfg["loop"])
        self.loop_box = ctk.CTkCheckBox(self.file_frame, text=i18n.tr("Rejouer en boucle (sinon : reste sur la dernière image)"),
                                        variable=self.loop_var, command=lambda: self._set("loop", self.loop_var.get()))
        self.loop_box.pack(anchor="w", pady=(10, 0))

        # --- darken ---
        self.dim_frame = ctk.CTkFrame(body, fg_color="transparent")
        ctk.CTkLabel(self.dim_frame, text=i18n.tr("Assombrir (pour bien lire les boutons)"), anchor="w",
                     text_color=T("#D1D5DB", "text")).pack(fill="x", pady=(10, 2))
        self.dim_slider = ctk.CTkSlider(self.dim_frame, from_=0, to=85, number_of_steps=17,
                                        command=lambda v: self._set("dim", v))
        self.dim_slider.set(self.cfg["dim"])
        self.dim_slider.pack(fill="x")

        self.message = ctk.CTkLabel(body, text="", anchor="w", justify="left", wraplength=480, text_color=T("#FBBF24", "text"))
        self.message.pack(fill="x", padx=14, pady=(10, 4))
        self.body = body

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(fill="x", padx=14, pady=10)
        ctk.CTkButton(buttons, text=i18n.tr("Annuler"), fg_color=T("#374151"), hover_color=T("#4B5563"),
                      command=self._cancel).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ctk.CTkButton(buttons, text=i18n.tr("Enregistrer"), command=self._save).pack(side="left", expand=True, fill="x", padx=(6, 0))
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self._update_visibility()

    # ---------------------------------------------------------------- colour rows
    def _color_row(self, parent, label, key):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(frame, text=i18n.tr(label), width=130, anchor="w", text_color=T("#D1D5DB", "text")).pack(side="left")
        swatch = ctk.CTkButton(frame, text="", width=40, height=28, fg_color=self.cfg[key],
                               hover_color=self.cfg[key], command=lambda: self._pick(key, swatch, entry))
        swatch.pack(side="left")
        entry = ctk.CTkEntry(frame, width=100)
        entry.insert(0, self.cfg[key])
        entry.pack(side="left", padx=8)
        entry.bind("<KeyRelease>", lambda _e: self._typed(key, swatch, entry))
        frame.swatch, frame.entry = swatch, entry
        return frame

    def _typed(self, key, swatch, entry):
        text = entry.get().strip()
        if bg._is_hex(text):
            swatch.configure(fg_color=text, hover_color=text)
            self._set(key, text)

    def _pick(self, key, swatch, entry):
        chosen = colorchooser.askcolor(color=self.cfg[key], parent=self)[1]
        if chosen:
            entry.delete(0, "end")
            entry.insert(0, chosen.upper())
            swatch.configure(fg_color=chosen, hover_color=chosen)
            self._set(key, chosen.upper())

    def _preset(self, c1, c2):
        self.cfg["color"], self.cfg["color2"] = c1, c2
        for row, color in ((self.color1, c1), (self.color2_row, c2)):
            row.entry.delete(0, "end")
            row.entry.insert(0, color)
            row.swatch.configure(fg_color=color, hover_color=color)
        if self.cfg["type"] not in ("gradient", "color"):
            self.cfg["type"] = "gradient"
            self.type_var.set(i18n.tr(TYPE_LABELS["gradient"]))
        self._update_visibility()
        self._apply()

    def _build_swatches(self):
        for child in self.swatches.winfo_children():
            child.destroy()
        for number, color in enumerate(self.cfg["cycle_colors"]):
            ctk.CTkButton(self.swatches, text="", width=44, height=34, fg_color=color, hover_color=color,
                          command=lambda n=number: self._pick_cycle(n)).pack(side="left", padx=(0, 6))
        if len(self.cfg["cycle_colors"]) < 6:
            ctk.CTkButton(self.swatches, text="＋", width=34, height=34, fg_color=T("#374151"),
                          command=self._add_cycle).pack(side="left", padx=(0, 6))
        if len(self.cfg["cycle_colors"]) > 2:
            ctk.CTkButton(self.swatches, text="−", width=34, height=34, fg_color=T("#374151"),
                          command=self._remove_cycle).pack(side="left")

    def _pick_cycle(self, number):
        chosen = colorchooser.askcolor(color=self.cfg["cycle_colors"][number], parent=self)[1]
        if chosen:
            self.cfg["cycle_colors"][number] = chosen.upper()
            self._build_swatches()
            self._apply()

    def _add_cycle(self):
        self.cfg["cycle_colors"].append(self.cfg["cycle_colors"][-1])
        self._build_swatches()
        self._apply()

    def _remove_cycle(self):
        self.cfg["cycle_colors"].pop()
        self._build_swatches()
        self._apply()

    # ---------------------------------------------------------------- reactions
    def _reverse(self, labels, text):
        return next((key for key, value in labels.items() if i18n.tr(value) == text), None)

    def _type_changed(self, text):
        self.cfg["type"] = self._reverse(TYPE_LABELS, text) or "none"
        self._update_visibility()
        self._apply()

    def _fit_changed(self, text):
        self.cfg["fit"] = self._reverse(FIT_LABELS, text) or "cover"
        self._apply()

    def _set(self, key, value):
        self.cfg[key] = value
        self._apply(delay=180)

    def _browse(self):
        kind = self.cfg["type"]
        path = filedialog.askopenfilename(parent=self, title=i18n.tr("Choisir le fichier de fond"),
                                          filetypes=FILE_TYPES.get(kind, FILE_TYPES["image"]))
        if path:
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, path)
            self._set("path", path)

    def _update_visibility(self):
        kind = self.cfg["type"]
        for frame in (self.color_frame, self.cycle_frame, self.file_frame, self.dim_frame):
            frame.pack_forget()
        before = self.message
        if kind in ("color", "gradient", "cycle"):
            self.color_frame.pack(fill="x", padx=14, before=before)
            for row in (self.color1, self.color2_row, self.angle_frame):
                row.pack_forget()
            if kind in ("color", "gradient"):
                self.color1.pack(fill="x", pady=(8, 0))
            if kind == "gradient":
                self.color2_row.pack(fill="x", pady=(8, 0))
            if kind in ("gradient", "cycle"):
                self.angle_frame.pack(fill="x", pady=(10, 0))
        if kind == "cycle":
            self.cycle_frame.pack(fill="x", padx=14, before=before)
        if kind in ("image", "gif", "video"):
            self.file_frame.pack(fill="x", padx=14, before=before)
            self.loop_box.pack_forget()
            if kind != "image":
                self.loop_box.pack(anchor="w", pady=(10, 0))
            self.dim_frame.pack(fill="x", padx=14, before=before)

    def _apply(self, delay=0):
        if self._job is not None:
            self.after_cancel(self._job)
        self._job = self.after(delay, self._apply_now)

    def _apply_now(self):
        self._job = None
        self.cfg = bg.normalize(self.cfg)
        error = self.app.background.configure(self.cfg)
        self.message.configure(text=i18n.tr(error) if error else "")

    def _cancel(self):
        self.app.background.configure(self.original)
        self.destroy()

    def _save(self):
        self.cfg = bg.normalize(self.cfg)
        self.app.config_data["background"] = self.cfg
        self.app.background.configure(self.cfg)
        self.app.save_background_setting()
        self.destroy()
