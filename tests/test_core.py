import numpy as np
import pytest

from bearing_pdm.alarm import threshold_alarm
from bearing_pdm.features import envelope_spectrum, line_amplitude, time_features
from bearing_pdm.geometry import REXNORD_ZA2115


def test_za2115_defect_frequencies_at_2000_rpm():
    f = REXNORD_ZA2115.defect_frequencies(2000 / 60)
    # Values quoted for this rig in the literature: BPFO 236 Hz, BPFI 297 Hz, BSF 140 Hz.
    assert f["BPFO"] == pytest.approx(236.4, abs=0.1)
    assert f["BPFI"] == pytest.approx(296.9, abs=0.1)
    assert f["BSF"] == pytest.approx(139.9, abs=0.1)
    assert f["FTF"] == pytest.approx(14.8, abs=0.1)


def test_bpfo_plus_bpfi_equals_roller_count():
    g = REXNORD_ZA2115
    assert g.bpfo_order + g.bpfi_order == pytest.approx(g.n_rollers)


def test_time_features_of_a_sine():
    t = np.arange(20480) / 20480
    f = time_features(2.0 * np.sin(2 * np.pi * 50 * t))
    assert f["rms"] == pytest.approx(2 / np.sqrt(2), rel=1e-3)
    assert f["crest_factor"] == pytest.approx(np.sqrt(2), rel=1e-3)
    assert f["kurtosis"] == pytest.approx(1.5, rel=1e-2)


def test_envelope_spectrum_recovers_impact_rate():
    """Synthetic outer-race fault: 4 kHz ringing bursts repeating at 236 Hz in noise."""
    fs, n, rate = 20480, 20480, 236.0
    rng = np.random.default_rng(0)
    t = np.arange(n) / fs
    x = rng.normal(0, 0.05, n)
    burst_t = np.arange(0, 0.004, 1 / fs)
    burst = np.exp(-burst_t * 1500) * np.sin(2 * np.pi * 4000 * burst_t)
    for t0 in np.arange(0, 1, 1 / rate):
        i = int(round(t0 * fs))
        seg = burst[: n - i]
        x[i : i + len(seg)] += 0.3 * seg
    freqs, spec = envelope_spectrum(x, fs, (2500, 5500))
    _, f_peak = line_amplitude(freqs, spec, 236.4)
    assert f_peak == pytest.approx(rate, abs=1.0)
    # and it is the dominant line below 1 kHz
    m = (freqs > 5) & (freqs < 1000)
    assert freqs[m][np.argmax(spec[m])] == pytest.approx(rate, abs=1.0)


def test_alarm_needs_persistence():
    v = np.r_[np.ones(50), 10, 1, 1, 10, 10, 10, 1]
    v = v + np.random.default_rng(1).normal(0, 0.01, len(v))
    r = threshold_alarm(v, n_baseline=50, k=5, persistence=3)
    assert r.index == 55  # the single spike at 50 is ignored; confirmed on the 3rd in a row
    assert threshold_alarm(np.ones(100) + 0.0, 50).index is None
