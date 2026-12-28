"""Health indicators: time-domain statistics and the envelope spectrum."""
from __future__ import annotations

import numpy as np
from scipy import signal, stats


def time_features(x: np.ndarray) -> dict[str, float]:
    """RMS, kurtosis and crest factor of one vibration record.

    RMS          overall vibration energy. Rises as damage grows.
    Kurtosis     "spikiness" (3.0 for Gaussian noise). Sensitive to isolated
                 impacts, but drops again once damage spreads around the race.
    Crest factor peak / RMS. Same idea as kurtosis, driven by a single sample.
    """
    x = x - x.mean()
    rms = float(np.sqrt(np.mean(x**2)))
    peak = float(np.max(np.abs(x)))
    return {
        "rms": rms,
        "kurtosis": float(stats.kurtosis(x, fisher=False)),
        "crest_factor": peak / rms if rms > 0 else float("nan"),
    }


def amplitude_spectrum(x: np.ndarray, fs: float) -> tuple[np.ndarray, np.ndarray]:
    """Single-sided amplitude spectrum with a Hann window (amplitude-corrected)."""
    x = x - x.mean()
    w = np.hanning(len(x))
    spec = np.abs(np.fft.rfft(x * w)) * 2 / w.sum()
    return np.fft.rfftfreq(len(x), 1 / fs), spec


def envelope_spectrum(
    x: np.ndarray, fs: float, band: tuple[float, float]
) -> tuple[np.ndarray, np.ndarray]:
    """Envelope (demodulated) spectrum.

    Each time a roller hits a spall it rings a structural resonance at a few kHz.
    The defect frequency is therefore not a strong line in the raw spectrum: it
    is the repetition rate of high-frequency bursts. Three steps recover it:
      1. band-pass around the excited resonance,
      2. take the envelope (magnitude of the analytic signal, Hilbert transform),
      3. FFT of the envelope -> lines at the impact repetition rate.
    """
    sos = signal.butter(4, band, btype="band", fs=fs, output="sos")
    filtered = signal.sosfiltfilt(sos, x - x.mean())
    envelope = np.abs(signal.hilbert(filtered))
    return amplitude_spectrum(envelope, fs)


def line_amplitude(
    freqs: np.ndarray, spec: np.ndarray, target_hz: float, tol: float = 0.02
) -> tuple[float, float]:
    """Largest spectral line within +/- tol (fraction) of target_hz.

    The tolerance covers roller slip and the uncertainty in shaft speed.
    Returns (amplitude, frequency of the peak).
    """
    m = (freqs >= target_hz * (1 - tol)) & (freqs <= target_hz * (1 + tol))
    i = int(np.argmax(spec[m]))
    return float(spec[m][i]), float(freqs[m][i])


def refine_peak(freqs: np.ndarray, spec: np.ndarray, lo: float, hi: float) -> float:
    """Sub-bin frequency of the largest peak in [lo, hi] (parabolic interpolation)."""
    m = np.flatnonzero((freqs >= lo) & (freqs <= hi))
    k = m[int(np.argmax(spec[m]))]
    a, b, c = spec[k - 1], spec[k], spec[k + 1]
    delta = 0.5 * (a - c) / (a - 2 * b + c)
    return float(freqs[k] + delta * (freqs[1] - freqs[0]))
