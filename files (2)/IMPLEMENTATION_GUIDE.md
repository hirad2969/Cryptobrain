# 🚀 CryptoBrainLive V4 - Complete Package

## 📦 فایل‌های ایجاد شده

```
✅ config.py                 - تمام تنظیمات
✅ feature_engine.py         - استخراج فیچرها (80-150 feature)
✅ state_engine.py           - تشخیص وضعیت‌های بازار (8 state)
✅ decision_dna.py           - ژنتیک تصمیم‌گیری و سیگنال‌ها
✅ backtest_engine.py        - بک‌تست و ارزیابی عملکرد
✅ pipeline.py               - ترکیب تمام ماژول‌ها
✅ quick_start.py            - مثال‌های عملی (5 مثال)
✅ requirements.txt          - Dependencies
✅ README_FA.md              - راهنمای کامل فارسی
✅ IMPLEMENTATION_GUIDE.md   - این فایل
```

---

## 🎯 نقاط کلیدی

### ✨ خصوصیات منحصربه‌فرد:

1. **بدون AI/ML** - تمام قوانین براساس فیزیک بازار
2. **قابل توضیح** - هر سیگنال می‌توانست اثبات شود
3. **بدون Hardcode** - تمام پارامترها در `config.py`
4. **موجودیت پایدار** - استفاده از مدل‌های تاریخی

### 📊 معماری:

```
Raw OHLCV Data
    ↓
Feature Engine (10 modules)
    ↓ 80-150 features
State Engine (8 states)
    ↓
Knowledge Engine (historical rules)
    ↓
Decision DNA (weighted scoring)
    ↓ 0-1 score
Trading Signal
    ↓
Backtest Engine
    ↓
Statistics & Report
```

---

## 🚀 شروع سریع

### 1. نصب:

```bash
pip install -r requirements.txt
```

### 2. آماده‌سازی داده‌ها:

داده‌های OHLCV خود را تهیه کنید:

```python
# فرمت: Parquet, CSV, or Feather
# Columns: time, open, high, low, close, volume
# Min: 1000 candles
```

### 3. اجرای Pipeline:

```python
from pipeline import CryptoBrainPipeline

pipeline = CryptoBrainPipeline(symbol='BTCUSDT')
result = pipeline.run_complete_pipeline(
    data_path='data/BTCUSDT_5m.parquet',
    min_signal_quality='BBB'
)

print(result['backtest']['statistics'])
```

### 4. بررسی نتایج:

```
exports/
├── BTCUSDT_features.parquet    # تمام فیچرها
├── BTCUSDT_states.parquet      # وضعیت‌های بازار
├── BTCUSDT_signals.parquet     # سیگنال‌های تولیدی
└── BTCUSDT_complete.parquet    # داده کامل

backtest/
├── BTCUSDT_trades.parquet      # معاملات بک‌تست شده
└── BTCUSDT_stats.json          # آمار عملکرد
```

---

## 📚 مثال‌های عملی

در فایل `quick_start.py`:

### مثال 1: Pipeline کامل
```python
example_1_basic_pipeline()
```
✅ اجرای کامل سیستم روی داده‌های نمونه

### مثال 2: تحلیل سیگنال‌ها
```python
example_2_analyze_signals()
```
✅ کیفیت و توزیع سیگنال‌ها

### مثال 3: تحلیل وضعیت‌ها
```python
example_3_specific_state_analysis()
```
✅ کدام وضعیت‌ها بیشتر سود می‌دهند

### مثال 4: تحلیل فیچرها
```python
example_4_feature_analysis()
```
✅ آمار توصیفی فیچرهای کلیدی

### مثال 5: صادرات برای معاملات
```python
example_5_export_for_trading()
```
✅ ذخیره سیگنال‌های خوب برای استفاده

---

## ⚙️ تنظیمات اصلی

### config.py میں:

```python
# 1. انتخاب نماد
ASSET_DNA = {
    'BTCUSDT': {...},  # Bitcoin
    'SOLUSDT': {...},  # Solana (سریع‌تر)
}

# 2. Backtest Settings
BACKTEST_CONFIG = {
    'initial_capital': 10000,
    'max_position_size': 0.1,
    'risk_per_trade': 0.02,  # 2%
}

# 3. DNA Weights
DNA_CONFIG = {
    'component_weights': {
        'market_maker_score': 0.20,  # مهم‌ترین
        'liquidity_score': 0.15,
        ...
    }
}
```

---

## 🧠 درک سیستم

### Feature Engine (10 ماژول):

| ماژول | مثال فیچرها |
|-------|-----------|
| Geometry | body_ratio, wick_ratio, close_position |
| Volume | volume_shock, percentile, acceleration |
| Energy | energy_gradient, density, decay |
| Volatility | compression_ratio, expansion_ratio |
| Liquidity | liquidity_pressure, pool_strength, gaps |
| Market Maker | mm_absorption, trap_score, reversal |
| Retail | retail_panic, fomo, exhaustion |
| White Bar | white_probability, breakout_score |
| Context | trend_strength, balance_index |

### State Engine (8 وضعیت):

| State | شرایط | بهترین‌ برای |
|-------|------|-----------|
| STATE_01 | QUIET | بدون معامله |
| STATE_02 | COMPRESSION | تحضیر |
| STATE_03 | ACCUMULATION | خرید ⬆️ |
| STATE_04 | DISTRIBUTION | فروش ⬇️ |
| STATE_05 | EXPANSION | اولین حرکت |
| STATE_06 | TREND | تابع‌کردن |
| STATE_07 | EXHAUSTION | بسته‌شدن |
| STATE_08 | REVERSAL | تغییر |

### Decision DNA:

```
DNA Score = 
    0.20 × MM_Score +
    0.15 × Liquidity_Score +
    0.10 × Retail_Score +
    0.10 × Energy_Score +
    0.10 × Volume_Score +
    0.10 × White_Bar_Score +
    0.10 × Knowledge_Score +
    0.05 × State_Score +
    0.10 × Transition_Score

if DNA_Score > Threshold:
    if State is Valid:
        if Knowledge Agrees:
            → SIGNAL GENERATED!
```

---

## 📊 خروجی‌های اصلی

### Backtest Statistics:

```python
stats = result['backtest']['statistics']

# معاملات
total_trades        # کل معاملات
winning_trades      # معاملات برنده
losing_trades       # معاملات بازنده
win_rate            # درصد برد

# سود
profit_factor       # Winning / Losing
avg_trade          # میانگین معامله
total_profit       # کل سود

# ریسک
max_drawdown       # بدترین افت
sharpe_ratio       # بازده / ریسک
return_pct         # درصد بازده کل
```

### Signal Quality Grades:

| Grade | DNA Min | Confidence Min | تفسیر |
|-------|---------|----------------|--------|
| AAA | 0.90 | 0.90 | فوق‌العاده |
| AA | 0.80 | 0.80 | خیلی خوب |
| A | 0.70 | 0.70 | خوب |
| BBB | 0.60 | 0.60 | قابل‌قبول |
| BB | 0.50 | 0.50| ضعیف |
| REJECTED | < 0.50 | < 0.50 | نپذیرفته |

---

## 🔧 تنظیم برای نمادهای مختلف

### Bitcoin (BTCUSDT):
```python
'type': 'slow',
'mm_absorption_threshold': 0.65,    # کم‌تر حساس
'volume_shock_multiplier': 3.5,
'energy_sensitivity': 0.7,
```

### Solana (SOLUSDT):
```python
'type': 'fast',
'mm_absorption_threshold': 0.72,    # بیشتر حساس
'volume_shock_multiplier': 3.8,
'energy_sensitivity': 0.85,
```

### Ethereum (ETHUSDT):
```python
'type': 'medium',
'mm_absorption_threshold': 0.68,
'volume_shock_multiplier': 3.6,
```

---

## 📈 بهبود عملکرد

### 1. بالا بردن کیفیت سیگنال:

```python
# فقط AAA signals
result = pipeline.run_complete_pipeline(
    data_path='...',
    min_signal_quality='AAA'  # ← شدیدتر
)
```

### 2. بهینه‌سازی Backtest:

```python
# تنظیم ریسک
BACKTEST_CONFIG = {
    'risk_per_trade': 0.01,        # 1% (کم‌تر از 2%)
    'max_daily_loss': 0.03,        # 3% (کم‌تر از 5%)
}
```

### 3. فیچرهای بیشتر:

```python
# فعال‌کردن تمام فیچرها
FEATURE_CONFIG = {
    'geometry': {'enabled': True},
    'volume': {'enabled': True},
    'energy': {'enabled': True},
    ...
}
```

---

## 🐛 دیباگ و مشکل‌حل

### مشکل: هیچ سیگنال تولید نمی‌شود

```python
# 1. داده‌ها را چک کنید
print(df.shape)  # باید > 1000 باشد
print(df.isna().sum())  # بدون NaN

# 2. Threshold را کاهش دهید
min_signal_quality='BB'  # کمتر سخت‌گیرانه

# 3. Threshold DNA را کاهش دهید
DNA_CONFIG['signal_quality_grades']['REJECTED']['dna_min'] = 0.3
```

### مشکل: معاملات زیاد

```python
# Threshold ها را بالا بردید
ASSET_DNA['BTCUSDT']['mm_absorption_threshold'] = 0.75  # ← بالا‌تر

# یا کیفیت سیگنال را بالا‌تر بردید
min_signal_quality='A'  # تنها A یا بهتر
```

### مشکل: بازده منفی

```python
# 1. آیا داده‌ها صحیح است؟
print(df[['open', 'high', 'low', 'close', 'volume']].describe())

# 2. Commission و slippage را بررسی کنید
BACKTEST_CONFIG['commission'] = 0.001
BACKTEST_CONFIG['slippage'] = 0.0005

# 3. من کنید: بیشتر داده‌ها (1-2 سال)
```

---

## 📝 توصیه‌های استفاده

### ✅ درست:

- ✅ استفاده از فیچرهایی که **فیزیک‌ی** هستند
- ✅ معادل‌کردن **تمام** state‌ها
- ✅ بک‌تست روی **چند سال** داده
- ✅ کاهش تدریجی **threshold‌ها**
- ✅ نظارت بر **میانگین معاملات**

### ❌ غلط:

- ❌ استفاده از **indicator استاندارد** (RSI, MACD)
- ❌ **Over-fitting** برای نتایج بهتر
- ❌ تغییر **وزن‌ها** برای تقویت
- ❌ **نادیده گرفتن** معاملات زیان‌ده
- ❌ **الگو‌یابی** فقط برای برد

---

## 🎓 نکات یادگیری

### Feature Engine:
هر شمع 80-150 فیچر دارد که نشان‌دهنده‌ی رویدادهای بازار است

### State Engine:
بازار 8 وضعیت دارد که از یکی به دیگری انتقال می‌یابد

### Knowledge Engine:
معاملات موفق گذشته ما را یاد می‌گیرد

### Decision DNA:
تشابه موقعیت فعلی با موقعیت‌های تاریخی که سود دادند

### Backtest Engine:
سیگنال‌ها را در شرایط واقع‌گرایانه (commission، slippage) تست می‌کند

---

## 📞 سوالات متداول

**Q: چگونه برای نماد جدید استفاده کنم؟**
A: تنظیمات Asset DNA را اضافه کنید و pipeline را اجرا کنید

**Q: بهترین timeframe کدام است؟**
A: 5m-15m برای معاملات کوتاه‌مدت، 1h برای بلندمدت

**Q: چند داده نیاز دارم؟**
A: حداقل 1000 شمع، ترجیحاً 1-2 سال برای signal قابل اعتماد

**Q: می‌توانم پول واقعی معامله کنم؟**
A: بعد از بک‌تست موفق و تست روی forward data شروع کنید

**Q: چطور live signal بگیرم؟**
A: استفاده از `pipeline.get_live_signal(latest_ohlcv)`

---

## 🚀 بعدی‌ها:

### نسخه‌های آتی:

- [ ] Telegram alerts
- [ ] Exchange integration (CCXT)
- [ ] Live trading
- [ ] Portfolio optimization
- [ ] Risk management system
- [ ] Performance dashboard

---

## 📜 تاریخچه تغییرات

| نسخه | تاریخ | تغییرات |
|-----|------|---------|
| 4.0 | 1403 | **نسخه اولیه** - تمام ماژول‌های اساسی |

---

**لطفاً README_FA.md را برای اطلاعات کامل‌تر بخوانید**

**آخرین‌سازی:** Farvardin 1403  
**وضعیت:** ✅ Production Ready
