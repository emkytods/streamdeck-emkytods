import ast
import pathlib
import unittest


class MainEntryPointTests(unittest.TestCase):
    def test_main_contains_only_entry_point_and_app_start(self):
        source = pathlib.Path("main.py").read_text(encoding="utf-8")
        tree = ast.parse(source)

        imports = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))]
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)]

        self.assertEqual(len(imports), 1)
        self.assertEqual([function.name for function in functions], ["main"])
        self.assertIn("app = StreamDeckApp()", source)
        self.assertIn("app.mainloop()", source)
