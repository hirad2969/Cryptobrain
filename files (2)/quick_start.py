#!/usr/bin/env python3
# =============================================================================
# CryptoBrainLive V4 - Quick Start Example
# =============================================================================

"""
سریع‌ترین راه برای شروع با CryptoBrainLive
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging

from pipeline import CryptoBrainPipeline

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_sample_data(days=365, timeframe_minutes=5):
    """
    نمونه داده ایجاد کنید (تاریخی)
    
    برای استفاده واقعی:
    - داده‌های خود را از exchange دانلود کنید
    - یا از API استفاده کنید (ccxt)
    """
    
    logger.info("Creating sample data...")
    
    # زمان‌های شمع
    num_candles = int((days * 24 * 60) / timeframe_minutes)
    times = [
        datetime.now() - timedelta(minutes=timeframe_minutes * i)
        for i in range(num_candles, 0, -1)
    ]
    
    # شروع قیمت
    start_price = 40000.0
    
    # داده‌های تصادفی (ولی واقع‌گرایانه)
    closes = []
    highs = []
    lows = []
    opens = []
    volumes = []
    
    current_price = start_price
    
    for i in range(num_candles):
        # قیمت‌های تصادفی
        change_pct = np.random.normal(0, 0.005)  # 0.5% volatility
        new_price = current_price * (1 + change_pct)
        
        # OHLCV
        open_price = current_price
        close_price = new_price
        high_price = max(current_price, new_price) * (1 + abs(np.random.normal(0, 0.002)))
        low_price = min(current_price, new_price) * (1 - abs(np.random.normal(0, 0.002)))
        volume = np.random.exponential(50000)  # حجم توزیع نمایی
        
        opens.append(open_price)
        closes.append(close_price)
        highs.append(high_price)
        lows.append(low_price)
        volumes.append(volume)
        
        current_price = new_price
    
    # DataFrame
    df = pd.DataFrame({
        'time': times,
        'open': opens,
        'high': highs,
        'low': lows,
        'close': closes,
        'volume': volumes,
    })
    
    logger.info(f"Sample data created: {len(df)} candles")
    logger.info(f"Period: {df['time'].min()} to {df['time'].max()}")
    logger.info(f"Price range: ${df['close'].min():.0f} - ${df['close'].max():.0f}")
    
    return df


def example_1_basic_pipeline():
    """
    مثال 1: Pipeline ساده
    
    اجرای کامل سیستم روی داده‌های نمونه
    """
    
    print("\n" + "="*70)
    print("مثال 1: Pipeline ساده")
    print("="*70 + "\n")
    
    # داده‌های نمونه
    df = create_sample_data(days=30)  # 30 روز داده
    
    # ذخیره موقت
    df.to_parquet('/tmp/sample_data.parquet')
    
    # Pipeline
    pipeline = CryptoBrainPipeline(symbol='BTCUSDT')
    
    # اجرای کامل
    result = pipeline.run_complete_pipeline(
        data_path='/tmp/sample_data.parquet',
        min_signal_quality='BBB'
    )
    
    if result:
        # نتایج
        stats = result['backtest']['statistics']
        
        print(f"""
╔════════════════════════════════════════╗
║         BACKTEST RESULTS
╚════════════════════════════════════════╝

📊 Trade Statistics
├─ Total Trades: {stats['total_trades']}
├─ Win Rate: {stats['win_rate']:.2%}
└─ Profit Factor: {stats['profit_factor']:.2f}

💰 Financial
├─ Total Profit: ${stats['total_profit']:,.2f}
├─ Return: {stats['return_pct']:.2f}%
└─ Avg Trade: ${stats['avg_trade']:,.2f}

📈 Risk
├─ Max Drawdown: {stats['max_drawdown']:.2%}
└─ Sharpe Ratio: {stats['sharpe_ratio']:.2f}

        """)
        
        return result
    
    return None


def example_2_analyze_signals():
    """
    مثال 2: تحلیل سیگنال‌ها
    
    بررسی سیگنال‌های تولید‌شده
    """
    
    print("\n" + "="*70)
    print("مثال 2: تحلیل سیگنال‌ها")
    print("="*70 + "\n")
    
    # داده‌های نمونه
    df = create_sample_data(days=30)
    df.to_parquet('/tmp/sample_data.parquet')
    
    # Pipeline
    pipeline = CryptoBrainPipeline(symbol='BTCUSDT')
    result = pipeline.run_complete_pipeline(
        data_path='/tmp/sample_data.parquet',
        min_signal_quality='A'
    )
    
    if result:
        df_complete = result['dataframe']
        
        # تحلیل سیگنال‌ها
        signal_counts = df_complete['signal_quality'].value_counts()
        
        print("🎯 Signal Quality Distribution:\n")
        for grade in ['AAA', 'AA', 'A', 'BBB', 'BB', 'REJECTED']:
            count = signal_counts.get(grade, 0)
            pct = (count / len(df_complete)) * 100
            print(f"  {grade}: {count:4d} ({pct:5.2f}%)")
        
        # بهترین سیگنال‌ها
        best_signals = df_complete[df_complete['signal_quality'] == 'AAA']
        if len(best_signals) > 0:
            print(f"\n⭐ AAA Signals: {len(best_signals)}")
            print("\nTop 5 AAA Signals:")
            print(best_signals[['time', 'close', 'dna_score', 'state']].head())
        
        return df_complete


def example_3_specific_state_analysis():
    """
    مثال 3: تحلیل وضعیت‌های خاص
    
    بررسی کدام وضعیت‌ها بیشتر سود می‌دهند
    """
    
    print("\n" + "="*70)
    print("مثال 3: تحلیل وضعیت‌های خاص")
    print("="*70 + "\n")
    
    # داده‌های نمونه
    df = create_sample_data(days=30)
    df.to_parquet('/tmp/sample_data.parquet')
    
    # Pipeline
    pipeline = CryptoBrainPipeline(symbol='BTCUSDT')
    result = pipeline.run_complete_pipeline(
        data_path='/tmp/sample_data.parquet',
        min_signal_quality='BBB'
    )
    
    if result:
        df_complete = result['dataframe']
        trades = pd.DataFrame(result['backtest']['trades'])
        
        # تحلیل وضعیت‌ها
        print("📊 Market States Distribution:\n")
        state_dist = df_complete['state'].value_counts()
        for state, count in state_dist.items():
            pct = (count / len(df_complete)) * 100
            print(f"  {state}: {count:4d} ({pct:5.2f}%)")
        
        # کدام وضعیت بیشتر معامله‌ها دارد
        if len(trades) > 0:
            print("\n\n🎯 Trades by State:\n")
            trades_by_state = trades['state'].value_counts()
            for state, count in trades_by_state.items():
                avg_profit = trades[trades['state'] == state]['profit'].mean()
                print(f"  {state}: {count:3d} trades | Avg Profit: ${avg_profit:,.2f}")


def example_4_feature_analysis():
    """
    مثال 4: تحلیل فیچرها
    
    بررسی اینکه کدام فیچرها مهم‌تر است
    """
    
    print("\n" + "="*70)
    print("مثال 4: تحلیل فیچرها")
    print("="*70 + "\n")
    
    # داده‌های نمونه
    df = create_sample_data(days=30)
    df.to_parquet('/tmp/sample_data.parquet')
    
    # Pipeline
    pipeline = CryptoBrainPipeline(symbol='BTCUSDT')
    result = pipeline.run_complete_pipeline(
        data_path='/tmp/sample_data.parquet',
        min_signal_quality='BBB'
    )
    
    if result:
        df_complete = result['dataframe']
        
        # فیچرهای کلیدی
        key_features = [
            'mm_absorption',
            'mm_accumulation',
            'mm_distribution',
            'retail_panic',
            'retail_fomo',
            'volume_shock',
            'energy_gradient',
            'white_probability',
            'energy_density',
            'liquidity_pressure',
        ]
        
        print("🎯 Key Features Statistics:\n")
        print(f"{'Feature':<25} {'Mean':>10} {'Std':>10} {'Min':>10} {'Max':>10}")
        print("-" * 65)
        
        for feat in key_features:
            if feat in df_complete.columns:
                mean = df_complete[feat].mean()
                std = df_complete[feat].std()
                min_val = df_complete[feat].min()
                max_val = df_complete[feat].max()
                
                print(f"{feat:<25} {mean:>10.3f} {std:>10.3f} {min_val:>10.3f} {max_val:>10.3f}")


def example_5_export_for_trading():
    """
    مثال 5: صادرات برای معاملات زندگی
    
    ذخیره سیگنال‌های خوب برای استفاده در معاملات
    """
    
    print("\n" + "="*70)
    print("مثال 5: صادرات برای معاملات زندگی")
    print("="*70 + "\n")
    
    # داده‌های نمونه
    df = create_sample_data(days=30)
    df.to_parquet('/tmp/sample_data.parquet')
    
    # Pipeline
    pipeline = CryptoBrainPipeline(symbol='BTCUSDT')
    result = pipeline.run_complete_pipeline(
        data_path='/tmp/sample_data.parquet',
        min_signal_quality='A'
    )
    
    if result:
        df_complete = result['dataframe']
        
        # سیگنال‌های خوب فقط
        good_signals = df_complete[df_complete['signal_quality'].isin(['AAA', 'AA', 'A'])]
        
        # فقط ستون‌های مهم
        export_df = good_signals[[
            'time',
            'open',
            'high',
            'low',
            'close',
            'volume',
            'signal_direction',
            'dna_score',
            'state',
            'expected_rr',
            'expected_pf',
        ]].copy()
        
        # ذخیره
        export_path = '/tmp/signals_for_trading.csv'
        export_df.to_csv(export_path, index=False)
        
        print(f"✅ Signals exported to: {export_path}")
        print(f"📊 Total signals: {len(export_df)}")
        print(f"\nFirst 5 signals:")
        print(export_df.head())


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    
    print("""
╔═══════════════════════════════════════════════════════════════╗
║                CryptoBrainLive V4
║              Quick Start Examples
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    # انتخاب کنید کدام مثال را اجرا کنید:
    
    # example_1_basic_pipeline()        # اجرای کامل
    # example_2_analyze_signals()       # تحلیل سیگنال‌ها
    # example_3_specific_state_analysis()  # تحلیل وضعیت‌ها
    # example_4_feature_analysis()      # تحلیل فیچرها
    # example_5_export_for_trading()    # صادرات
    
    # یا اجرای تمام‌شان:
    result1 = example_1_basic_pipeline()
    if result1:
        example_2_analyze_signals()
        example_3_specific_state_analysis()
        example_4_feature_analysis()
        example_5_export_for_trading()
    
    print("\n" + "="*70)
    print("✅ تمام مثال‌ها اجرا شدند!")
    print("="*70)
