import os
import tempfile
import unittest

import user_actions as ua


def step(kind, action=""):
    return {"action_type": kind, "action": action}


class UserActionsTests(unittest.TestCase):
    def test_keep_exclude_and_renumber(self):
        steps = [step("text", "a"), step("text", "b"), step("goto", "4"), step("text", "c")]
        block, warnings = ua.extract(steps, "2-4")
        self.assertEqual(block[1]["action"], "3")
        self.assertEqual(warnings, [])
        block, warnings = ua.extract(steps, "tout", "4")
        self.assertEqual((len(block), block[2]["action"]), (3, ""))
        self.assertEqual(len(warnings), 1)

    def test_invalid_range(self):
        for text in ("0", "3-2", "9", "abc"):
            with self.assertRaises(ValueError):
                ua.parse_lines(text, 4)

    def test_insert_shifts_jumps(self):
        result = ua.insert([step("goto", "2"), step("text", "z")], [step("goto", "1")], 1)
        self.assertEqual([s["action"] for s in result], ["3", "2", "z"])

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "a.json")
            self.assertEqual(ua.load(path), {})
            ua.save({"é": [step("text", "x")]}, path)
            self.assertEqual(ua.load(path)["é"][0]["action"], "x")
