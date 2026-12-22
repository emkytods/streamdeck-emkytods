import unittest

from app_ui_helpers import adjust_hover_color, blend_app_colors


class BlendAppColorsTests(unittest.TestCase):
    def test_blends_hex_colors(self):
        self.assertEqual(blend_app_colors("#000000", "#FFFFFF", 0.5), "#808080")

    def test_invalid_color_uses_application_fallback(self):
        self.assertEqual(blend_app_colors("invalid", "#FFFFFF", 0.5), "#92B1F5")


class AdjustHoverColorTests(unittest.TestCase):
    def test_darkens_valid_color(self):
        self.assertEqual(adjust_hover_color("#808080"), "#676767")

    def test_clamps_channels_to_zero(self):
        self.assertEqual(adjust_hover_color("#101010"), "#000000")

    def test_invalid_color_uses_fallback(self):
        self.assertEqual(adjust_hover_color("invalid"), "#1D4ED8")
