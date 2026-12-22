import unittest

from macro_flow import is_toggle_macro


class ToggleMacroTests(unittest.TestCase):
    def test_toggle_action_is_detected(self):
        self.assertTrue(is_toggle_macro({
            "steps": [{"action_type": "goto"}],
        }))

    def test_unlimited_repeat_is_toggle(self):
        self.assertTrue(is_toggle_macro({
            "steps": [{"action_type": "block_repeat", "action": "0"}],
        }))

    def test_normal_macro_is_not_toggle(self):
        self.assertFalse(is_toggle_macro({
            "steps": [{"action_type": "mouse_click"}],
        }))

    def test_invalid_data_is_not_toggle(self):
        self.assertFalse(is_toggle_macro(None))
