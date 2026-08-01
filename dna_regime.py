import numpy as np
import pandas as pd

def _compute_regime_score(candle_dna: pd.DataFrame) -> np.ndarray:
    """
    محاسبه شاخص رژیم بر اساس DNA کندل‌ها.
    این شاخص پایهٔ تشخیص:
    - روند صعودی
    - روند نزولی
    - رنج
    - انفجار
    است.
    """

    # انرژی کندل (قبلاً محاسبه شده)
    energy = candle_dna["dna_energy"].values

    # فشار کندل (قبلاً محاسبه شده)
    pressure = candle_dna["dna_pressure"].values

    # نوسان میکرو
    micro_vol = candle_dna["dna_micro_vol"].values

    # دلتا نرمال‌شده
    delta_norm = candle_dna["dna_delta_norm"].values

    # ترکیب وزنی
    score = (
        0.45 * pressure +
        0.35 * np.tanh(energy) +
        0.15 * np.tanh(delta_norm) +
        0.10 * np.tanh(micro_vol)
    )

    return score


def classify_regime(candle_dna: pd.DataFrame,
                    wave_dna: pd.DataFrame | None = None) -> pd.DataFrame:
    """
    طبقه‌بندی رژیم بازار برای هر کندل.
    """

    out = candle_dna.copy()

    # ---------------------------------------------------------
    # 1) محاسبه شاخص رژیم
    # ---------------------------------------------------------
    regime_score = _compute_regime_score(out)
    out["regime_score"] = regime_score

    # ---------------------------------------------------------
    # 2) هموارسازی
    # ---------------------------------------------------------
    out["regime_score_smooth"] = out["regime_score"].rolling(10, min_periods=1).mean()

    # ---------------------------------------------------------
    # 3) طبقه‌بندی رژیم
    # ---------------------------------------------------------
    up_th = 0.5
    down_th = -0.5
    explosive_th = 1.5
    neutral_th = 0.2

    labels = []
    for s in out["regime_score_smooth"]:
        if s >= explosive_th:
            labels.append("explosive_up")
        elif s <= -explosive_th:
            labels.append("explosive_down")
        elif s >= up_th:
            labels.append("uptrend")
        elif s <= down_th:
            labels.append("downtrend")
        elif abs(s) <= neutral_th:
            labels.append("range")
        else:
            labels.append("neutral")

    out["regime_label"] = labels

    # ---------------------------------------------------------
    # 4) تشخیص تغییر رژیم
    # ---------------------------------------------------------
    prev_label = out["regime_label"].shift(1)
    out["regime_shift"] = (out["regime_label"] != prev_label) & prev_label.notna()

    # ---------------------------------------------------------
    # 5) موج‌ها (اختیاری)
    # ---------------------------------------------------------
    if wave_dna is None or len(wave_dna) == 0:
        out["wave_regime_label"] = None
        return out

    # میانگین انرژی موج‌ها
    wave_energy_mean = wave_dna["energy"].mean()

    wave_regime = np.full(len(out), None, dtype=object)

    for _, w in wave_dna.iterrows():
        start = int(w["start_idx"])
        end = int(w["end_idx"])
        direction = w["direction"]
        energy = w["energy"]

        strong = abs(energy) > wave_energy_mean

        if strong:
            label = "wave_up_strong" if direction > 0 else "wave_down_strong"
        else:
            label = "wave_up_weak" if direction > 0 else "wave_down_weak"

        wave_regime[start:end + 1] = label

    out["wave_regime_label"] = wave_regime

    return out
