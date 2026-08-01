"""
context_history_fibo.py

DNA سطوح تاریخی + فیبوناچی برای سیستم معاملاتی Trend DNA

این ماژول:
- High/Low تاریخی را استخراج می‌کند
- محدوده‌های مهم (Range Zones) را می‌سازد
- فیبوناچی موج قبلی و موج فعلی را محاسبه می‌کند
- موقعیت کندل نسبت به این سطوح را برچسب‌گذاری می‌کند
"""

import pandas as pd
import numpy as np


def compute_history_fibo_context(df: pd.DataFrame,
                                 wave_dna: pd.DataFrame) -> pd.DataFrame:
    """
    استخراج DNA سطوح تاریخی + فیبوناچی.
    """

    out = df.copy()
    close = df["Close"].values
    high = df["High"].values
    low = df["Low"].values
    n = len(df)

    # ---------------------------------------------------------
    # 1) High/Low تاریخی
    # ---------------------------------------------------------
    out["hist_high_200"] = df["High"].rolling(200).max()
    out["hist_low_200"] = df["Low"].rolling(200).min()

    out["hist_high_1000"] = df["High"].rolling(1000).max()
    out["hist_low_1000"] = df["Low"].rolling(1000).min()

    out["hist_high_200_dist_pct"] = (close - out["hist_high_200"]) / out["hist_high_200"]
    out["hist_low_200_dist_pct"] = (close - out["hist_low_200"]) / out["hist_low_200"]

    out["hist_high_1000_dist_pct"] = (close - out["hist_high_1000"]) / out["hist_high_1000"]
    out["hist_low_1000_dist_pct"] = (close - out["hist_low_1000"]) / out["hist_low_1000"]

    # ---------------------------------------------------------
    # 2) محدوده‌های مهم (Range Zones)
    # ---------------------------------------------------------
    out["range_zone"] = None

    for i in range(n):
        if out["hist_high_200_dist_pct"].iloc[i] > -0.01:
            out.at[i, "range_zone"] = "near_hist_high_200"
        elif out["hist_low_200_dist_pct"].iloc[i] < 0.01:
            out.at[i, "range_zone"] = "near_hist_low_200"
        elif out["hist_high_1000_dist_pct"].iloc[i] > -0.01:
            out.at[i, "range_zone"] = "near_hist_high_1000"
        elif out["hist_low_1000_dist_pct"].iloc[i] < 0.01:
            out.at[i, "range_zone"] = "near_hist_low_1000"
        else:
            out.at[i, "range_zone"] = "middle_zone"

    # ---------------------------------------------------------
    # 3) فیبوناچی موج قبلی
    # ---------------------------------------------------------
    fib_prev = np.full(n, np.nan)

    for _, w in wave_dna.iterrows():
        start = int(w["start_idx"])
        end = int(w["end_idx"])

        wave_high = df["High"].iloc[start:end + 1].max()
        wave_low = df["Low"].iloc[start:end + 1].min()

        for i in range(end + 1, min(end + 100, n)):
            price = close[i]
            fib_prev[i] = (price - wave_low) / (wave_high - wave_low + 1e-9)

    out["fibo_prev_wave"] = fib_prev

    # ---------------------------------------------------------
    # 4) فیبوناچی موج فعلی
    # ---------------------------------------------------------
    fib_curr = np.full(n, np.nan)

    for _, w in wave_dna.iterrows():
        start = int(w["start_idx"])
        end = int(w["end_idx"])

        wave_high = df["High"].iloc[start:end + 1].max()
        wave_low = df["Low"].iloc[start:end + 1].min()

        for i in range(start, end + 1):
            price = close[i]
            fib_curr[i] = (price - wave_low) / (wave_high - wave_low + 1e-9)

    out["fibo_curr_wave"] = fib_curr

    # ---------------------------------------------------------
    # 5) برچسب‌گذاری فیبوناچی
    # ---------------------------------------------------------
    fib_label = []

    for f in out["fibo_prev_wave"]:
        if np.isnan(f):
            fib_label.append(None)
        elif f < 0.2:
            fib_label.append("fibo_0_20")
        elif f < 0.38:
            fib_label.append("fibo_20_38")
        elif f < 0.5:
            fib_label.append("fibo_38_50")
        elif f < 0.618:
            fib_label.append("fibo_50_618")
        elif f < 0.786:
            fib_label.append("fibo_618_786")
        else:
            fib_label.append("fibo_786_100")

    out["fibo_prev_label"] = fib_label

    return out
