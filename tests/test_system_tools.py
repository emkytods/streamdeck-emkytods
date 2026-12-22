import os
import tempfile
import unittest
from unittest import mock

from system_actions import (
    clean_folder,
    defender_result_message,
    format_elapsed,
    format_size,
    format_system_info,
    parse_video_duration,
    record_frames,
    temp_folders,
)


class FakeImage:
    size = (101, 50)


class FakeWriter:
    def __init__(self, fps, size):
        self.fps, self.size, self.frames, self.released = fps, size, 0, False

    def write(self, _image):
        self.frames += 1

    def release(self):
        self.released = True


class FakeClock:
    """Simulated clock: each capture takes `grab_time` seconds, pauses move time forward."""

    def __init__(self, grab_time=0.0, stop_at=None):
        self.now, self.grab_time, self.stop_at = 0.0, grab_time, stop_at

    def __call__(self):
        return self.now

    def grab(self):
        self.now += self.grab_time
        return FakeImage()

    def wait(self, seconds):
        self.now += seconds
        return self.stop_at is not None and self.now >= self.stop_at


class RecordFramesTests(unittest.TestCase):
    def record(self, clock, duration=None):
        writers = []

        def factory(fps, size):
            writers.append(FakeWriter(fps, size))
            return writers[0]

        frames = record_frames(clock.grab, factory, 10, duration, stop_event=clock, clock=clock)
        return frames, writers[0]

    def test_fixed_duration_gives_exact_frame_count(self):
        frames, writer = self.record(FakeClock(), duration=2)
        self.assertEqual((frames, writer.frames), (20, 20))
        self.assertTrue(writer.released)
        self.assertEqual(writer.size, (100, 50))  # even dimensions for MP4

    def test_slow_capture_repeats_frames_to_keep_duration(self):
        frames, _writer = self.record(FakeClock(grab_time=0.25), duration=3)
        self.assertEqual(frames, 30)

    def test_stop_event_ends_recording(self):
        frames, writer = self.record(FakeClock(stop_at=1.0))
        self.assertTrue(writer.released)
        self.assertEqual(frames, 10)


class FormattingTests(unittest.TestCase):
    def test_video_duration(self):
        self.assertIsNone(parse_video_duration(""))
        self.assertIsNone(parse_video_duration("0"))
        self.assertEqual(parse_video_duration("2 min"), 120)
        with self.assertRaises(ValueError):
            parse_video_duration("5 h")

    def test_sizes_and_durations(self):
        self.assertEqual(format_size(512), "512 o")
        self.assertEqual(format_size(3.5 * 1024 ** 2), "3,5 Mo")
        self.assertEqual(format_size(5 * 1024 ** 4), "5120,0 Go")
        self.assertEqual(format_elapsed(45), "45 s")
        self.assertEqual(format_elapsed(185), "3 min 05 s")
        self.assertEqual(format_elapsed(2 * 86400 + 4 * 3600 + 12 * 60), "2 j 4 h 12 min")

    def test_system_info_text(self):
        self.assertEqual(
            format_system_info([("Ordinateur", "PC"), ("Mémoire", "8 Go")]),
            "Ordinateur : PC\nMémoire : 8 Go"
        )

    def test_defender_messages(self):
        self.assertIn("aucune menace", defender_result_message("quick", 0))
        self.assertIn("menace(s) détectée(s)", defender_result_message("full", 2))
        self.assertNotIn("menace", defender_result_message("update", 0))
        self.assertIn("code 5", defender_result_message("update", 5))


class CleanTempTests(unittest.TestCase):
    def test_folder_is_emptied_but_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, "sub", "deep"))
            for name in ("a.tmp", os.path.join("sub", "b.log"), os.path.join("sub", "deep", "c")):
                with open(os.path.join(folder, name), "wb") as handle:
                    handle.write(b"x" * 10)
            self.assertEqual(clean_folder(folder), (3, 30, 0))
            self.assertTrue(os.path.isdir(folder))
            self.assertEqual(os.listdir(folder), [])

    def test_link_is_removed_without_touching_its_target(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as outside:
            kept = os.path.join(outside, "important.txt")
            with open(kept, "w") as handle:
                handle.write("garde-moi")
            os.symlink(outside, os.path.join(folder, "lien"))
            clean_folder(folder)
            self.assertTrue(os.path.isfile(kept))
            self.assertEqual(os.listdir(folder), [])

    def test_locked_files_are_skipped(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, "sub"))
            for name in ("ok", os.path.join("sub", "locked")):
                open(os.path.join(folder, name), "w").close()
            real_remove = os.remove

            def remove(path):
                if path.endswith("locked"):
                    raise PermissionError(path)
                real_remove(path)

            with mock.patch("system_actions.os.remove", side_effect=remove):
                self.assertEqual(clean_folder(folder), (1, 0, 1))
            self.assertEqual(os.listdir(folder), ["sub"])

    def test_unusual_temp_variable_is_refused(self):
        with mock.patch("system_actions.tempfile.gettempdir", return_value=os.path.expanduser("~")):
            self.assertEqual(temp_folders("user"), [])
        with mock.patch("system_actions.tempfile.gettempdir", return_value="/home/u/AppData/Roaming/Templates"):
            self.assertEqual(temp_folders("user"), [])
        with mock.patch("system_actions.tempfile.gettempdir", return_value="/home/u/AppData/Local/Temp"):
            self.assertEqual(temp_folders("user"), [os.path.normpath("/home/u/AppData/Local/Temp")])


if __name__ == "__main__":
    unittest.main()
