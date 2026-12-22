import unittest

import hotkeys


class NormalizeEventKeyTests(unittest.TestCase):
    def test_normalizes_capture_names(self):
        cases = {
            "Control_L": "ctrl",
            "AMPERSAND": "&",
            "eacute": "é",
            "Equal": "+",
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(hotkeys.normalize_event_key(source), expected)

    def test_unknown_key_is_lowercased(self):
        self.assertEqual(hotkeys.normalize_event_key("F12"), "f12")
