"""
main_backtest_parquet.py

Pipeline بک‌تست مخصوص داده‌های پارکت 1h
"""

import pandas as pd

from load_parquet_data import load_parquet_parts
from data_loader import normalize_ohlcv
from structure_engine import detect_fractal_swings, detect_bos_events
from dna_candle import compute_candle_dna
from dna_wave import compute_wave_dna
from dna_regime import classify_regime
from context_location import compute_location_context
from context_htf import compute_htf_context
from context_history_fibo import compute_history_fibo_context
from backtest_structural import run_backtest


def main():
    # ---------------------------------------------------------
    # 1) لود داده‌های پارکت
    # ---------------------------------------------------------
    df = load_parquet_parts([
        "BTCUSDT_1h_part1_2020_2021.parquet",
        "BTCUSDT_1h_part2_2022_2023.parquet",
        "BTCUSDT_1h_part3_2024_2026.parquet",
    ])

    df = normalize_ohlcv(df)

    # ---------------------------------------------------------
    # 2) ساختار قیمت
    # ---------------------------------------------------------
    swings = detect_fractal_swings(df)
    bos_events = detect_bos_events(df, swings)

    # ---------------------------------------------------------
    # 3) DNA کندل
    # ---------------------------------------------------------
    candle_dna = compute_candle_dna(df)

    # ---------------------------------------------------------
    # 4) DNA موج
    # ---------------------------------------------------------
    wave_dna = compute_wave_dna(df, swings)

    # ---------------------------------------------------------
    # 5) DNA رژیم
    # ---------------------------------------------------------
    regime_dna = classify_regime(candle_dna, wave_dna)

    # ---------------------------------------------------------
    # 6) کانتکست مکان–زمان
    # ---------------------------------------------------------
    loc_ctx = compute_location_context(df, swings, bos_events, wave_dna)

    # ---------------------------------------------------------
    # 7) کانتکست تاریخ + فیبوناچی
    # ---------------------------------------------------------
    hist_fibo_ctx = compute_history_fibo_context(df, wave_dna)

    # ---------------------------------------------------------
    # 8) اجرای بک‌تست
    # ---------------------------------------------------------
    trades, equity_curve = run_backtest(
        df=df,
        swings=swings,
        bos_events=bos_events,
        candle_dna=candle_dna,
        regime_dna=regime_dna,
        entry_min_bars=3,
        start_time=df["Time"].iloc[0],
        end_time=df["Time"].iloc[-1],
        initial_equity=10000.0
    )

    # ---------------------------------------------------------
    # 9) ذخیره خروجی
    # ---------------------------------------------------------
    trades.to_csv("backtest_trades.csv", index=False)
    equity_curve.to_csv("backtest_equity_curve.csv", index=False)

    print("Backtest completed.")
    print("Files saved: backtest_trades.csv, backtest_equity_curve.csv")


if __name__ == "__main__":
    main()
