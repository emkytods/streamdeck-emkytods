import unittest

from knob import manual_text_size


class ManualTextSizeTests(unittest.TestCase):
    def test_auto_size_returns_none(self):
        self.assertIsNone(manual_text_size({"text_size": 30}))
        self.assertIsNone(manual_text_size({"text_size": 30, "text_auto": True}))

    def test_manual_size_is_used(self):
        self.assertEqual(manual_text_size({"text_size": 30, "text_auto": False}), 30)

    def test_manual_size_is_clamped(self):
        self.assertEqual(manual_text_size({"text_size": 2, "text_auto": False}), 8)
        self.assertEqual(manual_text_size({"text_size": 99, "text_auto": False}), 48)

    def test_invalid_size_falls_back_to_default(self):
        self.assertEqual(manual_text_size({"text_size": "abc", "text_auto": False}), 14)


if __name__ == "__main__":
    unittest.main()
