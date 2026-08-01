"""
context_location.py

DNA مکان–زمان برای سیستم معاملاتی Trend DNA

این ماژول برای هر کندل و موج:
- فاصله تا سوینگ‌ها
- فاصله تا BOS
- موقعیت در موج (ابتدا، وسط، انتها)
- موقعیت نسبت به High/Low تاریخی
- موقعیت نسبت به Rangeهای قبلی
- موقعیت نسبت به فیبوناچی موج قبلی
- موقعیت نسبت به تایم‌فریم بالاتر
- موقعیت زمانی (روز، ساعت، جلسه معاملاتی)
را استخراج می‌کند.
"""

import pandas as pd
import numpy as np


def compute_location_context(df: pd.DataFrame,
                             swings: list,
                             bos_events: list,
                             wave_dna: pd.DataFrame) -> pd.DataFrame:
    """
    استخراج DNA مکان–زمان برای هر کندل.
    """

    out = df.copy()

    n = len(df)
    close = df["Close"].values
    time = df["Time"]

    # ---------------------------------------------------------
    # 1) فاصله تا آخرین سوینگ
    # ---------------------------------------------------------
    last_swing_idx = np.full(n, np.nan)
    last_swing_price = np.full(n, np.nan)

    sw_ptr = 0
    for i in range(n):
        while sw_ptr < len(swings) and swings[sw_ptr]["idx"] <= i:
            sw_ptr += 1
        if sw_ptr > 0:
            last_swing_idx[i] = swings[sw_ptr - 1]["idx"]
            last_swing_price[i] = swings[sw_ptr - 1]["price"]

    out["loc_last_swing_idx"] = last_swing_idx
    out["loc_last_swing_dist"] = i - last_swing_idx
    out["loc_last_swing_price"] = last_swing_price
    out["loc_last_swing_price_dist_pct"] = (close - last_swing_price) / last_swing_price

    # ---------------------------------------------------------
    # 2) فاصله تا آخرین BOS
    # ---------------------------------------------------------
    last_bos_idx = np.full(n, np.nan)
    last_bos_price = np.full(n, np.nan)
    last_bos_dir = np.full(n, None)

    bos_ptr = 0
    for i in range(n):
        while bos_ptr < len(bos_events) and bos_events[bos_ptr]["bos_idx"] <= i:
            bos_ptr += 1
        if bos_ptr > 0:
            ev = bos_events[bos_ptr - 1]
            last_bos_idx[i] = ev["bos_idx"]
            last_bos_price[i] = ev["broken_swing_price"]
            last_bos_dir[i] = ev["direction"]

    out["loc_last_bos_idx"] = last_bos_idx
    out["loc_last_bos_dist"] = i - last_bos_idx
    out["loc_last_bos_price"] = last_bos_price
    out["loc_last_bos_price_dist_pct"] = (close - last_bos_price) / last_bos_price
    out["loc_last_bos_dir"] = last_bos_dir

    # ---------------------------------------------------------
    # 3) موقعیت در موج (ابتدا، وسط، انتها)
    # ---------------------------------------------------------
    wave_pos = np.full(n, None)

    for _, w in wave_dna.iterrows():
        start = int(w["start_idx"])
        end = int(w["end_idx"])
        length = end - start + 1

        for i in range(start, end + 1):
            rel = (i - start) / length
            if rel < 0.33:
                wave_pos[i] = "wave_start"
            elif rel < 0.66:
                wave_pos[i] = "wave_middle"
            else:
                wave_pos[i] = "wave_end"

    out["loc_wave_position"] = wave_pos

    # ---------------------------------------------------------
    # 4) موقعیت نسبت به High/Low تاریخی
    # ---------------------------------------------------------
    out["loc_hist_high"] = df["High"].rolling(200).max()
    out["loc_hist_low"] = df["Low"].rolling(200).min()

    out["loc_hist_high_dist_pct"] = (close - out["loc_hist_high"]) / out["loc_hist_high"]
    out["loc_hist_low_dist_pct"] = (close - out["loc_hist_low"]) / out["loc_hist_low"]

    # ---------------------------------------------------------
    # 5) موقعیت نسبت به فیبوناچی موج قبلی
    # ---------------------------------------------------------
    fib_level = np.full(n, np.nan)

    for _, w in wave_dna.iterrows():
        start = int(w["start_idx"])
        end = int(w["end_idx"])
        high = df["High"].iloc[start:end + 1].max()
        low = df["Low"].iloc[start:end + 1].min()

        for i in range(end + 1, min(end + 50, n)):
            price = close[i]
            fib_level[i] = (price - low) / (high - low + 1e-9)

    out["loc_fibo_level"] = fib_level

    # ---------------------------------------------------------
    # 6) موقعیت زمانی (روز، ساعت، جلسه معاملاتی)
    # ---------------------------------------------------------
    out["loc_day_of_week"] = time.dt.dayofweek
    out["loc_hour"] = time.dt.hour

    session = []
    for h in out["loc_hour"]:
        if 0 <= h < 8:
            session.append("asia")
        elif 8 <= h < 16:
            session.append("europe")
        else:
            session.append("us")
    out["loc_session"] = session

    return out
