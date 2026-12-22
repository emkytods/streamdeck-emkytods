"""Every window stays on the screen of the main window and never exceeds it.
`install(ctk)` wraps `CTkToplevel.geometry` / `minsize`; `follow(app)` handles the main window and
the windows that never set a geometry (input dialogs). Coordinates are physical pixels."""
import ctypes
import re
import tkinter as tk
from ctypes import wintypes

from app_layout import main_window_fit

_SIZE = re.compile(r"(\d+)x(\d+)(?:\+?([+-]?\d+)([+-]\d+))?")
MARGIN = 12
TITLE_BAR = 40
NORMAL_MINIMUM = (780, 520)


class _MonitorInfo(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("monitor", wintypes.RECT),
                ("work", wintypes.RECT), ("flags", wintypes.DWORD)]


def work_area(widget, whole=False):
    """(left, top, right, bottom) on the screen of the main window; without the taskbar unless `whole`."""
    root = widget._root()
    try:
        user32 = ctypes.windll.user32
        user32.MonitorFromWindow.restype = ctypes.c_void_p
        user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
        user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        monitor = user32.MonitorFromWindow(int(root.wm_frame(), 16), 2)  # 2 = nearest
        info = _MonitorInfo()
        info.size = ctypes.sizeof(info)
        if user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            work = info.monitor if whole else info.work
            return work.left, work.top, work.right, work.bottom
    except Exception:
        pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


def _scaling(widget):
    try:
        return widget._root()._get_window_scaling() or 1.0
    except Exception:
        return 1.0


def _max_size(area, scaling):
    left, top, right, bottom = area
    return (max(300, int((right - left - MARGIN) / scaling)),
            max(240, int((bottom - top - MARGIN) / scaling - TITLE_BAR)))


def place(width, height, area, scaling=1.0, position=None):
    """Physical position of a window: centered, or `position` kept inside the area."""
    left, top, right, bottom = area
    real_w, real_h = int(width * scaling), int((height + TITLE_BAR) * scaling)
    x, y = position or ((left + right - real_w) // 2, (top + bottom - real_h) // 2)
    return max(left, min(x, right - real_w)), max(top, min(y, bottom - real_h))


def clamp_geometry(text, area, scaling=1.0, current=None):
    """'WxH[+X+Y]' -> same window kept inside the area (CTk units). `current` = present position."""
    match = _SIZE.fullmatch(str(text).strip())
    if not match:
        return text
    max_w, max_h = _max_size(area, scaling)
    width, height = min(int(match.group(1)), max_w), min(int(match.group(2)), max_h)
    if match.group(3) is not None:
        current = int(match.group(3)), int(match.group(4))
    x, y = place(width, height, area, scaling, current)
    return f"{width}x{height}+{x}+{y}"


def install(ctk):
    toplevel = ctk.CTkToplevel
    if getattr(toplevel, "_small_screen", False):
        return
    original_geometry, original_minsize = toplevel.geometry, toplevel.minsize

    def geometry(self, geometry_string=None):
        if geometry_string is None:
            return original_geometry(self)
        try:
            current = (self.winfo_x(), self.winfo_y()) if self.winfo_ismapped() else None
            geometry_string = clamp_geometry(geometry_string, work_area(self), _scaling(self), current)
        except Exception:
            pass
        return original_geometry(self, geometry_string)

    def minsize(self, width=None, height=None):
        try:
            max_w, max_h = _max_size(work_area(self), _scaling(self))
            width = min(width, max_w) if width else width
            height = min(height, max_h) if height else height
        except Exception:
            pass
        return original_minsize(self, width, height)

    toplevel.geometry, toplevel.minsize, toplevel._small_screen = geometry, minsize, True


def _bring_back(window):
    """Moves a window opened on another screen onto the screen of the application."""
    try:
        if not window.winfo_exists() or window.overrideredirect():
            return
        area = work_area(window)
        center_x = window.winfo_rootx() + window.winfo_width() // 2
        center_y = window.winfo_rooty() + window.winfo_height() // 2
        if area[0] <= center_x < area[2] and area[1] <= center_y < area[3]:
            return
        x, y = place(window.winfo_width(), window.winfo_height(), area)
        window.wm_geometry(f"+{x}+{y}")
    except tk.TclError:
        pass


class _Placement(ctypes.Structure):
    _fields_ = [("length", wintypes.UINT), ("flags", wintypes.UINT), ("show", wintypes.UINT),
                ("minimized", wintypes.POINT), ("maximized", wintypes.POINT), ("normal", wintypes.RECT)]


def is_fullscreen(app):
    return getattr(app, "_fullscreen", None) is not None


def set_fullscreen(app, enabled):
    """Full screen on the screen where the window is (Tk's own mode jumps to the main screen)."""
    if enabled == is_fullscreen(app):
        return
    try:
        user32 = ctypes.windll.user32
    except AttributeError:
        app.attributes("-fullscreen", enabled)
        app._fullscreen = True if enabled else None
        return
    app.update_idletasks()
    hwnd = wintypes.HWND(int(app.wm_frame(), 16))
    flags = 0x0004 | 0x0020  # NOZORDER, FRAMECHANGED
    if enabled:
        left, top, right, bottom = work_area(app, whole=True)
        placement = _Placement()
        placement.length = ctypes.sizeof(placement)
        user32.GetWindowPlacement(hwnd, ctypes.byref(placement))
        style = user32.GetWindowLongW(hwnd, -16)  # GWL_STYLE
        app._fullscreen = style, placement
        # no title bar, no resizing border, not "maximized"
        user32.SetWindowLongW(hwnd, -16, style & ~(0x00C00000 | 0x00040000 | 0x01000000))
        user32.SetWindowPos(hwnd, None, left, top, right - left, bottom - top, flags)
        take_focus(app)  # lets Windows hide the taskbar of that screen
    else:
        style, placement = app._fullscreen
        app._fullscreen = None
        user32.SetWindowLongW(hwnd, -16, style)
        user32.SetWindowPlacement(hwnd, ctypes.byref(placement))
        user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, flags | 0x0001 | 0x0002)  # keep size and position


def fit_main(app):
    """Small screen: maximized. Large screen: normal window, never bigger than the screen."""
    if is_fullscreen(app):
        return
    area, scaling = work_area(app), _scaling(app)
    width, height = (area[2] - area[0]) / scaling, (area[3] - area[1]) / scaling
    small, minimum = main_window_fit(width, height)
    app.minsize(*(minimum or NORMAL_MINIMUM))
    if small is not None:
        if app.state() != "zoomed":
            app.state("zoomed")
            app._auto_zoomed = True
    elif getattr(app, "_auto_zoomed", False):
        app._auto_zoomed = False
        app.state("normal")
        x, y = place(1150, 740, area, scaling)
        app.geometry(f"1150x740+{x}+{y}")


def mouse_is_down():
    try:
        return bool(ctypes.windll.user32.GetAsyncKeyState(1) & 0x8000)
    except AttributeError:
        return False


def set_no_focus(app, enabled):
    """Touching or clicking the main window leaves the focus to the game / program in use."""
    try:
        user32 = ctypes.windll.user32
        hwnd = wintypes.HWND(int(app.wm_frame(), 16))
        style = user32.GetWindowLongW(hwnd, -20)  # GWL_EXSTYLE
        flags = 0x08000000 | 0x00040000  # NOACTIVATE, APPWINDOW (keeps the taskbar button)
        new = style | flags if enabled else style & ~flags
        if new != style:
            user32.SetWindowLongW(hwnd, -20, new)
    except (AttributeError, ValueError, tk.TclError):
        pass


def take_focus(app):
    try:
        ctypes.windll.user32.SetForegroundWindow(wintypes.HWND(int(app.wm_frame(), 16)))
    except (AttributeError, ValueError, tk.TclError):
        pass


def apply_focus_setting(app):
    set_no_focus(app, app.config_data.get("no_focus", True))


def follow(app):
    """Adapts the main window when it changes screen; keeps the other windows on the same one."""
    state = {"job": None, "area": work_area(app)}

    def check():
        state["job"] = None
        try:
            if ctypes.windll.user32.GetAsyncKeyState(1) & 0x8000:  # still being dragged
                state["job"] = app.after(300, check)
                return
        except AttributeError:
            pass
        area = work_area(app)
        if area != state["area"] and app.state() != "iconic":
            state["area"] = area
            app.after(1200, lambda: fit_main(app))  # after CustomTkinter has applied the new DPI

    def on_configure(event):
        if event.widget is app and state["job"] is None:
            state["job"] = app.after(500, check)

    def on_map(event):
        widget = event.widget
        if widget is app:
            app.after(200, lambda: apply_focus_setting(app))
        elif isinstance(widget, tk.Toplevel):
            app.after(30, lambda: _bring_back(widget))

    app.bind("<Configure>", on_configure, add="+")
    app.bind_all("<Map>", on_map, add="+")
    app.after(300, lambda: fit_main(app))
    app.after(600, lambda: apply_focus_setting(app))
