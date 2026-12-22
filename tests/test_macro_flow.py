import unittest

from macro_flow import (
    CHRONO,
    MacroState,
    conflicting_globals,
    format_globals_for_display,
    apply_text_variable,
    describe_condition,
    evaluate_condition,
    block_depths,
    block_errors,
    compile_blocks,
    condition_chain,
    describe_chain,
    evaluate_chain,
    run_control_step,
    delay_error,
    parse_globals,
    remove_conflicting_globals,
    serialize_globals,
    step_delay,
)


class StepDelayTests(unittest.TestCase):
    def test_step_delay_accepts_units(self):
        self.assertEqual(step_delay({"delay": "500 ms"}, "delay", "Le délai"), 0.5)
        self.assertEqual(step_delay({"delay": "2 min"}, "delay", "Le délai"), 120)

    def test_step_delay_rejects_upper_bound(self):
        with self.assertRaises(ValueError):
            step_delay({"delay": "301"}, "delay", "Le délai")

    def test_delay_error_reports_first_invalid_delay(self):
        error = delay_error({"delay_before": "oops", "delay": "1"})
        self.assertIn("invalide", error)

    def test_valid_delays_return_no_error(self):
        self.assertIsNone(delay_error({"delay_before": "0.5", "delay": "1 s"}))


class GlobalVariablesTests(unittest.TestCase):
    def test_serialize_globals_keeps_only_supported_global_values(self):
        serialized = serialize_globals({
            "g_score": 42,
            "g_name": "Maison",
            "g_enabled": True,
            "local": 10,
        })

        self.assertEqual(serialized["variables"], {
            "g_name": "Maison",
            "g_score": 42,
        })

    def test_parse_globals_accepts_application_export(self):
        variables, ignored = parse_globals({
            "type": "streamdeck_maison_globals",
            "variables": {"g_score": 42, "g_name": "Maison"},
        })

        self.assertEqual(variables, {"g_score": 42, "g_name": "Maison"})
        self.assertEqual(ignored, 0)

    def test_parse_globals_counts_invalid_entries(self):
        variables, ignored = parse_globals({
            "g_score": 42,
            "g-bad": 1,
            "normal": "x",
        })

        self.assertEqual(variables, {"g_score": 42})
        self.assertEqual(ignored, 2)

    def test_format_globals_for_display(self):
        text = format_globals_for_display({"g_score": 42, "g_name": "Maison"})
        self.assertIn("g_name = « Maison »", text)
        self.assertIn("g_score = 42", text)

    def test_conflicts_and_rejected_import(self):
        existing = {"g_score": 10, "g_name": "Maison"}
        imported = {"g_score": 20, "g_name": "Maison", "g_new": 1}
        clashes = conflicting_globals(existing, imported)
        self.assertEqual(clashes, ["g_score"])
        self.assertEqual(
            remove_conflicting_globals(imported, clashes),
            {"g_name": "Maison", "g_new": 1},
        )


class MacroStateTests(unittest.TestCase):
    def test_local_and_shared_variables_use_separate_scopes(self):
        shared = {"g_score": 10}
        state = MacroState(clock=lambda: 100.0, shared=shared)

        state.set("score", 3)
        state.set("g_score", 20)

        self.assertEqual(state.get("score"), 3)
        self.assertEqual(state.get("g_score"), 20)
        self.assertTrue(state.shared_dirty)

    def test_numeric_string_is_read_as_number(self):
        state = MacroState(clock=lambda: 100.0)
        state.set_text("score", "1,5")

        self.assertEqual(state.get("score"), 1.5)

    def test_text_values_are_formatted_for_tokens(self):
        state = MacroState(clock=lambda: 100.0, shared={"g_score": 10})
        state.set("score", 2.5)

        values = state.text_values()

        self.assertEqual(values["g_score"], "10")
        self.assertEqual(values["score"], "2.5")
        self.assertIn(CHRONO, values)

    def test_text_error_is_not_silently_converted(self):
        state = MacroState(clock=lambda: 100.0)
        state.set_text("score", "texte")

        with self.assertRaises(ValueError):
            state.get("score")


class MacroBlocksTests(unittest.TestCase):
    def test_valid_if_block_is_compiled(self):
        steps = [
            {"action_type": "block_if"},
            {"action_type": "mouse_click"},
            {"action_type": "block_else"},
            {"action_type": "mouse_click"},
            {"action_type": "block_end"},
        ]

        compiled = compile_blocks(steps)

        self.assertEqual(compiled["end"][1], 5)
        self.assertEqual(compiled["else"][1], 3)
        self.assertEqual(compiled["start_of"][3], 1)

    def test_unclosed_block_reports_error(self):
        errors = block_errors([
            {"action_type": "block_repeat"},
            {"action_type": "mouse_click"},
        ])

        self.assertIn(1, errors)
        self.assertIn("n'est pas fermé", errors[1])

    def test_block_depths_match_editor_indentation(self):
        depths = block_depths([
            {"action_type": "block_repeat"},
            {"action_type": "mouse_click"},
            {"action_type": "block_end"},
        ])

        self.assertEqual(depths, [0, 1, 0])


class ConditionLinksTests(unittest.TestCase):
    @staticmethod
    def window(name, action_type="block_if"):
        return {"action_type": action_type, "mode": "window", "action": name}

    def run_if(self, steps, visible):
        checked = []

        def detect(_kind, step):
            checked.append(step["action"])
            return step["action"] in visible

        state = MacroState(clock=lambda: 100.0)
        _message, jump = run_control_step(steps[0], 1, len(steps), state, steps=steps, detect=detect)
        return jump, checked

    def test_and_has_priority_over_or(self):
        chain = [(None, self.window("A")), ("block_and", self.window("B")), ("block_or", self.window("C"))]
        state = MacroState(clock=lambda: 100.0)
        cases = {(): False, ("A",): False, ("A", "B"): True, ("C",): True, ("B", "C"): True}
        for visible, expected in cases.items():
            result = evaluate_chain(chain, state, detect=lambda _k, step, v=visible: step["action"] in v)
            self.assertEqual(result, expected, visible)

    def test_evaluation_stops_as_soon_as_result_is_known(self):
        steps = [
            self.window("A"), self.window("B", "block_and"), self.window("C", "block_or"),
            {"action_type": "mouse_click"}, {"action_type": "block_end"},
        ]
        self.assertEqual(self.run_if(steps, {"C"}), (4, ["A", "C"]))
        self.assertEqual(self.run_if(steps, {"A", "B"}), (4, ["A", "B"]))
        self.assertEqual(self.run_if(steps, set()), (6, ["A", "C"]))

    def test_link_must_follow_a_condition(self):
        errors = block_errors([
            {"action_type": "mouse_click"},
            self.window("B", "block_and"),
        ])
        self.assertIn("doit suivre directement", errors[2])
        ok = [self.window("A"), self.window("B", "block_or"), {"action_type": "block_end"}]
        self.assertEqual(block_errors(ok), {})
        self.assertEqual(block_depths(ok), [0, 0, 0])

    def test_chain_description(self):
        steps = [self.window("A", "block_while"), self.window("B", "block_or"), {"action_type": "block_end"}]
        self.assertEqual(
            describe_chain(condition_chain(steps, 1)), "la fenêtre est ouverte ou la fenêtre est ouverte"
        )


class MacroConditionsTests(unittest.TestCase):
    def test_numeric_variable_condition(self):
        state = MacroState(clock=lambda: 100.0)
        state.set("score", 10)

        result = evaluate_condition({
            "mode": "variable",
            "variable": "score",
            "compare": "gt",
            "action": "5",
        }, state)

        self.assertTrue(result)

    def test_text_variable_condition_ignores_case_by_default(self):
        state = MacroState(clock=lambda: 100.0)
        state.set_text("name", "Maison")

        result = evaluate_condition({
            "mode": "variable",
            "variable": "name",
            "compare": "contains",
            "action": "SON",
        }, state)

        self.assertTrue(result)

    def test_negated_detection_condition(self):
        result = evaluate_condition({
            "mode": "window",
            "negate": True,
            "action": "Bloc-notes",
        }, MacroState(clock=lambda: 100.0), detect=lambda _kind, _step: False)

        self.assertTrue(result)

    def test_describe_condition_in_french(self):
        description = describe_condition({
            "mode": "variable",
            "variable": "score",
            "compare": "gt",
            "action": "5",
        })

        self.assertEqual(description, "score > 5")


class TextVariableTests(unittest.TestCase):
    class FakeEnvironment:
        def clipboard_text(self):
            return "Depuis le presse-papiers"

        def foreground_title(self):
            return "Titre de fenêtre"

    def test_set_and_append_text(self):
        state = MacroState(clock=lambda: 100.0)

        apply_text_variable({"mode": "set", "variable": "name", "action": "Mai"}, state)
        apply_text_variable({"mode": "append", "variable": "name", "action": "son"}, state)

        self.assertEqual(state.get_text("name"), "Maison")

    def test_extract_number_replaces_text_with_number(self):
        state = MacroState(clock=lambda: 100.0)
        state.set_text("score", "Score : 1 250,5 points")

        message = apply_text_variable(
            {"mode": "extract_number", "variable": "score"},
            state,
        )

        self.assertIn("1250.5", message)
        self.assertEqual(state.get("score"), 1250.5)

    def test_clipboard_source_uses_environment(self):
        state = MacroState(clock=lambda: 100.0)

        apply_text_variable(
            {"mode": "clipboard", "variable": "source", "action": ""},
            state,
            env=self.FakeEnvironment(),
        )

        self.assertEqual(state.get_text("source"), "Depuis le presse-papiers")

    def test_window_title_source_uses_environment(self):
        state = MacroState(clock=lambda: 100.0)

        apply_text_variable(
            {"mode": "window_title", "variable": "source", "action": ""},
            state,
            env=self.FakeEnvironment(),
        )

        self.assertEqual(state.get_text("source"), "Titre de fenêtre")
