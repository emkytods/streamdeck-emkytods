"""Windows keyboard and mouse capture for the recorder."""

import threading
import time

import hotkeys

STOP_KEY = "f9"
MOVE_SAMPLE_PIXELS = 3


class Recorder:
    """Real capture (Windows). start() then stop() returns the captured events."""

    def __init__(self, ignore_rect=None, poll=0.01, clock=time.monotonic, record_moves=False,
                 move_pixels=MOVE_SAMPLE_PIXELS):
        self.events = []
        self.record_moves = record_moves
        self.move_pixels = max(1, int(move_pixels))
        self.ignore_rect = ignore_rect
        self.poll = poll
        self.clock = clock
        self._stop = threading.Event()
        self._thread = None
        self._hook = None
        self._start = 0.0
        self.stop_requested = threading.Event()

    def _inside_ignored(self, x, y):
        if not self.ignore_rect:
            return False
        left, top, right, bottom = self.ignore_rect
        return left <= x <= right and top <= y <= bottom

    def start(self):
        import keyboard as global_keyboard

        self._start = self.clock()
        self._stop.clear()
        self.stop_requested.clear()

        def on_key(event):
            if not event.name:
                return
            if hotkeys.canonical(event.name) == STOP_KEY:
                if event.event_type == "down":
                    self.stop_requested.set()
                return
            self.events.append({
                "t": self.clock() - self._start,
                "type": "key",
                "name": event.name,
                "down": event.event_type == "down",
            })

        self._hook = global_keyboard.hook(on_key)
        self._thread = threading.Thread(target=self._poll_mouse, daemon=True)
        self._thread.start()

    def _poll_mouse(self):
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        buttons = {"left": 0x01, "right": 0x02, "middle": 0x04}
        previous = {name: False for name in buttons}
        point = wintypes.POINT()
        last_position = None
        while not self._stop.is_set():
            user32.GetCursorPos(ctypes.byref(point))
            x, y = point.x, point.y
            ignored = self._inside_ignored(x, y)
            for name, code in buttons.items():
                down = bool(user32.GetAsyncKeyState(code) & 0x8000)
                if not ignored and down != previous[name]:
                    self.events.append({
                        "t": self.clock() - self._start,
                        "type": "click" if down else "release",
                        "x": x,
                        "y": y,
                        "button": name,
                    })
                previous[name] = down
            if self.record_moves and not ignored and (
                last_position is None
                or max(abs(x - last_position[0]), abs(y - last_position[1])) >= self.move_pixels
            ):
                last_position = (x, y)
                self.events.append({
                    "t": self.clock() - self._start,
                    "type": "move",
                    "x": x,
                    "y": y,
                })
            self._stop.wait(self.poll)

    def stop(self):
        import keyboard as global_keyboard

        self._stop.set()
        if self._hook is not None:
            try:
                global_keyboard.unhook(self._hook)
            except Exception:
                pass
            self._hook = None
        if self._thread is not None:
            self._thread.join(timeout=1)
        return list(self.events)
