"""
data_loader.py

ماژول لود داده برای سیستم معاملاتی Trend DNA
این ماژول داده‌های OHLCV + Order Flow را از فرمت‌های parquet/csv لود کرده
و به فرم استاندارد زیر تبدیل می‌کند:

COLUMNS = [
    "Time",
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
    "QuoteVolume",
    "Trades",
    "TakerBuyBase",
    "TakerBuyQuote",
]

این ماژول کاملاً سازگار با فایل‌های:
- BTCUSDT_1h_part1_2020_2021.parquet
- BTCUSDT_1h_part2_2022_2023.parquet
- BTCUSDT_1h_part3_2024_2026.parquet
"""

import pandas as pd
import numpy as np


REQUIRED_COLS = [
    "Time",
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
    "QuoteVolume",
    "Trades",
    "TakerBuyBase",
    "TakerBuyQuote",
]


def _pick(df, *names):
    """انتخاب اولین نام موجود از بین چند گزینه."""
    for n in names:
        if n in df.columns:
            return df[n]
    raise KeyError(f"ستون‌های مورد انتظار یافت نشدند: {names}")


def normalize_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    """
    نرمال‌سازی داده به فرم استاندارد.
    اگر ستونی وجود نداشت، مقدار NaN قرار داده می‌شود.
    """

    out = pd.DataFrame()

    # --- Time ---
    time_col = None
    for cand in ["Time", "time", "timestamp", "Timestamp", "Date", "date"]:
        if cand in df.columns:
            time_col = cand
            break
    if time_col is None:
        raise KeyError("ستون زمان (Time/timestamp/Date) یافت نشد.")
    out["Time"] = pd.to_datetime(df[time_col])

    # --- OHLC ---
    out["Open"] = _pick(df, "Open", "open")
    out["High"] = _pick(df, "High", "high")
    out["Low"] = _pick(df, "Low", "low")
    out["Close"] = _pick(df, "Close", "close")

    # --- Volume ---
    out["Volume"] = _pick(df, "Volume", "volume")

    # --- QuoteVolume ---
    if "QuoteVolume" in df.columns:
        out["QuoteVolume"] = df["QuoteVolume"]
    elif "quoteVolume" in df.columns:
        out["QuoteVolume"] = df["quoteVolume"]
    else:
        # اگر نبود، از Close * Volume می‌سازیم
        out["QuoteVolume"] = out["Close"] * out["Volume"]

    # --- Trades ---
    out["Trades"] = df["Trades"] if "Trades" in df.columns else np.nan

    # --- TakerBuyBase ---
    out["TakerBuyBase"] = df["TakerBuyBase"] if "TakerBuyBase" in df.columns else np.nan

    # --- TakerBuyQuote ---
    out["TakerBuyQuote"] = df["TakerBuyQuote"] if "TakerBuyQuote" in df.columns else np.nan

    # --- مرتب‌سازی زمانی ---
    out = out.sort_values("Time").reset_index(drop=True)

    # --- بررسی ستون‌های ضروری ---
    for col in REQUIRED_COLS:
        if col not in out.columns:
            raise KeyError(f"ستون ضروری '{col}' در داده نهایی وجود ندارد.")

    return out


def load_data_any(path: str) -> pd.DataFrame:
    """
    لود داده از parquet یا csv و نرمال‌سازی آن.
    """
    if path.endswith(".parquet"):
        df = pd.read_parquet(path)
    elif path.endswith(".csv"):
        df = pd.read_csv(path)
    else:
        raise ValueError("فقط فرمت‌های parquet/csv پشتیبانی می‌شوند.")

    return normalize_ohlcv(df)
