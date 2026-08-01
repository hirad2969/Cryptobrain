"""
runner_24_7.py

اجرای زنده 24/7 برای سیستم معاملاتی Trend DNA

وظایف:
- دریافت دادهٔ زنده (API یا فایل)
- تشخیص کندل بسته‌شده
- اجرای DNA کندل + موج + رژیم
- اجرای سیگنال زنده (live_signal_engine)
- مدیریت پوزیشن
- ذخیره وضعیت برای ریکاوری
- لاگ‌گیری کامل
"""

import time
import json
import pandas as pd
from typing import Optional, Dict

from data_loader import normalize_ohlcv
from structure_engine import detect_fractal_swings, detect_bos_events
from dna_candle import compute_candle_dna
from dna_wave import compute_wave_dna
from dna_regime import classify_regime
from live_signal_engine import generate_live_signal


# ---------------------------------------------------------
# 1) ذخیره و بازیابی پوزیشن برای ریکاوری
# ---------------------------------------------------------

POSITION_FILE = "current_position.json"

def save_position(position: Optional[Dict]):
    with open(POSITION_FILE, "w") as f:
        json.dump(position, f)

def load_position() -> Optional[Dict]:
    try:
        with open(POSITION_FILE, "r") as f:
            return json.load(f)
    except:
        return None


# ---------------------------------------------------------
# 2) اجرای زنده
# ---------------------------------------------------------

def run_live(api_fetch_func,
             sleep_seconds: int = 5):
    """
    اجرای زنده 24/7.

    ورودی:
    - api_fetch_func: تابعی که دادهٔ زنده را برمی‌گرداند (OHLCV)
    """

    print("Trend DNA Live Runner Started (24/7)...")

    position = load_position()
    df = pd.DataFrame()

    while True:
        try:
            # ---------------------------------------------------------
            # دریافت دادهٔ جدید
            # ---------------------------------------------------------
            new_df = api_fetch_func()

            # نرمال‌سازی
            new_df = normalize_ohlcv(new_df)

            # ادغام با دادهٔ قبلی
            df = pd.concat([df, new_df]).drop_duplicates("Time").sort_values("Time")

            # ---------------------------------------------------------
            # فقط وقتی کندل جدید بسته شد، تحلیل انجام می‌دهیم
            # ---------------------------------------------------------
            if len(df) < 50:
                time.sleep(sleep_seconds)
                continue

            i = len(df) - 1  # آخرین کندل بسته‌شده

            # ---------------------------------------------------------
            # استخراج ساختار
            # ---------------------------------------------------------
            swings = detect_fractal_swings(df)
            bos_events = detect_bos_events(df, swings)

            # ---------------------------------------------------------
            # استخراج DNA کندل
            # ---------------------------------------------------------
            candle_dna = compute_candle_dna(df)

            # ---------------------------------------------------------
            # استخراج DNA موج
            # ---------------------------------------------------------
            wave_dna = compute_wave_dna(df, swings)

            # ---------------------------------------------------------
            # استخراج DNA رژیم
            # ---------------------------------------------------------
            regime_dna = classify_regime(candle_dna, wave_dna)

            # ---------------------------------------------------------
            # تولید سیگنال زنده
            # ---------------------------------------------------------
            signal = generate_live_signal(
                i=i,
                df=df,
                swings=swings,
                bos_events=bos_events,
                candle_dna=candle_dna,
                wave_dna=wave_dna,
                regime_dna=regime_dna,
                position=position
            )

            # ---------------------------------------------------------
            # اجرای سیگنال
            # ---------------------------------------------------------
            if signal["signal"] == "long":
                position = {
                    "direction": "up",
                    "entry_price": signal["price"],
                    "entry_idx": i,
                    "entry_time": signal["time"],
                    "stop": signal["stop"],
                    "notional": 0,  # در نسخه بعدی محاسبه می‌شود
                    "entry_reason": signal["reason"]
                }
                save_position(position)
                print(f"[{signal['time']}] LONG → {signal['price']} ({signal['reason']})")

            elif signal["signal"] == "short":
                position = {
                    "direction": "down",
                    "entry_price": signal["price"],
                    "entry_idx": i,
                    "entry_time": signal["time"],
                    "stop": signal["stop"],
                    "notional": 0,
                    "entry_reason": signal["reason"]
                }
                save_position(position)
                print(f"[{signal['time']}] SHORT → {signal['price']} ({signal['reason']})")

            elif signal["signal"] == "exit":
                print(f"[{signal['time']}] EXIT → {signal['price']} ({signal['reason']})")
                position = None
                save_position(None)

            elif signal["signal"] == "hold":
                print(f"[{signal['time']}] HOLD → {signal['price']}")

            else:
                print(f"[{signal['time']}] NONE → {signal['price']}")

            # ---------------------------------------------------------
            # صبر برای کندل بعدی
            # ---------------------------------------------------------
            time.sleep(sleep_seconds)

        except Exception as e:
            print("ERROR:", e)
            time.sleep(3)
            continue
