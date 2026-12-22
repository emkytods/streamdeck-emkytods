"""Reusable interface components of StreamDeck Emkytods.

- PathField: text box + "Browse..." button (file or folder)
- Collapsible: foldable section ("Advanced options")
- pick_screen_point: choose a point on screen by clicking it
- pick_screen_region: draw an area on screen
- capture_screen_image: crop an image on screen and save it as PNG
- pick_screen_color: eyedropper (colour of a screen pixel)
- capture_cursor_after: remember the mouse position after a countdown
- open_action_picker: action selection window (search + groups + descriptions)"""
import os
import time
import tkinter as tk
import small_screen
from tkinter import filedialog, messagebox

import customtkinter as ctk

from theme import T

import i18n

from action_catalog import ACTION_DEFINITIONS

GROUP_ORDER = [
    "Programmes", "Web", "Clavier", "Souris", "Blocs", "Variables", "Détection", "Fenêtres", "Audio",
    "Médias", "Système", "Windows", "Productivité", "Temporisation", "Flux avancé",
]

ALL_FILES = ("Tous les fichiers", "*.*")
BROWSE_FILETYPES = {
    "program": [("Programmes et scripts", "*.exe *.bat *.cmd *.com *.lnk *.py *.pyw *.ps1"), ALL_FILES],
    "python": [("Scripts Python", "*.py *.pyw"), ALL_FILES],
    "powershell": [("Scripts PowerShell", "*.ps1"), ALL_FILES],
    "image": [("Images", "*.png *.jpg *.jpeg *.bmp *.webp"), ALL_FILES],
    "audio": [("Sons WAV", "*.wav"), ALL_FILES],
    "any": [ALL_FILES],
}


def watch_entry(entry, callback):
    """Calls callback(text) on every change: typing, paste, cut, loss of focus."""
    def fire(_event=None):
        try:
            callback(entry.get())
        except tk.TclError:
            pass

    entry.bind("<KeyRelease>", fire, add="+")
    entry.bind("<FocusOut>", fire, add="+")
    entry.bind("<<Paste>>", lambda _e: entry.after(20, fire), add="+")
    entry.bind("<<Cut>>", lambda _e: entry.after(20, fire), add="+")


def set_entry_text(entry, text):
    entry.delete(0, "end")
    if text:
        entry.insert(0, text)


# ============================================================
# PATH FIELD WITH "BROWSE" BUTTON
# ============================================================

class PathField(ctk.CTkFrame):
    """Text box + button to choose a file or a folder."""

    def __init__(self, parent, kind="program", placeholder="", initial="",
                 on_change=None, on_picked=None, button_text="📁 Parcourir…",
                 title=None):
        super().__init__(parent, fg_color="transparent")
        self.kind = kind  # program | python | powershell | image | any | folder
        self.on_change = on_change
        self.on_picked = on_picked
        self.title = title
        self.grid_columnconfigure(0, weight=1)
        self.entry = ctk.CTkEntry(self, placeholder_text=placeholder, height=32)
        self.entry.grid(row=0, column=0, sticky="ew")
        set_entry_text(self.entry, initial)
        watch_entry(self.entry, self._changed)
        self.button = ctk.CTkButton(
            self, text=button_text, width=112, height=32, command=self.browse
        )
        self.button.grid(row=0, column=1, padx=(6, 0))

    def _changed(self, text):
        if self.on_change:
            self.on_change(text)

    def get(self):
        return self.entry.get()

    def set(self, text):
        set_entry_text(self.entry, text)
        self._changed(text)

    def browse(self):
        parent = self.winfo_toplevel()
        current = os.path.expandvars(os.path.expanduser(self.entry.get().strip().strip('"')))
        initial_dir = None
        if current:
            if os.path.isdir(current):
                initial_dir = current
            elif os.path.isdir(os.path.dirname(current)):
                initial_dir = os.path.dirname(current)
        options = {"parent": parent}
        if initial_dir:
            options["initialdir"] = initial_dir
        if self.kind == "folder":
            path = filedialog.askdirectory(title=self.title or "Choisir un dossier", **options)
        else:
            path = filedialog.askopenfilename(
                title=self.title or "Choisir un fichier",
                filetypes=BROWSE_FILETYPES.get(self.kind, BROWSE_FILETYPES["any"]),
                **options
            )
        if path:
            path = os.path.normpath(path)
            self.set(path)
            if self.on_picked:
                self.on_picked(path)


# ============================================================
# FOLDABLE SECTION
# ============================================================

class Collapsible(ctk.CTkFrame):
    def __init__(self, parent, title, opened=False, on_toggle=None):
        super().__init__(parent, fg_color="transparent")
        self.title = title
        self.opened = opened
        self.on_toggle = on_toggle
        self.header = ctk.CTkButton(
            self,
            text=self._header_text(),
            anchor="w",
            height=26,
            fg_color="transparent",
            hover_color=T("#374151"),
            text_color=T("#9CA3AF", "text"),
            font=ctk.CTkFont(size=12),
            command=self.toggle
        )
        self.header.pack(fill="x")
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        if opened:
            self.body.pack(fill="x", padx=(14, 0))

    def _header_text(self):
        return ("▾  " if self.opened else "▸  ") + self.title

    def toggle(self):
        self.opened = not self.opened
        if self.opened:
            self.body.pack(fill="x", padx=(14, 0))
        else:
            self.body.pack_forget()
        self.header.configure(text=self._header_text())
        if self.on_toggle:
            self.on_toggle(self.opened)


# ============================================================
# ON-SCREEN SELECTION
# ============================================================

def _app_root(window):
    return window.nametowidget(".")


def _hide(window):
    try:
        window.withdraw()
    except tk.TclError:
        pass


def _restore(window, previous_grab):
    try:
        window.deiconify()
        window.lift()
        window.focus_force()
        if previous_grab is not None:
            window.after(60, lambda: _safe_grab(previous_grab))
    except tk.TclError:
        pass


def _safe_grab(widget):
    try:
        widget.grab_set()
    except tk.TclError:
        pass


def _run_overlay(window, mode, callback, before_restore=None):
    """Translucent veil over every screen. callback(result); None if cancelled.

    before_restore(result) is called once the veil is gone but BEFORE the editor window comes
    back: the right moment to capture the screen. Its return value replaces the result;
    an exception cancels with an error message."""
    from system_actions import get_virtual_screen

    root = _app_root(window)
    try:
        left, top, width, height = get_virtual_screen()
        if width <= 0 or height <= 0:
            raise OSError
    except Exception:
        left, top = 0, 0
        width, height = root.winfo_screenwidth(), root.winfo_screenheight()

    previous_grab = window.grab_current()
    _hide(window)

    overlay = tk.Toplevel(root)
    overlay.overrideredirect(True)
    overlay.geometry(f"{width}x{height}+{left}+{top}")
    overlay.attributes("-topmost", True)
    overlay.attributes("-alpha", 0.4)
    overlay.configure(bg="#000000")
    canvas = tk.Canvas(overlay, bg="#000000", highlightthickness=0, cursor="crosshair")
    canvas.pack(fill="both", expand=True)

    hint = (
        "Clique sur l'endroit voulu   •   Échap ou clic droit : annuler"
        if mode == "point"
        else "Maintiens le clic et dessine la zone   •   Échap ou clic droit : annuler"
    )
    canvas.create_text(
        width // 2, 46, text=hint, fill="#FFFFFF", font=("Segoe UI", 18, "bold")
    )
    coords = canvas.create_text(
        0, 0, text="", fill="#FBBF24", anchor="nw", font=("Segoe UI", 14, "bold")
    )
    state = {"start": None, "rect": None, "done": False}

    def finish(result):
        if state["done"]:
            return
        state["done"] = True
        try:
            overlay.grab_release()
        except tk.TclError:
            pass
        overlay.destroy()
        error = None
        if before_restore is not None and result is not None:
            try:
                root.update()      # let Windows remove the veil from the screen
                time.sleep(0.15)
                result = before_restore(result)
            except Exception as problem:
                result, error = None, problem
        _restore(window, previous_grab)
        if error is not None:
            messagebox.showerror("Capture impossible", str(error), parent=window)
        callback(result)

    def on_motion(event):
        canvas.coords(coords, event.x + 18, event.y + 18)
        canvas.itemconfigure(coords, text=f"{event.x_root}, {event.y_root}")

    def on_press(event):
        if mode == "point":
            finish((event.x_root, event.y_root))
        else:
            state["start"] = (event.x_root, event.y_root, event.x, event.y)

    def on_drag(event):
        on_motion(event)
        start = state["start"]
        if mode != "region" or start is None:
            return
        if state["rect"] is None:
            state["rect"] = canvas.create_rectangle(
                start[2], start[3], event.x, event.y,
                outline="#60A5FA", width=2, fill="#60A5FA", stipple="gray25"
            )
        else:
            canvas.coords(state["rect"], start[2], start[3], event.x, event.y)

    def on_release(event):
        start = state["start"]
        if mode != "region" or start is None:
            return
        x1, y1 = start[0], start[1]
        x2, y2 = event.x_root, event.y_root
        region = (min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1))
        if region[2] < 3 or region[3] < 3:
            finish(None)  # simple click: not an area
        else:
            finish(region)

    canvas.bind("<Motion>", on_motion)
    canvas.bind("<ButtonPress-1>", on_press)
    canvas.bind("<B1-Motion>", on_drag)
    canvas.bind("<ButtonRelease-1>", on_release)
    for widget in (canvas, overlay):
        widget.bind("<Escape>", lambda _e: finish(None))
        widget.bind("<Button-3>", lambda _e: finish(None))
    overlay.update_idletasks()
    overlay.focus_force()
    _safe_grab(overlay)


def pick_screen_point(window, callback):
    """callback((x, y)) or callback(None)."""
    _run_overlay(window, "point", callback)


def pick_screen_region(window, callback):
    """callback((x, y, width, height)) or callback(None)."""
    _run_overlay(window, "region", callback)


def capture_screen_image(window, folder, callback):
    """Draws an area on screen, saves it as PNG in `folder`, then callback(path, area)."""
    def grab_and_save(region):
        from PIL import ImageGrab

        x, y, width, height = region
        image = ImageGrab.grab(bbox=(x, y, x + width, y + height), all_screens=True)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, time.strftime("capture_%Y%m%d_%H%M%S.png"))
        image.save(path)
        return path, region

    _run_overlay(
        window, "region",
        lambda result: callback(*result) if result else None,
        before_restore=grab_and_save
    )


def pick_screen_color(window, callback):
    """Eyedropper: click a screen pixel, then callback('#RRGGBB', (x, y))."""
    def read_pixel(point):
        from PIL import ImageGrab

        x, y = point
        pixel = ImageGrab.grab(bbox=(x, y, x + 1, y + 1), all_screens=True).convert("RGB").getpixel((0, 0))
        return "#%02X%02X%02X" % pixel, point

    _run_overlay(
        window, "point",
        lambda result: callback(*result) if result else None,
        before_restore=read_pixel
    )


_RECORD_OPTIONS = {"moves": False, "precise": False, "tolerance": "1"}


def record_actions(window, layout, callback, on_done=None):
    """Records clicks and keys then callback(steps). Stop: F9 or the stop button."""
    from recorder import STOP_KEY, Recorder, events_to_steps, precise_events_to_steps

    root = _app_root(window)
    previous_grab = window.grab_current()
    if previous_grab is not None:  # otherwise the grab of a hidden window can block the whole application
        previous_grab.grab_release()
    _hide(window)
    badge = tk.Toplevel(root)
    badge.overrideredirect(True)
    badge.attributes("-topmost", True)
    badge.configure(bg="#111827")
    label = tk.Label(
        badge, text="", fg="#FBBF24", bg="#111827", font=("Segoe UI", 13, "bold"), padx=18, pady=10
    )
    label.pack(side="left")
    stop_button = tk.Button(
        badge, text="■ Arrêter", bg="#991B1B", fg="white", relief="flat", padx=12,
        font=("Segoe UI", 11, "bold")
    )
    stop_button.pack(side="left", padx=(0, 12), pady=8)
    moves_var = tk.BooleanVar(value=_RECORD_OPTIONS["moves"])
    moves_box = tk.Checkbutton(
        badge, text=i18n.tr("Mouvements de souris"), variable=moves_var, fg="#D1D5DB", bg="#111827",
        selectcolor="#1F2937", activebackground="#111827", activeforeground="#FFFFFF",
        font=("Segoe UI", 10)
    )
    moves_box.pack(side="left", padx=(0, 10))
    precise_var = tk.BooleanVar(value=_RECORD_OPTIONS["precise"])
    precise_box = tk.Checkbutton(
        badge, text=i18n.tr("Précis (tout, au pixel près)"), variable=precise_var, fg="#FBBF24",
        bg="#111827", selectcolor="#1F2937", activebackground="#111827", activeforeground="#FFFFFF",
        font=("Segoe UI", 10)
    )
    precise_box.pack(side="left", padx=(0, 4))
    tolerance_label = tk.Label(badge, text=i18n.tr("Tolérance (px) :"), fg="#9CA3AF", bg="#111827",
                               font=("Segoe UI", 10))
    tolerance_label.pack(side="left")
    tolerance_entry = tk.Entry(badge, width=3, justify="center", font=("Segoe UI", 10))
    tolerance_entry.insert(0, _RECORD_OPTIONS["tolerance"])
    tolerance_entry.pack(side="left", padx=(2, 10))
    recorder = Recorder()
    state = {"recording": False, "done": False}

    def finish(_event=None):
        if state["done"]:
            return
        state["done"] = True
        events = []
        try:
            if state["recording"]:
                events = recorder.stop()
        finally:  # whatever happens, the banner disappears and the window comes back
            badge.destroy()
            _restore(window, previous_grab)
            if on_done:
                on_done()

        def deliver():  # after the window and its grab are back
            if _RECORD_OPTIONS["precise"] and events:
                callback(precise_events_to_steps(events, layout, int(_RECORD_OPTIONS["tolerance"])))
            else:
                callback(events_to_steps(events, layout))

        root.after(150, deliver)

    stop_button.configure(command=finish)
    start_button = tk.Button(
        badge, text="▶ " + i18n.tr("Démarrer l'enregistrement"), bg="#047857", fg="white", relief="flat", padx=12,
        font=("Segoe UI", 11, "bold")
    )
    start_button.pack(side="left", padx=(0, 12), pady=8)

    def watch():
        if state["done"]:
            return
        if recorder.stop_requested.is_set():
            finish()
            return
        root.after(100, watch)

    def start_recording():
        if state["done"]:
            return
        if state["recording"]:
            return
        _RECORD_OPTIONS["precise"] = bool(precise_var.get())
        raw_tolerance = tolerance_entry.get().strip()
        _RECORD_OPTIONS["tolerance"] = raw_tolerance if raw_tolerance.isdigit() else "1"
        # precise mode: every position is captured (the tolerance filters afterwards)
        _RECORD_OPTIONS["moves"] = bool(moves_var.get()) or _RECORD_OPTIONS["precise"]
        recorder.record_moves = _RECORD_OPTIONS["moves"]
        recorder.move_pixels = 1 if _RECORD_OPTIONS["precise"] else recorder.move_pixels
        for widget in (moves_box, precise_box, tolerance_entry, start_button):
            widget.configure(state="disabled")
        try:
            recorder.start()
        except Exception as error:
            state["recording"] = True  # so that finish() cleans up whatever started
            finish()
            messagebox.showerror("Enregistrement", f"Impossible de démarrer : {error}", parent=window)
            return
        state["recording"] = True
        label.configure(text=f"⏺ Enregistrement… {STOP_KEY.upper()} ou ■ pour arrêter")
        watch()

    start_button.configure(command=start_recording)
    label.configure(text=i18n.tr("Configure les options puis démarre l'enregistrement"))
    # placement AFTER all widgets: the ignored area then covers the whole banner
    badge.update_idletasks()
    width, height = badge.winfo_reqwidth(), badge.winfo_reqheight()
    area = small_screen.work_area(root)
    left = max(area[0], (area[0] + area[2] - width) // 2)
    top = area[1] + 20
    badge.geometry(f"+{left}+{top}")
    recorder.ignore_rect = (left - 4, top - 4, left + width + 4, top + height + 4)


def identify_screens(window, duration_ms=2500):
    """Shows "Screen N" in the middle of each screen (same numbering as the lists)."""
    from system_actions import get_monitor_rectangles

    root = _app_root(window)
    for number, (left, top, right, bottom) in enumerate(get_monitor_rectangles(), start=1):
        badge = tk.Toplevel(root)
        badge.overrideredirect(True)
        badge.attributes("-topmost", True)
        badge.geometry(f"320x200+{(left + right) // 2 - 160}+{(top + bottom) // 2 - 100}")
        tk.Label(badge, text=f"Écran {number}", bg="#111827", fg="#FBBF24",
                 font=("Segoe UI", 40, "bold")).pack(fill="both", expand=True)
        badge.after(duration_ms, badge.destroy)


def capture_cursor_after(window, seconds, callback):
    """Hides the window, leaves `seconds` seconds to place the mouse (menus, hovers...),
    then callback((x, y))."""
    from system_actions import get_cursor_position

    root = _app_root(window)
    previous_grab = window.grab_current()
    _hide(window)
    badge = tk.Toplevel(root)
    badge.overrideredirect(True)
    badge.attributes("-topmost", True)
    badge.configure(bg="#111827")
    label = tk.Label(
        badge, text="", fg="#FBBF24", bg="#111827", font=("Segoe UI", 16, "bold"),
        padx=22, pady=12
    )
    label.pack()
    area = small_screen.work_area(root)
    badge.geometry(f"+{(area[0] + area[2]) // 2 - 220}+{area[1] + 30}")

    def tick(remaining):
        if remaining <= 0:
            try:
                position = get_cursor_position()
            except Exception:
                position = None
            badge.destroy()
            _restore(window, previous_grab)
            callback(position)
            return
        label.configure(text=f"Place la souris… capture dans {remaining} s")
        root.after(1000, tick, remaining - 1)

    tick(seconds)


# ============================================================
# CHOOSING AN ACTION
# ============================================================

def _group_rank(group):
    return GROUP_ORDER.index(group) if group in GROUP_ORDER else len(GROUP_ORDER)


def picker_columns(width):
    """Number of category columns according to the available width (2 to 4)."""
    return max(2, min(5, int(width) // 215))


def balance_groups(sizes, columns):
    """Spreads groups (number of rows of each) over `columns` columns, keeping the category order:
    returns a list of columns, each = list of group indices."""
    result = [[] for _ in range(columns)]
    heights = [0] * columns
    for number, size in enumerate(sizes):
        target = min(range(columns), key=lambda column: heights[column])
        result[target].append(number)
        heights[target] += size + 2  # + the category header
    return result


def open_action_picker(parent, current_type, on_select):
    """ "What should this step do?": every action grouped by category in ONE window
    (columns, normally no scrolling), instant search, description on hover.
    Labels are plain tk.Label created only once: filtering recreates nothing (no lag)."""
    window = ctk.CTkToplevel(parent)
    window.title(i18n.tr("Choisir une action"))
    window.geometry("1180x660")
    window.minsize(480, 360)
    window.transient(parent)
    try:
        window.grab_set()
    except tk.TclError:
        pass

    dark = ctk.get_appearance_mode() == "Dark"
    colors = {
        "bg": "#111827" if dark else "#E2E8F0", "fg": "#E5E7EB" if dark else "#111827",
        "head": "#60A5FA" if dark else "#1D4ED8", "hover": "#1F2937" if dark else "#CBD5E1",
        "current": "#1E3A8A" if dark else "#BFDBFE", "dim": "#6B7280",
        "match": "#78350F" if dark else "#FDE68A",
    }

    top = ctk.CTkFrame(window, fg_color="transparent")
    top.pack(fill="x", padx=16, pady=(12, 4))
    ctk.CTkLabel(top, text=i18n.tr("Que doit faire cette étape ?"),
                 font=ctk.CTkFont(size=17, weight="bold")).pack(side="left")
    search_var = tk.StringVar()
    search = ctk.CTkEntry(top, textvariable=search_var, height=34, width=300,
                          placeholder_text=i18n.tr("🔍 Rechercher : volume, fenêtre, souris, site…"))
    search.pack(side="right")

    info = ctk.CTkLabel(window, text=i18n.tr("Survole une action pour lire sa description, clique pour la choisir."),
                        anchor="w", justify="left", text_color=T("#9CA3AF", "text"),
                        font=ctk.CTkFont(size=12), wraplength=900)
    info.pack(side="bottom", fill="x", padx=16, pady=(2, 10))
    ctk.CTkButton(window, text=i18n.tr("Annuler"), fg_color=T("#374151"), hover_color=T("#4B5563"),
                  height=28, width=90, command=window.destroy).pack(side="bottom", pady=(0, 2))

    holder = ctk.CTkScrollableFrame(window, fg_color=T("#111827"))
    holder.pack(fill="both", expand=True, padx=16, pady=(4, 6))
    surface = tk.Frame(holder, bg=colors["bg"], height=400)
    surface.pack(fill="x")
    surface.pack_propagate(False)

    # --- ONE-TIME creation of all labels ---
    groups = {}
    for action_type, definition in ACTION_DEFINITIONS.items():
        groups.setdefault(definition.get("group", "Autres"), []).append(action_type)
    ordered = sorted(groups, key=_group_rank)
    cards, items = {}, {}   # group -> (frame, title); action -> (label, haystack, group)

    def choose(action_type):
        window.destroy()
        on_select(action_type)

    default_info = info.cget("text")
    for group in ordered:
        frame = tk.Frame(surface, bg=colors["bg"])
        tk.Label(frame, text=i18n.tr(group).upper(), anchor="w", bg=colors["bg"], fg=colors["head"],
                 font=("Segoe UI", 9, "bold")).pack(fill="x", padx=4, pady=(7, 1))
        cards[group] = frame
        for action_type in groups[group]:
            definition = ACTION_DEFINITIONS[action_type]
            selected = action_type == current_type
            label = tk.Label(
                frame, text=("✓ " if selected else "") + definition["label"], anchor="w", cursor="hand2",
                bg=colors["current"] if selected else colors["bg"], fg=colors["fg"],
                font=("Segoe UI", 10, "bold" if selected else "normal"), padx=6, pady=1
            )
            label.pack(fill="x")
            haystack = " ".join((definition["label"], definition.get("description", ""),
                                 definition.get("group", ""), action_type)).casefold()
            items[action_type] = (label, haystack, group, selected)
            label.bind("<Button-1>", lambda _e, t=action_type: choose(t))
            label.bind("<Enter>", lambda _e, t=action_type: (
                items[t][0].configure(bg=colors["hover"]),
                info.configure(text=f"{ACTION_DEFINITIONS[t]['label']} — {ACTION_DEFINITIONS[t].get('description', '')}")
            ))
            label.bind("<Leave>", lambda _e, t=action_type: (
                items[t][0].configure(bg=colors["current"] if items[t][3] else colors["bg"]),
                info.configure(text=default_info)
            ))

    state = {"columns": 0, "visible": list(ordered), "first": None, "fitted": False}

    def fit_height():
        """On opening: the window takes the height of the content (within the screen limit)."""
        if state["fitted"] or not window.winfo_exists():
            return
        state["fitted"] = True
        surface.update_idletasks()
        needed = state.get("content_h", 520) + top.winfo_reqheight() + info.winfo_reqheight() + 120
        area = small_screen.work_area(window)
        limit = area[3] - area[1] - 90
        window.geometry(f"{window.winfo_width()}x{max(360, min(needed, limit))}")

    def layout(force=False):
        """Independent columns (place): each column has its own height, rows are not aligned."""
        width = max(300, (surface.winfo_width() if surface.winfo_width() > 50 else window.winfo_width() - 70))
        columns = picker_columns(width + 40)
        key = (columns, width // 20)
        if key == state.get("key") and not force:
            return
        state["key"], state["columns"] = key, columns
        column_width = max(160, width // columns)
        wrap = max(110, column_width - 38)
        for label, _h, _g, _s in items.values():
            label.configure(wraplength=wrap, justify="left")  # long labels wrap
        for frame in cards.values():
            frame.place_forget()
        visible = state["visible"]
        sizes = [sum(1 for t in groups[g] if items[t][0].winfo_manager()) for g in visible]
        tallest = 0
        for column, indices in enumerate(balance_groups(sizes, columns)):
            y = 0
            for number in indices:
                card = cards[visible[number]]
                card.place(x=column * column_width + 4, y=y, width=column_width - 10)
                card.update_idletasks()
                y += card.winfo_reqheight() + 2
            tallest = max(tallest, y)
        surface.configure(height=max(tallest, 40))
        state["content_h"] = tallest

    def filter_items(*_args):
        words = search_var.get().strip().casefold().split()
        visible_groups, first = [], None
        for group in ordered:
            shown = 0
            for action_type in groups[group]:
                label, haystack, _g, selected = items[action_type]
                if all(word in haystack for word in words):
                    if not label.winfo_manager():
                        label.pack(fill="x")
                    label.configure(bg=colors["match"] if words else (colors["current"] if selected else colors["bg"]))
                    shown += 1
                    first = first or action_type
                else:
                    label.pack_forget()
            if shown:
                visible_groups.append(group)
        state["visible"], state["first"] = visible_groups, first
        layout(force=True)

    def pick_first(_event=None):
        if state["first"]:
            choose(state["first"])

    search_var.trace_add("write", filter_items)
    search.bind("<Return>", pick_first)
    window.bind("<Escape>", lambda _e: window.destroy())
    resize_job = {"id": None}

    def on_resize(_event=None):
        if resize_job["id"]:
            window.after_cancel(resize_job["id"])
        resize_job["id"] = window.after(120, lambda: (
            info.configure(wraplength=max(200, window.winfo_width() - 40)), layout()))

    window.bind("<Configure>", on_resize, add="+")
    filter_items()
    window.after(160, lambda: (layout(force=True), window.after(40, fit_height)))
    window.after(120, search.focus_set)
    return window


MIN_DURATION_FIELD_WIDTH = 70
DURATION_UNITS = ("ms", "s", "min", "h")
_DURATION_RE = __import__("re").compile(r"\s*([0-9]*[.,]?[0-9]+)\s*(ms|sec|s|min|h)?\s*", __import__("re").I)


def split_duration(raw, default_unit="s"):
    """'300 ms' -> ('300', 'ms'); '12' -> ('12', default_unit); '' -> ('', default_unit).
    Unreadable text: (text, default_unit) (it stays visible and is reported on validation)."""
    text = str(raw if raw is not None else "").strip()
    if not text:
        return "", default_unit
    match = _DURATION_RE.fullmatch(text)
    if not match:
        return text, default_unit
    unit = (match.group(2) or default_unit).lower()
    return match.group(1).replace(",", "."), "s" if unit == "sec" else unit


def join_duration(number, unit):
    """('300', 'ms') -> '300 ms'; empty number -> ''. A non-numeric text is returned as is."""
    number = str(number or "").strip()
    if not number:
        return ""
    return f"{number} {unit}" if _DURATION_RE.fullmatch(number) else number


class DurationField(ctk.CTkFrame):
    """Number + unit menu (ms, s, min, h): no more ambiguity about the unit of a duration.
    get() returns "300 ms" (or "" if empty), directly readable by parse_duration."""

    def __init__(self, parent, value="", default_unit="s", on_change=None, width=80, placeholder="0"):
        super().__init__(parent, fg_color="transparent")
        self.on_change = on_change
        number, unit = split_duration(value, default_unit)
        self.entry = ctk.CTkEntry(self, width=width, height=30, placeholder_text=placeholder, justify="right")
        self.entry.pack(side="left")
        set_entry_text(self.entry, number)
        self.unit_var = tk.StringVar(value=unit if unit in DURATION_UNITS else default_unit)
        self.menu = ctk.CTkOptionMenu(
            self, values=list(DURATION_UNITS), variable=self.unit_var, width=MIN_DURATION_FIELD_WIDTH - 10,
            height=30, dynamic_resizing=False, command=lambda _v: self._fire()
        )
        self.menu.pack(side="left", padx=(4, 0))
        watch_entry(self.entry, lambda _t: self._fire())

    def get(self):
        return join_duration(self.entry.get(), self.unit_var.get())

    def _fire(self):
        if self.on_change:
            self.on_change(self.get())
