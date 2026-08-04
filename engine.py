#!/usr/bin/env python3
"""
موتور تشخیص سیگنال — سیستم اصلاح vs تغییر روند V3 (فریز شده)
"""
import numpy as np
import pandas as pd


class CorrectionReversalEngine:
    """موتور تشخیص اصلاح vs تغییر روند برای داده زنده"""

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.n = len(df)
        self._compute_indicators()
        self._detect_swings()
        self._detect_bos()
        self._detect_counter_moves()

    def _compute_indicators(self):
        """محاسبه اندیکاتورها"""
        df = self.df
        if "TakerBuyBase" not in df.columns:
            df["TakerBuyBase"] = df["Volume"] * 0.5
        for span in [20, 50, 100, 200]:
            df[f"EMA{span}"] = df["Close"].ewm(span=span).mean()
        df["trend_st"] = np.where(df["EMA20"] > df["EMA50"], 1, -1)
        df["trend_mt"] = np.where(df["EMA50"] > df["EMA200"], 1, -1)
        df["trend_lt"] = np.where(df["EMA200"] > df["EMA200"].shift(50), 1,
                          np.where(df["EMA200"] < df["EMA200"].shift(50), -1, 0))
        df["primary_trend"] = np.sign(0.5 * df["trend_lt"] + 0.3 * df["trend_mt"] + 0.2 * df["trend_st"]).astype(int)
        trend_alignment = (df["trend_st"] == df["trend_lt"]).astype(int) + (df["trend_mt"] == df["trend_lt"]).astype(int)
        df["trend_strength"] = (trend_alignment / 2 * 100).clip(0, 100)
        df["Range"] = (df["High"] - df["Low"]).replace(0, np.nan)
        if "BuyVolume" not in df.columns:
            df["BuyVolume"] = df["TakerBuyBase"]
            df["SellVolume"] = df["Volume"] - df["TakerBuyBase"]
            df["Delta"] = df["BuyVolume"] - df["SellVolume"]
            df["AbsDelta"] = df["Delta"].abs()
            df["DeltaRatio"] = df["Delta"] / df["Volume"].replace(0, np.nan)

    def _detect_swings(self, k=3, min_range_pct=0.01):
        """تشخیص سوینگ‌ها"""
        highs, lows, closes = self.df["High"].values, self.df["Low"].values, self.df["Close"].values
        n = self.n
        self.swings = []
        for i in range(k, n - k):
            if highs[i] >= max(highs[i-k:i+k+1]):
                price_pct = abs(highs[i] - closes[i-20]) / closes[i-20] if i >= 20 else 0
                if price_pct >= min_range_pct:
                    self.swings.append({"idx": i, "price": highs[i], "type": "H", "significance": price_pct})
            elif lows[i] <= min(lows[i-k:i+k+1]):
                price_pct = abs(closes[i-20] - lows[i]) / closes[i-20] if i >= 20 else 0
                if price_pct >= min_range_pct:
                    self.swings.append({"idx": i, "price": lows[i], "type": "L", "significance": price_pct})

    def _detect_bos(self):
        """تشخیص BOS"""
        close = self.df["Close"].values
        n = self.n
        primary_trend = self.df["primary_trend"].values
        self.bos_events = []
        for s in self.swings:
            idx = s["idx"]
            if s["type"] == "H":
                for j in range(idx + 1, n):
                    if close[j] > s["price"]:
                        self.bos_events.append({
                            "bos_idx": j, "direction": "up",
                            "broken_price": s["price"],
                            "swing_significance": s["significance"],
                            "is_counter_trend": primary_trend[j] == -1
                        })
                        break
            elif s["type"] == "L":
                for j in range(idx + 1, n):
                    if close[j] < s["price"]:
                        self.bos_events.append({
                            "bos_idx": j, "direction": "down",
                            "broken_price": s["price"],
                            "swing_significance": s["significance"],
                            "is_counter_trend": primary_trend[j] == 1
                        })
                        break

    def _detect_counter_moves(self):
        """تشخیص حرکت‌های خلاف روند"""
        out = self.df
        n = self.n
        counter_bos = [b for b in self.bos_events if b["is_counter_trend"]]
        self.counter_moves = []
        for b in counter_bos:
            start_idx = b["bos_idx"]
            direction = b["direction"]
            end_idx = min(start_idx + 50, n - 1)
            if direction == "up":
                peak_idx = start_idx
                for j in range(start_idx, min(start_idx + 50, n)):
                    if out["High"].iloc[j] >= out["High"].iloc[peak_idx]:
                        peak_idx = j
                    if j > start_idx + 3 and out["Close"].iloc[j] < out["Low"].iloc[start_idx:j].min():
                        end_idx = j
                        break
                else:
                    end_idx = min(start_idx + 50, n - 1)
                move_pct = (out["Close"].iloc[peak_idx] - out["Close"].iloc[start_idx]) / out["Close"].iloc[start_idx]
            else:
                trough_idx = start_idx
                for j in range(start_idx, min(start_idx + 50, n)):
                    if out["Low"].iloc[j] <= out["Low"].iloc[trough_idx]:
                        trough_idx = j
                    if j > start_idx + 3 and out["Close"].iloc[j] > out["High"].iloc[start_idx:j].max():
                        end_idx = j
                        break
                else:
                    end_idx = min(start_idx + 50, n - 1)
                move_pct = (out["Close"].iloc[trough_idx] - out["Close"].iloc[start_idx]) / out["Close"].iloc[start_idx]
            if abs(move_pct) >= 0.01:
                self.counter_moves.append({
                    "start_idx": start_idx, "end_idx": end_idx,
                    "direction": direction, "move_pct": move_pct,
                    "bos_significance": b["swing_significance"],
                })

    def _extract_features(self, move):
        """استخراج ویژگی‌ها"""
        df = self.df
        start, end, direction = move["start_idx"], move["end_idx"], move["direction"]
        n = self.n
        features = {}
        features["bos_significance"] = move["bos_significance"]
        segment_delta = df["Delta"].iloc[start:end+1].mean()
        segment_price_dir = 1 if direction == "up" else -1
        delta_dir = np.sign(segment_delta)
        features["delta_divergence"] = 1.0 if delta_dir != segment_price_dir and abs(segment_delta) > df["AbsDelta"].rolling(50).mean().iloc[start] else 0.0
        features["delta_strength"] = abs(segment_delta) / (df["AbsDelta"].rolling(50).mean().iloc[start] + 1e-12)
        segment_vol = df["Volume"].iloc[start:end+1].mean()
        avg_vol = df["Volume"].rolling(50).mean().iloc[start]
        features["volume_ratio"] = segment_vol / (avg_vol + 1e-12)
        features["high_volume"] = 1.0 if features["volume_ratio"] > 1.5 else 0.0
        ema200_at_start = df["EMA200"].iloc[start]
        close_at_end = df["Close"].iloc[end]
        features["ema200_break"] = 1.0 if (direction == "up" and close_at_end > ema200_at_start) or (direction == "down" and close_at_end < ema200_at_start) else 0.0
        features["ema200_distance"] = abs(close_at_end - ema200_at_start) / ema200_at_start
        if start >= 20:
            range_before = df["Range"].iloc[start-20:start].mean()
            range_during = df["Range"].iloc[start:end+1].mean()
            features["compression_before"] = range_before / (range_during + 1e-12)
            features["was_compressed"] = 1.0 if features["compression_before"] > 1.5 else 0.0
        else:
            features["compression_before"] = 1.0
            features["was_compressed"] = 0.0
        features["trend_strength"] = df["trend_strength"].iloc[start] / 100.0
        counter_delta_count = 0
        for j in range(start, min(end+1, n)):
            price_up = df["Close"].iloc[j] > df["Open"].iloc[j]
            if (direction == "up" and price_up and df["Delta"].iloc[j] < 0) or (direction == "down" and not price_up and df["Delta"].iloc[j] > 0):
                counter_delta_count += 1
        segment_len = end - start + 1
        features["smart_money_ratio"] = counter_delta_count / segment_len if segment_len > 0 else 0
        features["trend_st_flipped"] = 1.0 if df["trend_st"].iloc[max(0, start-1)] != df["trend_st"].iloc[end] else 0.0
        features["trend_mt_flipped"] = 1.0 if df["trend_mt"].iloc[max(0, start-1)] != df["trend_mt"].iloc[end] else 0.0
        hour = pd.to_datetime(df["Time"].iloc[start]).hour
        features["us_session"] = 1.0 if 13 <= hour < 17 else 0.0
        return features

    def _score_move(self, features):
        """امتیازدهی V3"""
        reversal_score = (
            25 * features["delta_divergence"] +
            20 * features["ema200_break"] +
            18 * features["smart_money_ratio"] +
            15 * features["trend_mt_flipped"] +
            12 * features["high_volume"] +
            10 * features["trend_st_flipped"] +
            8 * features["was_compressed"] +
            10 * features["us_session"] +
            5 * min(features["bos_significance"], 0.05) / 0.05
        )
        correction_score = (
            5 * features["trend_strength"] +
            15 * (1 - features["delta_divergence"]) * min(features["delta_strength"], 1) +
            15 * (1 - features["ema200_break"]) +
            10 * (1 - features["high_volume"]) +
            10 * (1 - features["trend_mt_flipped"]) +
            5 * (1 - features["smart_money_ratio"]) +
            5 * (1 - features["us_session"])
        )
        if reversal_score > correction_score:
            decision, confidence = "reversal", reversal_score
        elif correction_score > reversal_score:
            decision, confidence = "correction", correction_score
        else:
            decision, confidence = "neutral", 50
        return {
            "decision": decision,
            "confidence": round(confidence, 2),
            "reversal_score": round(reversal_score, 2),
            "correction_score": round(correction_score, 2),
        }

    def get_latest_signal(self) -> dict:
        """دریافت آخرین سیگنال"""
        if not self.counter_moves:
            return {"signal": "none", "reason": "no_counter_move"}
        move = self.counter_moves[-1]
        features = self._extract_features(move)
        scores = self._score_move(features)
        return {
            "signal": scores["decision"],
            "confidence": scores["confidence"],
            "direction": move["direction"],
            "move_pct": round(move["move_pct"] * 100, 2),
            "start_idx": move["start_idx"],
            "end_idx": move["end_idx"],
            "start_time": str(self.df["Time"].iloc[move["start_idx"]]),
            "end_time": str(self.df["Time"].iloc[move["end_idx"]]),
            "price": float(self.df["Close"].iloc[-1]),
            "reversal_score": scores["reversal_score"],
            "correction_score": scores["correction_score"],
            "features": {k: round(v, 4) if isinstance(v, float) else v for k, v in features.items()},
        }