import unittest

from app_ui_helpers import shrink_round_padding


class Label:
    def __init__(self):
        self.padx = None

    def grid_configure(self, padx):
        self.padx = padx


class Button:
    def __init__(self):
        self.columns = None
        self._text_label = Label()
        self._image_label = Label()

    def grid_columnconfigure(self, columns, minsize):
        self.columns = (columns, minsize)


class ShrinkRoundPaddingTests(unittest.TestCase):
    def test_configures_internal_columns_and_labels(self):
        button = Button()

        shrink_round_padding(button)

        self.assertEqual(button.columns, ((0, 4), 6))
        self.assertEqual(button._text_label.padx, 2)
        self.assertEqual(button._image_label.padx, 2)

    def test_unsupported_button_does_not_raise(self):
        class UnsupportedButton:
            def grid_columnconfigure(self, _columns, minsize):
                raise RuntimeError(minsize)

        shrink_round_padding(UnsupportedButton())
