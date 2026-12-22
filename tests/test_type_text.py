import threading
import unittest

from system_actions import parse_key_delay, parse_random_range, type_text_slowly


class ParseKeyDelayTests(unittest.TestCase):
    def test_empty_means_paste_at_once(self):
        self.assertIsNone(parse_key_delay(""))
        self.assertIsNone(parse_key_delay("   "))

    def test_number_without_unit_is_milliseconds(self):
        self.assertEqual(parse_key_delay("50"), (0.05, 0.05))

    def test_random_range_with_units(self):
        self.assertEqual(parse_key_delay("30 ms - 0.2 s"), (0.03, 0.2))

    def test_upper_bound_may_start_with_decimal_separator(self):
        self.assertEqual(parse_key_delay("50 - .2 s"), (0.05, 0.2))
        self.assertEqual(parse_key_delay("50 - ,2 s"), (0.05, 0.2))

    def test_too_long_or_reversed_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_key_delay("10 s")
        with self.assertRaises(ValueError):
            parse_key_delay("200 - 100")

    def test_wait_range_keeps_seconds_by_default(self):
        self.assertEqual(parse_random_range("2-5"), (2.0, 5.0))


class TypeTextSlowlyTests(unittest.TestCase):
    def test_each_character_is_sent_with_delay_between(self):
        sent, waits = [], []

        class Event:
            def wait(self, seconds):
                waits.append(seconds)
                return False

        type_text_slowly("ab\r\nc", (0.01, 0.05), Event(), send_char=sent.append, chooser=lambda low, high: high)
        self.assertEqual(sent, ["a", "b", "\n", "c"])
        self.assertEqual(waits, [0.05, 0.05, 0.05])

    def test_stop_interrupts_typing(self):
        stop = threading.Event()
        stop.set()
        sent = []
        with self.assertRaises(InterruptedError):
            type_text_slowly("abc", (0.0, 0.0), stop, send_char=sent.append)
        self.assertEqual(sent, ["a"])


if __name__ == "__main__":
    unittest.main()
