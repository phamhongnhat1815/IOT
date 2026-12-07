import sys
import unittest
from unittest.mock import patch
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.analysis.physiology import (
    analyze,
    estimate_ppg,
    temperature_summary,
    pulse_reference,
    oxygen_reference,
    _pulse_region_peaks,
)


def waveform(bpm=80, ratio=0.5, fs=100, seconds=15, invert=False):
    t = np.arange(int(seconds * fs)) / fs
    wave = np.sin(2 * np.pi * bpm / 60 * t) + 0.15 * np.sin(4 * np.pi * bpm / 60 * t)
    if invert:
        wave = -wave
    samples = pd.DataFrame(
        {
            "index": np.arange(len(t)),
            "t": t,
            "ir": 80000 + 1200 * wave,
            "red": 70000 + 1200 * ratio * 70000 / 80000 * wave,
            "segment": 0,
        }
    )
    return samples, {"complete": True, "rate": fs}


class PhysiologyTests(unittest.TestCase):
    def test_known_rate_across_sample_rates_and_polarities(self):
        for fs, bpm, inverse in (
            (100, 80, False),
            (50, 120, True),
            (100, 45, False),
            (100, 150, False),
        ):
            with self.subTest(fs=fs, bpm=bpm):
                raw, info = waveform(bpm=bpm, fs=fs, invert=inverse)
                before = raw.copy(deep=True)
                result = estimate_ppg(raw, info)
                self.assertTrue(result["bpm_valid"], result["reasons"])
                self.assertAlmostEqual(result["bpm"], bpm, delta=2)
                self.assertTrue(raw.equals(before))

    def test_secondary_pulse_peaks_do_not_double_the_known_rate(self):
        for inverse in (False, True):
            for secondary in (0.25, 0.4, 0.55):
                with self.subTest(inverse=inverse, secondary=secondary):
                    raw, info = waveform(bpm=60)
                    phase = raw["t"].to_numpy() % 1
                    wave = np.exp(
                        -0.5 * ((phase - 0.2) / 0.055) ** 2
                    ) + secondary * np.exp(-0.5 * ((phase - 0.52) / 0.05) ** 2)
                    if inverse:
                        wave = -wave
                    raw["ir"] = 80000 + 2000 * wave
                    raw["red"] = 70000 + 875 * wave
                    result = estimate_ppg(raw, info)
                    self.assertTrue(result["bpm_valid"], result["reasons"])
                    self.assertAlmostEqual(result["bpm"], 60, delta=2)
                    q = result["quality"]["bpm_window"]
                    self.assertEqual(q["peak_method"], "pulse_regions")
                    self.assertLessEqual(q["ibi_cv"], 0.25)
                    self.assertLessEqual(
                        q["bpm_difference"], max(5, 0.1 * result["bpm"])
                    )

    def test_pulse_regions_are_not_forced_to_an_autocorrelation_period(self):
        fs = 100
        t = np.arange(800) / fs
        wave = np.sin(2 * np.pi * 2 * t)
        peaks = _pulse_region_peaks(wave, fs)
        self.assertGreaterEqual(len(peaks), 14)
        self.assertAlmostEqual(60 / np.median(np.diff(peaks) / fs), 120, delta=1)
        self.assertEqual(len(_pulse_region_peaks(np.zeros(800), fs)), 0)

    def test_fast_and_slow_rates_are_not_automatically_halved_or_doubled(self):
        for rate in (45, 52, 105, 120, 200):
            raw, info = waveform(bpm=rate)
            result = estimate_ppg(raw, info)
            self.assertTrue(result["bpm_valid"], result["reasons"])
            self.assertAlmostEqual(result["bpm"], rate, delta=3)

    def test_relaxed_cv_accepts_previously_rejected_double_peak_signal(self):
        raw, info = waveform(bpm=60)
        phase = raw["t"].to_numpy() % 1
        wave = np.exp(-0.5 * ((phase - 0.2) / 0.055) ** 2) + 0.7 * np.exp(
            -0.5 * ((phase - 0.52) / 0.05) ** 2
        )
        raw["ir"] = 80000 + 2000 * wave
        raw["red"] = 70000 + 875 * wave
        result = estimate_ppg(raw, info)
        self.assertTrue(result["bpm_valid"], result["reasons"])
        cv = result["quality"]["bpm_window"]["ibi_cv"]
        self.assertGreater(cv, 0.25)
        self.assertLessEqual(cv, 0.35)

    def test_trial_accepts_peak_bpm_without_agreement_but_keeps_quality_gates(self):
        raw, info = waveform(bpm=90)
        t = raw["t"].to_numpy()
        wave = np.sin(2 * np.pi * 1.5 * t) * (1 + 0.6 * np.cos(2 * np.pi * 0.75 * t))
        raw["ir"] = 80000 + 1200 * wave
        raw["red"] = 70000 + 525 * wave
        result = estimate_ppg(raw, info)
        self.assertTrue(result["bpm_valid"], result["reasons"])
        q = result["quality"]["bpm_window"]
        self.assertFalse(q["bpm_agreement_required"])
        self.assertGreater(q["bpm_difference"], max(5, 0.1 * q["bpm_peaks"]))
        self.assertLessEqual(q["ibi_cv"], 0.25)
        self.assertGreaterEqual(q["autocorrelation"], 0.5)
        self.assertEqual(result["bpm"], q["bpm_peaks"])
        self.assertNotAlmostEqual(
            result["bpm"], (q["bpm_peaks"] + q["bpm_autocorrelation"]) / 2
        )

    def test_ratio_and_spo2_are_estimates_not_clinical_validation(self):
        raw, info = waveform(ratio=0.5)
        result = estimate_ppg(raw, info)
        self.assertTrue(result["spo2_valid"])
        self.assertAlmostEqual(
            result["quality"]["spo2_window"]["ratio"], 0.5, delta=0.001
        )
        self.assertAlmostEqual(result["spo2"], 98.757, delta=0.01)
        self.assertEqual(result["calibration_status"], "unvalidated")
        self.assertIsNone(result["clinical_level"])

    def test_incomplete_gaps_clipping_and_flatline_never_report_normal(self):
        original, info = waveform()
        cases = [(original, {**info, "complete": False})]
        gap = original.drop(index=500)
        cases.append((gap, info))
        flat = original.copy()
        flat["ir"] = 80000
        cases.append((flat, info))
        clipped = original.copy()
        clipped.loc[100:120, "ir"] = 262143
        cases.append((clipped, info))
        for raw, meta in cases:
            result = estimate_ppg(raw, meta)
            self.assertIsNone(result["bpm"])
            self.assertIsNone(result["spo2"])
            self.assertIsNone(result["reference_level"])

    def test_random_noise_is_not_a_pulse(self):
        raw, info = waveform()
        rng = np.random.default_rng(100)
        raw["ir"] = 80000 + rng.normal(0, 1000, len(raw))
        raw["red"] = 70000 + rng.normal(0, 1000, len(raw))
        result = estimate_ppg(raw, info)
        self.assertFalse(result["bpm_valid"])

    def test_bad_red_quality_does_not_invent_spo2(self):
        raw, info = waveform()
        raw["red"] = 70000 + 800 * np.sin(2 * np.pi * 1.9 * raw["t"])
        result = estimate_ppg(raw, info)
        self.assertTrue(result["bpm_valid"])
        self.assertIsNone(result["spo2"])
        self.assertIsNone(result["reference_level"])

    def test_window_is_full_eight_seconds_and_uses_one_aligned_pair_of_channels(self):
        raw, info = waveform()
        result = estimate_ppg(raw, info)
        q = result["quality"]["spo2_window"]
        fs = info["rate"]
        self.assertEqual(q["window_samples"], 800)
        self.assertAlmostEqual(q["window_end_s"] - q["window_start_s"], 8)
        self.assertEqual(result["quality"]["windows_evaluated"], 12)
        self.assertGreaterEqual(q["window_start_s"], 0.75)
        self.assertLessEqual(q["window_end_s"], 14.25)
        first = round(q["window_start_s"] * fs)
        stop = first + 800
        dc = {}
        rms = {}
        for channel in ("ir", "red"):
            values = raw[channel].to_numpy()
            filtered = signal.sosfiltfilt(
                signal.butter(3, [0.5, 5], btype="bandpass", fs=fs, output="sos"),
                signal.detrend(values),
            )
            dc[channel] = float(values[first:stop].mean())
            rms[channel] = float(np.sqrt(np.mean(filtered[first:stop] ** 2)))
        expected_ratio = (rms["red"] / dc["red"]) / (rms["ir"] / dc["ir"])
        self.assertAlmostEqual(q["ratio"], expected_ratio, places=12)
        pulse = result["quality"]["bpm_window"]
        self.assertTrue(
            all(
                pulse["window_start_s"] <= t < pulse["window_end_s"]
                for t in result["peaks"]
            )
        )
        self.assertEqual(len(result["curve"]), len(raw))

    def test_clean_middle_is_selected_despite_noisy_ends(self):
        raw, info = waveform()
        rng = np.random.default_rng(624)
        disturbed = (raw["t"] < 3) | (raw["t"] >= 12)
        for channel in ("ir", "red"):
            raw.loc[disturbed, channel] += rng.normal(0, 12000, disturbed.sum())
        before = raw.copy(deep=True)
        result = estimate_ppg(raw, info)
        self.assertTrue(result["bpm_valid"], result["reasons"])
        self.assertTrue(result["spo2_valid"], result["reasons"])
        self.assertAlmostEqual(result["bpm"], 80, delta=2)
        self.assertGreaterEqual(result["quality"]["bpm_window"]["window_start_s"], 2.5)
        self.assertLessEqual(result["quality"]["bpm_window"]["window_end_s"], 12.5)
        self.assertTrue(raw.equals(before))

    def test_bpm_and_oxygen_choose_independent_windows(self):
        raw, info = waveform()
        baseline = estimate_ppg(raw, info)
        rng = np.random.default_rng(624)
        disturbed = raw["t"] < 5
        raw.loc[disturbed, "red"] += rng.normal(0, 7000, disturbed.sum())
        result = estimate_ppg(raw, info)
        self.assertTrue(result["bpm_valid"])
        self.assertTrue(result["spo2_valid"])
        pulse = result["quality"]["bpm_window"]
        oxygen = result["quality"]["spo2_window"]
        # Altering only RED must not move the chosen BPM window.
        self.assertEqual(
            pulse["window_start_s"], baseline["quality"]["bpm_window"]["window_start_s"]
        )
        self.assertNotEqual(pulse["window_start_s"], oxygen["window_start_s"])
        self.assertLess(pulse["red_ir_correlation"], 0.8)
        self.assertGreaterEqual(oxygen["red_ir_correlation"], 0.8)
        self.assertAlmostEqual(result["bpm"], 80, delta=2)
        ratio = oxygen["ratio"]
        self.assertAlmostEqual(
            result["spo2"], -45.060 * ratio**2 + 30.354 * ratio + 94.845, places=10
        )
        self.assertEqual(result["reasons"], [])
        self.assertEqual(result["reference_level"], "Bình thường")
        self.assertTrue(
            all(
                pulse["window_start_s"] <= t < pulse["window_end_s"]
                for t in result["peaks"]
            )
        )

    def test_oxygen_failure_does_not_remove_independently_valid_bpm(self):
        raw, info = waveform()
        raw["red"] = 70000 + 800 * np.sin(2 * np.pi * 1.9 * raw["t"])
        result = estimate_ppg(raw, info)
        self.assertTrue(result["bpm_valid"])
        self.assertIsNotNone(result["quality"]["bpm_window"])
        self.assertFalse(result["spo2_valid"])
        self.assertIsNone(result["quality"]["spo2_window"])
        self.assertEqual(result["quality"]["windows_spo2_valid"], 0)
        self.assertIsNone(result["reference_level"])

    def test_no_good_window_keeps_missing_values_and_no_selected_window(self):
        raw, info = waveform()
        rng = np.random.default_rng(901)
        for channel, baseline in (("ir", 80000), ("red", 70000)):
            raw[channel] = baseline + rng.normal(0, 1000, len(raw))
        result = estimate_ppg(raw, info)
        self.assertIsNone(result["bpm"])
        self.assertIsNone(result["spo2"])
        self.assertEqual(result["quality"]["windows_bpm_valid"], 0)
        self.assertIsNone(result["quality"]["bpm_window"])
        self.assertIsNone(result["quality"]["spo2_window"])
        self.assertTrue(result["reasons"])

    def test_interval_failure_is_not_hidden_by_more_weak_windows(self):
        raw, info = waveform()
        weak = {"bpm_valid": False, "reasons": ["Tính tuần hoàn yếu"], "quality": {}}
        intervals = {
            "bpm_valid": False,
            "reasons": [
                "Khoảng nhịp chưa ổn định (CV 0.3535 > 0.3500)",
                "SpO₂ chưa đạt",
            ],
            "quality": {"ibi_cv": 0.3535},
        }
        with patch(
            "backend.analysis.physiology._estimate_window",
            side_effect=[weak] * 11 + [intervals],
        ):
            result = estimate_ppg(raw, info)
        self.assertIsNone(result["bpm"])
        self.assertIsNone(result["spo2"])
        self.assertIn("CV 0.3535", result["reasons"][0])

    def test_eight_seconds_without_filter_context_is_not_silently_shortened(self):
        raw, info = waveform(seconds=8)
        result = estimate_ppg(raw, info)
        self.assertFalse(result["bpm_valid"])
        self.assertIn("biên bộ lọc", result["reasons"][0])

    def test_temperature_median_keeps_outlier_visible_and_deduplicates(self):
        temps = pd.DataFrame(
            {
                "temperature_at_ms": list(range(15)) + [0],
                "object_temp": [34.2] * 14 + [80, 34.2],
                "ambient_temp": [28] * 16,
            }
        )
        result = temperature_summary(temps)
        self.assertEqual(result["object"]["count"], 15)
        self.assertEqual(result["object"]["value"], 34.2)
        self.assertEqual(result["object"]["max"], 80)
        self.assertFalse(result["object"]["stable"])
        self.assertFalse(result["body_temperature"])

    def test_invalid_temperature_is_not_zero_or_fever(self):
        temps = pd.DataFrame(
            {"object_temp": [np.nan, float("inf"), 400], "ambient_temp": [28] * 3}
        )
        result = temperature_summary(temps)
        self.assertIsNone(result["object"]["value"])
        self.assertEqual(result["object"]["invalid_count"], 3)

    def test_reference_boundaries_do_not_leave_fractional_gaps(self):
        for value, level in (
            (92, "Nguy hiểm"),
            (92.1, "Cảnh báo"),
            (94.9, "Cảnh báo"),
            (95, "Bình thường"),
        ):
            self.assertEqual(oxygen_reference(value), level)
        self.assertEqual(pulse_reference(40), "Nguy hiểm")
        self.assertEqual(pulse_reference(60), "Bình thường")
        self.assertEqual(pulse_reference(100), "Bình thường")
        self.assertEqual(pulse_reference(131), "Nguy hiểm")

    def test_missing_temperature_cannot_make_combined_result_normal(self):
        raw, info = waveform()
        temps = pd.DataFrame({"object_temp": [34.2] * 3, "ambient_temp": [28] * 3})
        result = analyze(raw, temps, info)
        self.assertTrue(result["bpm_valid"])
        self.assertTrue(result["spo2_valid"])
        self.assertIsNone(result["reference_level"])
        self.assertIsNone(result["clinical_level"])


if __name__ == "__main__":
    unittest.main()
