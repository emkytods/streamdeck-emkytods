""" "Hardware style" widgets: knob (dial) and slider, shared by the grid and the previews.

KnobCanvas: drawn dial (ticks, value arc, knurled cap, marker) that can really be handled:
mouse wheel or circular drag = notches; a click = action. SliderCard: card with icon, large
value and thick slider (handy with a finger). Drawing only uses the math module; colours are
#RRGGBB strings."""
import math
import tkinter as tk

import customtkinter as ctk

SWEEP_START = 135.0     # angle (degrees, clockwise, 0 = right) of the minimum
SWEEP = 270.0           # dial range
DRAG_DETENT = 24.0      # modes without a value (track, profile): degrees of drag per notch
TICKS = 27

MODE_ICONS = {"volume": "🔊", "brightness": "☀", "media": "⏯", "profile": "⇄"}
MODE_VALUE = ("volume", "brightness")   # modes that have a 0-100 value to display


def blend(color, other, ratio):
    """Blends two #RRGGBB (ratio = share of `other`)."""
    try:
        a = [int(str(color).lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
        b = [int(str(other).lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    except ValueError:
        return "#2563EB"
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * ratio) for x, y in zip(a, b))


def value_to_angle(value):
    return SWEEP_START + SWEEP * max(0.0, min(100.0, float(value))) / 100.0


def polar(cx, cy, radius, angle_degrees):
    angle = math.radians(angle_degrees)
    return cx + radius * math.cos(angle), cy + radius * math.sin(angle)


def resolve_bg(widget, default="#111827"):
    """Actual background colour (current theme) of a customtkinter container, as #RRGGBB."""
    try:
        color = widget._apply_appearance_mode(widget.cget("fg_color"))
        if color and str(color).startswith("#") and len(color) == 7:
            return color
    except Exception:
        pass
    return default


def bind_move(widgets, on_move):
    """Dragging from these widgets = moving the button: on_move(event, "press" | "motion" | "release")."""
    if not on_move:
        return
    for widget in widgets:
        for sequence, phase in (("<ButtonPress-1>", "press"), ("<B1-Motion>", "motion"),
                                ("<ButtonRelease-1>", "release")):
            widget.bind(sequence, lambda event, p=phase: on_move(event, p), add="+")


class KnobCanvas(tk.Canvas):
    """Interactive knob. Callbacks: on_notch(+1/-1), on_click(), on_context(event), on_move(event, phase).
    Dragging from the dial turns it; dragging from the name (under the dial) or the corners calls
    on_move to move the button. text_size: manual text size (None = auto)."""

    def __init__(self, parent, size, color="#7C3AED", name="Molette", mode="volume", step=2,
                 value=None, bg=None, active=False, on_notch=None, on_click=None,
                 on_context=None, interactive=True, text_color="#FFFFFF", on_value=None,
                 text_size=None, on_move=None):
        bg = bg or resolve_bg(parent)
        super().__init__(parent, width=size, height=size, bg=bg, highlightthickness=0, bd=0,
                         cursor="hand2" if interactive else "")
        self.size, self.color, self.name, self.mode = size, color, name, mode
        self.step = max(1, int(step))
        self.value = value                   # 0-100 or None (unknown / mode without value)
        self.rotation = 0.0                  # accumulated rotation for modes without a value
        self.active, self.hover = active, False
        self.text_color = text_color
        self.on_notch, self.on_click, self.on_context = on_notch, on_click, on_context
        self.on_value = on_value             # drag: ABSOLUTE value 0-100 (volume / brightness modes)
        self.text_size = text_size
        self.on_move = on_move
        self._moving = False
        self._press = None
        self._drag_total = 0.0
        self._moved = False
        self._start_rel = 0.0                # marker angle (0-270) when the drag started
        self._acc = 0.0                      # mouse rotation since the drag started
        self._last_sent = None
        self.draw()
        if interactive:
            self.bind("<MouseWheel>", lambda e: self.notch(1 if e.delta > 0 else -1))
            self.bind("<Button-4>", lambda _e: self.notch(1))
            self.bind("<Button-5>", lambda _e: self.notch(-1))
            self.bind("<ButtonPress-1>", self._on_press)
            self.bind("<B1-Motion>", self._on_motion)
            self.bind("<ButtonRelease-1>", self._on_release)
            self.bind("<Button-3>", lambda e: self.on_context(e) if self.on_context else None)
            self.bind("<Enter>", lambda _e: self._set_hover(True))
            self.bind("<Leave>", lambda _e: self._set_hover(False))

    # ---------------------------------------------------------------- interaction
    def notch(self, direction):
        """One notch: updates the display then notifies the application."""
        if self.mode in MODE_VALUE:
            current = 50 if self.value is None else self.value
            self.value = max(0, min(100, current + direction * self.step))
        else:
            self.rotation += direction * 24.0
        self.draw()
        if self.on_notch:
            self.on_notch(direction)
        return "break"

    def set_value(self, value):
        self.value = None if value is None else max(0, min(100, float(value)))
        self.draw()

    def _angle_at(self, event):
        c = self.size / 2
        return math.degrees(math.atan2(event.y - self._cy(), event.x - c))

    def _cy(self):
        return (self.size - self._label_height()) / 2

    def _in_dial(self, event):
        radius = (self.size - self._label_height()) / 2 - 3
        return math.hypot(event.x - self.size / 2, event.y - self._cy()) <= radius

    def _on_press(self, event):
        self._moving = bool(self.on_move) and not self._in_dial(event)
        if self._moving:
            self._press = None
            self._move_start = (event.x_root, event.y_root)
            self._moved = False
            self.on_move(event, "press")
            return
        self._press = (event.x, event.y)
        self._last_angle = self._angle_at(event)
        self._drag_total = 0.0
        self._moved = False
        self._acc = 0.0
        self._start_rel = 2.7 * (50 if self.value is None else self.value)
        self._last_sent = None

    def _on_motion(self, event):
        """The marker follows the mouse 1:1: same angular speed as the pointer around the center."""
        if self._moving:
            if abs(event.x_root - self._move_start[0]) + abs(event.y_root - self._move_start[1]) > 4:
                self._moved = True
            self.on_move(event, "motion")
            return
        if self._press is None:
            return
        if abs(event.x - self._press[0]) + abs(event.y - self._press[1]) > 4:
            self._moved = True
        c = self.size / 2
        if math.hypot(event.x - c, event.y - self._cy()) < self.size * 0.10:
            return  # too close to the center: the angle would be unstable
        angle = self._angle_at(event)
        delta = (angle - self._last_angle + 180) % 360 - 180   # -180..180, handles the 180 / -180 degree crossing
        self._last_angle = angle
        if self.mode in MODE_VALUE:
            relative = max(0.0, min(SWEEP, self._start_rel + self._acc + delta))
            self._acc = relative - self._start_rel     # end stop: turning back responds immediately
            self.value = relative / SWEEP * 100
            self.draw()
            rounded = round(self.value)
            if rounded != self._last_sent:
                self._last_sent = rounded
                if self.on_value:
                    self.on_value(rounded)
        else:
            self.rotation += delta
            self._drag_total += delta
            self.draw()
            while abs(self._drag_total) >= DRAG_DETENT:
                direction = 1 if self._drag_total > 0 else -1
                self._drag_total -= direction * DRAG_DETENT
                if self.on_notch:
                    self.on_notch(direction)

    def _on_release(self, event):
        if self._moving:
            self._moving = False
            self.on_move(event, "release")
            if not self._moved and self.on_click:  # simple click on the name: runs the macro
                self.on_click()
            return
        was_click = self._press is not None and not self._moved
        self._press = None
        if was_click and self.on_click:
            self.on_click()

    def _set_hover(self, state):
        self.hover = state
        self.draw()

    # ---------------------------------------------------------------- drawing
    def _label_height(self):
        auto = max(16, int(self.size * 0.13))
        if self.text_size is None:
            return auto
        return max(auto, min(int(self.size * 0.40), int(self.text_size * 1.3)))

    def draw(self):
        self.delete("all")
        s = self.size
        dial = s - self._label_height()          # the name is written under the dial
        cx, cy = s / 2, dial / 2
        radius = dial / 2 - 3
        base = self.color
        ring = "#FBBF24" if self.active else blend(base, "#FFFFFF", 0.55 if self.hover else 0.30)
        # body + rim
        self.create_oval(cx - radius, cy - radius, cx + radius, cy + radius,
                         fill=blend(base, "#000000", 0.62), outline=ring, width=3 if self.active else 2)
        # ticks: lit up to the value
        has_value = self.mode in MODE_VALUE and self.value is not None
        lit = round((TICKS - 1) * (self.value or 0) / 100) if has_value else -1
        for index in range(TICKS):
            angle = SWEEP_START + SWEEP * index / (TICKS - 1)
            major = index % 6 == 0
            x1, y1 = polar(cx, cy, radius * (0.80 if major else 0.85), angle)
            x2, y2 = polar(cx, cy, radius * 0.95, angle)
            on = has_value and index <= lit
            self.create_line(x1, y1, x2, y2, width=3 if major else 2, capstyle="round",
                             fill=blend(base, "#FFFFFF", 0.82) if on else blend(base, "#000000", 0.35))
        # knurled cap (the grooves turn with the value)
        cap = radius * 0.66
        angle = value_to_angle(self.value) if has_value else SWEEP_START + 90 + self.rotation
        self.create_oval(cx - cap - 3, cy - cap - 3, cx + cap + 3, cy + cap + 3,
                         fill=blend(base, "#000000", 0.45), outline="")
        self.create_oval(cx - cap, cy - cap, cx + cap, cy + cap,
                         fill=blend(base, "#000000", 0.08), outline=blend(base, "#FFFFFF", 0.35), width=2)
        for index in range(36):
            a = angle + index * 10
            x1, y1 = polar(cx, cy, cap * 0.90, a)
            x2, y2 = polar(cx, cy, cap, a)
            self.create_line(x1, y1, x2, y2, fill=blend(base, "#000000", 0.28), width=2)
        inner = cap * 0.80
        self.create_oval(cx - inner, cy - inner, cx + inner, cy + inner,
                         fill=blend(base, "#FFFFFF", 0.10), outline=blend(base, "#FFFFFF", 0.22))
        # marker
        x1, y1 = polar(cx, cy, cap * 0.30, angle)
        x2, y2 = polar(cx, cy, cap * 0.86, angle)
        self.create_line(x1, y1, x2, y2, fill="#FFFFFF", width=max(3, int(s * 0.03)), capstyle="round")
        # text: value in the center (or icon), name in the bottom gap
        center = f"{round(self.value)}%" if has_value else MODE_ICONS.get(self.mode, "●")
        center_size = max(9, int(dial * 0.12))
        if self.text_size is not None:  # size in pixels (like CustomTkinter buttons)
            center_font = ("Segoe UI", -max(9, min(int(cap * 0.75), self.text_size)), "bold")
            font_size = min(self.text_size, int(self._label_height() / 1.3))
            name_font = ("Segoe UI", -font_size, "bold")
        else:
            center_font = ("Segoe UI", center_size, "bold")
            font_size = max(8, int(self._label_height() * 0.62))
            name_font = ("Segoe UI", font_size, "bold")
        self.create_text(cx, cy + cap * 0.02, text=center, fill=self.text_color, font=center_font)
        label_color = self.text_color
        try:  # light background (light theme): the name, written outside the dial, must be dark
            red, green, blue = (int(str(self["bg"]).lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
            if (red + green + blue) / 3 > 150 and self.text_color.upper() in ("#FFFFFF", "#F9FAFB"):
                label_color = "#111827"
        except (ValueError, tk.TclError):
            pass
        limit = max(4, int(s / (font_size * 0.78)))
        label = self.name if len(self.name) <= limit else self.name[:limit - 1] + "…"
        self.create_text(s / 2, dial + self._label_height() / 2, text=label, fill=label_color,
                         font=name_font)


class SliderCard(ctk.CTkFrame):
    """Readable 0-100 % slider: icon + name, large value, thick slider. Dragging from the card
    (outside the bar) calls on_move to move the button. text_size: manual name size (None = auto),
    the value is displayed larger."""

    def __init__(self, parent, width, height, color="#047857", name="Curseur", mode="volume",
                 on_change=None, on_release=None, text_color="#FFFFFF", interactive=True,
                 text_size=None, on_move=None):
        super().__init__(parent, width=width, height=height, corner_radius=16, fg_color=color,
                         border_width=2, border_color=blend(color, "#FFFFFF", 0.28))
        self.grid_propagate(False)
        self.pack_propagate(False)
        self.name, self.mode, self.on_change, self.on_release = name, mode, on_change, on_release
        compact = height < 100
        small = max(10, min(14, int(height * 0.13)))
        big = max(16, min(34, int(height * 0.30)))
        if text_size is not None:  # bounded to keep the bar visible
            small = min(text_size, max(10, int(height * 0.2)))
            big = max(big, min(int(height * 0.38), int(small * 1.6)))
        top = ctk.CTkFrame(self, fg_color="transparent")
        self.title = ctk.CTkLabel(top, text=f"{MODE_ICONS.get(mode, '●')} {name}", anchor="w",
                                  font=ctk.CTkFont(size=small, weight="bold"), text_color=text_color)
        self.title.configure(wraplength=max(60, width - 24))
        self.title.pack(side="top", fill="x")
        self.slider = ctk.CTkSlider(
            self, from_=0, to=100, number_of_steps=100, height=max(26, min(48, int(height * 0.28))),
            button_length=10,  # wider handle, easier to grab with a finger
            progress_color=blend(color, "#FFFFFF", 0.80), fg_color=blend(color, "#000000", 0.45),
            button_color="#FFFFFF", button_hover_color="#F3F4F6", state="normal" if interactive else "disabled",
            command=self._moved
        )
        self.slider.set(0)
        self.value_label = ctk.CTkLabel(
            self, text="--", anchor="center", font=ctk.CTkFont(size=big, weight="bold"), text_color=text_color
        )
        # bar and value placed first: a long large title is clipped instead of hiding them
        self.value_label.pack(side="bottom", pady=(0, 5 if not compact else 2))
        self.slider.pack(side="bottom", fill="x", padx=14, pady=(5, 0), expand=True)
        top.pack(side="top", fill="x", padx=12, pady=(8 if not compact else 4, 0))
        if interactive:
            self.slider.bind("<ButtonRelease-1>", lambda _e: self._released(), add="+")
            bind_move((self, top, self.title, self.value_label), on_move)

    def _moved(self, value):
        self.value_label.configure(text=f"{round(value)}%")
        if self.on_change:
            self.on_change(round(value))

    def _released(self):
        if self.on_release:
            self.on_release(round(self.slider.get()))

    def set_value(self, value):
        if value is None:
            self.value_label.configure(text="--")
            return
        self.slider.set(value)
        self.value_label.configure(text=f"{round(value)}%")
