import os
import tempfile
import unittest

from build_exe import exe_name, pyinstaller_command


class BuildExeTests(unittest.TestCase):
    def test_main_takes_folder_name(self):
        self.assertEqual(exe_name(os.path.join("x", "Deck", "main.py")), "Deck")

    def test_gui_project_hides_console(self):
        with tempfile.TemporaryDirectory() as folder:
            source = os.path.join(folder, "main.py")
            with open(source, "w") as handle:
                handle.write("import customtkinter\n")
            command = pyinstaller_command("python", source, folder)
        self.assertIn("--noconsole", command)
        self.assertIn("customtkinter", command)


if __name__ == "__main__":
    unittest.main()
