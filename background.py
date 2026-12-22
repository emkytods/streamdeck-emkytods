"""Grid wallpaper: colour, gradient, changing gradient, image, animated GIF, short video.

All image computation is pure (PIL only, testable); `BackgroundManager` puts the image in a
tk.Label placed UNDER the grid buttons (it shows between them). Safety rules: GIF / video are
reduced (<= 480 px wide, <= 150 frames) to stay smooth on a Raspberry Pi; the animation stops
as soon as the grid is rebuilt or closed."""
import math
import time
import tkinter as tk

DEFAULTS = {
    "type": "none",          # none | color | gradient | cycle | image | gif | video
    "color": "#0F172A", "color2": "#7C3AED", "angle": 135,
    "cycle_colors": ["#7F1D1D", "#9D174D", "#1E3A8A", "#065F46"], "cycle_seconds": 30,
    "path": "", "fit": "cover", "loop": True, "dim": 25, "fps": 15,
}
TYPES = ("none", "color", "gradient", "cycle", "image", "gif", "video")
FITS = ("cover", "contain", "stretch", "tile", "center")
PRESETS = {   # name -> (colour 1, colour 2)
    "Rouge": ("#7F1D1D", "#EF4444"), "Rose": ("#9D174D", "#F472B6"), "Vert": ("#166534", "#22C55E"),
    "Bleu": ("#1D4ED8", "#60A5FA"), "Violet": ("#6D28D9", "#A78BFA"), "Orange": ("#C2410C", "#FB923C"),
    "Nuit": ("#1E293B", "#64748B"),
}
MAX_FRAMES = 150
MAX_SOURCE_WIDTH = 480


def normalize(cfg):
    """Complete and valid config (unknown values -> defaults, numbers bounded)."""
    result = dict(DEFAULTS)
    if isinstance(cfg, dict):
        result.update({key: cfg[key] for key in DEFAULTS if key in cfg})
    if result["type"] not in TYPES:
        result["type"] = "none"
    if result["fit"] not in FITS:
        result["fit"] = "cover"
    for key, low, high in (("dim", 0, 85), ("angle", 0, 360), ("cycle_seconds", 4, 3600), ("fps", 4, 30)):
        try:
            result[key] = max(low, min(high, float(result[key])))
        except (TypeError, ValueError):
            result[key] = DEFAULTS[key]
    colors = [c for c in (result.get("cycle_colors") or []) if _is_hex(c)]
    result["cycle_colors"] = colors if len(colors) >= 2 else list(DEFAULTS["cycle_colors"])
    for key in ("color", "color2"):
        if not _is_hex(result[key]):
            result[key] = DEFAULTS[key]
    result["loop"] = bool(result["loop"])
    return result


def _is_hex(value):
    text = str(value or "")
    return len(text) == 7 and text[0] == "#" and all(c in "0123456789abcdefABCDEF" for c in text[1:])


def hex_to_rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, ratio):
    return tuple(round(x + (y - x) * ratio) for x, y in zip(a, b))


def cycle_pair(colors, seconds, moment):
    """(colour 1, colour 2) at time `moment` of a `seconds`-long cycle through `colors`.
    Colour 2 is a third of a cycle ahead: the gradient always has two different shades."""
    rgb = [hex_to_rgb(c) for c in colors]

    def color_at(t):
        position = (t / seconds) % 1.0 * len(rgb)
        index, fraction = int(position), position - int(position)
        fraction = fraction * fraction * (3 - 2 * fraction)   # eased: no jumps between two shades
        return mix(rgb[index % len(rgb)], rgb[(index + 1) % len(rgb)], fraction)

    return color_at(moment), color_at(moment + seconds / 3)


def make_gradient(size, c1, c2, angle=135):
    """Linear gradient c1 -> c2 over (width, height); computed small then enlarged (fast)."""
    from PIL import Image
    width, height = max(2, size[0]), max(2, size[1])
    small_w, small_h = 48, max(2, round(48 * height / width))
    small_h = min(small_h, 96)
    direction = (math.cos(math.radians(angle)), math.sin(math.radians(angle)))
    corners = [(0, 0), (small_w, 0), (0, small_h), (small_w, small_h)]
    projections = [x * direction[0] + y * direction[1] for x, y in corners]
    low, high = min(projections), max(projections)
    span = (high - low) or 1.0
    image = Image.new("RGB", (small_w, small_h))
    pixels = []
    for y in range(small_h):
        for x in range(small_w):
            ratio = ((x + .5) * direction[0] + (y + .5) * direction[1] - low) / span
            pixels.append(mix(c1, c2, max(0.0, min(1.0, ratio))))
    image.putdata(pixels)
    return image.resize((width, height), Image.BICUBIC)


def fit_image(source, size, fit="cover", fill=(15, 23, 42)):
    """Places `source` (PIL) in an image of `size` according to the mode: cover / contain / stretch / tile / center."""
    from PIL import Image
    width, height = max(2, size[0]), max(2, size[1])
    sw, sh = source.size
    source = source.convert("RGB")
    if fit == "stretch":
        return source.resize((width, height), Image.BILINEAR)
    canvas = Image.new("RGB", (width, height), fill)
    if fit in ("cover", "contain"):
        scale = (max if fit == "cover" else min)(width / sw, height / sh)
        new = source.resize((max(1, round(sw * scale)), max(1, round(sh * scale))), Image.BILINEAR)
        canvas.paste(new, ((width - new.width) // 2, (height - new.height) // 2))
        return canvas
    if fit == "tile":
        for y in range(0, height, sh):
            for x in range(0, width, sw):
                canvas.paste(source, (x, y))
        return canvas
    canvas.paste(source, ((width - sw) // 2, (height - sh) // 2))   # center
    return canvas


def dim(image, percent):
    """Darkens the image by `percent` % (to keep the buttons readable)."""
    if percent <= 0:
        return image
    from PIL import Image
    return Image.blend(image, Image.new("RGB", image.size, (0, 0, 0)), min(0.85, percent / 100))


def load_frames(path, kind, fps=15):
    """GIF or video -> [(reduced PIL image, duration in ms)] (<= MAX_FRAMES frames, <= MAX_SOURCE_WIDTH px).
    ValueError with a clear message if the file is unreadable or opencv is missing (video)."""
    from PIL import Image
    frames = []
    if kind == "gif":
        try:
            image = Image.open(path)
            count = getattr(image, "n_frames", 1)
            step = max(1, math.ceil(count / MAX_FRAMES))
            for number in range(0, count, step):
                image.seek(number)
                delay = max(40, int(image.info.get("duration", 80))) * step
                frame = image.convert("RGB")
                if frame.width > MAX_SOURCE_WIDTH:
                    frame = frame.resize((MAX_SOURCE_WIDTH, round(frame.height * MAX_SOURCE_WIDTH / frame.width)))
                frames.append((frame.copy(), delay))
        except (OSError, ValueError, EOFError) as error:
            raise ValueError(f"GIF illisible : {error}") from None
    else:
        try:
            import cv2
        except ImportError:
            raise ValueError("la vidéo en fond demande opencv (pip install opencv-python)") from None
        capture = cv2.VideoCapture(str(path))
        if not capture.isOpened():
            raise ValueError("vidéo illisible (format non pris en charge ?)")
        native = capture.get(cv2.CAP_PROP_FPS) or 25.0
        step = max(1, round(native / max(4, fps)))
        number = 0
        while len(frames) < MAX_FRAMES:
            ok, bgr = capture.read()
            if not ok:
                break
            if number % step == 0:
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                frame = Image.fromarray(rgb)
                if frame.width > MAX_SOURCE_WIDTH:
                    frame = frame.resize((MAX_SOURCE_WIDTH, round(frame.height * MAX_SOURCE_WIDTH / frame.width)))
                frames.append((frame, int(1000 * step / native)))
            number += 1
        capture.release()
    if not frames:
        raise ValueError("aucune image lisible dans ce fichier")
    return frames


class BackgroundManager:
    """Sets and animates the wallpaper in the grid. `attach(container)` after each grid rebuild."""

    def __init__(self, app):
        self.app = app
        self.cfg = normalize(None)
        self.label = None
        self.container = None
        self.photo = None
        self.job = None
        self.size = (0, 0)
        self.frames = None          # GIF / video: [(image, ms)]
        self.frame_index = 0
        self.source = None          # still image (PIL)
        self.source_key = None
        self.error = ""
        self._resize_job = None

    # ---------------------------------------------------------------- configuration
    def configure(self, cfg):
        """New configuration (returns an error message if any, otherwise "")."""
        self.cfg = normalize(cfg)
        self.source = self.frames = None
        self.source_key = None
        self.error = ""
        kind, path = self.cfg["type"], self.cfg["path"]
        if kind in ("image", "gif", "video") and not str(path).strip():
            self.error = "choisis un fichier avec « Parcourir… »"
            if self.container is not None:
                self.attach(self.container)
            return self.error
        try:
            if kind == "image":
                from PIL import Image
                self.source = Image.open(path).convert("RGB")
            elif kind in ("gif", "video"):
                self.frames = load_frames(path, kind, self.cfg["fps"])
        except (OSError, ValueError) as error:
            self.error = str(error) if isinstance(error, ValueError) else f"fichier illisible : {error}"
            self.source = self.frames = None
        if self.container is not None:
            self.attach(self.container)
        return self.error

    # ---------------------------------------------------------------- display / animation
    def attach(self, container):
        """(Re)creates the wallpaper label in `container` (called right after emptying the grid)."""
        self.stop()
        if self.label is not None:  # the old label (same container) must go, otherwise it hides the new one
            try:
                self.label.destroy()
            except tk.TclError:
                pass
        self.container, self.label, self.photo = container, None, None
        if self.cfg["type"] == "none" or (self.cfg["type"] in ("image", "gif", "video") and self.error):
            return
        self.label = tk.Label(container, bd=0, highlightthickness=0)
        self.label.place(x=0, y=0, relwidth=1, relheight=1)
        self.label.lower()
        self.label.bind("<Configure>", self._on_resize)
        self.frame_index = 0
        self.size = (0, 0)
        self.container.after(30, self._tick)

    def stop(self):
        if self.job is not None and self.container is not None:
            try:
                self.container.after_cancel(self.job)
            except (ValueError, tk.TclError):
                pass
        self.job = None

    def _on_resize(self, _event=None):
        if self._resize_job is not None and self.container is not None:
            try:
                self.container.after_cancel(self._resize_job)
            except (ValueError, tk.TclError):
                pass
        if self.container is not None:
            self._resize_job = self.container.after(120, self._tick_once)

    def _current_size(self):
        try:
            return max(2, self.label.winfo_width()), max(2, self.label.winfo_height())
        except tk.TclError:
            return (2, 2)

    def render(self, moment):
        """PIL image of the wallpaper at time `moment` (seconds), at the label size."""
        cfg, size = self.cfg, self._current_size()
        kind = cfg["type"]
        if kind == "color":
            from PIL import Image
            image = Image.new("RGB", size, hex_to_rgb(cfg["color"]))
        elif kind == "gradient":
            image = make_gradient(size, hex_to_rgb(cfg["color"]), hex_to_rgb(cfg["color2"]), cfg["angle"])
        elif kind == "cycle":
            c1, c2 = cycle_pair(cfg["cycle_colors"], cfg["cycle_seconds"], moment)
            image = make_gradient(size, c1, c2, cfg["angle"])
        elif kind == "image" and self.source is not None:
            image = fit_image(self.source, size, cfg["fit"], hex_to_rgb(cfg["color"]))
        elif self.frames:
            frame, _delay = self.frames[self.frame_index % len(self.frames)]
            image = fit_image(frame, size, cfg["fit"], hex_to_rgb(cfg["color"]))
        else:
            from PIL import Image
            image = Image.new("RGB", size, hex_to_rgb(cfg["color"]))
        return dim(image, cfg["dim"] if kind not in ("color", "gradient", "cycle") else 0)

    def _tick_once(self):
        self._resize_job = None
        self._draw(time.monotonic())

    def _draw(self, moment):
        if self.label is None:
            return
        try:
            from PIL import ImageTk
            self.photo = ImageTk.PhotoImage(self.render(moment))
            self.label.configure(image=self.photo)
        except (tk.TclError, ImportError):
            pass

    def _tick(self):
        """One wallpaper frame, then the next if the wallpaper is animated."""
        self.job = None
        if self.label is None:
            return
        try:
            if not self.label.winfo_exists():
                return
        except tk.TclError:
            return
        self._draw(time.monotonic())
        kind, delay = self.cfg["type"], None
        if kind == "cycle":
            delay = 250
        elif self.frames and len(self.frames) > 1:
            _frame, milliseconds = self.frames[self.frame_index % len(self.frames)]
            delay = max(1000 // int(self.cfg["fps"] or 15), milliseconds)
            self.frame_index += 1
            if self.frame_index >= len(self.frames) and not self.cfg["loop"]:
                delay = None
                self.frame_index = len(self.frames) - 1
        if delay:
            self.job = self.container.after(int(delay), self._tick)
