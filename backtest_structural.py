"""
backtest_structural.py

بک‌تست ساختاری + DNA برای سیستم معاملاتی Trend DNA

این ماژول:
- ورود بر اساس BOS + دوام سطح
- خروج بر اساس شکست ساختار یا تغییر رژیم
- مدیریت پوزیشن بر اساس سوینگ‌ها
- استفاده از DNA کندل‌ها و موج‌ها برای فیلتر ورود/خروج
- کاملاً causal (بدون نگاه به آینده)
"""

import pandas as pd
import numpy as np
from typing import List, Dict


LEVERAGE = 20
RISK_PER_TRADE = 0.03
TAKER_FEE = 0.0005


def run_backtest(df: pd.DataFrame,
                 swings: List[Dict],
                 bos_events: List[Dict],
                 candle_dna: pd.DataFrame,
                 regime_dna: pd.DataFrame,
                 entry_min_bars: int,
                 start_time: pd.Timestamp,
                 end_time: pd.Timestamp,
                 initial_equity: float = 10000.0):

    equity = initial_equity
    equity_curve = []
    trades = []
    position = None

    close = df["Close"].values
    n = len(df)

    # سوینگ‌های تأیید شده
    swings_sorted = sorted(swings, key=lambda s: s.get("confirm_idx", s["idx"]))
    sw_ptr = 0
    confirmed_swings: List[Dict] = []

    # BOS مرتب‌شده
    bos_sorted = sorted(bos_events, key=lambda e: e["bos_idx"])
    bos_ptr = 0

    def mark_to_market(i: int) -> float:
        if position is None:
            return equity
        if position["direction"] == "up":
            pnl = (close[i] - position["entry_price"]) / position["entry_price"] * position["notional"]
        else:
            pnl = (position["entry_price"] - close[i]) / position["entry_price"] * position["notional"]
        return equity + pnl

    for i in range(n):
        t = df["Time"].iloc[i]

        # زمان شروع/پایان بک‌تست
        if t < start_time:
            equity_curve.append({"time": t, "equity": equity})
            continue
        if t >= end_time:
            break

        # ---------------------------------------------------------
        # 1) آپدیت سوینگ‌های تأیید شده
        # ---------------------------------------------------------
        while sw_ptr < len(swings_sorted) and swings_sorted[sw_ptr].get("confirm_idx", swings_sorted[sw_ptr]["idx"]) <= i:
            confirmed_swings.append(swings_sorted[sw_ptr])
            sw_ptr += 1

        # ---------------------------------------------------------
        # 2) خروج بر اساس تغییر رژیم
        # ---------------------------------------------------------
        if position is not None:
            if regime_dna["regime_shift"].iloc[i]:
                exit_price = close[i]
                pnl = (exit_price - position["entry_price"]) / position["entry_price"] * position["notional"] \
                    if position["direction"] == "up" else \
                    (position["entry_price"] - exit_price) / position["entry_price"] * position["notional"]

                fee = (position["notional"] * 2) * TAKER_FEE
                equity += pnl - fee

                trades.append({
                    **position,
                    "exit_idx": i,
                    "exit_time": t,
                    "exit_price": exit_price,
                    "pnl": pnl - fee,
                    "exit_reason": "regime_shift"
                })

                position = None

        # ---------------------------------------------------------
        # 3) خروج بر اساس شکست ساختار (سوینگ)
        # ---------------------------------------------------------
        if position is not None:
            if position["direction"] == "up":
                last_sl = next((s for s in reversed(confirmed_swings)
                                if s["type"] == "L" and s["idx"] > position["entry_idx"]), None)
                if last_sl is not None and last_sl["price"] > position["stop"]:
                    position["stop"] = last_sl["price"]

                if close[i] < position["stop"]:
                    exit_price = position["stop"]
                    pnl = (exit_price - position["entry_price"]) / position["entry_price"] * position["notional"]
                    fee = (position["notional"] * 2) * TAKER_FEE
                    equity += pnl - fee

                    trades.append({
                        **position,
                        "exit_idx": i,
                        "exit_time": t,
                        "exit_price": exit_price,
                        "pnl": pnl - fee,
                        "exit_reason": "structural_break"
                    })

                    position = None

            else:
                last_sh = next((s for s in reversed(confirmed_swings)
                                if s["type"] == "H" and s["idx"] > position["entry_idx"]), None)
                if last_sh is not None and last_sh["price"] < position["stop"]:
                    position["stop"] = last_sh["price"]

                if close[i] > position["stop"]:
                    exit_price = position["stop"]
                    pnl = (position["entry_price"] - exit_price) / position["entry_price"] * position["notional"]
                    fee = (position["notional"] * 2) * TAKER_FEE
                    equity += pnl - fee

                    trades.append({
                        **position,
                        "exit_idx": i,
                        "exit_time": t,
                        "exit_price": exit_price,
                        "pnl": pnl - fee,
                        "exit_reason": "structural_break"
                    })

                    position = None

        # ---------------------------------------------------------
        # 4) ورود بر اساس BOS + فیلتر DNA
        # ---------------------------------------------------------
        while bos_ptr < len(bos_sorted) and bos_sorted[bos_ptr]["bos_idx"] < i:
            bos_ptr += 1

        if bos_ptr < len(bos_sorted) and bos_sorted[bos_ptr]["bos_idx"] == i and position is None:
            ev = bos_sorted[bos_ptr]
            bars_since = ev["bos_idx"] - ev["broken_swing_idx"]

            if bars_since >= entry_min_bars:
                # فیلتر DNA کندل‌ها
                if candle_dna["dna_energy"].iloc[i] < candle_dna["dna_energy"].rolling(20).mean().iloc[i]:
                    continue  # انرژی کم → ورود ممنوع

                if abs(candle_dna["dna_pressure"].iloc[i]) < 0.1:
                    continue  # فشار کم → ورود ممنوع

                entry_price = close[i]
                stop = ev["invalidation_level"]

                risk_dist_pct = abs(entry_price - stop) / entry_price
                if risk_dist_pct > 0:
                    risk_amount = equity * RISK_PER_TRADE
                    notional = min(risk_amount / risk_dist_pct, equity * LEVERAGE)

                    entry_fee = notional * TAKER_FEE
                    equity -= entry_fee

                    position = {
                        "direction": ev["direction"],
                        "entry_price": entry_price,
                        "entry_idx": i,
                        "entry_time": t,
                        "stop": stop,
                        "notional": notional,
                        "risk_dist_pct": risk_dist_pct,
                        "bars_since_broken_swing": bars_since,
                        "entry_reason": "bos_dna"
                    }

        # ---------------------------------------------------------
        # 5) ذخیره equity curve
        # ---------------------------------------------------------
        equity_curve.append({"time": t, "equity": mark_to_market(i)})

    return pd.DataFrame(trades), pd.DataFrame(equity_curve)
