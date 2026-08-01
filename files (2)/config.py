# =============================================================================
# CryptoBrainLive V4 - Configuration File
# =============================================================================

import os
from datetime import datetime

# =============================================================================
# PROJECT STRUCTURE
# =============================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DIRS = {
    'config': os.path.join(BASE_DIR, 'config'),
    'data': os.path.join(BASE_DIR, 'data'),
    'research': os.path.join(BASE_DIR, 'research'),
    'engine': os.path.join(BASE_DIR, 'engine'),
    'backtest': os.path.join(BASE_DIR, 'backtest'),
    'optimizer': os.path.join(BASE_DIR, 'optimizer'),
    'live': os.path.join(BASE_DIR, 'live'),
    'reports': os.path.join(BASE_DIR, 'reports'),
    'logs': os.path.join(BASE_DIR, 'logs'),
    'exports': os.path.join(BASE_DIR, 'exports'),
}

# =============================================================================
# ASSET DNA CONFIGURATIONS
# =============================================================================

ASSET_DNA = {
    'BTCUSDT': {
        'name': 'Bitcoin',
        'type': 'slow',
        'characteristics': 'Liquidity Driven, Deep Mean Reversion',
        'mm_absorption_threshold': 0.65,
        'retail_panic_threshold': 0.58,
        'volume_shock_multiplier': 3.5,
        'energy_sensitivity': 0.7,
        'sweep_detection_enabled': True,
        'institutional_volume_probability': 0.75,
    },
    'SOLUSDT': {
        'name': 'Solana',
        'type': 'fast',
        'characteristics': 'Momentum Driven, Fast Expansion',
        'mm_absorption_threshold': 0.72,
        'retail_panic_threshold': 0.61,
        'volume_shock_multiplier': 3.8,
        'energy_sensitivity': 0.85,
        'sweep_detection_enabled': True,
        'institutional_volume_probability': 0.68,
    },
    'ETHUSDT': {
        'name': 'Ethereum',
        'type': 'medium',
        'characteristics': 'Balanced, Institutional',
        'mm_absorption_threshold': 0.68,
        'retail_panic_threshold': 0.60,
        'volume_shock_multiplier': 3.6,
        'energy_sensitivity': 0.75,
        'sweep_detection_enabled': True,
        'institutional_volume_probability': 0.72,
    },
}

# =============================================================================
# FEATURE ENGINE SETTINGS
# =============================================================================

FEATURE_CONFIG = {
    'geometry': {
        'enabled': True,
        'features': [
            'range', 'body', 'body_ratio', 'upper_wick', 'lower_wick',
            'upper_wick_ratio', 'lower_wick_ratio', 'close_position',
            'open_position', 'candle_direction', 'candle_symmetry',
            'body_center', 'wick_imbalance', 'body_efficiency'
        ]
    },
    'volume': {
        'enabled': True,
        'volume_window': 20,
        'volume_percentile_window': 100,
        'features': [
            'volume', 'rolling_volume_mean', 'rolling_volume_std',
            'volume_percentile', 'volume_shock', 'volume_rank',
            'volume_gradient', 'volume_zscore'
        ]
    },
    'energy': {
        'enabled': True,
        'energy_window': 20,
        'features': [
            'energy', 'energy_gradient', 'energy_acceleration',
            'energy_decay', 'energy_density', 'energy_efficiency',
            'energy_compression', 'energy_release', 'energy_rank'
        ]
    },
    'volatility': {
        'enabled': True,
        'volatility_window': 20,
        'features': [
            'volatility', 'rolling_volatility', 'compression_ratio',
            'expansion_ratio', 'range_percentile', 'volatility_gradient'
        ]
    },
    'liquidity': {
        'enabled': True,
        'lookback_swing': 20,
        'lookback_equal': 30,
        'features': [
            'equal_high_distance', 'equal_low_distance',
            'swing_high_distance', 'swing_low_distance',
            'liquidity_pool_strength', 'liquidity_density',
            'stop_cluster_score', 'liquidity_gap', 'liquidity_balance'
        ]
    },
    'market_maker': {
        'enabled': True,
        'features': [
            'mm_absorption', 'mm_distribution', 'mm_accumulation',
            'mm_release', 'mm_pressure', 'mm_energy', 'mm_trap_score',
            'mm_reversal_score', 'mm_aggression', 'mm_exhaustion'
        ]
    },
    'retail': {
        'enabled': True,
        'features': [
            'retail_fomo', 'retail_panic', 'late_buying', 'late_selling',
            'emotional_volume', 'retail_aggression', 'retail_exhaustion'
        ]
    },
    'white_bar': {
        'enabled': True,
        'features': [
            'white_core_score', 'white_body_score', 'white_volume_score',
            'white_energy_score', 'white_breakout_score', 'white_probability'
        ]
    },
    'context': {
        'enabled': True,
        'trend_window': 50,
        'features': [
            'compression_index', 'expansion_index', 'trend_strength',
            'trend_quality', 'balance_index', 'imbalance_index'
        ]
    }
}

# =============================================================================
# STATE ENGINE SETTINGS
# =============================================================================

STATE_CONFIG = {
    'states': {
        'STATE_00': {'name': 'UNKNOWN', 'priority': 0},
        'STATE_01': {'name': 'QUIET', 'priority': 1},
        'STATE_02': {'name': 'COMPRESSION', 'priority': 2},
        'STATE_03': {'name': 'ACCUMULATION', 'priority': 3},
        'STATE_04': {'name': 'DISTRIBUTION', 'priority': 4},
        'STATE_05': {'name': 'EXPANSION', 'priority': 5},
        'STATE_06': {'name': 'TREND', 'priority': 6},
        'STATE_07': {'name': 'EXHAUSTION', 'priority': 7},
        'STATE_08': {'name': 'REVERSAL', 'priority': 8},
    },
    'valid_transitions': [
        ('STATE_01', 'STATE_02'),
        ('STATE_02', 'STATE_03'),
        ('STATE_03', 'STATE_05'),
        ('STATE_05', 'STATE_06'),
        ('STATE_06', 'STATE_07'),
        ('STATE_07', 'STATE_08'),
        ('STATE_08', 'STATE_01'),
    ],
    'confidence_threshold': 0.60,
    'min_state_bars': 2,
}

# =============================================================================
# DECISION DNA SETTINGS
# =============================================================================

DNA_CONFIG = {
    'component_weights': {
        'geometry_score': 0.10,
        'volume_score': 0.10,
        'energy_score': 0.10,
        'liquidity_score': 0.15,
        'market_maker_score': 0.20,
        'retail_score': 0.10,
        'white_bar_score': 0.10,
        'knowledge_score': 0.10,
        'state_score': 0.05,
        'transition_score': 0.10,
    },
    'signal_quality_grades': {
        'AAA': {'dna_min': 0.90, 'confidence_min': 0.90},
        'AA': {'dna_min': 0.80, 'confidence_min': 0.80},
        'A': {'dna_min': 0.70, 'confidence_min': 0.70},
        'BBB': {'dna_min': 0.60, 'confidence_min': 0.60},
        'BB': {'dna_min': 0.50, 'confidence_min': 0.50},
        'REJECTED': {'dna_min': 0.0, 'confidence_min': 0.0},
    }
}

# =============================================================================
# BACKTEST SETTINGS
# =============================================================================

BACKTEST_CONFIG = {
    'initial_capital': 10000,
    'max_position_size': 0.1,
    'commission': 0.001,  # 0.1%
    'slippage': 0.0005,   # 0.05%
    'risk_per_trade': 0.02,  # 2%
    'max_daily_loss': 0.05,  # 5%
    'use_stop_loss': True,
    'use_take_profit': True,
}

# =============================================================================
# DATA SETTINGS
# =============================================================================

DATA_CONFIG = {
    'input_format': 'parquet',  # csv, parquet, feather, arrow
    'required_columns': ['time', 'open', 'high', 'low', 'close', 'volume'],
    'optional_columns': ['trades', 'taker_buy_volume', 'quote_volume'],
    'min_candles': 1000,
}

# =============================================================================
# OPTIMIZATION SETTINGS
# =============================================================================

OPTIMIZE_CONFIG = {
    'objective': 'profit_factor',  # profit_factor, sharpe, sortino, calmar
    'constraints': {
        'min_trades': 10,
        'min_win_rate': 0.30,
        'max_drawdown': 0.20,
    },
    'parameter_ranges': {
        'mm_absorption_threshold': (0.50, 0.80),
        'retail_panic_threshold': (0.50, 0.75),
        'volume_shock_multiplier': (2.0, 5.0),
    },
}

# =============================================================================
# LOGGING
# =============================================================================

LOGGING_CONFIG = {
    'level': 'INFO',
    'format': '[%(asctime)s] %(name)s - %(levelname)s - %(message)s',
    'log_file': os.path.join(DIRS['logs'], f'cryptobrain_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
}

# =============================================================================
# TELEGRAM SETTINGS (Optional)
# =============================================================================

TELEGRAM_CONFIG = {
    'enabled': False,
    'token': '',
    'chat_id': '',
}

# =============================================================================
# EXCHANGE SETTINGS (Optional)
# =============================================================================

EXCHANGE_CONFIG = {
    'enabled': False,
    'exchange': 'binance',
    'api_key': '',
    'api_secret': '',
}
