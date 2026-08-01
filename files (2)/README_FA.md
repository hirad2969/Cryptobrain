# 🚀 CryptoBrainLive V4

**موتور فیزیک بازار** برای تحلیل و معاملات کریپتوکارنسی

---

## 📋 فهرست

1. [معرفی](#معرفی)
2. [نصب](#نصب)
3. [ساختار پروژه](#ساختار-پروژه)
4. [راهنمای استفاده](#راهنمای-استفاده)
5. [ماژول‌های پروژه](#ماژول‌های-پروژه)
6. [مثال‌های عملی](#مثال‌های-عملی)
7. [تنظیمات پیشرفته](#تنظیمات-پیشرفته)

---

## ✨ معرفی

**CryptoBrainLive V4** یک سیستم **بدون هیچ‌گونه AI یا Black Box** است که:

✅ **بازار را به عنوان یک سیستم فیزیک** مطالعه می‌کند  
✅ **رفتار Market Makers را بازسازی** می‌کند  
✅ **خدعه‌های خرده‌فروشان را شناخت** می‌کند  
✅ **سیگنال‌های قابل توضیح** تولید می‌کند  
✅ **تمام تصمیمات معاملاتی را اثبات** می‌کند  

### فلسفه:

```
Raw Market Data
    ↓
Feature Extraction (فیزیک بازار)
    ↓
State Detection (وضعیت‌های بازار)
    ↓
Knowledge Database (قوانین تاریخی)
    ↓
Decision DNA (امتیاز تشابه)
    ↓
Trading Signal (سیگنال معاملاتی)
```

---

## 📦 نصب

### 1. نیازمندی‌ها:

```bash
# Python 3.8+
python --version

# نصب dependencies
pip install -r requirements.txt
```

### 2. ساختار دایرکتوری:

```bash
# ایجاد پوشه‌های لازم
mkdir -p data research engine backtest live logs exports reports
```

### 3. اصلاح config.py:

```python
# Tickers پشت‌ایده‌ای
ASSET_DNA = {
    'BTCUSDT': {...},
    'SOLUSDT': {...},
    # اضافه کنید یا ویرایش کنید
}
```

---

## 🏗️ ساختار پروژه

```
CryptoBrainLive_V4/
├── config.py                 # تنظیمات کامل
├── feature_engine.py         # استخراج فیچرها
├── state_engine.py           # تشخیص وضعیت‌های بازار
├── decision_dna.py           # ژنتیک تصمیم‌گیری
├── backtest_engine.py        # بک‌تست و ارزیابی
├── pipeline.py               # ترکیب تمام ماژول‌ها
├── requirements.txt          # Dependencies
│
├── data/                     # داده‌های خام OHLCV
├── research/                 # تحقیقات و تجزیه‌تحلیل
├── engine/                   # هسته سیستم
│   ├── features/
│   ├── states/
│   └── rules/
├── backtest/                 # نتایج بک‌تست
├── live/                     # معاملات زندگی
├── logs/                     # فایل‌های Log
├── exports/                  # داده‌های پردازش‌شده
└── reports/                  # گزارش‌های عملکردی
```

---

## 🎯 راهنمای استفاده

### مرحله 1: آماده‌سازی داده‌ها

```python
from pipeline import CryptoBrainPipeline

# اولین قدم: داده‌ها را تهیه کنید
# فرمت: OHLCV (5m، 15m، 1h)
# ستون‌های مورد نیاز:
# time, open, high, low, close, volume

# مثال: BTCUSDT_5m.parquet
```

### مرحله 2: اجرای Pipeline

```python
from pipeline import CryptoBrainPipeline

# شروع Pipeline
pipeline = CryptoBrainPipeline(symbol='BTCUSDT')

# اجرای کامل
result = pipeline.run_complete_pipeline(
    data_path='data/BTCUSDT_5m.parquet',
    min_signal_quality='BBB'  # AAA, AA, A, BBB, BB
)

# نتایج
if result:
    print("✅ موفق!")
    print(f"سیگنال‌ها: {result['backtest']['statistics']['total_trades']}")
    print(f"Profit Factor: {result['backtest']['statistics']['profit_factor']:.2f}")
```

### مرحله 3: بررسی نتایج

```python
import pandas as pd

# داده‌های کامل شامل تمام فیچرها و سیگنال‌ها
df_complete = result['dataframe']

# سیگنال‌های AAA
signals_aaa = df_complete[df_complete['signal_quality'] == 'AAA']
print(f"سیگنال‌های AAA: {len(signals_aaa)}")

# معاملات موفق
trades = pd.DataFrame(result['backtest']['trades'])
winning_trades = trades[trades['profit'] > 0]
print(f"معاملات موفق: {len(winning_trades)} / {len(trades)}")
```

---

## 🧠 ماژول‌های پروژه

### 1. Feature Engine (استخراج فیچرها)

**هدف:** تبدیل شمع‌های OHLCV به نمایش فیزیک‌ی بازار

#### ماژول‌های داخلی:

| ماژول | توضیح | فیچرها |
|-------|-------|---------|
| **Geometry** | هندسه شمع | body, wick, position, symmetry |
| **Volume** | حجم و شوک‌های حجم | shock, percentile, acceleration |
| **Energy** | انرژی (Volume × Range) | gradient, density, decay |
| **Volatility** | نوسان‌پذیری | compression, expansion ratio |
| **Liquidity** | نقاط تامین نقدینگی | pool, gaps, sweeps |
| **Market Maker** | ردپای‌های Smart Money | absorption, distribution, traps |
| **Retail** | رفتار خرده‌فروشان | FOMO, panic, exhaustion |
| **White Bar** | شمع‌های توسعه‌ای | core score, probability |
| **Context** | بافت بازار | trend, compression, balance |

**مثال:**

```python
from feature_engine import FeatureEngine
from config import FEATURE_CONFIG

engine = FeatureEngine('BTCUSDT', {'feature_config': FEATURE_CONFIG})
df_features = engine.calculate_all_features(df_raw)

print(df_features.columns)  # تمام 80-150 فیچر
print(df_features['mm_absorption'])  # جذب Smart Money
print(df_features['retail_panic'])   # هراس خرده‌فروشان
```

### 2. State Engine (تشخیص وضعیت‌ها)

**هدف:** تشخیص رژیم‌های مختلف بازار

#### 8 وضعیت:

| کد | نام | توضیح |
|----|------|---------|
| STATE_00 | UNKNOWN | نامشخص |
| STATE_01 | QUIET | آرام (حجم پایین، انرژی پایین) |
| STATE_02 | COMPRESSION | فشرده‌سازی (عمل بر نقدینگی) |
| STATE_03 | ACCUMULATION | تجمیع (Smart Money خرید) |
| STATE_04 | DISTRIBUTION | توزیع (Smart Money فروش) |
| STATE_05 | EXPANSION | توسعه (انرژی آزاد شده) |
| STATE_06 | TREND | رونق (جریان جهت‌دار) |
| STATE_07 | EXHAUSTION | خستگی (ضعیف‌شدن حرکت) |
| STATE_08 | REVERSAL | برگشت (تغییر جهت) |

**مثال:**

```python
from state_engine import StateEngine
from config import STATE_CONFIG

engine = StateEngine('BTCUSDT', {'state_config': STATE_CONFIG})
df_states = engine.detect_states(df_features)

print(df_states['state'].value_counts())
# STATE_06    150
# STATE_03    120
# STATE_01    100
```

### 3. Knowledge Engine (دانایی و قوانین)

**هدف:** استخراج و یادگیری از معاملات موفق

```python
from decision_dna import KnowledgeEngine

engine = KnowledgeEngine('BTCUSDT', config)

# یادگیری از معاملات گذشته
trades = [
    {'entry_idx': 100, 'exit_idx': 110, 'profit': 250, 'direction': 'LONG'},
    {'entry_idx': 120, 'exit_idx': 135, 'profit': 180, 'direction': 'LONG'},
]

rules = engine.extract_rules(df, trades)
print(f"Profit Factor: {rules['profit_factor'].mean():.2f}")
```

### 4. Decision DNA (ژنتیک تصمیم‌گیری)

**هدف:** تولید سیگنال‌های معاملاتی بر اساس فیچرها و وضعیت

#### وزن‌دهی DNA:

```
Geometry Score        10%
Volume Score          10%
Energy Score          10%
Liquidity Score       15%  ← مهم‌ترین
Market Maker Score    20%  ← بیشترین وزن
Retail Score          10%
White Bar Score       10%
Knowledge Score       10%
State Score            5%
Transition Score      10%
───────────────────────
کل DNA Score         100%
```

**مثال:**

```python
from decision_dna import DecisionDNA

dna = DecisionDNA('BTCUSDT', config)

# تولید سیگنال
signal = dna.generate_signal(row, similar_patterns)

print(f"DNA Score: {signal['dna_score']:.2f}")
print(f"Quality: {signal['quality_grade']}")  # AAA, AA, A, BBB, ...
print(f"Direction: {signal['direction']}")   # LONG, SHORT, NEUTRAL
```

### 5. Backtest Engine (بک‌تست)

**هدف:** ارزیابی عملکرد سیگنال‌ها

```python
from backtest_engine import BacktestEngine

engine = BacktestEngine('BTCUSDT', BACKTEST_CONFIG)

# اجرای بک‌تست
result = engine.run_backtest(df_complete, min_signal_quality='BBB')

# نتایج
stats = result['statistics']
print(f"معاملات: {stats['total_trades']}")
print(f"برد: {stats['win_rate']:.2%}")
print(f"Profit Factor: {stats['profit_factor']:.2f}")
print(f"Sharpe: {stats['sharpe_ratio']:.2f}")
print(f"بازده: {stats['return_pct']:.2f}%")
```

---

## 📊 مثال‌های عملی

### مثال 1: تحلیل یک نماد

```python
from pipeline import CryptoBrainPipeline
import pandas as pd

# آماده‌سازی
pipeline = CryptoBrainPipeline(symbol='BTCUSDT')

# اجرا
result = pipeline.run_complete_pipeline(
    data_path='data/BTCUSDT_5m_1year.parquet',
    min_signal_quality='A'
)

# بررسی نتایج
df = result['dataframe']
stats = result['backtest']['statistics']

print(f"✅ تمام شده!")
print(f"📊 آماری:")
print(f"  • معاملات: {stats['total_trades']}")
print(f"  • برد: {stats['win_rate']:.2%}")
print(f"  • PF: {stats['profit_factor']:.2f}")
print(f"  • بازده: {stats['return_pct']:.2f}%")
```

### مثال 2: تحلیل یک نقطه‌ی خاص

```python
import pandas as pd
from pipeline import CryptoBrainPipeline

# داده‌ها
df = pd.read_parquet('data/BTCUSDT_5m.parquet')

# Pipeline
pipeline = CryptoBrainPipeline('BTCUSDT')

# فیچرها
df = pipeline.feature_engine.calculate_all_features(df)

# وضعیت
df = pipeline.state_engine.detect_states(df)

# بررسی یک نقطه
idx = 1000
row = df.iloc[idx]

print(f"⏰ زمان: {row['time']}")
print(f"💰 قیمت: {row['close']}")
print(f"\n🎯 وضعیت: {row['state']} (اطمینان: {row['state_confidence']:.2%})")
print(f"\n📊 فیچرهای کلیدی:")
print(f"  • MM Absorption: {row['mm_absorption']:.2f}")
print(f"  • Retail Panic: {row['retail_panic']:.2f}")
print(f"  • Volume Shock: {row['volume_shock']:.2f}")
print(f"  • Energy Gradient: {row['energy_gradient']:.2f}")
print(f"  • White Probability: {row['white_probability']:.2f}")
```

### مثال 3: مقایسه‌ی نمادهای مختلف

```python
from pipeline import CryptoBrainPipeline
import pandas as pd

symbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']
results = {}

for symbol in symbols:
    pipeline = CryptoBrainPipeline(symbol=symbol)
    result = pipeline.run_complete_pipeline(
        data_path=f'data/{symbol}_5m.parquet',
        min_signal_quality='BBB'
    )
    
    stats = result['backtest']['statistics']
    results[symbol] = stats

# مقایسه
comparison = pd.DataFrame(results).T
print(comparison[['total_trades', 'win_rate', 'profit_factor', 'return_pct']])
```

---

## ⚙️ تنظیمات پیشرفته

### تنظیم Asset DNA

```python
# config.py میں

ASSET_DNA = {
    'BTCUSDT': {
        'name': 'Bitcoin',
        'type': 'slow',
        'mm_absorption_threshold': 0.65,      # حساسیت جذب
        'retail_panic_threshold': 0.58,       # حساسیت هراس
        'volume_shock_multiplier': 3.5,       # حساسیت حجم
        'energy_sensitivity': 0.7,            # حساسیت انرژی
    },
}
```

### تنظیم Backtest

```python
BACKTEST_CONFIG = {
    'initial_capital': 10000,
    'max_position_size': 0.1,    # 10% از سرمایه
    'commission': 0.001,          # 0.1% کمیسیون
    'slippage': 0.0005,           # 0.05% لغزش
    'risk_per_trade': 0.02,       # 2% تحمل ریسک
    'max_daily_loss': 0.05,       # توقف روزانه 5%
}
```

### تنظیم Feature Windows

```python
FEATURE_CONFIG = {
    'volume': {
        'volume_window': 20,
        'volume_percentile_window': 100,
    },
    'energy': {
        'energy_window': 20,
    },
    'volatility': {
        'volatility_window': 20,
    },
    'liquidity': {
        'lookback_swing': 20,
        'lookback_equal': 30,
    },
}
```

---

## 🎓 چگونه کار می‌کند؟

### 1. فیچر استخراج

هر شمع به یک سیری از نمره‌های فیزیکی تبدیل می‌شود:

```
شمع OHLCV
    ↓
هندسه (body ratio، wick ratio، etc)
حجم (shock، percentile، etc)
انرژی (gradient، density، etc)
نقدینگی (pool، gaps، etc)
Smart Money رفتار
Retail رفتار
...
↓
80-150 فیچر برای هر شمع
```

### 2. شناسایی وضعیت

فیچرها به یک وضعیت بازار نقشه‌برداری می‌شوند:

```
فیچرها + قوانین + تاریخ
    ↓
احتمال هر وضعیت محاسبه می‌شود
    ↓
بهترین تطابق انتخاب می‌شود
    ↓
STATE_03 (ACCUMULATION) انتخاب شد
```

### 3. تولید سیگنال

وضعیت و فیچرها → DNA Score → سیگنال معاملاتی

```
DNA Score = ∑ (Component Score × Weight)

اگر DNA Score > Threshold:
    و State معتبر است:
        و Knowledge تأیید می‌کند:
            → Signal Generated!
```

---

## 📈 متریک‌های اصلی

| متریک | نام | توضیح |
|-------|------|---------|
| **Profit Factor** | عامل سود | Winning / Losing |
| **Win Rate** | درصد برد | (Wins / Total) × 100 |
| **Sharpe Ratio** | شارپ | Return / Volatility |
| **Max Drawdown** | بدترین افت | (Peak - Trough) / Peak |
| **Expectancy** | امید ریاضی | Avg Return per Trade |

---

## 🚨 نکات مهم

### ✅ درست:

- ✅ فیچرهایی که بر اساس فیزیک بازار تعریف شده‌اند
- ✅ قوانینی که از داده‌های تاریخی استخراج شده‌اند
- ✅ وزن‌دهی منطقی بر اساس اهمیت
- ✅ سیگنال‌هایی قابل توضیح و تأیید
- ✅ بک‌تست دقیق با commission و slippage

### ❌ غلط:

- ❌ استفاده از indicator استاندارد (RSI, MACD, etc)
- ❌ استفاده از Machine Learning
- ❌ Over-fitting به داده‌های تاریخی
- ❌ حساسیت بیش از حد به یک فیچر
- ❌ نادیده‌گرفتن تأخیر معاملات واقعی

---

## 📝 لاگ‌گیری و دیباگ

```python
import logging

# فعال‌کردن لاگ
logging.basicConfig(level=logging.DEBUG)

# اجرای pipeline
result = pipeline.run_complete_pipeline(...)

# بررسی لاگ‌ها
# logs/cryptobrain_YYYYMMDD_HHMMSS.log
```

---

## 🔗 فایل‌های خروجی

پس از اجرا، این فایل‌ها تولید می‌شوند:

```
exports/
├── BTCUSDT_features.parquet      # تمام فیچرها
├── BTCUSDT_states.parquet        # وضعیت‌ها
├── BTCUSDT_signals.parquet       # سیگنال‌ها
└── BTCUSDT_complete.parquet      # همه چیز

backtest/
├── BTCUSDT_trades.parquet        # معاملات
└── BTCUSDT_stats.json            # آماری

reports/
└── backtest_report_*.html        # گزارش HTML
```

---

## 📞 پشتیبانی

اگر مشکلی دارید:

1. لاگ‌ها را چک کنید: `logs/`
2. داده‌های ورودی را اعتبار‌سنجی کنید
3. تنظیمات را بررسی کنید: `config.py`
4. Features را بررسی کنید: `exports/*_features.parquet`

---

## 📜 مجوز

CryptoBrainLive V4 - تمامی حقوق محفوظ است

---

**آخرین بروزرسانی:** Farvardin 1403  
**ورژن:** 4.0.0  
**وضعیت:** Production Ready
