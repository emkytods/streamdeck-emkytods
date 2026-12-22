""""Save as custom action" and "Insert custom action" windows."""
from tkinter import messagebox

import customtkinter as ctk

import tas_ops
import user_actions


def _window(parent, title):
    previous = parent.grab_current()
    window = ctk.CTkToplevel(parent)
    window.title(title)
    window.geometry("520x500")
    window.transient(parent)
    window.after(150, lambda: window.winfo_exists() and window.grab_set())

    def closed(event):
        if event.widget is window and previous is not None:
            try:
                previous.grab_set()
            except Exception:
                pass

    window.bind("<Destroy>", closed, add="+")
    return window


def _lines(steps):
    rows = []
    for number, step in enumerate(steps, start=1):
        label, value, detail = tas_ops.describe(step) if step.get("action_type") else ("À choisir", "", "")
        rows.append(f"{number:>3}. {label}  {value}  {detail}".rstrip())
    return "\n".join(rows)


def _preview(parent, text):
    box = ctk.CTkTextbox(parent, wrap="none")
    box.pack(fill="both", expand=True, padx=15, pady=8)
    box.insert("1.0", text)
    box.configure(state="disabled")
    return box


def _library(parent):
    try:
        return user_actions.load()
    except (OSError, ValueError) as error:
        messagebox.showerror("Actions perso", f"Bibliothèque illisible : {error}\n"
                             f"{user_actions.LIBRARY_FILE}", parent=parent)
        return None


def open_save(parent, steps, selected_indices=()):
    window = _window(parent, "Enregistrer comme action perso")

    def field(label, value="", placeholder=""):
        ctk.CTkLabel(window, text=label, anchor="w").pack(fill="x", padx=15, pady=(8, 0))
        entry = ctk.CTkEntry(window, placeholder_text=placeholder)
        entry.pack(fill="x", padx=15)
        if value:
            entry.insert(0, value)
        return entry

    name = field("Nom de l'action", placeholder="Ex : Connexion au logiciel")
    # several lines selected in the list = prefilled; otherwise everything
    chosen = ", ".join(str(i + 1) for i in selected_indices) if len(selected_indices) > 1 else ""
    keep = field("Lignes à garder (vide = tout)", chosen, "Ex : 2-8, 11")
    exclude = field("Lignes à exclure (facultatif)", placeholder="Ex : 4-5")
    _preview(window, _lines(steps))

    def validate():
        title = name.get().strip()
        if not title:
            messagebox.showwarning("Actions perso", "Donne un nom à l'action.", parent=window)
            return
        try:
            block, warnings = user_actions.extract(steps, keep.get(), exclude.get())
        except ValueError as error:
            messagebox.showwarning("Actions perso", str(error), parent=window)
            return
        library = _library(window)
        if library is None:
            return
        question = f"Enregistrer {len(block)} étape(s) sous « {title} » ?"
        if title in library:
            question += "\nL'action du même nom sera remplacée."
        if warnings:
            question += "\n\nÀ vérifier :\n" + "\n".join(warnings[:6])
        if not messagebox.askyesno("Actions perso", question, parent=window):
            return
        library[title] = block
        try:
            user_actions.save(library)
        except OSError as error:
            messagebox.showerror("Actions perso", str(error), parent=window)
            return
        window.destroy()

    ctk.CTkButton(window, text="Enregistrer", command=validate).pack(pady=(0, 12))


def open_library(parent, on_insert):
    library = _library(parent)
    if library is None:
        return
    if not library:
        messagebox.showinfo("Actions perso", "Aucune action perso pour l'instant.", parent=parent)
        return
    window = _window(parent, "Insérer une action perso")
    names = sorted(library, key=str.lower)
    menu = ctk.CTkOptionMenu(window, values=names)
    menu.pack(fill="x", padx=15, pady=(15, 0))
    preview = _preview(window, _lines(library[names[0]]))
    menu.set(names[0])

    def show(title):
        preview.configure(state="normal")
        preview.delete("1.0", "end")
        preview.insert("1.0", _lines(library[title]))
        preview.configure(state="disabled")

    def apply():
        block = library[menu.get()]
        window.destroy()
        on_insert(block)

    def delete():
        title = menu.get()
        if not messagebox.askyesno("Actions perso", f"Supprimer « {title} » ?", parent=window):
            return
        del library[title]
        try:
            user_actions.save(library)
        except OSError as error:
            messagebox.showerror("Actions perso", str(error), parent=window)
            return
        window.destroy()

    menu.configure(command=show)
    buttons = ctk.CTkFrame(window, fg_color="transparent")
    buttons.pack(pady=(0, 12))
    ctk.CTkButton(buttons, text="Insérer", command=apply).pack(side="left", padx=4)
    ctk.CTkButton(buttons, text="Supprimer", fg_color="#991B1B", hover_color="#7F1D1D",
                  command=delete).pack(side="left", padx=4)
