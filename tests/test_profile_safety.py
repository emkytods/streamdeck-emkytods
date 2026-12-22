import unittest

from profile_safety import count_risky_steps


class CountRiskyStepsTests(unittest.TestCase):
    def test_counts_risky_steps_and_ignores_folders(self):
        profile = {
            "buttons": {
                "1": {
                    "name": "Dossier",
                    "folder": True,
                    "buttons": {
                        "1": {"action_type": "power"},
                    },
                },
                "2": {
                    "steps": [
                        {"action_type": "script"},
                        {"action_type": "mouse_click"},
                        {"action_type": "kill_process"},
                    ],
                },
            },
        }

        self.assertEqual(count_risky_steps(profile), 2)

    def test_invalid_profile_returns_zero(self):
        self.assertEqual(count_risky_steps(None), 0)
