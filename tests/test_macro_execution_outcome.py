import unittest

from macro_flow import macro_execution_outcome


class MacroExecutionOutcomeTests(unittest.TestCase):
    def test_deactivated_toggle(self):
        message, color, level = macro_execution_outcome("arrêt", True, True)
        self.assertEqual(message, "désactivé")
        self.assertEqual(color, "#4ADE80")
        self.assertEqual(level, "info")

    def test_user_stopped(self):
        message, color, level = macro_execution_outcome("arrêt", True, False)
        self.assertEqual(message, "Macro arrêtée par l'utilisateur")
        self.assertEqual(color, "#FBBF24")
        self.assertEqual(level, "warning")

    def test_error(self):
        message, color, level = macro_execution_outcome("Erreur", False, False)
        self.assertEqual(message, "Erreur")
        self.assertEqual(color, "#F87171")
        self.assertEqual(level, "error")
