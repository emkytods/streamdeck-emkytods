"""Pure calculations for the size of the grid buttons."""

MIN_BUTTON_WIDTH = 70
MIN_BUTTON_HEIGHT = 56


def usable_grid_viewport(viewport_width, viewport_height, rows, columns,
                         fallback_button_width, fallback_button_height):
    """Replaces a viewport that is too small with an estimated grid size."""
    if viewport_width <= 100 or viewport_height <= 100:
        return (
            (fallback_button_width + 24) * columns + 30,
            (fallback_button_height + 24) * rows + 20,
        )
    return viewport_width, viewport_height


def grid_button_size(viewport_width, viewport_height, rows, columns, zoom,
                     compact, cell_gap, fallback_button_width, fallback_button_height):
    """Computes the button (width, height) for the current mode."""
    viewport_width, viewport_height = usable_grid_viewport(
        viewport_width,
        viewport_height,
        rows,
        columns,
        fallback_button_width,
        fallback_button_height,
    )
    if zoom is not None:
        return (
            int(fallback_button_width * zoom),
            int(fallback_button_height * zoom),
        )

    padding = 2 * cell_gap
    width = int(max(
        MIN_BUTTON_WIDTH,
        (viewport_width - (22 if compact else 6)) / columns - padding,
    ))
    height = int(max(
        MIN_BUTTON_HEIGHT,
        (viewport_height - 6) / rows - padding,
    ))
    return width, height


def grid_cell(index, columns):
    """Returns (row, column) for a grid slot."""
    return index // columns, index % columns


def normalized_ui_zoom(value, zoom_steps):
    """Turns the saved value into a bounded zoom, or None for "auto"."""
    if value == "auto":
        return None
    try:
        return max(zoom_steps[0], min(zoom_steps[-1], float(value)))
    except (TypeError, ValueError):
        return None


def next_zoom_step(current, direction, zoom_steps):
    """Returns the next step up or down, staying within bounds."""
    if direction > 0:
        larger = [step for step in zoom_steps if step > current + 0.02]
        return larger[0] if larger else zoom_steps[-1]
    smaller = [step for step in zoom_steps if step < current - 0.02]
    return smaller[-1] if smaller else zoom_steps[0]


def wants_compact(mode, window_width, window_height, screen_width, screen_height,
                  scaling=1.0, compact_width=1000, compact_height=650):
    """Decides on small screen mode from the setting and the visible dimensions."""
    if mode == "on":
        return True
    if mode == "off":
        return False

    width = window_width / scaling
    height = window_height / scaling
    if width <= 200:
        width = screen_width / scaling
        height = screen_height / scaling
    return width < compact_width or height < compact_height


def main_window_fit(screen_width, screen_height):
    """Values to apply to a main window that must stay on screen."""
    geometry = None
    minimum = None
    if screen_width < 1180 or screen_height < 780:
        geometry = f"{int(screen_width)}x{int(screen_height - 30)}+0+0"
    if screen_width < 800 or screen_height < 540:
        minimum = (
            int(min(480, screen_width)),
            int(min(320, screen_height)),
        )
    return geometry, minimum


def editor_preview_size(button_width, button_height, compact):
    """Size of the preview in the editor."""
    width = max(100, min(260, button_width))
    height = max(80, min(200, button_height))
    if compact:
        width = min(width, 110)
        height = min(height, 80)
    return width, height


def editor_control_visibility(editor_kind):
    """UI sections visible depending on the item type."""
    return {
        "show_sequence": editor_kind == "button",
        "show_slider": editor_kind == "slider",
        "show_knob": editor_kind == "knob",
        "show_folder": editor_kind == "folder",
    }


def sidebar_width(value, window_width, ui_scaling, minimum, maximum):
    """Computes a valid sidebar width within the available limits."""
    if ui_scaling <= 0:
        ui_scaling = 1
    available_maximum = min(maximum, max(minimum, int(window_width / ui_scaling * 0.45)))
    return int(max(minimum, min(available_maximum, value)))
