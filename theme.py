"""Light / dark theme: turns the hard-coded neutral colours into (light, dark) pairs.

customtkinter accepts a "(light, dark)" colour everywhere and switches by itself with
`set_appearance_mode`. T() leaves vivid colours (identical in both themes) and pure white
(text of coloured buttons) untouched. No Tk dependency: testable."""

THEMES = ("dark", "light", "system")
# Consistent light palette: window < deep panel < white card
WINDOW_LIGHT = "#F1F5F9"
PANEL_LIGHT = "#E2E8F0"
CARD_LIGHT = "#FFFFFF"
BORDER_LIGHT = "#CBD5E1"
TEXT_KEYS = {"text_color", "dropdown_text_color"}


def _rgb(color):
    text = str(color).lstrip("#")
    return int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16)


def T(color, role="fill"):
    """Colour adapted to both themes. role: "fill" (backgrounds, borders) or "text"."""
    try:
        red, green, blue = _rgb(color)
    except (ValueError, IndexError):
        return color
    if max(red, green, blue) - min(red, green, blue) > 40:
        return color  # vivid colour: same rendering in both themes
    lum = (red + green + blue) / 3
    if str(color).upper() == "#FFFFFF":
        return color
    if role == "text":
        if lum >= 190:
            return ("#111827", color)
        if lum >= 120:
            return ("#4B5563", color)
        return color
    if lum < 30:
        return (PANEL_LIGHT, color)   # deep background (grid, sidebar, preview)
    if lum < 50:
        return (CARD_LIGHT, color)    # card / block placed on the background
    return color  # mid greys: subtle buttons readable with white text in both themes


def role_for(keyword):
    return "text" if keyword in TEXT_KEYS else "fill"


def normalize(theme):
    return theme if theme in THEMES else "dark"


_LIGHT_FILLS = {"#E2E8F0", "#FFFFFF"}


def install_button_fix(ctk):
    """A button whose dark background becomes light in the light theme gets dark text
    (otherwise the default white text would be unreadable). Called once at startup."""
    def fix(kwargs):
        fill = kwargs.get("fg_color")
        if "text_color" in kwargs:
            return
        if fill == "transparent" or (
            isinstance(fill, tuple) and len(fill) == 2 and fill[0] in _LIGHT_FILLS
        ):
            kwargs["text_color"] = ("#111827", "#FFFFFF")

    for cls in (ctk.CTkButton, ctk.CTkOptionMenu):
        if getattr(cls, "_theme_fixed", False):
            continue
        original_init, original_configure = cls.__init__, cls.configure

        def init(self, *args, _orig=original_init, **kwargs):
            fix(kwargs)
            _orig(self, *args, **kwargs)

        def configure(self, *args, _orig=original_configure, **kwargs):
            fix(kwargs)
            return _orig(self, *args, **kwargs)

        cls.__init__, cls.configure, cls._theme_fixed = init, configure, True


def install_text_wrap(ctk):
    """Checkboxes and switches with long text wrap instead of being cut off by the window edge:
    text width = window width - margins (recomputed on resize)."""
    for cls in (ctk.CTkCheckBox, ctk.CTkSwitch):
        if getattr(cls, "_text_wrap", False):
            continue
        original_init = cls.__init__

        def init(self, *args, _orig=original_init, **kwargs):
            _orig(self, *args, **kwargs)

            def update(_event=None):
                try:
                    label = getattr(self, "_text_label", None)
                    top = self.winfo_toplevel()
                    if label is None or not self.winfo_exists():
                        return
                    # margins: frame, scrolling, box (about 130 px); never below 140 px
                    label.configure(wraplength=max(140, top.winfo_width() - 130), justify="left")
                except Exception:
                    pass

            self.after(80, update)
            try:
                self.winfo_toplevel().bind("<Configure>", update, add="+")
            except Exception:
                pass

        cls.__init__, cls._text_wrap = init, True


def install_label_wrap(ctk):
    """A CTkLabel created with a fixed `wraplength` never exceeds the window width: wrapping adapts
    when the window is narrower (small screen, shrunk window)."""
    cls = ctk.CTkLabel
    if getattr(cls, "_label_wrap", False):
        return
    original_init = cls.__init__

    def init(self, *args, _orig=original_init, **kwargs):
        _orig(self, *args, **kwargs)
        wanted = kwargs.get("wraplength") or 0
        if not wanted:
            return

        def update(_event=None):
            try:
                if self.winfo_exists():
                    width = self.winfo_toplevel().winfo_width()
                    if width > 100:
                        self.configure(wraplength=max(120, min(wanted, width - 110)))
            except Exception:
                pass

        self.after(100, update)
        try:
            self.winfo_toplevel().bind("<Configure>", update, add="+")
        except Exception:
            pass

    cls.__init__, cls._label_wrap = init, True


def install_light_palette(ctk):
    """Aligns customtkinter's default backgrounds (windows, frames, fields) with the light palette."""
    theme = getattr(ctk.ThemeManager, "theme", None)
    if not isinstance(theme, dict):
        return

    def set_light(widget, key, value):
        current = theme.get(widget, {}).get(key)
        if isinstance(current, (list, tuple)) and len(current) == 2:
            theme[widget][key] = [value, current[1]]

    for widget in ("CTk", "CTkToplevel"):
        set_light(widget, "fg_color", WINDOW_LIGHT)
    set_light("CTkFrame", "fg_color", PANEL_LIGHT)
    set_light("CTkFrame", "top_fg_color", CARD_LIGHT)
    for widget in ("CTkEntry", "CTkTextbox"):
        set_light(widget, "fg_color", CARD_LIGHT)
        set_light(widget, "border_color", BORDER_LIGHT)
    set_light("CTkScrollableFrame", "label_fg_color", PANEL_LIGHT)
