"""Main application windows split out of the large class."""

import time
import json
import os
import tkinter as tk
import small_screen
from tkinter import filedialog, messagebox, simpledialog

import customtkinter as ctk

import i18n

from app_data_helpers import (
    execution_log_export_message,
    execution_log_status,
    execution_log_text,
)
import logs
from config import (
    ensure_profiles,
    create_profile,
    duplicate_profile,
    rename_profile,
    save_active_profile,
    delete_profile,
    export_profile,
    import_profile,
    profile_is_dirty,
    save_config,
)
from config import DEFAULT_ROWS, DEFAULT_COLUMNS
from app_data_helpers import (
    option_code,
    parse_grid_size,
    settings_status,
)
from folders import disable_triggers
from profile_safety import count_risky_steps
from system_actions import is_autostart_enabled, set_autostart
from theme import T, normalize as normalize_theme


def open_profiles(app):
    """Opens the profile management window."""
    ensure_profiles(app.config_data)
    profile_window = ctk.CTkToplevel(app)
    profile_window.title("Profils")
    profile_window.geometry("420x560")
    profile_window.minsize(380, 520)
    profile_window.resizable(False, False)
    profile_window.grab_set()

    ctk.CTkLabel(
        profile_window,
        text="Profils de configuration",
        font=ctk.CTkFont(size=21, weight="bold"),
    ).pack(pady=(25, 8))

    ctk.CTkLabel(
        profile_window,
        text="Chaque profil possède sa propre grille, ses boutons et ses raccourcis.",
        text_color=T("#9CA3AF", "text"),
        wraplength=350,
    ).pack(pady=(0, 18))

    profile_var = tk.StringVar(value=app.config_data["active_profile"])
    profile_menu = ctk.CTkOptionMenu(
        profile_window,
        values=list(app.config_data["profiles"]),
        variable=profile_var,
        width=260,
    )
    profile_menu.pack(pady=(0, 6))

    profile_state = ctk.CTkLabel(
        profile_window,
        text="",
        wraplength=360,
        justify="center",
        font=ctk.CTkFont(size=12, weight="bold"),
    )
    profile_state.pack(pady=(0, 14))

    def refresh_profile_state():
        try:
            if not profile_window.winfo_exists():
                return
            active = app.config_data["active_profile"]
            if profile_is_dirty(app.config_data):
                profile_state.configure(
                    text=f"⚠ Le profil « {active} » a des modifications non sauvegardées. "
                         "Clique sur « Sauvegarder les profils » pour les garder.",
                    text_color=T("#FBBF24", "text"),
                )
            else:
                profile_state.configure(
                    text=f"✔ Le profil « {active} » est à jour (tout est sauvegardé).",
                    text_color=T("#4ADE80", "text"),
                )
            profile_window.after(700, refresh_profile_state)
        except tk.TclError:
            pass

    refresh_profile_state()

    def close_window():
        profile_window.destroy()

    def switch_selected():
        app.switch_profile(profile_var.get())
        close_window()

    def create_new():
        name = simpledialog.askstring(
            "Nouveau profil",
            "Nom du nouveau profil :",
            parent=profile_window,
        )
        if not name or not name.strip():
            return
        name = name.strip()
        if name in app.config_data["profiles"]:
            messagebox.showwarning(
                "Profil existant",
                "Un profil porte déjà ce nom.",
                parent=profile_window,
            )
            return
        create_profile(app.config_data, name)
        save_config(app.config_data)
        profile_var.set(name)
        profile_menu.configure(values=list(app.config_data["profiles"]))
        app.refresh_profile_menu()

    def duplicate_selected():
        source_name = profile_var.get()
        name = simpledialog.askstring(
            "Dupliquer le profil",
            f"Nom de la copie de « {source_name} » :",
            parent=profile_window,
        )
        if not name or not name.strip():
            return
        name = name.strip()
        if name in app.config_data["profiles"]:
            messagebox.showwarning(
                "Profil existant",
                "Un profil porte déjà ce nom.",
                parent=profile_window,
            )
            return
        save_active_profile(app.config_data)
        duplicate_profile(app.config_data, source_name, name)
        save_config(app.config_data)
        profile_var.set(name)
        profile_menu.configure(values=list(app.config_data["profiles"]))
        app.refresh_profile_menu()

    def rename_selected():
        old_name = profile_var.get()
        name = simpledialog.askstring(
            "Renommer le profil",
            f"Nouveau nom pour « {old_name} » :",
            initialvalue=old_name,
            parent=profile_window,
        )
        if name is None:
            return
        try:
            rename_profile(app.config_data, old_name, name)
        except ValueError as error:
            messagebox.showwarning("Renommage impossible", str(error), parent=profile_window)
            return
        save_config(app.config_data)
        profile_var.set(name.strip())
        profile_menu.configure(values=list(app.config_data["profiles"]))
        app.refresh_profile_menu()
        app.status_label.configure(
            text=f"● Profil renommé en « {name.strip()} »",
            text_color=T("#4ADE80", "text"),
        )

    def save_profiles():
        save_active_profile(app.config_data)
        save_config(app.config_data)
        app.status_label.configure(
            text="● Profils sauvegardés",
            text_color=T("#4ADE80", "text"),
        )

    def remove_selected():
        name = profile_var.get()
        if not messagebox.askyesno(
            "Supprimer le profil",
            f"Supprimer le profil « {name} » ?",
            parent=profile_window,
        ):
            return
        try:
            delete_profile(app.config_data, name)
        except ValueError as error:
            messagebox.showwarning("Suppression impossible", str(error), parent=profile_window)
            return
        app.current_path = []
        save_config(app.config_data)
        app.reset_history()
        app.unregister_all_hotkeys()
        app.refresh_grid()
        app.register_all_hotkeys()
        profile_var.set(app.config_data["active_profile"])
        profile_menu.configure(values=list(app.config_data["profiles"]))
        app.refresh_profile_menu()

    actions_frame = ctk.CTkFrame(profile_window, fg_color="transparent")
    actions_frame.pack(fill="x", padx=35, pady=5)
    for column in range(4):
        actions_frame.grid_columnconfigure(column, weight=1)
    ctk.CTkButton(actions_frame, text="Charger", command=switch_selected).grid(
        row=0, column=0, padx=(0, 3), sticky="ew"
    )
    ctk.CTkButton(actions_frame, text="Créer", command=create_new).grid(
        row=0, column=1, padx=3, sticky="ew"
    )
    ctk.CTkButton(actions_frame, text="Dupliquer", command=duplicate_selected).grid(
        row=0, column=2, padx=3, sticky="ew"
    )
    ctk.CTkButton(
        actions_frame,
        text="Supprimer",
        fg_color=T("#7F1D1D"),
        hover_color=T("#991B1B"),
        command=remove_selected,
    ).grid(row=0, column=3, padx=(3, 0), sticky="ew")

    def export_selected():
        name = profile_var.get()
        path = filedialog.asksaveasfilename(
            parent=profile_window,
            title="Exporter le profil",
            defaultextension=".json",
            initialfile=f"{name}.json",
            filetypes=[("Profil StreamDeck Emkytods", "*.json")],
        )
        if not path:
            return
        try:
            payload = export_profile(app.config_data, name)
            with open(path, "w", encoding="utf-8") as file:
                json.dump(payload, file, indent=4, ensure_ascii=False)
        except OSError as error:
            messagebox.showerror("Export impossible", str(error), parent=profile_window)
            return
        app.status_label.configure(
            text=f"● Profil « {name} » exporté",
            text_color=T("#4ADE80", "text"),
        )

    def import_from_file():
        path = filedialog.askopenfilename(
            parent=profile_window,
            title="Importer un profil",
            filetypes=[("Profil StreamDeck Emkytods", "*.json"), ("Tous les fichiers", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as file:
                payload = json.load(file)
            if not isinstance(payload, dict):
                raise ValueError("Ce fichier n'est pas un profil StreamDeck Emkytods valide.")
            risky = count_risky_steps(payload.get("profile", payload))
            if risky and not messagebox.askyesno(
                "Profil importé : vérifie sa source",
                f"Ce profil contient {risky} étape(s) qui lancent des programmes, des scripts, "
                "ferment des programmes ou pilotent l'alimentation de l'ordinateur.\n\n"
                "Importe-le seulement si tu fais confiance à la personne qui te l'a envoyé. "
                "Continuer ?",
                parent=profile_window,
            ):
                return
            suggestion = str(payload.get("name") or os.path.splitext(os.path.basename(path))[0])
            name = simpledialog.askstring(
                "Importer le profil",
                "Nom du profil importé :",
                initialvalue=suggestion,
                parent=profile_window,
            )
            if not name or not name.strip():
                return
            name = name.strip()
            base_name, number = name, 2
            while name in app.config_data["profiles"]:
                name = f"{base_name} ({number})"
                number += 1
            disabled = disable_triggers(payload.get("profile", payload).get("buttons", {}))
            import_profile(app.config_data, payload, name)
            if disabled:
                messagebox.showinfo(
                    "Déclencheurs désactivés",
                    f"{disabled} déclencheur(s) automatique(s) du profil importé ont été "
                    "désactivés par sécurité. Réactive-les dans l'éditeur de chaque bouton "
                    "si tu leur fais confiance.",
                    parent=profile_window,
                )
        except (OSError, ValueError) as error:
            messagebox.showerror("Import impossible", str(error), parent=profile_window)
            return
        save_config(app.config_data)
        profile_var.set(name)
        profile_menu.configure(values=list(app.config_data["profiles"]))
        app.refresh_profile_menu()

    exchange_frame = ctk.CTkFrame(profile_window, fg_color="transparent")
    exchange_frame.pack(fill="x", padx=35, pady=(10, 0))
    for column in range(3):
        exchange_frame.grid_columnconfigure(column, weight=1)
    ctk.CTkButton(
        exchange_frame,
        text="Renommer…",
        fg_color=T("#374151"),
        hover_color=T("#4B5563"),
        command=rename_selected,
    ).grid(row=0, column=0, padx=(0, 4), sticky="ew")
    ctk.CTkButton(
        exchange_frame,
        text="Exporter…",
        fg_color=T("#374151"),
        hover_color=T("#4B5563"),
        command=export_selected,
    ).grid(row=0, column=1, padx=4, sticky="ew")
    ctk.CTkButton(
        exchange_frame,
        text="Importer…",
        fg_color=T("#374151"),
        hover_color=T("#4B5563"),
        command=import_from_file,
    ).grid(row=0, column=2, padx=(4, 0), sticky="ew")

    ctk.CTkButton(
        profile_window,
        text="Sauvegarder les profils",
        fg_color=T("#2563EB"),
        hover_color=T("#1D4ED8"),
        command=save_profiles,
    ).pack(fill="x", padx=35, pady=(12, 0))

    ctk.CTkButton(
        profile_window,
        text="Fermer",
        fg_color=T("#374151"),
        hover_color=T("#4B5563"),
        command=close_window,
    ).pack(fill="x", padx=35, pady=(18, 20))


def open_execution_log(app):
    """Opens the execution log window."""
    log_window = ctk.CTkToplevel(app)
    log_window.title("Journal d'exécution")
    log_window.geometry("720x480")
    log_window.minsize(560, 320)
    log_window.grab_set()

    ctk.CTkLabel(
        log_window,
        text="Journal d'exécution",
        font=ctk.CTkFont(size=21, weight="bold"),
    ).pack(pady=(20, 8))

    log_box = ctk.CTkTextbox(log_window, wrap="word")
    log_box.pack(fill="both", expand=True, padx=20, pady=(5, 12))
    log_box.tag_config("error", foreground="#F87171")
    log_box.tag_config("warning", foreground="#FBBF24")

    if app.execution_log:
        for item in app.execution_log:
            log_box.insert(
                "end",
                f"[{item['timestamp']}] {item['message']}\n",
                item.get("level", "info"),
            )
        log_box.see("end")
    else:
        log_box.insert("end", execution_log_status(app.execution_log))
    log_box.configure(state="disabled")

    def clear_log():
        app.execution_log.clear()
        log_window.destroy()
        app.open_execution_log()

    def copy_log():
        app.clipboard_clear()
        app.clipboard_append(execution_log_text(app.execution_log))

    def export_log():
        if not app.execution_log:
            messagebox.showinfo("Journal vide", "Il n'y a rien à exporter.", parent=log_window)
            return
        path = filedialog.asksaveasfilename(
            parent=log_window,
            title="Exporter le journal",
            defaultextension=".csv",
            initialfile=time.strftime("journal_%Y%m%d_%H%M.csv"),
            filetypes=[("Tableur CSV (Excel)", "*.csv"), ("Texte", "*.txt")],
        )
        if not path:
            return
        try:
            count = logs.export(app.execution_log, path)
        except OSError as error:
            messagebox.showerror("Export impossible", str(error), parent=log_window)
            return
        messagebox.showinfo(
            "Journal exporté",
            execution_log_export_message(count, path),
            parent=log_window,
        )

    buttons = ctk.CTkFrame(log_window, fg_color="transparent")
    buttons.pack(fill="x", padx=20, pady=(0, 15))
    ctk.CTkButton(
        buttons,
        text="Copier",
        width=100,
        fg_color=T("#374151"),
        hover_color=T("#4B5563"),
        command=copy_log,
    ).pack(side="left")
    ctk.CTkButton(
        buttons,
        text="Exporter…",
        width=100,
        fg_color=T("#374151"),
        hover_color=T("#4B5563"),
        command=export_log,
    ).pack(side="left", padx=(8, 0))
    ctk.CTkButton(
        buttons,
        text="Effacer",
        width=100,
        fg_color=T("#374151"),
        hover_color=T("#4B5563"),
        command=clear_log,
    ).pack(side="left", padx=8)
    ctk.CTkButton(
        buttons,
        text="Fermer",
        width=100,
        command=log_window.destroy,
    ).pack(side="right")


def open_settings(app):
    settings = ctk.CTkToplevel(app)
    settings.title("Paramètres")
    settings.geometry("540x720")
    settings.minsize(420, 520)
    settings.grab_set()

    body = ctk.CTkScrollableFrame(settings, fg_color="transparent")
    body.pack(fill="both", expand=True, padx=10, pady=(10, 0))

    def section(title):
        ctk.CTkLabel(
            body,
            text=title,
            anchor="w",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=T("#60A5FA", "text")
        ).pack(fill="x", padx=20, pady=(18, 6))

    ctk.CTkLabel(
        body,
        text="Paramètres",
        font=ctk.CTkFont(size=22, weight="bold")
    ).pack(pady=(10, 0))

    section("Grille du profil actif")
    grid_frame = ctk.CTkFrame(body, fg_color="transparent")
    grid_frame.pack(fill="x", padx=20)
    grid_frame.grid_columnconfigure(0, weight=1)
    grid_frame.grid_columnconfigure(1, weight=1)
    ctk.CTkLabel(grid_frame, text="Lignes", anchor="w").grid(row=0, column=0, sticky="w")
    ctk.CTkLabel(grid_frame, text="Colonnes", anchor="w").grid(row=0, column=1, sticky="w", padx=(12, 0))
    rows_entry = ctk.CTkEntry(grid_frame)
    rows_entry.grid(row=1, column=0, sticky="ew", pady=(4, 0))
    rows_entry.insert(0, str(app.config_data.get("rows", DEFAULT_ROWS)))
    columns_entry = ctk.CTkEntry(grid_frame)
    columns_entry.grid(row=1, column=1, sticky="ew", padx=(12, 0), pady=(4, 0))
    columns_entry.insert(0, str(app.config_data.get("columns", DEFAULT_COLUMNS)))
    ctk.CTkLabel(
        body,
        text="Réduire la grille archive les boutons qui ne rentrent plus.",
        anchor="w",
        text_color=T("#9CA3AF", "text"),
        font=ctk.CTkFont(size=11)
    ).pack(fill="x", padx=20, pady=(4, 0))

    section("Affichage")
    initial_settings = settings_status(app.config_data)
    show_hotkeys_var = tk.BooleanVar(
        value=initial_settings["show_hotkeys"]
    )
    ctk.CTkSwitch(
        body,
        text="Afficher les raccourcis sur les boutons",
        variable=show_hotkeys_var,
        onvalue=True,
        offvalue=False
    ).pack(anchor="w", padx=20, pady=4)
    theme_names = {"dark": "Sombre", "light": "Clair (bêta)", "system": "Comme Windows"}
    theme_row = ctk.CTkFrame(body, fg_color="transparent")
    theme_row.pack(fill="x", padx=20, pady=(4, 0))
    ctk.CTkLabel(theme_row, text="Thème :", anchor="w").pack(side="left")
    theme_var = tk.StringVar(
        value=theme_names[normalize_theme(app.config_data.get("theme", "dark"))]
    )
    ctk.CTkOptionMenu(theme_row, values=list(theme_names.values()), variable=theme_var,
                      width=170).pack(side="left", padx=10)
    ctk.CTkButton(
        body, text="🖼  Fond d'écran de la grille…", width=240, fg_color=T("#374151"),
        hover_color=T("#4B5563"), command=app.open_background
    ).pack(anchor="w", padx=20, pady=(8, 0))
    compact_names = {"auto": "Automatique", "on": "Activé", "off": "Désactivé"}
    compact_row = ctk.CTkFrame(body, fg_color="transparent")
    compact_row.pack(fill="x", padx=20, pady=(6, 0))
    ctk.CTkLabel(compact_row, text="Mode petit écran (7 pouces) :", anchor="w").pack(side="left")
    compact_var = tk.StringVar(
        value=compact_names.get(app.config_data.get("compact_mode", "auto"), "Automatique")
    )
    ctk.CTkOptionMenu(compact_row, values=list(compact_names.values()), variable=compact_var,
                      width=150).pack(side="left", padx=10)
    fullscreen_var = tk.BooleanVar(value=initial_settings["fullscreen"])
    ctk.CTkCheckBox(
        body, text="Démarrer en plein écran (F11 pour basculer)", variable=fullscreen_var,
        onvalue=True, offvalue=False
    ).pack(anchor="w", padx=20, pady=(6, 0))
    ctk.CTkLabel(
        body,
        text="Taille des boutons : − / + en haut de la fenêtre ou Ctrl + molette.\n"
             "Largeur de la barre latérale : glisse le séparateur (double-clic = défaut).",
        anchor="w",
        justify="left",
        text_color=T("#9CA3AF", "text"),
        font=ctk.CTkFont(size=11)
    ).pack(fill="x", padx=20, pady=(4, 0))

    section("Système")
    hotkeys_enabled_var = tk.BooleanVar(
        value=initial_settings["hotkeys_enabled"]
    )
    ctk.CTkSwitch(
        body,
        text="Activer les raccourcis clavier globaux",
        variable=hotkeys_enabled_var,
        onvalue=True,
        offvalue=False
    ).pack(anchor="w", padx=20, pady=4)

    language_names = i18n.available_languages()
    language_var = tk.StringVar(
        value=language_names.get(app.config_data.get("language", "fr"), "Français")
    )
    language_row = ctk.CTkFrame(body, fg_color="transparent")
    language_row.pack(anchor="w", padx=20, pady=(8, 4))
    ctk.CTkLabel(language_row, text="Langue / Language").pack(side="left")
    ctk.CTkOptionMenu(
        language_row, values=list(language_names.values()), variable=language_var, width=140
    ).pack(side="left", padx=(10, 0))

    no_focus_var = tk.BooleanVar(value=app.config_data.get("no_focus", True))
    ctk.CTkSwitch(
        body,
        text="Ne pas prendre le focus (jeux en plein écran)",
        variable=no_focus_var,
        onvalue=True,
        offvalue=False
    ).pack(anchor="w", padx=20, pady=4)

    triggers_enabled_var = tk.BooleanVar(
        value=initial_settings["triggers_enabled"]
    )
    ctk.CTkSwitch(
        body,
        text="Activer les déclencheurs automatiques (heure, programme, démarrage…)",
        variable=triggers_enabled_var,
        onvalue=True,
        offvalue=False
    ).pack(anchor="w", padx=20, pady=4)
    ctk.CTkButton(
        body, text="Variables globales…", width=170, fg_color=T("#374151"),
        hover_color=T("#4B5563"), command=lambda: app.show_global_variables(settings)
    ).pack(anchor="w", padx=20, pady=(4, 8))

    try:
        autostart_initial = is_autostart_enabled()
    except Exception:
        autostart_initial = False
    autostart_var = tk.BooleanVar(value=autostart_initial)
    ctk.CTkSwitch(
        body,
        text="Lancer StreamDeck Emkytods au démarrage de Windows",
        variable=autostart_var,
        onvalue=True,
        offvalue=False
    ).pack(anchor="w", padx=20, pady=4)

    ctk.CTkLabel(
        body,
        text="Raccourci d'arrêt d'urgence (arrête la macro en cours)",
        anchor="w"
    ).pack(fill="x", padx=20, pady=(10, 0))
    stop_hotkey_frame = ctk.CTkFrame(body, fg_color="transparent")
    stop_hotkey_frame.pack(fill="x", padx=20, pady=(4, 0))
    stop_hotkey_var = tk.StringVar(value=app.config_data.get("stop_hotkey", "ctrl+alt+x"))
    ctk.CTkEntry(
        stop_hotkey_frame,
        textvariable=stop_hotkey_var,
        state="readonly"
    ).pack(side="left", fill="x", expand=True)
    ctk.CTkButton(
        stop_hotkey_frame,
        text="Effacer",
        width=70,
        fg_color=T("#7F1D1D"),
        hover_color=T("#991B1B"),
        command=lambda: stop_hotkey_var.set("")
    ).pack(side="right", padx=(8, 0))
    ctk.CTkButton(
        stop_hotkey_frame,
        text="Capturer",
        width=80,
        command=lambda: app.capture_hotkey_dialog(settings, stop_hotkey_var.set)
    ).pack(side="right", padx=(8, 0))

    def save_settings():

        grid_size, grid_error = parse_grid_size(rows_entry.get(), columns_entry.get())
        if grid_error == "numbers":
            messagebox.showerror("Erreur", "Entre des nombres valides.", parent=settings)
            return
        if grid_error == "positive":
            messagebox.showerror("Erreur", "Il faut au moins 1 ligne et 1 colonne.", parent=settings)
            return
        if grid_error == "limit":
            messagebox.showwarning(
                "Limite",
                "Maximum conseillé : 8 lignes et 10 colonnes.",
                parent=settings
            )
            return
        rows, columns = grid_size

        if not app.resize_grid(rows, columns):
            return

        if autostart_var.get() != autostart_initial:
            try:
                set_autostart(autostart_var.get())
            except Exception as error:
                messagebox.showwarning(
                    "Démarrage automatique",
                    f"Impossible de modifier le démarrage automatique : {error}",
                    parent=settings
                )

        app.config_data["show_hotkeys_on_buttons"] = show_hotkeys_var.get()
        app.config_data["theme"] = option_code(theme_names, theme_var.get(), "dark")
        ctk.set_appearance_mode(app.config_data["theme"])
        app.config_data["compact_mode"] = option_code(
            compact_names, compact_var.get(), "auto"
        )
        app.config_data["fullscreen"] = bool(fullscreen_var.get())
        app.after(100, app.update_compact)
        app.config_data["hotkeys_enabled"] = hotkeys_enabled_var.get()
        app.config_data["stop_hotkey"] = stop_hotkey_var.get()
        app.config_data["triggers_enabled"] = triggers_enabled_var.get()
        chosen_language = option_code(language_names, language_var.get(), "fr")
        language_changed = chosen_language != app.config_data.get("language", "fr")
        app.config_data["language"] = chosen_language
        app.config_data["no_focus"] = bool(no_focus_var.get())
        small_screen.apply_focus_setting(app)

        app.commit()
        app.unregister_all_hotkeys()
        app.refresh_grid()
        app.register_all_hotkeys()

        settings.destroy()
        if language_changed:
            messagebox.showinfo(
                "Langue / Language",
                "Redémarre l'application pour appliquer la langue.\n\n"
                "Restart the application to apply the language."
            )

    footer = ctk.CTkFrame(settings, fg_color="transparent")
    footer.pack(fill="x", padx=30, pady=18)
    ctk.CTkButton(
        footer,
        text="Annuler",
        height=40,
        fg_color=T("#374151"),
        hover_color=T("#4B5563"),
        command=settings.destroy
    ).pack(side="left", expand=True, fill="x", padx=(0, 8))
    ctk.CTkButton(
        footer,
        text="Enregistrer",
        height=40,
        command=save_settings
    ).pack(side="right", expand=True, fill="x", padx=(8, 0))
