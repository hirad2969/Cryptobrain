"""
dna_candle.py

استخراج DNA فردی کندل‌ها برای سیستم معاملاتی Trend DNA

این ماژول ویژگی‌های رفتاری کندل را استخراج می‌کند:
- قدرت کندل (Body Ratio)
- انرژی کندل (Energy)
- استرس کندل (Wick Stress)
- فشار واقعی (Real Pressure)
- دلتا واقعی (Delta)
- نوسان میکرو (Micro Volatility)
- سایه‌ها (Upper/Lower Wick Ratio)
- موقعیت زمانی (Day, Hour)
- موقعیت مکانی نسبت به سوینگ‌ها (در نسخه بعدی موج‌ها اضافه می‌شود)

این DNA پایهٔ تشخیص:
- میله‌های شروع روند
- میله‌های انفجار قیمتی
- میله‌های اصلاحیه
- میله‌های برگشتی
- میله‌های تغییر رژیم
است.
"""

import pandas as pd
import numpy as np


def compute_candle_dna(df: pd.DataFrame) -> pd.DataFrame:
    """
    استخراج DNA فردی کندل‌ها.
    """

    out = df.copy()

    # ---------------------------------------------------------
    # 1) قدرت کندل (Body Ratio)
    # ---------------------------------------------------------
    body = (out["Close"] - out["Open"]).abs()
    range_ = (out["High"] - out["Low"]).abs().replace(0, np.nan)
    out["dna_body_ratio"] = body / range_

    # ---------------------------------------------------------
    # 2) انرژی کندل (Energy = Body * Volume)
    # ---------------------------------------------------------
    out["dna_energy"] = body * out["Volume"]

    # ---------------------------------------------------------
    # 3) سایه‌ها و استرس کندل
    # ---------------------------------------------------------
    upper_wick = out["High"] - out[["Open", "Close"]].max(axis=1)
    lower_wick = out[["Open", "Close"]].min(axis=1) - out["Low"]

    out["dna_upper_wick_ratio"] = upper_wick / range_
    out["dna_lower_wick_ratio"] = lower_wick / range_

    # استرس کندل = نسبت مجموع سایه‌ها به دامنه
    out["dna_stress"] = (upper_wick + lower_wick) / range_

    # ---------------------------------------------------------
    # 4) دلتا واقعی (Real Delta)
    # ---------------------------------------------------------
    if "TakerBuyBase" in out.columns and not out["TakerBuyBase"].isna().all():
        buy = out["TakerBuyBase"]
        sell = out["Volume"] - buy
        delta = buy - sell
        out["dna_delta"] = delta
        out["dna_delta_norm"] = delta / out["Volume"].replace(0, np.nan)
    else:
        out["dna_delta"] = np.nan
        out["dna_delta_norm"] = np.nan

    # ---------------------------------------------------------
    # 5) فشار واقعی (Real Pressure)
    # ---------------------------------------------------------
    # فشار = جهت کندل * دلتا نرمال‌شده
    direction = np.sign(out["Close"] - out["Open"])
    out["dna_pressure"] = direction * out["dna_delta_norm"]

    # ---------------------------------------------------------
    # 6) نوسان میکرو (Micro Volatility)
    # ---------------------------------------------------------
    out["dna_micro_vol"] = range_ / out["Close"].replace(0, np.nan)

    # ---------------------------------------------------------
    # 7) موقعیت زمانی (Day of Week, Hour)
    # ---------------------------------------------------------
    out["dna_day_of_week"] = out["Time"].dt.dayofweek
    out["dna_hour"] = out["Time"].dt.hour

    # ---------------------------------------------------------
    # 8) موقعیت مکانی نسبت به سوینگ‌ها (در نسخه موج‌ها کامل می‌شود)
    # ---------------------------------------------------------
    # فعلاً فقط placeholder
    out["dna_loc_swing_dist"] = np.nan

    return out
