"""
live_signal_engine.py

تولید سیگنال زنده برای سیستم معاملاتی Trend DNA
این ماژول در هر کندل بسته‌شده تصمیم می‌گیرد:
- ورود (long/short)
- خروج
- نگه‌داری پوزیشن
- عدم ورود

بر اساس:
- BOS
- DNA کندل‌ها
- DNA موج‌ها
- DNA رژیم‌ها
- ساختار قیمت
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional


def generate_live_signal(i: int,
                         df: pd.DataFrame,
                         swings: list,
                         bos_events: list,
                         candle_dna: pd.DataFrame,
                         wave_dna: pd.DataFrame,
                         regime_dna: pd.DataFrame,
                         position: Optional[Dict]) -> Dict:
    """
    تولید سیگنال برای کندل i.
    """

    close = df["Close"].iloc[i]
    time = df["Time"].iloc[i]

    signal = {
        "time": time,
        "signal": "none",
        "price": close,
        "reason": None,
        "stop": None,
        "direction": None,
    }

    # ---------------------------------------------------------
    # 1) خروج بر اساس تغییر رژیم
    # ---------------------------------------------------------
    if position is not None:
        if regime_dna["regime_shift"].iloc[i]:
            signal["signal"] = "exit"
            signal["reason"] = "regime_shift"
            return signal

    # ---------------------------------------------------------
    # 2) خروج بر اساس شکست ساختار
    # ---------------------------------------------------------
    if position is not None:
        if position["direction"] == "up":
            last_sl = next((s for s in reversed(swings)
                            if s["type"] == "L" and s["idx"] > position["entry_idx"]), None)
            if last_sl is not None and close < last_sl["price"]:
                signal["signal"] = "exit"
                signal["reason"] = "structural_break"
                return signal

        else:
            last_sh = next((s for s in reversed(swings)
                            if s["type"] == "H" and s["idx"] > position["entry_idx"]), None)
            if last_sh is not None and close > last_sh["price"]:
                signal["signal"] = "exit"
                signal["reason"] = "structural_break"
                return signal

    # ---------------------------------------------------------
    # 3) بررسی BOS برای ورود
    # ---------------------------------------------------------
    bos_here = next((ev for ev in bos_events if ev["bos_idx"] == i), None)

    if bos_here and position is None:
        direction = bos_here["direction"]

        # ---------------------------------------------------------
        # 4) فیلتر DNA کندل‌ها
        # ---------------------------------------------------------
        if candle_dna["dna_energy"].iloc[i] < candle_dna["dna_energy"].rolling(20).mean().iloc[i]:
            return signal  # انرژی کم → ورود ممنوع

        if abs(candle_dna["dna_pressure"].iloc[i]) < 0.1:
            return signal  # فشار کم → ورود ممنوع

        # ---------------------------------------------------------
        # 5) فیلتر DNA موج‌ها
        # ---------------------------------------------------------
        # موج فعلی را پیدا می‌کنیم
        wave_here = None
        for _, w in wave_dna.iterrows():
            if w["start_idx"] <= i <= w["end_idx"]:
                wave_here = w
                break

        if wave_here is not None:
            if abs(wave_here["energy"]) < wave_dna["energy"].mean():
                return signal  # موج ضعیف → ورود ممنوع

        # ---------------------------------------------------------
        # 6) فیلتر DNA رژیم‌ها
        # ---------------------------------------------------------
        regime_label = regime_dna["regime_label"].iloc[i]

        if direction == "up" and regime_label not in ["uptrend", "explosive_up"]:
            return signal

        if direction == "down" and regime_label not in ["downtrend", "explosive_down"]:
            return signal

        # ---------------------------------------------------------
        # 7) ورود
        # ---------------------------------------------------------
        signal["signal"] = "long" if direction == "up" else "short"
        signal["direction"] = direction
        signal["reason"] = "bos_dna"
        signal["stop"] = bos_here["invalidation_level"]

        return signal

    # ---------------------------------------------------------
    # 8) نگه‌داری پوزیشن
    # ---------------------------------------------------------
    if position is not None:
        signal["signal"] = "hold"
        signal["reason"] = "holding_position"

    return signal
