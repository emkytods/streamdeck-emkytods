import unittest

from folders import (
    archive_restore_slot,
    breadcrumb_parts,
    button_at,
    duplicate_button_data,
    grid_size,
    movable_folders,
    parent_folder_name,
    resolve_current,
)


class BreadcrumbPartsTests(unittest.TestCase):
    def test_root_breadcrumb(self):
        self.assertEqual(breadcrumb_parts({}, []), [("🏠 Accueil", 0)])

    def test_folder_breadcrumb_is_truncated(self):
        buttons = {
            "1": {"name": "Un dossier très long", "folder": True, "children": {}},
        }

        crumbs = breadcrumb_parts(buttons, ["1"], name_limit=10)

        self.assertEqual(crumbs[0], ("🏠 Accueil", 0))
        self.assertEqual(crumbs[1][1], 1)
        self.assertEqual(len(crumbs[1][0]), len("📁 ") + 10)

    def test_parent_folder_name(self):
        self.assertEqual(parent_folder_name([]), "Accueil")
        self.assertEqual(parent_folder_name(["Accueil", "Sous-dossier"]), "Accueil")
        self.assertEqual(parent_folder_name(["Racine", "Parent", "Courant"]), "Parent")


class GridHelpersTests(unittest.TestCase):
    def test_grid_size_uses_config_values(self):
        self.assertEqual(grid_size({"rows": 4, "columns": 5}, 3, 6), (4, 5, 20))

    def test_grid_size_uses_defaults(self):
        self.assertEqual(grid_size({}, 3, 6), (3, 6, 18))

    def test_button_at_resolves_index(self):
        buttons = {"1": {"folder": True, "children": {"2": {"name": "Test"}}}}
        root = {"1": buttons["1"]}

        self.assertEqual(button_at(root, ["1"], 2)["name"], "Test")
        self.assertIs(button_at(root, [], 1), buttons["1"])

    def test_resolve_current_returns_valid_path(self):
        root = {"1": {"folder": True, "children": {"2": {"name": "Test"}}}}

        buttons, path = resolve_current(root, ["1"])

        self.assertEqual(path, ["1"])
        self.assertIs(buttons, root["1"]["children"])

    def test_resolve_current_falls_back_to_root(self):
        root = {"1": {"folder": True, "children": {}}}

        buttons, path = resolve_current(root, ["missing"])

        self.assertIs(buttons, root)
        self.assertEqual(path, [])

    def test_archive_restore_uses_original_free_slot(self):
        self.assertEqual(archive_restore_slot({}, [], 3, 12), 3)

    def test_archive_restore_finds_free_slot_when_original_is_used(self):
        self.assertEqual(
            archive_restore_slot({"1": {"name": "Occupé"}}, [], 1, 12),
            0,
        )

    def test_duplicate_button_data_is_safe_copy(self):
        original = {
            "name": "Bouton",
            "hotkey": "ctrl+a",
            "triggers": [{"enabled": True, "type": "daily"}],
        }

        duplicate = duplicate_button_data(original)

        self.assertEqual(duplicate["name"], "Bouton (copie)")
        self.assertEqual(duplicate["hotkey"], "")
        self.assertFalse(duplicate["triggers"][0]["enabled"])
        self.assertEqual(original["hotkey"], "ctrl+a")

    def test_movable_folders_excludes_source_and_sorts_numerically(self):
        buttons = {
            "10": {"folder": True, "name": "Dix"},
            "2": {"folder": True, "name": "Deux"},
            "1": {"name": "Bouton"},
        }

        folders = movable_folders(buttons, 10)

        self.assertEqual([key for key, _data in folders], ["2"])
