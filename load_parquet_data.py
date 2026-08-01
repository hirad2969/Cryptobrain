"""
load_parquet_data.py

لود داده‌های پارکت 1h برای بک‌تست Trend DNA
سه فایل ۲ ساله را به هم وصل می‌کند و یک DataFrame واحد می‌سازد.
"""

import pandas as pd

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


def load_parquet_parts(paths: list[str]) -> pd.DataFrame:
    """
    لود سه فایل پارکت و اتصال آن‌ها به یک DataFrame واحد.
    """

    dfs = []

    for p in paths:
        df = pd.read_parquet(p)

        # اطمینان از وجود ستون‌ها
        missing = [c for c in COLUMNS if c not in df.columns]
        if missing:
            raise ValueError(f"ستون‌های زیر در فایل {p} وجود ندارند: {missing}")

        # تبدیل زمان
        df["Time"] = pd.to_datetime(df["Time"])

        dfs.append(df)

    # اتصال
    full = pd.concat(dfs).sort_values("Time").reset_index(drop=True)

    return full
