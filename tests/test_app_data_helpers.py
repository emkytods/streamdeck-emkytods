import json
import unittest

from app_data_helpers import (
    append_execution_entry,
    append_history,
    button_editor_title,
    button_editor_name_placeholder,
    option_code,
    parse_grid_size,
    settings_status,
    editor_location_text,
    apply_editor_action_data,
    apply_editor_control_type,
    apply_editor_folder_action,
    button_editor_common_data,
    button_editor_defaults,
    button_editor_kind,
    context_menu_actions,
    editor_text_size,
    hotkey_conflict_names,
    execution_log_text,
    execution_log_status,
    execution_log_export_message,
    history_restore_state,
    history_snapshot,
    profile_menu_state,
    profile_switch_action,
    registerable_button_hotkeys,
)


class HistorySnapshotTests(unittest.TestCase):
    def test_snapshot_contains_current_profile_data(self):
        snapshot = history_snapshot(
            {"buttons": {"1": {"name": "Test"}}, "archive": [], "rows": 4, "columns": 5},
            3,
            5,
        )

        self.assertEqual(
            json.loads(snapshot),
            {"buttons": {"1": {"name": "Test"}}, "archive": [], "rows": 4, "columns": 5},
        )

    def test_snapshot_uses_config_defaults(self):
        snapshot = history_snapshot({}, 3, 5)

        self.assertEqual(json.loads(snapshot)["rows"], 3)
        self.assertEqual(json.loads(snapshot)["columns"], 5)


class ProfileMenuStateTests(unittest.TestCase):
    def test_profile_names_and_active_profile(self):
        names, active = profile_menu_state({
            "profiles": {"Maison": {}, "Travail": {}},
            "active_profile": "Travail",
        })
        self.assertEqual(names, ["Maison", "Travail"])
        self.assertEqual(active, "Travail")

    def test_missing_profiles_uses_empty_fallback(self):
        names, active = profile_menu_state({})
        self.assertEqual(names, [""])
        self.assertEqual(active, "")

    def test_unknown_active_profile_falls_back_to_first(self):
        names, active = profile_menu_state({
            "profiles": {"Maison": {}, "Travail": {}},
            "active_profile": "Absent",
        })
        self.assertEqual(names, ["Maison", "Travail"])
        self.assertEqual(active, "Maison")


class ContextMenuActionsTests(unittest.TestCase):
    def test_folder_actions(self):
        self.assertEqual(
            context_menu_actions(True, False),
            ["Ouvrir le dossier", "Modifier", "Dupliquer", "Exporter ce dossier…", "Archiver", "Supprimer"],
        )

    def test_button_actions_include_move_in_subfolder(self):
        self.assertEqual(
            context_menu_actions(False, True),
            ["Tester", "Modifier", "Dupliquer", "Ranger dans…", "Archiver", "Supprimer"],
        )


class ButtonEditorDefaultsTests(unittest.TestCase):
    def test_button_defaults(self):
        defaults = button_editor_defaults(False)
        self.assertEqual(defaults["color"], "#2563EB")
        self.assertEqual(defaults["action_type"], "program")
        self.assertTrue(defaults["text_auto"])

    def test_folder_defaults(self):
        defaults = button_editor_defaults(True)
        self.assertEqual(defaults["color"], "#B45309")

    def test_common_editor_data(self):
        data = button_editor_common_data(
            "Nom", "Description", "#123456", "#FFFFFF",
            16, True, "image.png", False,
        )
        self.assertEqual(data["name"], "Nom")
        self.assertEqual(data["text_size"], 16)
        self.assertFalse(data["image_full"])

    def test_editor_kind(self):
        self.assertEqual(button_editor_kind({}, True), "folder")
        self.assertEqual(button_editor_kind({"slider": True}, False), "slider")
        self.assertEqual(button_editor_kind({"knob": True}, False), "knob")
        self.assertEqual(button_editor_kind({}, False), "button")

    def test_editor_text_size(self):
        self.assertEqual(editor_text_size("32", False), 32)
        self.assertEqual(editor_text_size("999", False), 48)
        self.assertEqual(editor_text_size("invalid", True), 14)
        self.assertIsNone(editor_text_size("invalid", False))

    def test_control_type_data(self):
        slider = apply_editor_control_type({}, "slider", "volume", "", "")
        knob = apply_editor_control_type({}, "knob", "", "media", "5")
        self.assertEqual(slider["knob_mode"], "volume")
        self.assertTrue(slider["slider"])
        self.assertEqual(knob["knob_step"], "5")
        self.assertTrue(knob["knob"])

    def test_folder_data_keeps_existing_password(self):
        data = apply_editor_folder_action(
            {}, True, {"password": "hash", "children": {"1": {}}},
            True, None, True,
        )
        self.assertTrue(data["folder"])
        self.assertEqual(data["password"], "hash")
        self.assertEqual(data["children"], {"1": {}})

    def test_editor_titles_and_location(self):
        self.assertEqual(
            button_editor_title(True, False),
            ("Nouveau bouton", "Configuration du bouton"),
        )
        self.assertEqual(
            editor_location_text(2, {}, []),
            "Emplacement #3  •  Accueil",
        )

    def test_editor_name_placeholders(self):
        self.assertIn("Jeux", button_editor_name_placeholder(True))
        self.assertIn("Photoshop", button_editor_name_placeholder(False))


class SettingsDataTests(unittest.TestCase):
    def test_parse_grid_size(self):
        self.assertEqual(parse_grid_size("4", "6"), ((4, 6), None))
        self.assertEqual(parse_grid_size("a", "6")[1], "numbers")
        self.assertEqual(parse_grid_size("0", "6")[1], "positive")
        self.assertEqual(parse_grid_size("9", "6")[1], "limit")

    def test_option_code(self):
        names = {"dark": "Sombre", "light": "Clair"}
        self.assertEqual(option_code(names, "Clair", "dark"), "light")
        self.assertEqual(option_code(names, "Inconnu", "dark"), "dark")

    def test_settings_status_defaults_and_overrides(self):
        status = settings_status({
            "hotkeys_enabled": False,
            "triggers_enabled": False,
            "fullscreen": True,
        }, profile_dirty=True)
        self.assertFalse(status["hotkeys_enabled"])
        self.assertFalse(status["triggers_enabled"])
        self.assertTrue(status["fullscreen"])
        self.assertTrue(status["profile_dirty"])

    def test_hotkey_conflict_names_exclude_current_button(self):
        buttons = {
            "1": {"hotkey": "ctrl+a", "name": "Courant"},
            "2": {"hotkey": "ctrl+b", "name": "Autre"},
        }
        names = hotkey_conflict_names(
            buttons, [], 1, "ctrl+a",
            lambda value: value,
            lambda other, current: other == current,
        )
        self.assertEqual(names, [])

    def test_action_data_uses_first_step(self):
        data = apply_editor_action_data(
            {"name": "Bouton"},
            [{"action_type": "program", "action": "notepad.exe"}],
            "ctrl+n",
            [{"type": "daily"}],
        )
        self.assertEqual(data["action_type"], "program")
        self.assertEqual(data["action"], "notepad.exe")
        self.assertEqual(data["hotkey"], "ctrl+n")
        self.assertEqual(data["triggers"], [{"type": "daily"}])


class RegisterableHotkeysTests(unittest.TestCase):
    def test_only_grid_buttons_with_hotkeys_are_returned(self):
        buttons = {
            "1": {"hotkey": "ctrl+a"},
            "2": {"hotkey": ""},
            "20": {"hotkey": "ctrl+b"},
        }

        entries = registerable_button_hotkeys(
            buttons,
            total_slots=10,
            normalize_hotkey=lambda value: value,
        )

        self.assertEqual(entries, [((), 1, "ctrl+a")])

    def test_profile_switch_action(self):
        config = {"active_profile": "Maison"}
        self.assertEqual(profile_switch_action(config, "Maison"), "none")
        self.assertEqual(profile_switch_action(config, "Travail"), "confirm")


class HistoryOperationsTests(unittest.TestCase):
    def test_append_discards_redo_branch(self):
        history = ["ancien", "rétabli"]

        updated, position, changed = append_history(history, 0, "nouveau")

        self.assertEqual(updated, ["ancien", "nouveau"])
        self.assertEqual(position, 1)
        self.assertTrue(changed)

    def test_append_limits_history_size(self):
        updated, position, changed = append_history(["1", "2", "3"], 2, "4", limit=3)

        self.assertEqual(updated, ["2", "3", "4"])
        self.assertEqual(position, 2)
        self.assertTrue(changed)

    def test_append_same_snapshot_keeps_history(self):
        history = ["identique"]

        updated, position, changed = append_history(history, 0, "identique")

        self.assertIs(updated, history)
        self.assertEqual(position, 0)
        self.assertFalse(changed)

    def test_restore_state_decodes_expected_fields(self):
        snapshot = history_snapshot(
            {"buttons": {"1": {}}, "archive": ["archive"], "rows": 4, "columns": 5},
            3,
            5,
        )

        state = history_restore_state(snapshot)

        self.assertEqual(state["buttons"], {"1": {}})
        self.assertEqual(state["archive"], ["archive"])
        self.assertEqual(state["rows"], 4)
        self.assertEqual(state["columns"], 5)


class ExecutionLogHelpersTests(unittest.TestCase):
    def test_append_execution_entry_is_limited(self):
        log = append_execution_entry([], "Premier", "info", "12:00:00", "2026-01-01 12:00:00", limit=1)
        log = append_execution_entry(log, "Dernier", "warning", "12:00:01", "2026-01-01 12:00:01", limit=1)

        self.assertEqual(len(log), 1)
        self.assertEqual(log[0]["message"], "Dernier")
        self.assertEqual(log[0]["level"], "warning")

    def test_execution_log_text_uses_display_format(self):
        text = execution_log_text([
            {"timestamp": "12:00:00", "message": "Premier"},
            {"timestamp": "12:00:01", "message": "Deuxième"},
        ])

        self.assertEqual(text, "[12:00:00] Premier\n[12:00:01] Deuxième")

    def test_execution_log_empty_status(self):
        self.assertEqual(
            execution_log_status([]),
            "Aucune exécution enregistrée.",
        )
        self.assertIsNone(execution_log_status([{"timestamp": "12:00", "message": "Ok"}]))

    def test_execution_log_export_message(self):
        self.assertEqual(
            execution_log_export_message(3, "C:\\journal.csv"),
            "3 entrée(s) enregistrée(s) dans :\nC:\\journal.csv",
        )
