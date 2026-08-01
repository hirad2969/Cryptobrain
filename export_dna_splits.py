"""
export_dna_splits.py

خروجی DNA بزرگ را به چند فایل CSV کوچک تبدیل می‌کند
تا بتوانی محتوا را در چت ارسال کنی.
"""

import pandas as pd

def main():
    dna = pd.read_parquet("BTCUSDT_1h_DNA.parquet")

    # 1) DNA کندل
    candle_cols = [c for c in dna.columns if c.startswith("dna_") and "wave" not in c]
    dna[candle_cols].head(500).to_csv("dna_candle_sample.csv", index=False)

    # 2) DNA موج
    wave_cols = [c for c in dna.columns if "wave" in c]
    dna[wave_cols].head(500).to_csv("dna_wave_sample.csv", index=False)

    # 3) DNA رژیم
    regime_cols = [c for c in dna.columns if "regime" in c]
    dna[regime_cols].head(500).to_csv("dna_regime_sample.csv", index=False)

    # 4) DNA مکان–زمان
    loc_cols = [c for c in dna.columns if "loc_" in c]
    dna[loc_cols].head(500).to_csv("dna_location_sample.csv", index=False)

    # 5) DNA تاریخ/فیبو
    hist_cols = [c for c in dna.columns if "hist_" in c or "fibo" in c]
    dna[hist_cols].head(500).to_csv("dna_history_fibo_sample.csv", index=False)

    print("DNA samples exported as CSV files.")

if __name__ == "__main__":
    main()
