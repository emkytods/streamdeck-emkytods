"""Pure functions used by the main interface."""


def blend_app_colors(color, other, ratio):
    """Blends two #RRGGBB colours, with the application's fallback values."""
    try:
        first = [int(color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
        second = [int(other.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    except (ValueError, IndexError):
        first, second = [37, 99, 235], [255, 255, 255]
    mixed = [round(a + (b - a) * ratio) for a, b in zip(first, second)]
    return "#%02X%02X%02X" % tuple(mixed)


def shrink_round_padding(button):
    """Reduces the inner margins reserved for text on round buttons."""
    try:
        button.grid_columnconfigure((0, 4), minsize=6)
        for label_name in ("_text_label", "_image_label"):
            label = getattr(button, label_name, None)
            if label is not None:
                label.grid_configure(padx=2)
    except Exception:
        # Some CustomTkinter versions do not expose the same internals.
        pass


def adjust_hover_color(hex_color):
    """Darkens a colour for the hover state; returns the historical fallback if it is invalid."""
    try:
        hex_color = hex_color.lstrip("#")
        red = max(0, int(hex_color[0:2], 16) - 25)
        green = max(0, int(hex_color[2:4], 16) - 25)
        blue = max(0, int(hex_color[4:6], 16) - 25)
        return f"#{red:02x}{green:02x}{blue:02x}"
    except Exception:
        return "#1D4ED8"
