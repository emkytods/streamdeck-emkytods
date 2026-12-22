import os
import tempfile
import unittest

import logs


class LogsTests(unittest.TestCase):
    def test_text_export_uses_full_date_and_level(self):
        text = logs.to_text([
            {
                "datetime": "2026-12-21 04:00:00",
                "timestamp": "04:00:00",
                "level": "warning",
                "message": "Attention",
            },
        ])

        self.assertEqual(
            text,
            "[2026-12-21 04:00:00] (avertissement) Attention\n",
        )

    def test_csv_export_has_expected_columns(self):
        csv_text = logs.to_csv([
            {"timestamp": "04:00:00", "level": "error", "message": "Erreur"},
        ])

        self.assertIn("date_heure;niveau;message", csv_text)
        self.assertIn("04:00:00;erreur;Erreur", csv_text)

    def test_export_creates_file_and_returns_count(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "journal.txt")
            count = logs.export(
                [{"timestamp": "04:00:00", "message": "Ok"}],
                path,
            )

            self.assertEqual(count, 1)
            with open(path, encoding="utf-8-sig") as file:
                self.assertIn("Ok", file.read())
