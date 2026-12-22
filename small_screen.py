"""Small screens (Raspberry Pi, 7-inch 800x480 / 1024x600): windows never exceed the screen.
`install(ctk)` wraps `CTkToplevel.geometry` and `minsize`: a requested size larger than the screen
is reduced to fit (the position too). Windows are not changed otherwise."""
import re

_SIZE = re.compile(r"(\d+)x(\d+)(?:([+-]-?\d+)([+-]-?\d+))?")
MARGIN = 12


def clamp_geometry(text, screen_width, screen_height, scaling=1.0):
    """'WxH+X+Y' -> same string, size and position kept inside the screen (CTk units)."""
    match = _SIZE.fullmatch(str(text).strip())
    if not match:
        return text
    width, height = int(match.group(1)), int(match.group(2))
    max_w = max(300, int((screen_width - MARGIN) / scaling))
    max_h = max(240, int((screen_height - MARGIN * 3) / scaling))
    width, height = min(width, max_w), min(height, max_h)
    result = f"{width}x{height}"
    if match.group(3) is not None:
        x, y = int(match.group(3)), int(match.group(4))
        x = max(0, min(x, int(screen_width - width * scaling)))
        y = max(0, min(y, int(screen_height - height * scaling - MARGIN * 2)))
        result += f"+{x}+{y}"
    return result


def install(ctk):
    toplevel = ctk.CTkToplevel
    if getattr(toplevel, "_small_screen", False):
        return
    original_geometry, original_minsize = toplevel.geometry, toplevel.minsize

    def geometry(self, geometry_string=None):
        if geometry_string is None:
            return original_geometry(self)
        try:
            scaling = self._get_window_scaling()
            geometry_string = clamp_geometry(
                geometry_string, self.winfo_screenwidth(), self.winfo_screenheight(), scaling
            )
        except Exception:
            pass
        return original_geometry(self, geometry_string)

    def minsize(self, width=None, height=None):
        try:
            scaling = self._get_window_scaling()
            if width:
                width = min(width, int((self.winfo_screenwidth() - MARGIN) / scaling))
            if height:
                height = min(height, int((self.winfo_screenheight() - MARGIN * 3) / scaling))
        except Exception:
            pass
        return original_minsize(self, width, height)

    toplevel.geometry, toplevel.minsize, toplevel._small_screen = geometry, minsize, True
