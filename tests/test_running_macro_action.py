import unittest

from macro_flow import running_macro_action


class RunningMacroActionTests(unittest.TestCase):
    def test_start_when_no_macro_is_running(self):
        self.assertEqual(running_macro_action(False, None, ((), 1)), "start")

    def test_stop_same_toggle_macro(self):
        key = (("folder",), 2)
        self.assertEqual(running_macro_action(True, key, key), "stop_toggle")

    def test_busy_when_another_macro_is_running(self):
        self.assertEqual(
            running_macro_action(True, ((), 1), ((), 2)),
            "busy",
        )
