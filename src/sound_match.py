"""Recognition of a specific sound (.wav file) in the sound played by the computer.
The fingerprint is a spectrogram in frequency bands (log scale). It is compared by correlation:
volume does not matter, only the "shape" of the sound does. No Tkinter dependency: the capture
(Windows, soundcard module) is isolated in loopback_recorder."""
import ctypes
import sys
import time
import wave
from contextlib import contextmanager

import numpy

RATE = 16000
FRAME = 512          # 32 ms
HOP = 256            # 16 ms
BANDS = 32
LOW_HZ, HIGH_HZ = 100, 7000
MIN_REFERENCE_SECONDS = 0.2
MAX_REFERENCE_SECONDS = 10
DEFAULT_SIMILARITY = 60
DYNAMIC_RANGE = 2     # 20 dB: weaker details (background noise) are ignored
SILENCE_RMS = 1e-3   # below this (about -60 dB), the passage is considered silent


def parse_similarity(value):
    """Minimum similarity (10-99 %, empty = 60) -> fraction."""
    raw = str(value if value is not None else "").strip().replace("%", "").replace(",", ".")
    if not raw:
        return DEFAULT_SIMILARITY / 100
    try:
        percent = float(raw)
    except ValueError:
        raise ValueError("La ressemblance minimale doit être un pourcentage (ex : 70)") from None
    if not 10 <= percent <= 99:
        raise ValueError("La ressemblance minimale doit être comprise entre 10 et 99 %")
    return percent / 100


def load_wav(path):
    """(mono float samples between -1 and 1, rate); 8, 16, 24 or 32-bit PCM."""
    if not str(path).lower().endswith(".wav"):
        raise ValueError("Seuls les fichiers .wav sont pris en charge")
    try:
        with wave.open(str(path), "rb") as handle:
            channels, width = handle.getnchannels(), handle.getsampwidth()
            rate, raw = handle.getframerate(), handle.readframes(handle.getnframes())
    except (wave.Error, EOFError) as error:
        raise ValueError(f"Fichier .wav illisible ({error}) : enregistre-le en PCM") from None
    if width == 1:
        samples = (numpy.frombuffer(raw, numpy.uint8).astype(numpy.float32) - 128) / 128
    elif width == 2:
        samples = numpy.frombuffer(raw, "<i2").astype(numpy.float32) / 32768
    elif width == 3:
        data = numpy.frombuffer(raw, numpy.uint8).reshape(-1, 3).astype(numpy.int32)
        values = data[:, 0] | (data[:, 1] << 8) | (data[:, 2] << 16)
        samples = numpy.where(values >= 1 << 23, values - (1 << 24), values).astype(numpy.float32) / (1 << 23)
    elif width == 4:
        samples = numpy.frombuffer(raw, "<i4").astype(numpy.float32) / 2 ** 31
    else:
        raise ValueError("Format .wav non pris en charge")
    return samples.reshape(-1, channels).mean(axis=1), rate


def resample(samples, rate, target=RATE):
    samples = numpy.asarray(samples, dtype=numpy.float32)
    if rate == target or not len(samples):
        return samples
    count = int(len(samples) * target / rate)
    return numpy.interp(
        numpy.arange(count) * (rate / target), numpy.arange(len(samples)), samples
    ).astype(numpy.float32)


def _band_bins():
    frequencies = numpy.fft.rfftfreq(FRAME, 1 / RATE)
    edges = numpy.geomspace(LOW_HZ, HIGH_HZ, BANDS + 1)
    return numpy.clip(numpy.searchsorted(frequencies, edges), 1, len(frequencies) - 1)


_BINS = _band_bins()
_WINDOW = numpy.hanning(FRAME).astype(numpy.float32)


def _frames(samples):
    if len(samples) < FRAME:
        return numpy.zeros((0, FRAME), numpy.float32)
    return numpy.lib.stride_tricks.sliding_window_view(samples, FRAME)[::HOP]


def features(samples):
    """(energy per frame, frames x bands fingerprint) of a signal at RATE Hz."""
    frames = _frames(samples)
    spectrum = numpy.abs(numpy.fft.rfft(frames * _WINDOW, axis=1)) ** 2
    cumulative = numpy.concatenate([numpy.zeros((len(spectrum), 1)), numpy.cumsum(spectrum, axis=1)], axis=1)
    bands = cumulative[:, _BINS[1:]] - cumulative[:, _BINS[:-1]]
    rms = numpy.sqrt((frames.astype(numpy.float64) ** 2).mean(axis=1)) if len(frames) else numpy.zeros(0)
    return rms, numpy.log10(bands + 1e-9)


def best_similarity(reference, live, live_rms=None):
    """Best correlation (0-1) of the reference fingerprint along the listened one."""
    count = len(reference)
    if len(live) < count or not count:
        return 0.0
    windows = numpy.lib.stride_tricks.sliding_window_view(live, (count, BANDS))[:, 0]
    windows = windows.reshape(len(windows), -1)
    windows = numpy.maximum(windows, windows.max(axis=1, keepdims=True) - DYNAMIC_RANGE)
    windows = windows - windows.mean(axis=1, keepdims=True)
    pattern = numpy.maximum(reference, reference.max() - DYNAMIC_RANGE).ravel()
    pattern = pattern - pattern.mean()
    norms = numpy.linalg.norm(windows, axis=1) * numpy.linalg.norm(pattern)
    scores = numpy.divide(windows @ pattern, norms, out=numpy.zeros(len(windows)), where=norms > 0)
    if live_rms is not None:  # a silent passage cannot "look like" the sound
        loudness = numpy.lib.stride_tricks.sliding_window_view(live_rms, count).mean(axis=1)
        scores[loudness < SILENCE_RMS] = 0.0
    return float(max(0.0, scores.max()))


def _trim_silence(samples):
    rms, _ = features(samples)
    loud = numpy.flatnonzero(rms >= max(SILENCE_RMS, rms.max() * 0.05)) if len(rms) else []
    if not len(loud):
        raise ValueError("Le fichier son est silencieux")
    return samples[loud[0] * HOP:loud[-1] * HOP + FRAME]


class SoundMatcher:
    """Receives the captured sound chunk by chunk and gives the similarity with the reference."""

    def __init__(self, samples, rate):
        samples = _trim_silence(resample(samples, rate))
        seconds = len(samples) / RATE
        if seconds < MIN_REFERENCE_SECONDS:
            raise ValueError("Le son à reconnaître est trop court (0,2 s minimum)")
        if seconds > MAX_REFERENCE_SECONDS:
            raise ValueError("Le son à reconnaître est trop long (10 s maximum) : garde un extrait")
        self.reference_samples = len(samples)
        self.reference = features(samples)[1]
        self._buffer = numpy.zeros(0, numpy.float32)
        self._rate = None

    @classmethod
    def from_file(cls, path):
        return cls(*load_wav(path))

    def feed(self, chunk, rate):
        if rate != self._rate:
            self._buffer, self._rate = numpy.zeros(0, numpy.float32), rate
        keep = int((self.reference_samples / RATE + 1.5) * rate)
        self._buffer = numpy.concatenate([self._buffer, numpy.asarray(chunk, numpy.float32)])[-keep:]
        rms, live = features(resample(self._buffer, rate))
        return best_similarity(self.reference, live, rms)


@contextmanager
def _com_thread():
    """Multithreaded COM for WASAPI capture in the macro's thread."""
    initialized = False
    if sys.platform == "win32":
        initialized = ctypes.windll.ole32.CoInitializeEx(None, 0) in (0, 1)  # S_OK, S_FALSE
    try:
        yield
    finally:
        if initialized:
            ctypes.windll.ole32.CoUninitialize()


@contextmanager
def loopback_recorder(rate=48000):
    """Capture of the sound sent to the default speakers: yield (record(sample_count), rate)."""
    try:
        import soundcard  # before _com_thread: its import initialises COM and rejects S_FALSE
    except ImportError:
        raise RuntimeError(
            "Module « soundcard » manquant : lance « pip install soundcard »"
        ) from None
    with _com_thread():
        speaker = soundcard.default_speaker()
        microphone = soundcard.get_microphone(speaker.id, include_loopback=True)
        with microphone.recorder(samplerate=rate) as recorder:
            def record(count):
                data = recorder.record(numframes=count)
                return data.mean(axis=1) if data.ndim == 2 else data

            yield record, rate


def wait_for_sound(path, similarity, timeout, stop_event=None, recorder=None, clock=time.monotonic,
                   chunk_seconds=0.25):
    """Waits until the file's sound is played; TimeoutError gives the best similarity measured."""
    matcher = SoundMatcher.from_file(path)
    best = 0.0
    with (recorder or loopback_recorder)() as (record, rate):
        deadline = clock() + timeout
        while True:
            if stop_event is not None and stop_event.is_set():
                raise InterruptedError("Macro arrêtée par l'utilisateur")
            score = matcher.feed(record(int(rate * chunk_seconds)), rate)
            best = max(best, score)
            if score >= similarity:
                return f"Son reconnu ({score * 100:.0f} % de ressemblance)"
            if clock() >= deadline:
                raise TimeoutError(
                    f"Son non reconnu après {timeout:g} s (meilleure ressemblance "
                    f"{best * 100:.0f} %, minimum {similarity * 100:.0f} %)"
                )
