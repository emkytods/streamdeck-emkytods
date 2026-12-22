import unittest

from app_layout import (
    grid_button_size,
    grid_cell,
    editor_preview_size,
    editor_control_visibility,
    main_window_fit,
    next_zoom_step,
    normalized_ui_zoom,
    sidebar_width,
    usable_grid_viewport,
    wants_compact,
)


class GridLayoutTests(unittest.TestCase):
    def test_grid_cell_converts_index_to_row_and_column(self):
        self.assertEqual(grid_cell(0, 5), (0, 0))
        self.assertEqual(grid_cell(7, 5), (1, 2))

    def test_auto_size_uses_available_viewport(self):
        width, height = grid_button_size(
            800, 600, rows=3, columns=5, zoom=None,
            compact=False, cell_gap=8,
            fallback_button_width=120, fallback_button_height=120,
        )

        self.assertEqual(width, 142)
        self.assertEqual(height, 182)

    def test_fixed_zoom_uses_base_button_size(self):
        size = grid_button_size(
            800, 600, rows=3, columns=5, zoom=1.5,
            compact=False, cell_gap=8,
            fallback_button_width=120, fallback_button_height=100,
        )

        self.assertEqual(size, (180, 150))

    def test_small_viewport_uses_fallback_grid_size(self):
        size = usable_grid_viewport(50, 50, 3, 5, 120, 100)

        self.assertEqual(size, (750, 392))

    def test_minimum_button_sizes_are_applied(self):
        size = grid_button_size(
            200, 200, rows=10, columns=10, zoom=None,
            compact=False, cell_gap=10,
            fallback_button_width=120, fallback_button_height=100,
        )

        # The computed values are below the minimums.
        self.assertEqual(size, (70, 56))


class InterfaceLayoutTests(unittest.TestCase):
    def test_normalized_ui_zoom(self):
        steps = (0.75, 1.0, 1.25)
        self.assertIsNone(normalized_ui_zoom("auto", steps))
        self.assertEqual(normalized_ui_zoom("9", steps), 1.25)
        self.assertIsNone(normalized_ui_zoom("invalid", steps))

    def test_sidebar_width_is_bounded(self):
        self.assertEqual(sidebar_width(100, 1000, 1, 180, 300), 180)
        self.assertEqual(sidebar_width(500, 1000, 1, 180, 300), 300)
        self.assertEqual(sidebar_width(220, 1000, 1, 180, 300), 220)

    def test_next_zoom_step(self):
        steps = (0.5, 1.0, 1.5)
        self.assertEqual(next_zoom_step(0.8, 1, steps), 1.0)
        self.assertEqual(next_zoom_step(0.8, -1, steps), 0.5)
        self.assertEqual(next_zoom_step(1.5, 1, steps), 1.5)
        self.assertEqual(next_zoom_step(0.5, -1, steps), 0.5)

    def test_compact_mode_can_be_forced(self):
        self.assertTrue(wants_compact("on", 1200, 800, 1920, 1080))
        self.assertFalse(wants_compact("off", 800, 480, 1920, 1080))

    def test_automatic_compact_uses_window_size(self):
        self.assertFalse(wants_compact("auto", 1200, 800, 1920, 1080))
        self.assertTrue(wants_compact("auto", 800, 600, 1920, 1080))

    def test_automatic_compact_uses_screen_before_window_is_ready(self):
        self.assertTrue(wants_compact("auto", 100, 100, 800, 480))

    def test_main_window_fit_for_large_screen(self):
        self.assertEqual(main_window_fit(1920, 1080), (None, None))

    def test_main_window_fit_for_small_screen(self):
        geometry, minimum = main_window_fit(800, 480)
        self.assertEqual(geometry, "800x450+0+0")
        self.assertEqual(minimum, (480, 320))

    def test_editor_preview_size(self):
        self.assertEqual(editor_preview_size(300, 300, False), (260, 200))
        self.assertEqual(editor_preview_size(300, 300, True), (110, 80))

    def test_editor_control_visibility(self):
        self.assertTrue(editor_control_visibility("button")["show_sequence"])
        self.assertTrue(editor_control_visibility("slider")["show_slider"])
        self.assertTrue(editor_control_visibility("knob")["show_knob"])
        self.assertTrue(editor_control_visibility("folder")["show_folder"])
