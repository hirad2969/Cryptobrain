"""
context_htf.py

DNA تایم‌فریم بالاتر برای سیستم معاملاتی Trend DNA

این ماژول:
- دادهٔ HTF (مثلاً 4h یا 1d) را می‌گیرد
- موج‌ها و رژیم HTF را استخراج می‌کند (با ماژول‌های موجود)
- هر کندل LTF (مثلاً 1h) را نسبت به HTF برچسب‌گذاری می‌کند:
  - جهت موج HTF
  - موقعیت در موج HTF (ابتدا/وسط/انتها)
  - فاصله تا High/Low HTF
  - رژیم HTF در آن لحظه
"""

import pandas as pd
import numpy as np

from structure_engine import detect_fractal_swings, detect_bos_events
from dna_wave import compute_wave_dna
from dna_regime import classify_regime


def compute_htf_context(
    ltf_df: pd.DataFrame,
    htf_df: pd.DataFrame
) -> pd.DataFrame:
    """
    ورودی:
    - ltf_df: دادهٔ تایم‌فریم پایین (مثلاً 1h)
    - htf_df: دادهٔ تایم‌فریم بالاتر (مثلاً 4h یا 1d)

    خروجی:
    - DataFrame هم‌اندازهٔ ltf_df با ستون‌های:
      - htf_wave_dir
      - htf_wave_pos
      - htf_regime_label
      - htf_high_dist_pct
      - htf_low_dist_pct
    """

    out = ltf_df.copy()

    # ---------------------------------------------------------
    # 1) ساختار و موج HTF
    # ---------------------------------------------------------
    htf_swings = detect_fractal_swings(htf_df)
    htf_bos = detect_bos_events(htf_df, htf_swings)
    htf_wave = compute_wave_dna(htf_df, htf_swings)
    htf_regime = classify_regime(
        candle_dna=htf_df.assign(
            dna_energy=(htf_df["Close"] - htf_df["Open"]).abs() * htf_df["Volume"],
            dna_pressure=np.sign(htf_df["Close"] - htf_df["Open"]),
            dna_delta_norm=0.0,
            dna_micro_vol=(htf_df["High"] - htf_df["Low"]) / htf_df["Close"]
        ),
        wave_dna=htf_wave
    )

    # ---------------------------------------------------------
    # 2) نگاشت زمان LTF به HTF
    # ---------------------------------------------------------
    ltf_time = out["Time"]
    htf_time = htf_df["Time"]

    htf_idx_for_ltf = np.searchsorted(htf_time.values, ltf_time.values, side="right") - 1
    htf_idx_for_ltf = np.clip(htf_idx_for_ltf, 0, len(htf_df) - 1)

    # ---------------------------------------------------------
    # 3) جهت موج HTF و موقعیت موج HTF
    # ---------------------------------------------------------
    htf_wave_dir = []
    htf_wave_pos = []

    for i_ltf, i_htf in enumerate(htf_idx_for_ltf):
        # موج HTF که این کندل داخلش است
        wave_here = None
        for _, w in htf_wave.iterrows():
            if int(w["start_idx"]) <= i_htf <= int(w["end_idx"]):
                wave_here = w
                break

        if wave_here is None:
            htf_wave_dir.append(None)
            htf_wave_pos.append(None)
        else:
            htf_wave_dir.append("up" if wave_here["direction"] > 0
                                else "down" if wave_here["direction"] < 0
                                else "flat")

            length = int(wave_here["end_idx"]) - int(wave_here["start_idx"]) + 1
            rel = (i_htf - int(wave_here["start_idx"])) / length
            if rel < 0.33:
                htf_wave_pos.append("htf_wave_start")
            elif rel < 0.66:
                htf_wave_pos.append("htf_wave_middle")
            else:
                htf_wave_pos.append("htf_wave_end")

    out["htf_wave_dir"] = htf_wave_dir
    out["htf_wave_pos"] = htf_wave_pos

    # ---------------------------------------------------------
    # 4) رژیم HTF در لحظهٔ هر کندل LTF
    # ---------------------------------------------------------
    htf_regime_label = htf_regime["regime_label"].iloc[htf_idx_for_ltf].values
    out["htf_regime_label"] = htf_regime_label

    # ---------------------------------------------------------
    # 5) فاصله تا High/Low HTF
    # ---------------------------------------------------------
    htf_high = htf_df["High"].iloc[htf_idx_for_ltf].values
    htf_low = htf_df["Low"].iloc[htf_idx_for_ltf].values
    ltf_close = out["Close"].values

    out["htf_high_dist_pct"] = (ltf_close - htf_high) / htf_high
    out["htf_low_dist_pct"] = (ltf_close - htf_low) / htf_low

    return out
