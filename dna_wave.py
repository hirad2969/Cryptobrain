"""
dna_wave.py

استخراج DNA موج‌ها برای سیستم معاملاتی Trend DNA

این ماژول ویژگی‌های رفتاری موج‌ها را استخراج می‌کند:
- انرژی موج (Energy)
- قدرت موج (Power)
- استرس موج (Stress)
- مدت موج (Duration)
- حجم موج (Total Volume)
- دامنه موج (Range)
- جهت موج (Direction)
- شیب موج (Slope)
- نوسان موج (Volatility)
- فشار موج (Wave Pressure)
- دلتا موج (Wave Delta)
- موقعیت موج نسبت به BOS (در نسخه بعدی تکمیل می‌شود)
- موقعیت موج نسبت به تایم‌فریم بالاتر (در نسخه بعدی تکمیل می‌شود)
- موقعیت موج نسبت به فیبوناچی (در نسخه بعدی تکمیل می‌شود)
- موقعیت موج نسبت به سطوح تاریخی (در نسخه بعدی تکمیل می‌شود)

این DNA پایهٔ تشخیص:
- موج‌های انفجاری
- موج‌های اصلاحی
- موج‌های برگشتی
- موج‌های روندی
- موج‌های تغییر رژیم
است.
"""

import pandas as pd
import numpy as np
from typing import List, Dict


def compute_wave_dna(df: pd.DataFrame, swings: List[Dict]) -> pd.DataFrame:
    """
    استخراج DNA موج‌ها بر اساس سوینگ‌ها.
    هر موج = فاصله بین دو سوینگ متوالی.
    """

    waves = []

    close = df["Close"].values
    vol = df["Volume"].values
    time = df["Time"].values

    # اگر سوینگ کمتر از 2 باشد، موجی وجود ندارد
    if len(swings) < 2:
        return pd.DataFrame()

    for i in range(len(swings) - 1):
        s1 = swings[i]
        s2 = swings[i + 1]

        start = s1["idx"]
        end = s2["idx"]

        if end <= start:
            continue

        # بخش موج
        segment_close = close[start:end + 1]
        segment_vol = vol[start:end + 1]
        segment_time = time[start:end + 1]

        # ---------------------------------------------------------
        # 1) دامنه موج (Range)
        # ---------------------------------------------------------
        wave_range = segment_close[-1] - segment_close[0]

        # ---------------------------------------------------------
        # 2) جهت موج (Direction)
        # ---------------------------------------------------------
        direction = np.sign(wave_range)

        # ---------------------------------------------------------
        # 3) مدت موج (Duration)
        # ---------------------------------------------------------
        duration = end - start + 1

        # ---------------------------------------------------------
        # 4) حجم موج (Total Volume)
        # ---------------------------------------------------------
        total_vol = segment_vol.sum()

        # ---------------------------------------------------------
        # 5) انرژی موج (Energy)
        # ---------------------------------------------------------
        # انرژی موج = مجموع |Δقیمت| * حجم
        energy = np.sum(np.abs(np.diff(segment_close)) * segment_vol[1:])

        # ---------------------------------------------------------
        # 6) قدرت موج (Power)
        # ---------------------------------------------------------
        # قدرت = دامنه موج * انرژی موج
        power = wave_range * energy

        # ---------------------------------------------------------
        # 7) استرس موج (Stress)
        # ---------------------------------------------------------
        # استرس = مجموع نوسان‌های کوچک / دامنه کلی
        micro_moves = np.abs(np.diff(segment_close))
        stress = micro_moves.sum() / (abs(wave_range) + 1e-9)

        # ---------------------------------------------------------
        # 8) نوسان موج (Volatility)
        # ---------------------------------------------------------
        volatility = np.std(segment_close)

        # ---------------------------------------------------------
        # 9) شیب موج (Slope)
        # ---------------------------------------------------------
        slope = wave_range / duration

        # ---------------------------------------------------------
        # 10) دلتا موج (Wave Delta)
        # ---------------------------------------------------------
        if "TakerBuyBase" in df.columns and not df["TakerBuyBase"].isna().all():
            buy = df["TakerBuyBase"].values[start:end + 1]
            sell = segment_vol - buy
            delta = buy.sum() - sell.sum()
        else:
            delta = np.nan

        # ---------------------------------------------------------
        # 11) فشار موج (Wave Pressure)
        # ---------------------------------------------------------
        # فشار = جهت موج * دلتا
        wave_pressure = direction * delta if not np.isnan(delta) else np.nan

        # ---------------------------------------------------------
        # ذخیره موج
        # ---------------------------------------------------------
        waves.append({
            "start_idx": start,
            "end_idx": end,
            "start_time": segment_time[0],
            "end_time": segment_time[-1],

            "range": wave_range,
            "direction": direction,
            "duration": duration,
            "total_vol": total_vol,

            "energy": energy,
            "power": power,
            "stress": stress,
            "volatility": volatility,
            "slope": slope,

            "delta": delta,
            "wave_pressure": wave_pressure,

            # موقعیت‌های مکانی–زمانی در نسخه بعدی تکمیل می‌شود
            "loc_bos_dist": np.nan,
            "loc_fibo": np.nan,
            "loc_htf": np.nan,
            "loc_history": np.nan,
        })

    return pd.DataFrame(waves)
