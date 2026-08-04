#!/usr/bin/env python3
"""
ماژول اعلان تلگرام
===================
ارسال پیام‌های وضعیت سیستم لایو به تلگرام
"""
import requests
import json
from datetime import datetime, timezone
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

class TelegramNotifier:
    """ارسال اعلان به تلگرام"""
    
    def __init__(self, bot_token=None, chat_id=None):
        self.bot_token = bot_token or TELEGRAM_BOT_TOKEN
        self.chat_id = chat_id or TELEGRAM_CHAT_ID
        self.api_url = f"https://api.telegram.org/bot{self.bot_token}"
        self.last_message_time = None
    
    def send_message(self, text: str, parse_mode: str = "HTML") -> bool:
        """ارسال پیام ساده"""
        try:
            url = f"{self.api_url}/sendMessage"
            payload = {
                "chat_id": self.chat_id,
                "text": text,
                "parse_mode": parse_mode,
            }
            resp = requests.post(url, json=payload, timeout=10)
            data = resp.json()
            if data.get("ok"):
                self.last_message_time = datetime.now(timezone.utc)
                return True
            else:
                print(f"[TELEGRAM] Error: {data.get('description', 'unknown')}")
                return False
        except Exception as e:
            print(f"[TELEGRAM] Exception: {e}")
            return False
    
    def send_trade_entry(self, position: dict) -> bool:
        """اعلان ورود به معامله"""
        side = position["side"].upper()
        entry = position["entry_price"]
        strategy = position["strategy"]
        confidence = position["confidence"]
        sl = position["sl_price"]
        tp = position["tp_price"]
        amount = position["amount_usdt"]
        
        emoji = "🟢" if side == "BUY" else "🔴"
        strategy_name = "سیستم سودده" if strategy == "profitable" else "سیستم معکوس"
        
        msg = f"""
{emoji} <b>ورود به معامله</b> {emoji}

📊 <b>سیگنال:</b> {strategy_name}
💱 <b>سمت:</b> {side}
💰 <b>قیمت ورود:</b> {entry:,.2f} USDT
📏 <b>حد ضرر (SL):</b> {sl:,.2f} USDT
🎯 <b>حد سود (TP):</b> {tp:,.2f} USDT
📈 <b>اعتماد سیگنال:</b> {confidence}
💵 <b>مبلغ:</b> {amount} USDT
⏰ <b>زمان:</b> {position.get('entry_time', 'N/A')}
"""
        return self.send_message(msg)
    
    def send_trade_exit(self, trade: dict) -> bool:
        """اعلان خروج از معامله"""
        side = trade["side"].upper()
        entry = trade["entry_price"]
        exit_price = trade["exit_price"]
        pnl_pct = trade["pnl_pct"]
        reason = trade["exit_reason"]
        strategy = trade["strategy"]
        
        emoji = "✅" if pnl_pct >= 0 else "❌"
        reason_name = "حد سود (TP)" if reason == "TP" else "حد ضرر (SL)"
        strategy_name = "سیستم سودده" if strategy == "profitable" else "سیستم معکوس"
        
        msg = f"""
{emoji} <b>خروج از معامله</b> {emoji}

📊 <b>استراتژی:</b> {strategy_name}
💱 <b>سمت:</b> {side}
💰 <b>قیمت ورود:</b> {entry:,.2f} USDT
💵 <b>قیمت خروج:</b> {exit_price:,.2f} USDT
📈 <b>سود/زیان:</b> {pnl_pct:+.2f}%
🏷️ <b>دلیل خروج:</b> {reason_name}
⏰ <b>زمان خروج:</b> {trade.get('exit_time', 'N/A')}
"""
        return self.send_message(msg)
    
    def send_status(self, status_text: str) -> bool:
        """ارسال وضعیت کلی"""
        msg = f"""
📊 <b>وضعیت سیستم لایو</b>

{status_text}
"""
        return self.send_message(msg)
    
    def send_error(self, error_msg: str) -> bool:
        """ارسال خطا"""
        msg = f"""
⚠️ <b>خطای سیستم</b>

{error_msg}
"""
        return self.send_message(msg)
    
    def send_startup(self) -> bool:
        """اعلان شروع سیستم"""
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        msg = f"""
🚀 <b>سیستم لایو راه‌اندازی شد</b>

⏰ <b>زمان:</b> {now}
📊 <b>حالت:</b> Paper Trading (تمرینی)
💱 <b>نماد:</b> BTCUSDT
"""
        return self.send_message(msg)
    
    def send_shutdown(self) -> bool:
        """اعلان توقف سیستم"""
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        msg = f"""
🛑 <b>سیستم لایو متوقف شد</b>

⏰ <b>زمان:</b> {now}
"""
        return self.send_message(msg)