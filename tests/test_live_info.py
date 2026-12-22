import time
import unittest

from live_info import expand_live, has_live_tokens


class LiveInfoTests(unittest.TestCase):
    def test_detects_builtin_and_variable_tokens(self):
        self.assertTrue(has_live_tokens("Il est {heure}"))
        self.assertTrue(has_live_tokens("{var:g_score}"))
        self.assertFalse(has_live_tokens("Texte sans jeton"))

    def test_expands_date_and_variable_tokens(self):
        now = time.strptime("2026-12-21 03:35:52", "%Y-%m-%d %H:%M:%S")

        text = expand_live(
            "{date_iso} {heure_s} {jour} {mois} {var:g_score}",
            now=now,
            variables={"g_score": 42},
        )

        self.assertEqual(text, "2026-12-21 03:35:52 lundi décembre 42")

    def test_expands_simulated_sensors(self):
        text = expand_live(
            "CPU {cpu} RAM {ram} BAT {batterie}",
            sensors={
                "cpu": "25%",
                "ram": "60%",
                "batterie": "80%⚡",
            },
        )

        self.assertEqual(text, "CPU 25% RAM 60% BAT 80%⚡")

    def test_text_without_tokens_is_unchanged(self):
        self.assertEqual(expand_live("Bonjour"), "Bonjour")
