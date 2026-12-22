import os
import tempfile
import threading
import unittest
import wave
from contextlib import contextmanager

import numpy

from sound_match import SoundMatcher, load_wav, parse_similarity, wait_for_sound

RATE = 48000
TIME = numpy.arange(int(1.2 * RATE)) / RATE
CHIME = (
    numpy.sin(2 * numpy.pi * 880 * TIME) * numpy.exp(-3 * TIME)
    + 0.6 * numpy.sin(2 * numpy.pi * 1320 * TIME) * numpy.exp(-2 * TIME) * (TIME > 0.4)
)
NOISE = numpy.random.default_rng(1).standard_normal(len(TIME))


def best_score(reference, played, chunk=RATE // 4):
    matcher = SoundMatcher(reference, RATE)
    stream = numpy.concatenate([numpy.zeros(int(0.7 * RATE)), played, numpy.zeros(int(0.8 * RATE))])
    return max(matcher.feed(stream[i:i + chunk], RATE) for i in range(0, len(stream), chunk))


def write_wav(path, samples, rate=RATE, channels=1):
    data = (numpy.repeat(samples, channels) * 32767).astype("<i2")
    with wave.open(path, "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(data.tobytes())


class SimilarityTests(unittest.TestCase):
    def test_same_sound_is_recognized_whatever_the_volume_or_background_noise(self):
        self.assertGreater(best_score(CHIME, CHIME * 0.1), 0.95)
        self.assertGreater(best_score(CHIME, CHIME + NOISE * 0.07), 0.9)
        self.assertGreater(best_score(CHIME, CHIME + NOISE * 0.22), 0.8)

    def test_other_sounds_and_silence_are_rejected(self):
        chirp = numpy.sin(2 * numpy.pi * (300 + 600 * TIME) * TIME) * 0.5
        shifted = numpy.sin(2 * numpy.pi * 1000 * TIME) * numpy.exp(-3 * TIME)
        for played in (chirp, shifted, NOISE * 0.2, numpy.zeros(len(TIME))):
            self.assertLess(best_score(CHIME, played), 0.4)

    def test_reference_limits(self):
        with self.assertRaises(ValueError):
            SoundMatcher(numpy.zeros(RATE), RATE)
        with self.assertRaises(ValueError):
            SoundMatcher(CHIME[: RATE // 20], RATE)

    def test_similarity_setting(self):
        self.assertEqual(parse_similarity(""), 0.6)
        self.assertEqual(parse_similarity("75 %"), 0.75)
        for wrong in ("5", "100", "abc"):
            with self.assertRaises(ValueError):
                parse_similarity(wrong)


class WavTests(unittest.TestCase):
    def test_stereo_file_is_mixed_to_mono(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "son.wav")
            write_wav(path, CHIME * 0.5, rate=44100, channels=2)
            samples, rate = load_wav(path)
            self.assertEqual(rate, 44100)
            self.assertEqual(len(samples), len(CHIME))
            self.assertAlmostEqual(float(samples.max()), 0.5 * CHIME.max(), places=3)

    def test_other_formats_are_refused(self):
        with self.assertRaises(ValueError):
            load_wav("son.mp3")


class WaitForSoundTests(unittest.TestCase):
    def fake_recorder(self, stream):
        position = [0]

        @contextmanager
        def recorder():
            def record(count):
                chunk = stream[position[0]:position[0] + count]
                position[0] += count
                return numpy.pad(chunk, (0, count - len(chunk)))

            yield record, RATE

        return recorder

    def test_waits_until_the_sound_is_played(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "son.wav")
            write_wav(path, CHIME * 0.5)
            stream = numpy.concatenate([NOISE[:RATE] * 0.02, CHIME * 0.3, numpy.zeros(RATE)])
            message = wait_for_sound(path, 0.6, 30, recorder=self.fake_recorder(stream))
            self.assertIn("Son reconnu", message)

    def test_timeout_reports_best_similarity(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "son.wav")
            write_wav(path, CHIME * 0.5)
            ticks = iter(range(100))
            with self.assertRaisesRegex(TimeoutError, "meilleure ressemblance"):
                wait_for_sound(path, 0.6, 3, recorder=self.fake_recorder(NOISE * 0.1),
                               clock=lambda: next(ticks))

    def test_stop_event_interrupts(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "son.wav")
            write_wav(path, CHIME * 0.5)
            stop = threading.Event()
            stop.set()
            with self.assertRaises(InterruptedError):
                wait_for_sound(path, 0.6, 30, stop, recorder=self.fake_recorder(NOISE))


if __name__ == "__main__":
    unittest.main()
