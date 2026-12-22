"""Automatic layout of button text (no Tk dependency).
Principle: find the largest font whose text fits in the button WITHOUT ever splitting a word
("Bluetoot / h"). Splitting character by character is only a last resort at the minimum size."""

MIN_SIZE = 8
MAX_AUTO_SIZE = 36
MAX_MANUAL_SIZE = 48


def _split_long_word(word, measure, max_width):
    lines = []
    current = ""
    for character in word:
        if current and measure(current + character) > max_width:
            lines.append(current)
            current = ""
        current += character
    if current:
        lines.append(current)
    return lines


def wrap_words(words, measure, max_width, allow_split=True, joiner=" "):
    """Returns the list of lines, or None if a word overflows and allow_split is False."""
    lines = []
    for word in words:
        if lines and measure(lines[-1] + joiner + word) <= max_width:
            lines[-1] += joiner + word
            continue
        if measure(word) <= max_width:
            lines.append(word)
            continue
        if not allow_split:
            return None
        lines.extend(_split_long_word(word, measure, max_width))
    return lines


def hotkey_words(hotkey):
    """ "ctrl+alt+s" -> ['[ctrl+', 'alt+', 's]'] (a break is possible after a +). """
    hotkey = (hotkey or "").strip()
    if not hotkey:
        return []
    parts = hotkey.split("+")
    words = [part + "+" for part in parts[:-1]] + [parts[-1]]
    words[0] = "[" + words[0]
    words[-1] = words[-1] + "]"
    return words


def _join(name_lines, hotkey_lines):
    return "\n".join(list(name_lines) + list(hotkey_lines))


def fit_text(name, hotkey, width, height, requested_size, auto,
             font_for_size, image_height=0, show_hotkey=True):
    """Computes (font_size, formatted_text).
    font_for_size(size) -> (measure_in_px_function, line_height_in_px)
    width / height: button size in the same unit as the measure."""
    name_words = (name or "").split()
    key_words = hotkey_words(hotkey) if show_hotkey else []
    available_width = max(24, width - 30)
    available_height = max(18, height - 14 - image_height)

    if not auto:
        try:
            size = int(requested_size)
        except (TypeError, ValueError):
            size = 14
        size = max(MIN_SIZE, min(MAX_MANUAL_SIZE, size))
        measure, _line_height = font_for_size(size)
        name_lines = wrap_words(name_words, measure, available_width, True)
        key_lines = wrap_words(key_words, measure, available_width, True, "")
        return size, _join(name_lines, key_lines)

    upper = max(MIN_SIZE, min(MAX_AUTO_SIZE, int(available_height * 0.55)))

    def attempt(size, with_hotkey):
        measure, line_height = font_for_size(size)
        name_lines = wrap_words(name_words, measure, available_width, False)
        if name_lines is None:
            return None
        key_lines = (
            wrap_words(key_words, measure, available_width, True, "")
            if with_hotkey else []
        )
        if (len(name_lines) + len(key_lines)) * line_height > available_height:
            return None
        return size, name_lines, key_lines

    best_plain = None
    for size in range(upper, MIN_SIZE - 1, -1):
        best_plain = attempt(size, False)
        if best_plain:
            break

    if best_plain is None:
        # Last resort: minimum size, splitting allowed
        measure, _line_height = font_for_size(MIN_SIZE)
        name_lines = wrap_words(name_words, measure, available_width, True)
        return MIN_SIZE, _join(name_lines, [])

    if key_words:
        for size in range(best_plain[0], MIN_SIZE - 1, -1):
            with_key = attempt(size, True)
            if with_key:
                # The hotkey is shown only if it does not force the name to shrink too much
                if size >= 11 and size >= min(best_plain[0], 22) * 0.8:
                    return size, _join(with_key[1], with_key[2])
                break

    return best_plain[0], _join(best_plain[1], [])