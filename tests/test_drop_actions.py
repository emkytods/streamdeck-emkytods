import os
import tempfile
import unittest

from drop_actions import button_from_path, decode_dropped_paths, dropped_destination


class ButtonFromPathTests(unittest.TestCase):
    def test_file_path_creates_program_button(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "example.txt")
            with open(path, "w", encoding="utf-8"):
                pass

            button = button_from_path(path)

        self.assertEqual(button["name"], "example")
        self.assertEqual(button["action_type"], "program")
        self.assertEqual(button["steps"][0]["action_type"], "program")
        self.assertFalse(button["steps"][0]["continue_on_error"])

    def test_directory_path_creates_folder_action_button(self):
        with tempfile.TemporaryDirectory() as directory:
            child = os.path.join(directory, "Documents")
            os.mkdir(child)

            button = button_from_path(child)

        self.assertEqual(button["name"], "Documents")
        self.assertEqual(button["action_type"], "open_location")
        self.assertEqual(button["steps"][0]["mode"], "folder")


class DecodeDroppedPathsTests(unittest.TestCase):
    def test_decodes_strings_and_utf8_bytes(self):
        paths = decode_dropped_paths(["C:\\First", "C:\\Second".encode("utf-8"), b"", None])
        self.assertEqual(paths, ["C:\\First", "C:\\Second"])

    def test_empty_values_are_removed(self):
        self.assertEqual(decode_dropped_paths(["", None, b"", 123]), [])


class DroppedDestinationTests(unittest.TestCase):
    def test_empty_slot_keeps_preferred_destination(self):
        buttons = {}
        destination, path, preferred = dropped_destination(buttons, [], 3)
        self.assertIs(destination, buttons)
        self.assertEqual(path, [])
        self.assertEqual(preferred, 3)

    def test_dropped_on_folder_enters_folder(self):
        folder = {"folder": True, "children": {}}
        buttons = {"2": folder}
        destination, path, preferred = dropped_destination(buttons, ["1"], 2)
        self.assertIs(destination, folder["children"])
        self.assertEqual(path, ["1", "2"])
        self.assertIsNone(preferred)

    def test_dropped_on_button_uses_grid_slot(self):
        buttons = {"2": {"name": "Bouton"}}
        destination, path, preferred = dropped_destination(buttons, [], 2)
        self.assertIs(destination, buttons)
        self.assertEqual(path, [])
        self.assertIsNone(preferred)
