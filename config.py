#!/usr/bin/env python3
"""
تنظیمات سیستم لایو مستقل
=========================
این فایل تنظیمات سیستم لایو را نگه می‌دارد.
⚠️ این فایل را در گیت آپلود نکنید — حاوی توکن‌هاست!
"""
import os
from pathlib import Path

# ============================================================
# مسیرها
# ============================================================
BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "data"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

POSITION_FILE = OUTPUT_DIR / "live_position.json"
LOG_FILE = OUTPUT_DIR / "live_trading_log.csv"
PAPER_TRADES_FILE = OUTPUT_DIR / "paper_trades.csv"
DASHBOARD_FILE = OUTPUT_DIR / "dashboard.html"
STATUS_FILE = OUTPUT_DIR / "status.json"

# ============================================================
# تنظیمات تلگرام
# ============================================================
TELEGRAM_BOT_TOKEN = "7770348869:AAF1cQcmXa9nOjFyLXX04bx3Wj84_F1diy8"
TELEGRAM_CHAT_ID = "132724450"

# ============================================================
# تنظیمات معاملاتی
# ============================================================
SYMBOL = "BTCUSDT"
TIMEFRAME = "1h"
TRADE_AMOUNT_USDT = 100.0

# پارامترهای SL/TP
SL_PCT_PROFITABLE = 0.02   # 2% — سیستم سودده
TP_PCT_PROFITABLE = 0.03   # 3% — سیستم سودده
SL_PCT_REVERSED = 0.03     # 3% — سیستم معکوس
TP_PCT_REVERSED = 0.02     # 2% — سیستم معکوس

# ============================================================
# تنظیمات اجرا
# ============================================================
CHECK_INTERVAL_SECONDS = 30  # هر 30 ثانیه بررسی کندل جدید
FETCH_LIMIT = 500            # تعداد کندل برای دریافت