"""
structure_engine.py

ماژول ساختار قیمت برای سیستم معاملاتی Trend DNA

وظایف:
- تشخیص سوینگ‌های fractal (بدون نگاه به آینده در تصمیم‌گیری)
- تشخیص سوینگ‌های ZigZag درصدی روی Close
- تشخیص BOS (Break of Structure)
- پایهٔ DNA موج‌ها و DNA رژیم‌ها

این ماژول کاملاً سازگار با داده‌های استاندارد:
Time, Open, High, Low, Close, Volume, QuoteVolume, Trades, TakerBuyBase, TakerBuyQuote
"""

import pandas as pd
import numpy as np
from typing import List, Dict


# ============================================================
# 1) سوینگ‌های Fractal (ساختار دقیق، بدون تقلب)
# ============================================================

def detect_fractal_swings(df: pd.DataFrame, k: int = 2) -> List[Dict]:
    """
    تشخیص سوینگ‌های fractal:
    - Swing High: high[i] > high[i-k ... i+k]
    - Swing Low:  low[i] < low[i-k ... i+k]
    تایید سوینگ در i+k انجام می‌شود (بدون نگاه به آینده در تصمیم‌گیری).
    """

    highs = df["High"].values
    lows = df["Low"].values
    times = df["Time"].values

    swings = []
    n = len(df)

    for i in range(k, n - k):
        window_high = highs[i - k:i + k + 1]
        window_low = lows[i - k:i + k + 1]

        pivot_high = highs[i]
        pivot_low = lows[i]

        # Swing High
        if pivot_high > window_high[:k].max() and pivot_high > window_high[k + 1:].max():
            swings.append({
                "idx": i,
                "confirm_idx": i + k,
                "time": times[i],
                "price": pivot_high,
                "type": "H",
            })

        # Swing Low
        elif pivot_low < window_low[:k].min() and pivot_low < window_low[k + 1:].min():
            swings.append({
                "idx": i,
                "confirm_idx": i + k,
                "time": times[i],
                "price": pivot_low,
                "type": "L",
            })

    return swings


# ============================================================
# 2) سوینگ‌های ZigZag درصدی (ساختار موج‌ها)
# ============================================================

def detect_zigzag_swings(df: pd.DataFrame, threshold_pct: float) -> List[Dict]:
    """
    سوینگ‌های ZigZag درصدی روی Close:
    - هر تغییر جهت ≥ threshold_pct سوینگ جدید می‌سازد.
    """

    close = df["Close"].values
    times = df["Time"].values
    n = len(close)

    if n == 0:
        return []

    swings = []
    last_idx = 0
    last_price = close[0]
    last_dir = 0  # 1 up, -1 down, 0 none

    for i in range(1, n):
        change = (close[i] - last_price) / last_price

        # تغییر جهت به نزول → Swing High
        if last_dir >= 0 and change <= -threshold_pct:
            swings.append({
                "idx": last_idx,
                "confirm_idx": last_idx,
                "time": times[last_idx],
                "price": last_price,
                "type": "H",
            })
            last_dir = -1
            last_idx = i
            last_price = close[i]

        # تغییر جهت به صعود → Swing Low
        elif last_dir <= 0 and change >= threshold_pct:
            swings.append({
                "idx": last_idx,
                "confirm_idx": last_idx,
                "time": times[last_idx],
                "price": last_price,
                "type": "L",
            })
            last_dir = 1
            last_idx = i
            last_price = close[i]

        # ادامهٔ جهت فعلی
        else:
            if (last_dir == 1 and close[i] > last_price) or (last_dir == -1 and close[i] < last_price):
                last_idx = i
                last_price = close[i]

    return swings


# ============================================================
# 3) تشخیص BOS (Break of Structure)
# ============================================================

def detect_bos_events(df: pd.DataFrame, swings: List[Dict]) -> List[Dict]:
    """
    تشخیص BOS:
    - شکست سقف سوینگ → BOS صعودی
    - شکست کف سوینگ → BOS نزولی
    """

    close = df["Close"].values
    events = []

    for s in swings:
        idx = s["idx"]

        # BOS صعودی
        if s["type"] == "H":
            for j in range(idx + 1, len(df)):
                if close[j] > s["price"]:
                    events.append({
                        "bos_idx": j,
                        "bos_time": df["Time"].iloc[j],
                        "direction": "up",
                        "broken_swing_idx": idx,
                        "broken_swing_price": s["price"],
                        "invalidation_level": s["price"],
                    })
                    break

        # BOS نزولی
        elif s["type"] == "L":
            for j in range(idx + 1, len(df)):
                if close[j] < s["price"]:
                    events.append({
                        "bos_idx": j,
                        "bos_time": df["Time"].iloc[j],
                        "direction": "down",
                        "broken_swing_idx": idx,
                        "broken_swing_price": s["price"],
                        "invalidation_level": s["price"],
                    })
                    break

    return events
