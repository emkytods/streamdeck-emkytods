import unittest

import recorder
from recorder_capture import Recorder


class PreciseEventsToStepsTests(unittest.TestCase):
    def test_mouse_move_with_tolerance_uses_only_kept_points(self):
        events = [
            {"t": 0.0, "type": "move", "x": 100, "y": 100},
            {"t": 0.1, "type": "move", "x": 101, "y": 100},
            {"t": 0.2, "type": "move", "x": 120, "y": 100},
        ]

        steps = recorder.precise_events_to_steps(events, tolerance=5)

        self.assertEqual(
            [step["action"] for step in steps if step["action_type"] == "mouse_goto"],
            ["100,100", "120,100"],
        )

    def test_key_up_is_not_emitted_twice(self):
        events = [
            {"t": 0.0, "type": "key", "name": "a", "down": True},
            {"t": 0.1, "type": "key", "name": "a", "down": False},
        ]

        steps = recorder.precise_events_to_steps(events)

        self.assertEqual(
            [(step["action_type"], step["action"]) for step in steps],
            [("key_down", "a"), ("wait", "0.1"), ("key_up", "a")],
        )


class EventsToStepsTests(unittest.TestCase):
    def test_drag_is_converted_to_one_drag_step(self):
        events = [
            {"t": 0.0, "type": "click", "x": 10, "y": 20, "button": "left"},
            {"t": 0.5, "type": "release", "x": 30, "y": 20, "button": "left"},
        ]

        steps = recorder.events_to_steps(events)

        self.assertEqual(steps, [{
            "action_type": "mouse_drag",
            "action": "10,20 > 30,20",
            "delay": 0,
            "continue_on_error": False,
            "mode": "left",
            "move_duration": "500",
        }])

    def test_adjacent_letters_are_collected_as_text(self):
        events = [
            {"t": 0.0, "type": "key", "name": "a", "down": True},
            {"t": 0.1, "type": "key", "name": "a", "down": False},
            {"t": 0.2, "type": "key", "name": "b", "down": True},
            {"t": 0.3, "type": "key", "name": "b", "down": False},
        ]

        steps = recorder.events_to_steps(events)

        self.assertEqual(steps[-1]["action_type"], "text")
        self.assertEqual(steps[-1]["action"], "ab")

    def test_two_close_left_clicks_become_double_click(self):
        events = [
            {"t": 0.0, "type": "click", "x": 10, "y": 20, "button": "left"},
            {"t": 0.1, "type": "release", "x": 10, "y": 20, "button": "left"},
            {"t": 0.2, "type": "click", "x": 10, "y": 20, "button": "left"},
        ]

        steps = recorder.events_to_steps(events, min_wait=0.0)

        clicks = [step for step in steps if step["action_type"] == "mouse_click"]
        self.assertEqual(len(clicks), 1)
        self.assertEqual(clicks[0]["mode"], "double")

    def test_control_key_creates_hotkey_step(self):
        events = [
            {"t": 0.0, "type": "key", "name": "ctrl", "down": True},
            {"t": 0.1, "type": "key", "name": "x", "down": True},
            {"t": 0.2, "type": "key", "name": "x", "down": False},
            {"t": 0.3, "type": "key", "name": "ctrl", "down": False},
        ]

        steps = recorder.events_to_steps(events)

        hotkeys = [step for step in steps if step["action_type"] == "hotkey"]
        self.assertEqual(hotkeys[0]["action"], "ctrl+x")


class RecorderCaptureTests(unittest.TestCase):
    def test_ignored_rectangle_includes_edges(self):
        recorder_instance = Recorder(ignore_rect=(10, 20, 30, 40))

        self.assertTrue(recorder_instance._inside_ignored(10, 20))
        self.assertTrue(recorder_instance._inside_ignored(30, 40))
        self.assertFalse(recorder_instance._inside_ignored(31, 40))
