# -*- coding: utf-8 -*-
"""
اسکریپت مستقل بک‌تست + گزارش DNA فرمول capital_ratio
=======================================================
این اسکریپت کاملاً مستقله و نیازی به فایل دیگه‌ای غیر از داده‌های خام نداره.

نحوهٔ اجرا:
1) این فایل رو در یک پوشه بذار
2) سه فایل پارکت زیر رو *در همون پوشه* (کنار همین اسکریپت) بذار:
   - BTCUSDT_1h_part1_2020_2021.parquet
   - BTCUSDT_1h_part2_2022_2023.parquet
   - BTCUSDT_1h_part3_2024_2026.parquet
3) کتابخانه‌های لازم رو نصب کن (یک‌بار):
   pip install pandas numpy scipy pyarrow
4) اجرا کن:
   python full_dna_and_backtest.py

خروجی‌ها (کنار همین اسکریپت ساخته می‌شن):
   - dna_report.txt                  : گزارش کامل DNA و نرخ موفقیت فرمول
   - trades_baseline.csv              : لاگ تمام معاملات نسخهٔ پایه (کد زندهٔ فعلی)
   - trades_enhanced.csv              : لاگ تمام معاملات نسخهٔ نهایی (+فیلتر ورود +فالبک)
   - backtest_summary.txt             : جدول مقایسهٔ نهایی (train/test/equity curve)
"""

import os
import sys
import numpy as np
import pandas as pd
from scipy import stats

# ============================================================
# تنظیمات قابل‌تغییر
# ============================================================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILES = [
    "BTCUSDT_1h_part1_2020_2021.parquet",
    "BTCUSDT_1h_part2_2022_2023.parquet",
    "BTCUSDT_1h_part3_2024_2026.parquet",
]
TRAIN_END = pd.Timestamp("2024-01-01")   # مرز train/test -- دقیقاً مطابق کل تحقیقات قبلی

# --- پارامترهای استراتژی (دقیقاً مطابق engine/strategy.py کد زنده) ---
LOOKBACK = 20
COMPRESSION_TRAIL = 250
HOLD_BARS = 10
RR = 2.0
FEE = 0.0005          # فرض کارمزد تیکر ۰.۰۵٪ هر طرف
SLIP = 0.0002         # فرض اسلیپیج ۰.۰۲٪ هر طرف
RT_COST = 2 * (FEE + SLIP)
BODY_RATIO_MIN = 0.55
OPPOSING_WICK_MAX = 0.25
VOLUME_MULT_MIN = 1.2
RANGE_WIDTH_PCTL_MAX = 0.5
BAD_HOURS_UTC = {19, 20, 21, 0}
BAD_WEEKDAY = 5
H4_STRENGTH_REJECT_PCTL = 0.9
H4_STRENGTH_WINDOW = 500
WHALE_PERCENTILE = 0.95
STAIRCASE_TIERS = ((0.007, 0.90), (0.015, 0.93), (0.03, 0.96), (0.05, 0.97))

# --- پارامترهای افزودهٔ جدید ---
CR_ENTRY_PERCENTILE = 0.50   # حداقل صدک capital_ratio برای تأیید ورود
FALLBACK_STOP_PCT = 0.03     # سقف ضرر اضطراری (وقتی استاپ ساختاری خیلی گشاده‌ست)

# --- پارامترهای شبیه‌سازی حساب (equity curve) ---
LEVERAGE = 10
RISK_PER_TRADE_PCT = 0.02
START_EQUITY = 1000.0


def log(msg, f=None):
    print(msg)
    if f is not None:
        f.write(msg + "\n")


# ============================================================
# بخش ۱: بارگذاری داده
# ============================================================
def load_data():
    paths = [os.path.join(SCRIPT_DIR, fn) for fn in DATA_FILES]
    missing = [p for p in paths if not os.path.exists(p)]
    if missing:
        print("خطا: فایل(های) زیر کنار این اسکریپت پیدا نشدن:")
        for m in missing:
            print("  -", m)
        print("لطفاً فایل‌های پارکت دادهٔ ۱ساعتهٔ BTCUSDT رو کنار همین اسکریپت بذار.")
        sys.exit(1)
    dfs = [pd.read_parquet(p) for p in paths]
    full = pd.concat(dfs, ignore_index=True).sort_values("Time").reset_index(drop=True)
    full = full.drop_duplicates(subset="Time").reset_index(drop=True)
    return full


# ============================================================
# بخش ۲: فرمول capital_ratio (کاملاً causal - baseline فقط از Train ساخته می‌شه)
# ============================================================
def add_capital_ratio(df, train_end=TRAIN_END, vol_window=250):
    df = df.copy()
    df["useful_move_pct"] = (df["Close"] - df["Open"]).abs() / df["Open"] * 100
    df["delta_pct"] = (2 * df["TakerBuyBase"] / df["Volume"] - 1).abs()

    def rolling_pct_rank(s, window):
        def rank_last(x):
            return (x < x[-1]).sum() / (len(x) - 1) * 100 if len(x) > 1 else np.nan
        return s.rolling(window + 1, min_periods=max(20, window // 5)).apply(rank_last, raw=True)

    df["volume_pct"] = rolling_pct_rank(df["Volume"], vol_window)

    train_mask = df["Time"] < train_end
    train = df[train_mask].dropna(subset=["volume_pct", "delta_pct", "useful_move_pct"])

    vol_bins = np.quantile(train["volume_pct"], np.linspace(0, 1, 11))
    vol_bins[0], vol_bins[-1] = -np.inf, np.inf
    delta_bins = np.quantile(train["delta_pct"], np.linspace(0, 1, 11))
    delta_bins[0], delta_bins[-1] = -np.inf, np.inf

    df["vol_bin"] = pd.cut(df["volume_pct"], bins=vol_bins, labels=False)
    df["delta_bin"] = pd.cut(df["delta_pct"], bins=delta_bins, labels=False)

    train2 = df[train_mask].dropna(subset=["vol_bin", "delta_bin", "useful_move_pct"])
    baseline_table = train2.groupby(["vol_bin", "delta_bin"])["useful_move_pct"].mean()

    df["baseline"] = df.set_index(["vol_bin", "delta_bin"]).index.map(baseline_table)
    df["capital_ratio"] = df["useful_move_pct"] / df["baseline"]
    return df


# ============================================================
# بخش ۳: تشخیص شکست ساختار (فرکتال سوئینگ) + گزارش DNA/نرخ موفقیت
# ============================================================
def find_swings(df, left=2, right=2):
    highs = df["High"].values
    lows = df["Low"].values
    n = len(df)
    swing_high = np.zeros(n, dtype=bool)
    swing_low = np.zeros(n, dtype=bool)
    for i in range(left, n - right):
        wh = highs[i - left:i + right + 1]
        wl = lows[i - left:i + right + 1]
        if highs[i] == wh.max() and (wh == highs[i]).sum() == 1:
            swing_high[i] = True
        if lows[i] == wl.min() and (wl == lows[i]).sum() == 1:
            swing_low[i] = True
    return swing_high, swing_low


def build_trend_bank(df, left=2, right=2, min_len=5, follow_bars=20):
    swing_high, swing_low = find_swings(df, left, right)
    closes = df["Close"].values
    n = len(df)
    confirmed = []
    for i in range(n):
        if swing_high[i]:
            confirmed.append((i + right, "H", highs_at(df, i)))
        if swing_low[i]:
            confirmed.append((i + right, "L", lows_at(df, i)))
    confirmed.sort(key=lambda x: x[0])

    records = []
    trend_dir = None
    trend_start_idx = None
    invalidation_level = None
    pivot_ptr = 0
    active_L = None
    active_H = None

    for t in range(n):
        while pivot_ptr < len(confirmed) and confirmed[pivot_ptr][0] <= t:
            conf_t, typ, price = confirmed[pivot_ptr]
            orig_i = conf_t - right
            if typ == "H":
                active_H = (orig_i, price)
            else:
                active_L = (orig_i, price)
            pivot_ptr += 1

        if trend_dir is None:
            if active_L is not None and active_H is not None:
                if active_L[0] > active_H[0]:
                    trend_dir = "up"; trend_start_idx = active_L[0]; invalidation_level = active_L[1]
                else:
                    trend_dir = "down"; trend_start_idx = active_H[0]; invalidation_level = active_H[1]
            continue

        if trend_dir == "up" and active_L is not None and active_L[0] > trend_start_idx:
            invalidation_level = active_L[1]
        if trend_dir == "down" and active_H is not None and active_H[0] > trend_start_idx:
            invalidation_level = active_H[1]

        broke = (trend_dir == "up" and closes[t] < invalidation_level) or \
                (trend_dir == "down" and closes[t] > invalidation_level)

        if broke and (t - trend_start_idx) >= min_len:
            break_idx = t
            duration = break_idx - trend_start_idx
            fut_end = min(n, break_idx + follow_bars + 1)
            fut_close = closes[break_idx + 1:fut_end]
            if len(fut_close) < follow_bars:
                outcome = "undetermined"
            else:
                if trend_dir == "up":
                    prior_extreme = df["High"].values[trend_start_idx:break_idx + 1].max()
                    outcome = "correction" if fut_close.max() > prior_extreme else "regime_change"
                else:
                    prior_extreme = df["Low"].values[trend_start_idx:break_idx + 1].min()
                    outcome = "correction" if fut_close.min() < prior_extreme else "regime_change"

            records.append(dict(start_idx=trend_start_idx, start_time=df["Time"].iloc[trend_start_idx],
                                 direction=trend_dir, break_idx=break_idx, break_time=df["Time"].iloc[break_idx],
                                 duration=duration, outcome=outcome))

            trend_dir = "down" if trend_dir == "up" else "up"
            trend_start_idx = t
            if trend_dir == "up":
                active_L = (t, closes[t])
            else:
                active_H = (t, closes[t])

    return pd.DataFrame(records)


def highs_at(df, i):
    return df["High"].values[i]


def lows_at(df, i):
    return df["Low"].values[i]


def write_dna_report(df_cr, report_path):
    """
    این تابع گزارش کامل DNA رو می‌سازه: چند درصد شکست‌های ساختاری درست تشخیص داده می‌شن،
    و capital_ratio چقدر بین اصلاحیهٔ ساده (correction) و تغییر رژیم واقعی (regime_change) فرق می‌ذاره.
    """
    with open(report_path, "w", encoding="utf-8") as f:
        log("=" * 70, f)
        log("گزارش DNA -- نرخ موفقیت فرمول capital_ratio در شناسایی نوع میلهٔ شکست", f)
        log("=" * 70, f)

        bank = build_trend_bank(df_cr, min_len=5, follow_bars=20)
        bank["break_capital_ratio"] = bank["break_idx"].map(df_cr["capital_ratio"])
        n_total = len(bank)
        vc = bank["outcome"].value_counts()
        log(f"\nتعداد کل روند/شکست شناسایی‌شده: {n_total}", f)
        for k, v in vc.items():
            log(f"  {k:15s}: {v:5d}  ({v/n_total*100:.1f}%)", f)

        d = bank.dropna(subset=["break_capital_ratio"])
        d = d[d.outcome != "undetermined"]
        rc = d[d.outcome == "regime_change"]["break_capital_ratio"]
        cor = d[d.outcome == "correction"]["break_capital_ratio"]
        if len(rc) > 5 and len(cor) > 5:
            u, p = stats.mannwhitneyu(rc, cor, alternative="two-sided")
            log(f"\ncapital_ratio میانگین در correction : {cor.mean():.3f}", f)
            log(f"capital_ratio میانگین در regime_change: {rc.mean():.3f}", f)
            log(f"آزمون Mann-Whitney U -- p-value = {p:.6f}  "
                f"({'معنادار ✅' if p < 0.05 else 'غیرمعنادار ❌'})", f)

            # نرخ موفقیت به‌عنوان طبقه‌بند ساده: آستانهٔ میانه -> پیش‌بینی regime_change
            from sklearn.metrics import roc_auc_score
            y = (d["outcome"] == "regime_change").astype(int)
            x = d["break_capital_ratio"]
            try:
                auc = roc_auc_score(y, x)
                log(f"AUC (قدرت تفکیک‌کنندگی به‌عنوان طبقه‌بند دودویی): {auc:.3f}", f)
            except Exception:
                pass
            thr = d["break_capital_ratio"].median()
            pred_regime = (x > thr)
            acc = (pred_regime == y.astype(bool)).mean()
            log(f"نرخ موفقیت با قانون سادهٔ «بالای میانه = regime_change»: {acc*100:.1f}%", f)
            log(f"(برای مقایسه: اگه همیشه فقط بگیم regime_change، دقت پایه = {(y.mean()*100):.1f}%)", f)
        log("\nجمع‌بندی: این فرمول در سطح آماری/طبقه‌بندی جمعیتی سیگنال واقعی و معنادار داره،", f)
        log("اما این به معنای برتری خودکار در بک‌تست معاملاتی روی هر تایم‌فریم و هر استراتژی نیست --", f)
        log("عملکرد استراتژی به عوامل دیگه‌ای هم مثل کارمزد، کالیبراسیون استاپ/تارگت، و نویز طبیعی اون مقیاس زمانی وابسته‌ست.", f)
        log("=" * 70, f)


# ============================================================
# بخش ۴: مهندسی ویژگی برای استراتژی breakout+whale (مطابق engine/strategy.py)
# ============================================================
def engineer(df):
    d = df.copy()
    d["Range"] = d["High"] - d["Low"]
    d["Body"] = (d["Close"] - d["Open"]).abs()
    d["BodyRatio"] = np.where(d["Range"] > 0, d["Body"] / d["Range"], 0)
    upper = d["High"] - d[["Open", "Close"]].max(axis=1)
    lower = d[["Open", "Close"]].min(axis=1) - d["Low"]
    d["UpperShadowRatio"] = np.where(d["Range"] > 0, upper / d["Range"], 0)
    d["LowerShadowRatio"] = np.where(d["Range"] > 0, lower / d["Range"], 0)
    d["roll_high"] = d["High"].shift(1).rolling(LOOKBACK).max()
    d["roll_low"] = d["Low"].shift(1).rolling(LOOKBACK).min()
    d["avg_vol"] = d["Volume"].shift(1).rolling(LOOKBACK).mean()
    d["avg_range"] = d["Range"].shift(1).rolling(LOOKBACK).mean()
    d["trail_median_range"] = d["avg_range"].rolling(COMPRESSION_TRAIL, min_periods=COMPRESSION_TRAIL).median()
    d["range_width_pct"] = (d["roll_high"] - d["roll_low"]) / d["roll_low"]
    d["range_width_rank"] = d["range_width_pct"].rolling(COMPRESSION_TRAIL, min_periods=COMPRESSION_TRAIL).rank(pct=True)
    hour = d["Time"].dt.hour
    weekday = d["Time"].dt.weekday
    d["good_time_window"] = (~hour.isin(BAD_HOURS_UTC)) & (weekday != BAD_WEEKDAY)
    d["Delta"] = 2 * d["TakerBuyBase"] - d["Volume"]
    sell_vol = d["Volume"] - d["TakerBuyBase"]
    d["whale_buy_th"] = d["TakerBuyBase"].shift(1).rolling(COMPRESSION_TRAIL, min_periods=COMPRESSION_TRAIL).quantile(WHALE_PERCENTILE)
    d["whale_sell_th"] = sell_vol.shift(1).rolling(COMPRESSION_TRAIL, min_periods=COMPRESSION_TRAIL).quantile(WHALE_PERCENTILE)
    d["WhaleBuy"] = (d["TakerBuyBase"] > d["whale_buy_th"]) & (d["Delta"] > 0)
    d["WhaleSell"] = (sell_vol > d["whale_sell_th"]) & (d["Delta"] < 0)
    return d


def build_4h_context(df):
    h4 = df.set_index("Time")[["Open", "High", "Low", "Close"]].resample(
        "4h", label="right", closed="right").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    ema_fast = h4["Close"].ewm(span=10, adjust=False).mean()
    ema_slow = h4["Close"].ewm(span=30, adjust=False).mean()
    h4["trend_up"] = ema_fast > ema_slow
    h4["trend_down"] = ema_fast < ema_slow
    h4["trend_strength"] = (ema_fast - ema_slow).abs() / ema_slow
    mapped = h4.shift(1).reindex(df["Time"], method="ffill")
    mapped.index = df.index
    out = mapped[["trend_up", "trend_down"]].add_prefix("h4_")
    out["h4_strength_rank"] = mapped["trend_strength"].rolling(H4_STRENGTH_WINDOW, min_periods=H4_STRENGTH_WINDOW // 2).rank(pct=True)
    return out


def build_signals(dd):
    core_long = (
        (dd["Close"] > dd["roll_high"] * 1.001) & (dd["BodyRatio"] >= BODY_RATIO_MIN) &
        (dd["LowerShadowRatio"] <= OPPOSING_WICK_MAX) & (dd["Volume"] >= VOLUME_MULT_MIN * dd["avg_vol"]) &
        (dd["avg_range"] <= dd["trail_median_range"]) & (dd["range_width_rank"] <= RANGE_WIDTH_PCTL_MAX) & dd["good_time_window"]
    ).fillna(False)
    core_short = (
        (dd["Close"] < dd["roll_low"] * 0.999) & (dd["BodyRatio"] >= BODY_RATIO_MIN) &
        (dd["UpperShadowRatio"] <= OPPOSING_WICK_MAX) & (dd["Volume"] >= VOLUME_MULT_MIN * dd["avg_vol"]) &
        (dd["avg_range"] <= dd["trail_median_range"]) & (dd["range_width_rank"] <= RANGE_WIDTH_PCTL_MAX) & dd["good_time_window"]
    ).fillna(False)
    strong_opp = (dd["h4_strength_rank"] >= H4_STRENGTH_REJECT_PCTL).fillna(False)
    core_long = core_long & ~(dd["h4_trend_down"].fillna(False) & strong_opp)
    core_short = core_short & ~(dd["h4_trend_up"].fillna(False) & strong_opp)
    whale_long = dd["WhaleBuy"].fillna(False) & dd["h4_trend_up"].fillna(False) & dd["good_time_window"]
    whale_short = dd["WhaleSell"].fillna(False) & dd["h4_trend_down"].fillna(False) & dd["good_time_window"]
    dd["long_signal"] = core_long | whale_long
    dd["short_signal"] = core_short | whale_short
    return dd


# ============================================================
# بخش ۵: موتور بک‌تست (پایه و نسخهٔ نهایی)
# ============================================================
def run_backtest(dd, use_cr_filter, use_fallback):
    cr_valid = dd["capital_ratio"].dropna()
    cr_entry_min = cr_valid.quantile(CR_ENTRY_PERCENTILE)

    highs, lows, closes, opens = dd["High"].values, dd["Low"].values, dd["Close"].values, dd["Open"].values
    cr = dd["capital_ratio"].values
    roll_high, roll_low = dd["roll_high"].values, dd["roll_low"].values
    n = len(dd)
    i = LOOKBACK + COMPRESSION_TRAIL
    trades = []
    while i < n - 1:
        row = dd.iloc[i]
        take_long, take_short = bool(row["long_signal"]), bool(row["short_signal"])
        if use_cr_filter:
            crv = cr[i]
            if np.isnan(crv) or crv < cr_entry_min:
                take_long = take_short = False
        if not (take_long or take_short):
            i += 1
            continue
        direction = "long" if take_long else "short"
        entry_idx = i + 1
        entry_price = opens[entry_idx]
        stop0 = roll_low[entry_idx - 1] if direction == "long" else roll_high[entry_idx - 1]
        risk = (entry_price - stop0) if direction == "long" else (stop0 - entry_price)
        if risk <= 0:
            i = entry_idx
            continue
        if use_fallback:
            fb = entry_price * (1 - FALLBACK_STOP_PCT) if direction == "long" else entry_price * (1 + FALLBACK_STOP_PCT)
            stop0_eff = max(stop0, fb) if direction == "long" else min(stop0, fb)
        else:
            stop0_eff = stop0
        target = entry_price + RR * risk if direction == "long" else entry_price - RR * risk
        last = min(entry_idx + HOLD_BARS, n - 1)
        cur_stop = stop0_eff
        exit_idx, exit_price, reason = last, closes[last], "time-exit"
        for j in range(entry_idx, last + 1):
            hi, lo = highs[j], lows[j]
            fav = (hi - entry_price) / entry_price if direction == "long" else (entry_price - lo) / entry_price
            locked = 0.0
            for trig, lock_pct in STAIRCASE_TIERS:
                if fav >= trig:
                    locked = max(locked, lock_pct * fav)
            if locked > 0:
                trail = entry_price * (1 + locked) if direction == "long" else entry_price * (1 - locked)
                cur_stop = max(cur_stop, trail) if direction == "long" else min(cur_stop, trail)
            if direction == "long":
                if lo <= cur_stop:
                    exit_idx, exit_price, reason = j, cur_stop, ("staircase" if cur_stop != stop0_eff else "stop")
                    break
                if hi >= target:
                    exit_idx, exit_price, reason = j, target, "target"
                    break
            else:
                if hi >= cur_stop:
                    exit_idx, exit_price, reason = j, cur_stop, ("staircase" if cur_stop != stop0_eff else "stop")
                    break
                if lo <= target:
                    exit_idx, exit_price, reason = j, target, "target"
                    break
        ret = ((exit_price / entry_price) - 1 - RT_COST) if direction == "long" else ((entry_price / exit_price) - 1 - RT_COST)
        trades.append(dict(signal_time=dd["Time"].iat[i], entry_time=dd["Time"].iat[entry_idx], direction=direction,
                            entry_price=entry_price, exit_price=exit_price, exit_time=dd["Time"].iat[exit_idx],
                            exit_reason=reason, ret_pct=ret, stop0=stop0))
        i = exit_idx
    return pd.DataFrame(trades)


def pf_of(x):
    if len(x) == 0:
        return None
    w = x[x.ret_pct > 0].ret_pct.sum()
    l = -x[x.ret_pct <= 0].ret_pct.sum()
    return w / l if l > 0 else float("inf")


def summarize(trades, label):
    train = trades[trades.entry_time < TRAIN_END]
    test = trades[trades.entry_time >= TRAIN_END]
    return dict(
        method=label,
        n_train=len(train), pf_train=round(pf_of(train), 3) if len(train) else None,
        ret_train_pct=round(((1 + train.ret_pct).prod() - 1) * 100, 1) if len(train) else None,
        n_test=len(test), pf_test=round(pf_of(test), 3) if len(test) else None,
        ret_test_pct=round(((1 + test.ret_pct).prod() - 1) * 100, 1) if len(test) else None,
        win_rate_test=round((test.ret_pct > 0).mean() * 100, 1) if len(test) else None,
        max_dd_test=round(((1 + test.ret_pct).cumprod() / (1 + test.ret_pct).cumprod().cummax() - 1).min() * 100, 1) if len(test) else None,
    )


def simulate_equity(trades, label, f):
    t = trades[trades.entry_time >= TRAIN_END].sort_values("entry_time").reset_index(drop=True)
    equity = START_EQUITY
    curve = [equity]
    bankrupt = False
    for _, row in t.iterrows():
        if equity <= 0:
            bankrupt = True
            break
        stop_dist = abs(row["entry_price"] - row["stop0"])
        if stop_dist <= 0:
            continue
        risk_amount = equity * RISK_PER_TRADE_PCT
        size_base = risk_amount / stop_dist
        notional = size_base * row["entry_price"]
        max_notional = equity * LEVERAGE
        if notional > max_notional:
            size_base = max_notional / row["entry_price"]
        pnl = size_base * row["entry_price"] * row["ret_pct"]
        equity += pnl
        curve.append(equity)
    curve_s = pd.Series(curve)
    dd_pct = (curve_s / curve_s.cummax() - 1).min() * 100
    log(f"\n[{label}] لوریج={LEVERAGE}x ریسک={RISK_PER_TRADE_PCT*100:.0f}% شروع=${START_EQUITY:.0f}", f)
    log(f"  موجودی نهایی: ${equity:,.2f}  (بازده {(equity/START_EQUITY-1)*100:.1f}%)  لیکویید: {bankrupt}  حداکثر افت: {dd_pct:.1f}%", f)
    return equity


# ============================================================
# اجرای اصلی
# ============================================================
def main():
    print("در حال بارگذاری داده...")
    full = load_data()
    print(f"تعداد کندل ۱ساعته: {len(full)}  از {full['Time'].min()} تا {full['Time'].max()}")

    print("در حال محاسبهٔ capital_ratio (causal)...")
    df_cr = add_capital_ratio(full)

    dna_path = os.path.join(SCRIPT_DIR, "dna_report.txt")
    print("در حال ساخت گزارش DNA...")
    write_dna_report(df_cr, dna_path)
    print(f"گزارش DNA ذخیره شد: {dna_path}")

    print("در حال مهندسی ویژگی‌های استراتژی breakout+whale...")
    d = engineer(df_cr)
    h4 = build_4h_context(df_cr)
    dd = pd.concat([d, h4], axis=1)
    dd = build_signals(dd)

    print("در حال اجرای بک‌تست پایه (کد زندهٔ فعلی، بدون تغییر)...")
    t_base = run_backtest(dd, use_cr_filter=False, use_fallback=False)
    print("در حال اجرای بک‌تست نهایی (+فیلتر ورود capital_ratio +فالبک ۳٪)...")
    t_final = run_backtest(dd, use_cr_filter=True, use_fallback=True)

    t_base.to_csv(os.path.join(SCRIPT_DIR, "trades_baseline.csv"), index=False)
    t_final.to_csv(os.path.join(SCRIPT_DIR, "trades_enhanced.csv"), index=False)

    summary_path = os.path.join(SCRIPT_DIR, "backtest_summary.txt")
    with open(summary_path, "w", encoding="utf-8") as f:
        log("=" * 70, f)
        log("مقایسهٔ نهایی: پایه در برابر نسخهٔ ترکیبی", f)
        log("=" * 70, f)
        res = pd.DataFrame([summarize(t_base, "پایه (بدون تغییر)"), summarize(t_final, "نهایی (+فیلتر ورود +فالبک)")])
        log(res.to_string(index=False), f)
        log("\n--- شبیه‌سازی حساب واقعی (فقط دورهٔ Test، خارج از نمونه) ---", f)
        simulate_equity(t_base, "پایه", f)
        simulate_equity(t_final, "نهایی", f)

    print(f"\nخلاصهٔ بک‌تست ذخیره شد: {summary_path}")
    print(f"لاگ معاملات پایه: trades_baseline.csv")
    print(f"لاگ معاملات نهایی: trades_enhanced.csv")
    print("\nتمام. لطفاً محتوای dna_report.txt و backtest_summary.txt رو بررسی کن.")


if __name__ == "__main__":
    main()
