#!/usr/bin/env python3
"""
کلاینت CoinEx مستقل برای سیستم لایو
====================================
دریافت داده زنده و ثبت سفارش‌های Paper Trading
"""
import time
import json
import requests
import pandas as pd
from datetime import datetime, timezone
from pathlib import Path
from config import (
    SYMBOL,
    TIMEFRAME,
    TRADE_AMOUNT_USDT,
    PAPER_TRADES_FILE,
)

BASE_URL = "https://api.coinex.com/v2"

class CoinExClient:
    """کلاینت CoinEx برای سیستم لایو"""
    
    def __init__(self, symbol=None, timeframe=None, trade_amount=None):
        self.symbol = symbol or SYMBOL
        self.timeframe = timeframe or TIMEFRAME
        self.trade_amount = trade_amount or TRADE_AMOUNT_USDT
        self.paper_trading = True  # همیشه Paper Trading
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    # ---------------------------------------------------------
    # دریافت داده زنده OHLCV
    # ---------------------------------------------------------
    def fetch_ohlcv(self, symbol=None, interval=None, limit=500) -> pd.DataFrame:
        """دریافت کندل‌های OHLCV از CoinEx"""
        symbol = symbol or self.symbol
        interval = interval or self.timeframe
        
        period_map = {
            "1m": "1min", "5m": "5min", "15m": "15min", "30m": "30min",
            "1h": "1hour", "2h": "2hour", "4h": "4hour", "6h": "6hour",
            "12h": "12hour", "1d": "1day", "3d": "3day", "1w": "1week",
        }
        period = period_map.get(interval, interval)
        
        url = f"{BASE_URL}/spot/kline"
        params = {"market": symbol, "period": period, "limit": limit}
        
        try:
            resp = self.session.get(url, params=params, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            
            if data.get("code") != 0:
                print(f"⚠️ خطای API: {data.get('message', 'ناشناخته')}")
                return pd.DataFrame()
            
            candles = data.get("data", [])
            if not candles:
                print("⚠️ داده‌ای دریافت نشد")
                return pd.DataFrame()
            
            rows = []
            for c in candles:
                rows.append({
                    "Time": pd.to_datetime(c["created_at"], unit="ms", utc=True),
                    "Open": float(c["open"]),
                    "High": float(c["high"]),
                    "Low": float(c["low"]),
                    "Close": float(c["close"]),
                    "Volume": float(c["volume"]),
                    "TakerBuyBase": float(c.get("value", 0)) if "value" in c else 0,
                })
            
            df = pd.DataFrame(rows)
            df = df.drop_duplicates(subset="Time").sort_values("Time").reset_index(drop=True)
            return df
            
        except Exception as e:
            print(f"❌ خطا در دریافت داده: {e}")
            return pd.DataFrame()
    
    # ---------------------------------------------------------
    # دریافت قیمت لحظه‌ای
    # ---------------------------------------------------------
    def fetch_ticker(self, symbol=None) -> dict:
        """دریافت قیمت لحظه‌ای"""
        symbol = symbol or self.symbol
        url = f"{BASE_URL}/spot/ticker"
        params = {"market": symbol}
        
        try:
            resp = self.session.get(url, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            
            if data.get("code") != 0:
                return {}
            
            tickers = data.get("data", [])
            if tickers:
                t = tickers[0]
                return {
                    "symbol": symbol,
                    "last": float(t.get("last", 0)),
                    "bid": float(t.get("bid", 0)),
                    "ask": float(t.get("ask", 0)),
                    "volume_24h": float(t.get("vol", 0)),
                    "change_24h": float(t.get("change", 0)),
                }
            return {}
            
        except Exception as e:
            print(f"❌ خطا در دریافت قیمت: {e}")
            return {}
    
    # ---------------------------------------------------------
    # ثبت سفارش Paper Trading
    # ---------------------------------------------------------
    def place_order(self, side: str, price: float, amount_usdt: float = None) -> dict:
        """ثبت سفارش Paper Trading"""
        amount_usdt = amount_usdt or self.trade_amount
        
        order = {
            "symbol": self.symbol,
            "side": side,
            "price": price,
            "amount_usdt": amount_usdt,
            "quantity": round(amount_usdt / price, 6),
            "status": "filled",
            "paper_trading": True,
            "time": datetime.now(timezone.utc).isoformat(),
        }
        
        # ذخیره در فایل
        self._save_paper_order(order)
        print(f"[PAPER] {side.upper()} {order['quantity']} {self.symbol} @ {price} = {amount_usdt} USDT")
        return order
    
    def _save_paper_order(self, order: dict):
        """ذخیره سفارش‌های Paper Trading"""
        file_path = PAPER_TRADES_FILE
        
        if file_path.exists():
            df = pd.read_csv(file_path)
        else:
            df = pd.DataFrame()
        
        new_row = pd.DataFrame([order])
        df = pd.concat([df, new_row], ignore_index=True)
        df.to_csv(file_path, index=False)