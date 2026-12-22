import unittest

from app_status import status_text


class StatusTextTests(unittest.TestCase):
    def test_root_status(self):
        text = status_text(3, 0, False, 3)
        self.assertEqual(text, "● Système prêt  |  3 bouton(s) configuré(s)")

    def test_folder_status_and_dirty_profile(self):
        text = status_text(2, 1, True, 8, profile_dirty=True)
        self.assertEqual(
            text,
            "● Système prêt  |  2 bouton(s), 1 dossier(s) ici"
            "  |  ⚠ profil non sauvegardé  (8 au total)",
        )
