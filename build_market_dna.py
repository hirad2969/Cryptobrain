import os
import glob
import pandas as pd
import numpy as np
from typing import List, Dict

def normalize_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    """
    نرمال‌سازی داده‌های OHLCV به فرم استاندارد جهت جلوگیری از عدم تطابق نام ستون‌ها.
    """
    out = pd.DataFrame()
    
    # شناسایی و استانداردسازی ستون زمان
    time_col = None
    for cand in ["Time", "time", "timestamp", "Timestamp", "Date", "date"]:
        if cand in df.columns:
            time_col = cand
            break
    if time_col is None:
        raise KeyError("ستون زمان (Time/Timestamp/Date) در داده‌ها پیدا نشد.")
    
    if df[time_col].dtype.kind in "iu":
        unit = "ns" if df[time_col].iloc[0] > 10**14 else "ms"
        out["Time"] = pd.to_datetime(df[time_col], unit=unit, utc=True)
    else:
        out["Time"] = pd.to_datetime(df[time_col], utc=True)

    # نگاشت قیمت‌ها و حجم معاملاتی
    out["Open"] = df["Open"] if "Open" in df.columns else df["open"]
    out["High"] = df["High"] if "High" in df.columns else df["high"]
    out["Low"] = df["Low"] if "Low" in df.columns else df["low"]
    out["Close"] = df["Close"] if "Close" in df.columns else df["close"]
    out["Volume"] = df["Volume"] if "Volume" in df.columns else df["volume"]

    # ستون‌های جریانات سفارشات (Order Flow / Taker Buy)
    out["QuoteVolume"] = df["QuoteVolume"] if "QuoteVolume" in df.columns else (out["Close"] * out["Volume"])
    out["Trades"] = df["Trades"] if "Trades" in df.columns else np.nan
    out["TakerBuyBase"] = df["TakerBuyBase"] if "TakerBuyBase" in df.columns else np.nan
    out["TakerBuyQuote"] = df["TakerBuyQuote"] if "TakerBuyQuote" in df.columns else np.nan

    return out.sort_values("Time").reset_index(drop=True)

def load_parquet_parts(file_paths: List[str]) -> pd.DataFrame:
    """
    بارگذاری و لود یکپارچه چند فایل پارکت
    """
    frames = []
    for fp in file_paths:
        if os.path.exists(fp):
            frames.append(pd.read_parquet(fp))
        else:
            print(f"هشدار: فایل {fp} پیدا نشد. صرف‌نظر شد.")
    if not frames:
        raise FileNotFoundError("هیچ فایل داده‌ای برای بارگذاری یافت نشد.")
    full_df = pd.concat(frames, ignore_index=True)
    return normalize_ohlcv(full_df)

def detect_fractal_swings(df: pd.DataFrame, k: int = 2) -> List[Dict]:
    """
    شناسایی سوینگ‌های فرکتال (k کندل قبل و بعد) بدون نگاه به آینده.
    تایید سوینگ در کندل (i + k) رخ می‌دهد.
    """
    highs = df["High"].values
    lows = df["Low"].values
    times = df["Time"].values
    n = len(df)
    swings = []

    for i in range(k, n - k):
        # بررسی سقف فرکتال
        if all(highs[i] > highs[i - j] for j in range(1, k + 1)) and \
           all(highs[i] >= highs[i + j] for j in range(1, k + 1)):
            swings.append({
                "idx": i,
                "confirm_idx": i + k,
                "type": "H",
                "price": highs[i],
                "time": times[i]
            })
        # بررسی کف فرکتال
        if all(lows[i] < lows[i - j] for j in range(1, k + 1)) and \
           all(lows[i] <= lows[i + j] for j in range(1, k + 1)):
            swings.append({
                "idx": i,
                "confirm_idx": i + k,
                "type": "L",
                "price": lows[i],
                "time": times[i]
            })
    return sorted(swings, key=lambda x: x["idx"])

def detect_zigzag_swings(df: pd.DataFrame, threshold_pct: float = 0.015) -> List[Dict]:
    """
    شناسایی سوینگ‌های زیگ‌زاگ بر اساس درصد تغییر قیمت
    """
    highs = df["High"].values
    lows = df["Low"].values
    times = df["Time"].values
    n = len(df)
    swings = []

    if n == 0:
        return swings

    trend = 0  # 1: صعودی, -1: نزولی
    last_h_idx, last_l_idx = 0, 0
    last_h_price, last_l_price = highs[0], lows[0]

    for i in range(1, n):
        if trend == 0:
            if highs[i] >= last_l_price * (1 + threshold_pct):
                trend = 1
                last_h_price = highs[i]
                last_h_idx = i
            elif lows[i] <= last_h_price * (1 - threshold_pct):
                trend = -1
                last_l_price = lows[i]
                last_l_idx = i
        elif trend == 1:
            if highs[i] > last_h_price:
                last_h_price = highs[i]
                last_h_idx = i
            elif lows[i] <= last_h_price * (1 - threshold_pct):
                swings.append({
                    "idx": last_h_idx,
                    "confirm_idx": i,
                    "type": "H",
                    "price": last_h_price,
                    "time": times[last_h_idx]
                })
                trend = -1
                last_l_price = lows[i]
                last_l_idx = i
        elif trend == -1:
            if lows[i] < last_l_price:
                last_l_price = lows[i]
                last_l_idx = i
            elif highs[i] >= last_l_price * (1 + threshold_pct):
                swings.append({
                    "idx": last_l_idx,
                    "confirm_idx": i,
                    "type": "L",
                    "price": last_l_price,
                    "time": times[last_l_idx]
                })
                trend = 1
                last_h_price = highs[i]
                last_h_idx = i

    return sorted(swings, key=lambda x: x["idx"])

def detect_bos_events(df: pd.DataFrame, swings: List[Dict]) -> List[Dict]:
    """
    تشخیص شکست ساختار قیمت (BOS) بر اساس بسته‌شدن کلوز کندل فوق/تحت سوینگ‌ها
    """
    closes = df["Close"].values
    n = len(df)
    bos_events = []
    
    last_h = None
    last_l = None
    
    for i in range(n):
        curr_swings = [s for s in swings if s["confirm_idx"] == i]
        for s in curr_swings:
            if s["type"] == "H":
                last_h = s["price"]
            elif s["type"] == "L":
                last_l = s["price"]
                
        if last_h is not None and closes[i] > last_h:
            bos_events.append({
                "bos_idx": i,
                "direction": "up",
                "broken_swing_price": last_h,
                "time": df["Time"].iat[i]
            })
            last_h = None
            
        elif last_l is not None and closes[i] < last_l:
            bos_events.append({
                "bos_idx": i,
                "direction": "down",
                "broken_swing_price": last_l,
                "time": df["Time"].iat[i]
            })
            last_l = None

    return bos_events

def map_structure_to_dataframe(df: pd.DataFrame, swings: List[Dict], bos_events: List[Dict]) -> pd.DataFrame:
    """
    نگاشت کامل داده‌های ساختاری (سقف/کف و BOS) روی سطر به سطر DataFrame
    بدون نگاه به آینده (Lookahead Bias).
    """
    out = pd.DataFrame(index=df.index)
    n = len(df)
    
    swing_high = np.full(n, np.nan)
    swing_low = np.full(n, np.nan)
    last_bos_dir = np.zeros(n, dtype=int)
    last_bos_price = np.full(n, np.nan)
    struct_trend = np.zeros(n, dtype=int)
    
    # نگاشت سوینگ‌ها
    for s in swings:
        c_idx = s["confirm_idx"]
        if c_idx < n:
            if s["type"] == "H":
                swing_high[c_idx:] = s["price"]
            elif s["type"] == "L":
                swing_low[c_idx:] = s["price"]

    # نگاشت BOSها
    for b in bos_events:
        b_idx = b["bos_idx"]
        if b_idx < n:
            dir_val = 1 if b["direction"] == "up" else -1
            last_bos_dir[b_idx:] = dir_val
            last_bos_price[b_idx:] = b["broken_swing_price"]
            struct_trend[b_idx:] = dir_val

    out["swing_high"] = swing_high
    out["swing_low"] = swing_low
    out["last_bos_direction"] = last_bos_dir
    out["last_bos_price"] = last_bos_price
    out["structure_trend"] = struct_trend

    # محاسبه فاصله‌های درصدی قیمت تا سقف و کف ساختاری
    closes = df["Close"].values
    out["dist_to_swing_high_pct"] = np.where(np.isnan(swing_high), np.nan, (swing_high - closes) / closes)
    out["dist_to_swing_low_pct"] = np.where(np.isnan(swing_low), np.nan, (closes - swing_low) / closes)

    return out

def compute_candle_dna(df: pd.DataFrame) -> pd.DataFrame:
    """
    محاسبه ویژگی‌های کندل به کندل (انرژی، استرس، دلتا و فشار)
    """
    out = pd.DataFrame(index=df.index)
    body = (df["Close"] - df["Open"]).abs()
    range_ = (df["High"] - df["Low"]).abs().replace(0, np.nan)
    
    out["dna_body_ratio"] = body / range_
    out["dna_energy"] = body * df["Volume"]
    
    upper_wick = df["High"] - df[["Open", "Close"]].max(axis=1)
    lower_wick = df[["Open", "Close"]].min(axis=1) - df["Low"]
    
    out["dna_upper_wick_ratio"] = upper_wick / range_
    out["dna_lower_wick_ratio"] = lower_wick / range_
    out["dna_stress"] = (upper_wick + lower_wick) / range_
    
    if "TakerBuyBase" in df.columns and not df["TakerBuyBase"].isna().all():
        buy = df["TakerBuyBase"].fillna(df["Volume"] * 0.5)
        sell = df["Volume"] - buy
        delta = buy - sell
        out["dna_delta"] = delta
        out["dna_delta_norm"] = delta / df["Volume"].replace(0, np.nan)
    else:
        out["dna_delta"] = 0.0
        out["dna_delta_norm"] = 0.0
        
    direction = np.sign(df["Close"] - df["Open"])
    out["dna_pressure"] = direction * out["dna_delta_norm"]
    out["dna_micro_vol"] = range_ / df["Close"].replace(0, np.nan)
    
    return out

def compute_compression_dna(df: pd.DataFrame, lookback: int = 20, trail: int = 250) -> pd.DataFrame:
    """
    استخراج ویژگی‌های فشرده‌سازی قیمت بر اساس استراتژی v4 (Compression Breakout)
    """
    out = pd.DataFrame(index=df.index)
    
    roll_high = df["High"].shift(1).rolling(lookback).max()
    roll_low = df["Low"].shift(1).rolling(lookback).min()
    avg_range = (df["High"] - df["Low"]).shift(1).rolling(lookback).mean()
    trail_median_range = avg_range.rolling(trail, min_periods=trail).median()
    
    range_width_pct = (roll_high - roll_low) / roll_low
    range_width_rank = range_width_pct.rolling(trail, min_periods=trail).rank(pct=True)

    out["comp_avg_range"] = avg_range
    out["comp_trail_median_range"] = trail_median_range
    out["comp_range_width_pct"] = range_width_pct
    out["comp_range_width_rank"] = range_width_rank
    out["comp_is_compressed"] = (avg_range <= trail_median_range) & (range_width_rank <= 0.5)
    
    # فیلتر ساعات معاملاتی و روزهای هفته (بر اساس UTC)
    times = pd.to_datetime(df["Time"])
    bad_hours = {19, 20, 21, 0}
    bad_weekday = 5  # شنبه
    out["good_time_window"] = (~times.dt.hour.isin(bad_hours)) & (times.dt.weekday != bad_weekday)
    
    return out

def compute_wave_dna(df: pd.DataFrame, swings: List[Dict]) -> pd.DataFrame:
    """
    استخراج مشخصات امواج قیمت بر اساس گام‌های بین سوینگ‌ها
    """
    waves = []
    close = df["Close"].values
    vol = df["Volume"].values
    time = df["Time"].values

    if len(swings) < 2:
        return pd.DataFrame()

    for i in range(len(swings) - 1):
        s1 = swings[i]
        s2 = swings[i + 1]
        start, end = s1["idx"], s2["idx"]

        if end <= start:
            continue

        segment_close = close[start:end + 1]
        segment_vol = vol[start:end + 1]
        
        wave_range = segment_close[-1] - segment_close[0]
        direction = np.sign(wave_range)
        duration = end - start + 1
        total_vol = segment_vol.sum()
        
        energy = np.sum(np.abs(np.diff(segment_close)) * segment_vol[1:]) if len(segment_close) > 1 else 0.0
        power = wave_range * energy
        micro_moves = np.abs(np.diff(segment_close)) if len(segment_close) > 1 else np.array([0])
        stress = micro_moves.sum() / (abs(wave_range) + 1e-9)
        volatility = np.std(segment_close) if len(segment_close) > 1 else 0.0
        slope = wave_range / duration

        waves.append({
            "start_idx": start,
            "end_idx": end,
            "start_time": time[start],
            "end_time": time[end],
            "range": wave_range,
            "direction": direction,
            "duration": duration,
            "total_vol": total_vol,
            "energy": energy,
            "power": power,
            "stress": stress,
            "volatility": volatility,
            "slope": slope
        })

    return pd.DataFrame(waves)

def classify_regime(candle_dna: pd.DataFrame, wave_dna: pd.DataFrame) -> pd.DataFrame:
    """
    طبقه‌بندی رژیم حرکتی بازار (روندی، انباشت/رنج، انفجاری)
    """
    out = pd.DataFrame(index=candle_dna.index)
    
    energy = candle_dna["dna_energy"].values
    pressure = candle_dna["dna_pressure"].values
    micro_vol = candle_dna["dna_micro_vol"].values
    delta_norm = candle_dna["dna_delta_norm"].values

    score = (
        0.45 * pressure +
        0.35 * np.tanh(energy / (np.nanmean(energy) + 1e-9)) +
        0.15 * np.tanh(delta_norm) +
        0.10 * np.tanh(micro_vol / (np.nanmean(micro_vol) + 1e-9))
    )
    
    out["regime_score"] = score
    out["regime_score_smooth"] = out["regime_score"].rolling(10, min_periods=1).mean()

    conditions = [
        out["regime_score_smooth"] >= 1.5,
        out["regime_score_smooth"] <= -1.5,
        out["regime_score_smooth"] >= 0.5,
        out["regime_score_smooth"] <= -0.5,
        out["regime_score_smooth"].abs() <= 0.2
    ]
    choices = ["explosive_up", "explosive_down", "uptrend", "downtrend", "range"]
    out["regime_label"] = np.select(conditions, choices, default="neutral")
    out["regime_shift"] = (out["regime_label"] != out["regime_label"].shift(1))

    return out

def compute_location_context(df: pd.DataFrame, swings: List[Dict], wave_dna: pd.DataFrame) -> pd.DataFrame:
    """
    محاسبه موقعیت مکانی کندل نسبت به جلسات معاملاتی و موقعیت درون موج
    """
    out = pd.DataFrame(index=df.index)
    n = len(df)
    times = pd.to_datetime(df["Time"])

    # 1. موقعیت زمانی و جلسات معاملاتی (Vectorized)
    out["loc_hour"] = times.dt.hour
    out["loc_day_of_week"] = times.dt.dayofweek
    
    session_conditions = [
        (out["loc_hour"] >= 0) & (out["loc_hour"] < 8),
        (out["loc_hour"] >= 8) & (out["loc_hour"] < 16)
    ]
    out["loc_session"] = np.select(session_conditions, ["asia", "europe"], default="us")

    # 2. موقعیت در موج
    wave_pos = np.full(n, "outside_wave", dtype=object)
    if not wave_dna.empty:
        for _, w in wave_dna.iterrows():
            start, end = int(w["start_idx"]), int(w["end_idx"])
            length = end - start + 1
            if length <= 0:
                continue
            for idx in range(start, min(end + 1, n)):
                rel = (idx - start) / length
                if rel < 0.33:
                    wave_pos[idx] = "wave_start"
                elif rel < 0.66:
                    wave_pos[idx] = "wave_middle"
                else:
                    wave_pos[idx] = "wave_end"
    out["loc_wave_position"] = wave_pos

    return out

def compute_history_fibo_context(df: pd.DataFrame, wave_dna: pd.DataFrame) -> pd.DataFrame:
    """
    استخراج سطوح تاریخی و نسبت‌های فیبوناچی موج قبلی
    """
    out = pd.DataFrame(index=df.index)
    close = df["Close"].values
    n = len(df)

    out["hist_high_200"] = df["High"].rolling(200, min_periods=10).max()
    out["hist_low_200"] = df["Low"].rolling(200, min_periods=10).min()
    out["hist_high_200_dist_pct"] = (close - out["hist_high_200"]) / out["hist_high_200"]
    out["hist_low_200_dist_pct"] = (close - out["hist_low_200"]) / out["hist_low_200"]

    # تعیین زون‌های مهم به روش برداری
    zone_conds = [
        out["hist_high_200_dist_pct"] > -0.01,
        out["hist_low_200_dist_pct"] < 0.01
    ]
    out["range_zone"] = np.select(zone_conds, ["near_hist_high_200", "near_hist_low_200"], default="middle_zone")

    # فیبوناچی موج قبلی
    fib_prev = np.full(n, np.nan)
    if not wave_dna.empty:
        for _, w in wave_dna.iterrows():
            start, end = int(w["start_idx"]), int(w["end_idx"])
            w_high = df["High"].iloc[start:end + 1].max()
            w_low = df["Low"].iloc[start:end + 1].min()
            denom = (w_high - w_low) + 1e-9

            for i in range(end + 1, min(end + 50, n)):
                fib_prev[i] = (close[i] - w_low) / denom

    out["fibo_prev_wave"] = fib_prev
    
    # برچسب‌گذاری فیبوناچی
    fib_conds = [
        out["fibo_prev_wave"] < 0.2,
        out["fibo_prev_wave"] < 0.382,
        out["fibo_prev_wave"] < 0.5,
        out["fibo_prev_wave"] < 0.618,
        out["fibo_prev_wave"] < 0.786
    ]
    fib_labels = ["fibo_0_20", "fibo_20_38", "fibo_38_50", "fibo_50_618", "fibo_618_786"]
    out["fibo_prev_label"] = np.select(fib_conds, fib_labels, default="fibo_786_100")

    return out

def compute_htf_context(ltf_df: pd.DataFrame) -> pd.DataFrame:
    """
    تولید خودکار داده ۴ساعته از ۱ساعته و استخراج کانتکست HTF بدون Lookahead Bias
    """
    htf = ltf_df.set_index("Time").resample("4h", label="right", closed="right").agg({
        "Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"
    }).dropna().reset_index()

    # نگاشت HTF به LTF
    htf_idx = np.searchsorted(htf["Time"].values, ltf_df["Time"].values, side="right") - 1
    htf_idx = np.clip(htf_idx, 0, len(htf) - 1)

    out = pd.DataFrame(index=ltf_df.index)
    htf_close = htf["Close"].iloc[htf_idx].values
    htf_high = htf["High"].iloc[htf_idx].values
    htf_low = htf["Low"].iloc[htf_idx].values

    out["htf_close"] = htf_close
    out["htf_high_dist_pct"] = (ltf_df["Close"].values - htf_high) / htf_high
    out["htf_low_dist_pct"] = (ltf_df["Close"].values - htf_low) / htf_low
    
    # میانگین متحرک جهت روند 4H
    ema_fast = htf["Close"].ewm(span=10).mean()
    ema_slow = htf["Close"].ewm(span=30).mean()
    htf_trend = np.where(ema_fast > ema_slow, "htf_bullish", "htf_bearish")
    out["htf_trend_regime"] = htf_trend[htf_idx]

    return out

def main():
    print("=" * 60)
    print("      استخراج جامع DNA بازار برای جفت‌ارز BTCUSDT (1H)     ")
    print("=" * 60)

    # مسیر فایل‌های داده ورودی در ویندوز
    data_files = [
        r"D:\trading\crypto_quantum_ecosystem\BTCUSDT_1h_part1_2020_2021.parquet",
        r"D:\trading\crypto_quantum_ecosystem\BTCUSDT_1h_part2_2022_2023.parquet",
        r"D:\trading\crypto_quantum_ecosystem\BTCUSDT_1h_part3_2024_2026.parquet",
    ]

    print("۱. در حال بارگذاری و استانداردسازی داده‌های ۱ساعته...")
    df = load_parquet_parts(data_files)
    print(f"   تعداد کل کندل‌ها: {len(df):,} | از {df['Time'].min()} تا {df['Time'].max()}")

    print("۲. استخراج سوینگ‌ها (فرکتال و زیگ‌زاگ) و شکست‌های ساختار (BOS)...")
    fractal_swings = detect_fractal_swings(df, k=2)
    zigzag_swings = detect_zigzag_swings(df, threshold_pct=0.015)
    bos_events = detect_bos_events(df, fractal_swings)
    print(f"   تعداد سوینگ‌های فرکتال: {len(fractal_swings):,} | زیگ‌زاگ: {len(zigzag_swings):,} | تعداد BOS: {len(bos_events):,}")

    print("۳. نگاشت کامل ساختار قیمت (Swing High/Low & BOS) به دیتافریم...")
    struct_dna = map_structure_to_dataframe(df, fractal_swings, bos_events)

    print("۴. استخراج ویژگی‌های کندل-دی‌ان‌ای (Candle DNA)...")
    candle_dna = compute_candle_dna(df)

    print("۵. استخراج ویژگی‌های فشرده‌سازی قیمت (Compression DNA)...")
    compression_dna = compute_compression_dna(df)

    print("۶. تحلیل امواج قیمت (Wave DNA)...")
    wave_dna = compute_wave_dna(df, fractal_swings)
    print(f"   تعداد امواج استخراج‌شده: {len(wave_dna):,}")

    print("۷. طبقه‌بندی رژیم حرکتی بازار (Regime Classification)...")
    regime_dna = classify_regime(candle_dna, wave_dna)

    print("۸. محاسبه کانتکست مکان–زمان و جلسات معاملاتی...")
    loc_ctx = compute_location_context(df, fractal_swings, wave_dna)

    print("۹. محاسبه سطوح تاریخی و نسبت‌های فیبوناچی...")
    hist_fibo_ctx = compute_history_fibo_context(df, wave_dna)

    print("۱۰. استخراج و نگاشت کانتکست تایم‌فریم بالاتر (4H HTF Context)...")
    htf_ctx = compute_htf_context(df)

    print("۱۱. ادغام تمامی لایه‌ها در دیتافریم جامع DNA...")
    dna_df = pd.concat([
        df,
        struct_dna,
        candle_dna,
        compression_dna,
        regime_dna,
        loc_ctx,
        hist_fibo_ctx,
        htf_ctx
    ], axis=1)

    output_path = r"D:\trading\crypto_quantum_ecosystem\BTCUSDT_1h_DNA.parquet"
    print(f"۱۲. ذخیره‌سازی خروجی نهایی در مسیر:\n    {output_path}")
    dna_df.to_parquet(output_path, index=False)
    
    print("\n[پایان موفقیت‌آمیز] فایل DNA جامع بازار آماده شد!")
    print(f"تعداد کل ستون‌های استخراج‌شده: {len(dna_df.columns)}")
    print("نمونه ستون‌های کلیدی DNA:")
    show_cols = [
        "Time", "Close", "swing_high", "swing_low", "last_bos_direction",
        "structure_trend", "comp_is_compressed", "regime_label", "loc_session", "htf_trend_regime"
    ]
    print(dna_df[show_cols].tail(5).to_string())

if __name__ == "__main__":
    main()