"""
api_fetch_binance.py

دریافت دادهٔ زنده از API بایننس برای سیستم معاملاتی Trend DNA

این ماژول:
- دادهٔ OHLCV را از بایننس دریافت می‌کند
- آن را به فرمت استاندارد پروژه تبدیل می‌کند
- برای runner_24_7 آماده می‌کند
"""

import requests
import pandas as pd
import time


BINANCE_URL = "https://api.binance.com/api/v3/klines"


def fetch_binance_ohlcv(symbol: str = "BTCUSDT",
                        interval: str = "1h",
                        limit: int = 200) -> pd.DataFrame:
    """
    دریافت دادهٔ OHLCV از بایننس.
    """

    params = {
        "symbol": symbol,
        "interval": interval,
        "limit": limit
    }

    try:
        r = requests.get(BINANCE_URL, params=params, timeout=10)
        r.raise_for_status()
        raw = r.json()

        # تبدیل به DataFrame
        df = pd.DataFrame(raw, columns=[
            "OpenTime",
            "Open",
            "High",
            "Low",
            "Close",
            "Volume",
            "CloseTime",
            "QuoteVolume",
            "Trades",
            "TakerBuyBase",
            "TakerBuyQuote",
            "Ignore"
        ])

        # تبدیل زمان
        df["Time"] = pd.to_datetime(df["CloseTime"], unit="ms")

        # حذف ستون‌های اضافی
        df = df[[
            "Time",
            "Open",
            "High",
            "Low",
            "Close",
            "Volume",
            "QuoteVolume",
            "Trades",
            "TakerBuyBase",
            "TakerBuyQuote"
        ]]

        # تبدیل به float
        df = df.astype({
            "Open": float,
            "High": float,
            "Low": float,
            "Close": float,
            "Volume": float,
            "QuoteVolume": float,
            "Trades": float,
            "TakerBuyBase": float,
            "TakerBuyQuote": float,
        })

        return df

    except Exception as e:
        print("Binance API Error:", e)
        time.sleep(3)
        return pd.DataFrame()
