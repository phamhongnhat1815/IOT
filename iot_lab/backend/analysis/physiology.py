"""Research estimates from raw PPG. No diagnosis, clinical validation or raw mutation.

See docs/THUAT_TOAN_BPM_SPO2_VA_NGUONG_THAM_KHAO.md and ANALYSIS.md.
All quality thresholds below are engineering starting points, not medical cutoffs.
"""

import math
from collections import Counter
import numpy as np
import pandas as pd
from scipy import signal, ndimage

VERSION = "ppg-v5.2-trial-cv035-no-bpm-agreement"
WINDOW_SECONDS = 8
WINDOW_STEP_SECONDS = 0.5
FILTER_EDGE_SECONDS = 0.75
MAX_IBI_CV = 0.35
MIN_AUTOCORRELATION = 0.5
LEVELS = ("Bình thường", "Cảnh báo", "Nguy hiểm")


def temperature_summary(temps):
    """Use each distinct physical reading once, with no ambient/body correction."""
    frame = temps.copy()
    if "temperature_at_ms" in frame:
        frame = frame.drop_duplicates("temperature_at_ms")

    def describe(key, low, high):
        values = pd.to_numeric(
            frame.get(key, pd.Series(dtype=float)), errors="coerce"
        ).to_numpy(dtype=float)
        valid = values[np.isfinite(values) & (values >= low) & (values <= high)]
        if not len(valid):
            return {
                "value": None,
                "count": 0,
                "invalid_count": len(values),
                "stable": False,
                "min": None,
                "max": None,
                "iqr": None,
                "mean": None,
            }
        q1, q3 = np.percentile(valid, [25, 75])
        return {
            "value": float(np.median(valid)),
            "mean": float(np.mean(valid)),
            "count": len(valid),
            "invalid_count": len(values) - len(valid),
            "min": float(valid.min()),
            "max": float(valid.max()),
            "iqr": float(q3 - q1),
            "stable": bool(len(valid) >= 5 and q3 - q1 <= 0.3 and np.ptp(valid) <= 1.0),
        }

    return {
        "object": describe("object_temp", -70, 380),
        "ambient": describe("ambient_temp", -40, 125),
        "method": "median",
        "body_temperature": False,
    }


def pulse_reference(bpm):
    if bpm is None or not math.isfinite(bpm):
        return None
    if bpm <= 40 or bpm >= 131:
        return LEVELS[2]
    if bpm < 60 or bpm > 100:
        return LEVELS[1]
    return LEVELS[0]


def oxygen_reference(spo2):
    if spo2 is None or not math.isfinite(spo2) or not 0 <= spo2 <= 100:
        return None
    # Continuous boundaries avoid leaving fractional estimates (94.5, 92.5) unclassified.
    if spo2 <= 92:
        return LEVELS[2]
    if spo2 < 95:
        return LEVELS[1]
    return LEVELS[0]


def _invalid(reason):
    return {
        "version": VERSION,
        "bpm": None,
        "spo2": None,
        "bpm_valid": False,
        "spo2_valid": False,
        "reasons": [reason],
        "calibration_status": "unvalidated",
        "clinical_level": None,
        "reference_level": None,
        "quality": {},
        "curve": [],
        "peaks": [],
        "method": "pulse-regions+peaks+autocorrelation / RMS ratio",
    }


def estimate_ppg(samples, info):
    """Choose independent best 8s windows for pulse and oxygen, preserving raw."""
    if not info.get("complete"):
        return _invalid("Chưa đủ phiên liên tục; chờ đủ gói, không nội suy mẫu thiếu.")
    fs = float(info.get("rate", 0))
    if not math.isfinite(fs) or not 20 <= fs <= 3200:
        return _invalid("Tần số mẫu ngoài phạm vi bộ xử lý.")
    if len(samples) < math.ceil(8 * fs):
        return _invalid("Cần ít nhất 8 giây dữ liệu liên tục.")
    index = samples["index"].to_numpy(dtype=float)
    if not np.all(np.diff(index) == 1) or samples["segment"].nunique() != 1:
        return _invalid("Dữ liệu có gián đoạn hoặc chồng mẫu.")
    ir = samples["ir"].to_numpy(dtype=float, copy=True)
    red = samples["red"].to_numpy(dtype=float, copy=True)
    if not np.isfinite(ir).all() or not np.isfinite(red).all():
        return _invalid("Có mẫu quang học không hợp lệ.")
    if (
        np.any(ir <= 0)
        or np.any(ir >= 262143)
        or np.any(red <= 0)
        or np.any(red >= 262143)
    ):
        return _invalid("ADC chạm biên; cần kiểm tra tiếp xúc/LED và đo lại.")
    if np.std(ir) < 1 or np.std(red) < 1:
        return _invalid("Tín hiệu phẳng hoặc biên độ quá nhỏ.")
    # A sustained exact plateau is inconsistent with a usable unclipped PPG waveform.
    for values in (ir, red):
        changes = np.r_[0, np.flatnonzero(np.diff(values) != 0) + 1, len(values)]
        if np.max(np.diff(changes)) >= math.ceil(0.2 * fs):
            return _invalid("Có đoạn phẳng kéo dài ít nhất 0,2 giây.")
    # Filter once with the whole session as context. Never refilter each short
    # window or remove another 0.75s from an already selected 8-second window.
    sos = signal.butter(3, [0.5, 5], btype="bandpass", fs=fs, output="sos")
    ac_ir = signal.sosfiltfilt(sos, signal.detrend(ir))
    ac_red = signal.sosfiltfilt(sos, signal.detrend(red))
    trim = int(round(FILTER_EDGE_SECONDS * fs))
    width = int(math.ceil(WINDOW_SECONDS * fs))
    step = max(1, int(round(WINDOW_STEP_SECONDS * fs)))
    last = len(samples) - trim - width
    if last < trim:
        return _invalid(
            "Chưa đủ vùng tín hiệu 8 giây sau khi loại ảnh hưởng biên bộ lọc."
        )
    starts = list(range(trim, last + 1, step))
    if starts[-1] != last:
        starts.append(last)
    times = samples["t"].to_numpy(dtype=float)
    candidates = []
    rejected = Counter()
    rejected_with_intervals = []
    for first in starts:
        stop = first + width
        candidate = _estimate_window(
            ir[first:stop],
            red[first:stop],
            ac_ir[first:stop],
            ac_red[first:stop],
            times[first:stop],
            fs,
        )
        if candidate["bpm_valid"]:
            candidate["quality"].update(
                window_start_s=float(times[first]),
                window_end_s=float(times[first] + width / fs),
                window_samples=width,
            )
            candidates.append(candidate)
        else:
            rejected.update(candidate["reasons"])
            if "ibi_cv" in candidate["quality"]:
                rejected_with_intervals.append(candidate)
    oxygen_candidates = [c for c in candidates if c["spo2_valid"]]
    if not candidates:
        reason = (
            rejected.most_common(1)[0][0]
            if rejected
            else "Chưa có đoạn tín hiệu đủ chất lượng."
        )
        if rejected_with_intervals:
            closest = min(rejected_with_intervals, key=lambda c: c["quality"]["ibi_cv"])
            reason = closest["reasons"][0]
        result = _invalid(reason)
        result["quality"] = {"bpm_window": None, "spo2_window": None}
    else:
        # BPM quality is independent of RED/oxygen success. Oxygen is ranked
        # separately by aligned RED/IR correlation, never by its reported value.
        pulse = max(
            candidates,
            key=lambda c: (
                -c["quality"]["ibi_cv"],
                c["quality"]["autocorrelation"],
                -c["quality"]["bpm_difference"],
            ),
        )
        oxygen = (
            max(
                oxygen_candidates,
                key=lambda c: (
                    c["quality"]["red_ir_correlation"],
                    c["quality"]["autocorrelation"],
                    -c["quality"]["ibi_cv"],
                    -c["quality"]["bpm_difference"],
                ),
            )
            if oxygen_candidates
            else None
        )
        result = _invalid("")
        result.update(
            bpm=pulse["bpm"],
            bpm_valid=True,
            peaks=pulse["peaks"],
            spo2=oxygen["spo2"] if oxygen else None,
            spo2_valid=oxygen is not None,
            reasons=(
                []
                if oxygen
                else ["SpO₂ chưa đủ điều kiện kỹ thuật; không ép kết quả vào 95–100%."]
            ),
            quality={
                "bpm_window": dict(pulse["quality"]),
                "spo2_window": dict(oxygen["quality"]) if oxygen else None,
            },
        )
    result["quality"].update(
        windows_evaluated=len(starts),
        windows_bpm_valid=len(candidates),
        windows_spo2_valid=len(oxygen_candidates),
    )
    # Recompute the combined level from the two independently selected values.
    levels = [pulse_reference(result["bpm"]), oxygen_reference(result["spo2"])]
    present = [level for level in levels if level is not None]
    if present and (len(present) == 2 or any(level != LEVELS[0] for level in present)):
        result["reference_level"] = max(present, key=LEVELS.index)
    # Backend diagnostics only; the mobile API keeps its existing response fields.
    result["curve"] = [
        {"t": float(t), "ir_ac": float(a), "red_ac": float(b)}
        for t, a, b in zip(times, ac_ir, ac_red)
    ]
    return result


def _pulse_region_peaks(values, fs):
    """One dominant peak per adaptive energy region; not an ACF-locked detector.

    Adapted ERMA principle (Elgendi 2013): 111/667ms moving averages and
    2% energy offset. Uses our existing 0.5–5Hz filter and 250ms refractory
    interval, so this is not an exact reproduction or a validated algorithm.
    """
    short = max(1, int(round(0.111 * fs)))
    long = max(short + 1, int(round(0.667 * fs)))
    energy = np.maximum(values, 0) ** 2
    mask = ndimage.uniform_filter1d(energy, short, mode="nearest") > (
        ndimage.uniform_filter1d(energy, long, mode="nearest") + 0.02 * np.mean(energy)
    )
    edges = np.diff(np.r_[False, mask, False].astype(int))
    starts, stops = np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)
    candidates = np.array(
        [
            first + int(np.argmax(values[first:stop]))
            for first, stop in zip(starts, stops)
            if stop - first >= short and first > 0 and stop < len(values)
        ],
        dtype=int,
    )
    if not len(candidates):
        return candidates
    prominence = signal.peak_prominences(values, candidates)[0]
    selected = []
    minimum = max(1, int(round(0.25 * fs)))
    for i in np.argsort(-prominence, kind="stable"):
        peak = int(candidates[i])
        if prominence[i] >= 0.5 * np.std(values) and all(
            abs(peak - old) >= minimum for old in selected
        ):
            selected.append(peak)
    return np.array(sorted(selected), dtype=int)


def _estimate_window(ir, red, x, y, times, fs):
    """Apply the existing pulse/oxygen gates to one aligned, filtered window."""
    dc_ir, dc_red = float(np.mean(ir)), float(np.mean(red))
    rms_ir, rms_red = float(np.sqrt(np.mean(x * x))), float(np.sqrt(np.mean(y * y)))
    if rms_ir < 1 or rms_ir / dc_ir < 0.0001:
        return _invalid("Phần dao động nhịp quá yếu so với nền.")
    low, high = math.ceil(fs * 60 / 240), math.floor(fs * 60 / 30)
    lags = np.arange(low, high + 1)
    acf = np.array(
        [
            np.dot(x[k:], x[:-k])
            / max(np.linalg.norm(x[k:]) * np.linalg.norm(x[:-k]), 1e-12)
            for k in lags
        ]
    )
    maxima, _ = signal.find_peaks(np.r_[-np.inf, acf, -np.inf])
    maxima = maxima - 1
    maxima = maxima[(maxima >= 0) & (maxima < len(acf))]
    if not len(maxima):
        return _invalid("Không tìm được chu kỳ mạch rõ trong khoảng 30–240 bpm.")
    best = float(np.max(acf[maxima]))
    candidates = maxima[acf[maxima] >= max(MIN_AUTOCORRELATION, 0.9 * best)]
    if not len(candidates):
        return _invalid("Tính tuần hoàn yếu; chưa đủ chất lượng tính nhịp.")
    # Match independent beat detectors against every strong ACF local maximum.
    # Never change peak spacing to fit an ACF period, or multiply/divide BPM.
    choices = []
    harmonic_disagreement = False
    for polarity in (1, -1):
        values = polarity * x
        local_peaks, _ = signal.find_peaks(
            values, distance=max(1, int(0.25 * fs)), prominence=0.5 * np.std(x)
        )
        for method, peaks in (
            ("local_peaks", local_peaks),
            ("pulse_regions", _pulse_region_peaks(values, fs)),
        ):
            if len(peaks) < 5:
                continue
            ibi = np.diff(peaks) / fs
            bpm = float(60 / np.median(ibi))
            cv = float(np.std(ibi) / np.mean(ibi))
            for chosen in candidates:
                bpm_auto = float(60 * fs / lags[chosen])
                periodicity = float(acf[chosen])
                difference = abs(bpm - bpm_auto)
                multiple = max(bpm, bpm_auto) / min(bpm, bpm_auto)
                harmonic_disagreement |= abs(multiple - 2) <= 0.15
                # TEMPORARILY DISABLED for measurement trials at user's request:
                # passed = 30 <= bpm <= 240 and difference <= max(5, .1*bpm) and cv <= MAX_IBI_CV
                # Restore the line above to require agreement again.
                passed = 30 <= bpm <= 240 and cv <= MAX_IBI_CV
                choices.append(
                    (
                        passed,
                        cv,
                        difference,
                        periodicity,
                        bpm,
                        bpm_auto,
                        peaks,
                        polarity,
                        method,
                        int(lags[chosen]),
                    )
                )
    if not choices:
        return _invalid("Không đủ nhịp rõ để kiểm tra khoảng cách nhịp.")
    passed, cv, difference, periodicity, bpm, bpm_auto, peaks, polarity, method, lag = (
        min(choices, key=lambda c: (not c[0], c[1], c[2] / max(5, 0.1 * c[4]), -c[3]))
    )
    correlation = float(np.corrcoef(x, y)[0, 1]) if np.std(y) > 0 else 0.0
    ratio = (rms_red / dc_red) / (rms_ir / dc_ir)
    result = _invalid("")
    result["reasons"] = []
    result["quality"] = {
        "autocorrelation": periodicity,
        "red_ir_correlation": correlation,
        "ibi_cv": cv,
        "bpm_autocorrelation": bpm_auto,
        "bpm_difference": difference,
        "dc_ir": dc_ir,
        "dc_red": dc_red,
        "ac_ir_rms": rms_ir,
        "ac_red_rms": rms_red,
        "ratio": float(ratio),
        "polarity": polarity,
        "bpm_agreement_required": False,
        "bpm_peaks": bpm,
        "peak_method": method,
        "autocorrelation_lag_samples": lag,
        "harmonic_disagreement_seen": bool(harmonic_disagreement),
    }
    if not passed:
        if cv > MAX_IBI_CV:
            result["reasons"].append(
                f"Khoảng nhịp chưa ổn định (CV {cv:.4f} > {MAX_IBI_CV:.4f}); cần đo lại."
            )
        elif not 30 <= bpm <= 240:
            result["reasons"].append(
                "Nhịp nằm ngoài phạm vi xử lý 30–240 BPM; cần đo lại."
            )
        else:
            result["reasons"].append(
                "Hai cách xác định nhịp chưa thống nhất; cần đo lại."
            )
    else:
        result.update(bpm=bpm, bpm_valid=True)
    # Baseline only. Coefficients have NOT been calibrated to this module/filter/optics.
    spo2 = float(-45.060 * ratio * ratio + 30.354 * ratio + 94.845)
    if (
        result["bpm_valid"]
        and rms_red >= 1
        and correlation >= 0.8
        and 0.02 < ratio < 1.84
        and 0 < spo2 <= 100
    ):
        result.update(spo2=spo2, spo2_valid=True)
    else:
        result["reasons"].append(
            "SpO₂ chưa đủ điều kiện kỹ thuật; không ép kết quả vào 95–100%."
        )
    result["peaks"] = [float(times[int(i)]) for i in peaks]
    return result


def analyze(samples, temps, info):
    result = estimate_ppg(samples, info)
    result["temperature"] = temperature_summary(temps)
    if (
        result["temperature"]["object"]["count"] < 5
        and result["reference_level"] == LEVELS[0]
    ):
        result["reference_level"] = None
        result["reasons"].append(
            "Chưa đủ 5 lần nhiệt độ vật thể hợp lệ; không tổng hợp thành mức bình thường."
        )
    parts = []
    if result["bpm_valid"]:
        parts.append(
            f'Nhịp mạch ước tính {result["bpm"]:.1f} bpm: {pulse_reference(result["bpm"]).lower()} theo quy tắc tham khảo người lớn lúc nghỉ.'
        )
    else:
        parts.append("Chưa có ước tính nhịp mạch đủ chất lượng.")
    if result["spo2_valid"]:
        parts.append(
            f'SpO₂ ước tính {result["spo2"]:.1f}% chưa hiệu chuẩn; mức tham khảo phải được kiểm chứng bằng máy đo đáng tin cậy.'
        )
    else:
        parts.append("SpO₂ chưa đủ điều kiện để báo số.")
    temp = result["temperature"]["object"]
    if temp["value"] is not None:
        parts.append(
            f'Nhiệt độ bề mặt trung vị {temp["value"]:.2f} °C từ {temp["count"]} lần đọc; không phải thân nhiệt để kết luận sốt.'
        )
    else:
        parts.append("Chưa có nhiệt độ vật thể hợp lệ.")
    result["summary"] = parts
    return result
