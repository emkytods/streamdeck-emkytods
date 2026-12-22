import unittest

from triggers import (
    can_start_pending,
    collect_trigger_entries,
    prune_pending,
    signal_targets,
)


class TriggerCollectionTests(unittest.TestCase):
    def test_collects_numeric_button_triggers_only(self):
        buttons = {
            "1": {
                "name": "Un",
                "triggers": [{"type": "daily", "time": "08:00", "days": ""}],
            },
            "not-a-slot": {
                "name": "Texte",
                "triggers": [{"type": "daily", "time": "08:00", "days": ""}],
            },
            "2": {"folder": True, "children": {}},
        }

        entries = collect_trigger_entries(buttons)

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0][1], "1")

    def test_signal_targets_only_include_valid_signals(self):
        entries = [
            ((), "1", {"name": "Son"}, 0, {"type": "sound"}),
            ((), "2", {"name": "Texte"}, 0, {"type": "text", "text": ""}),
        ]

        targets = signal_targets(entries)

        self.assertEqual([target[0][1] for target in targets], ["1"])

    def test_prune_pending_removes_expired_items(self):
        pending = [
            (90.0, "ancien"),
            (100.0, "limite"),
            (111.0, "récent"),
        ]

        kept = prune_pending(pending, 120.0)

        self.assertEqual(kept, [pending[1], pending[2]])

    def test_can_start_pending(self):
        pending = [(1.0, "déclencheur")]
        self.assertTrue(can_start_pending(pending, False))
        self.assertFalse(can_start_pending(pending, True))
        self.assertFalse(can_start_pending([], False))
