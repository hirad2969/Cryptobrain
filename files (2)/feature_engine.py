# =============================================================================
# CryptoBrainLive V4 - Feature Engine
# =============================================================================

import pandas as pd
import numpy as np
from typing import Tuple, Dict
import logging

logger = logging.getLogger(__name__)

class FeatureEngine:
    """
    Feature Engine transforms raw OHLCV into market physics representation
    """
    
    def __init__(self, symbol: str, config: dict):
        self.symbol = symbol
        self.config = config
        self.features_generated = 0
    
    # =========================================================================
    # MODULE 01: CANDLE GEOMETRY
    # =========================================================================
    
    def calculate_geometry_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate candle geometry features"""
        
        o = df['open'].values
        h = df['high'].values
        l = df['low'].values
        c = df['close'].values
        
        # Basic geometry
        df['range'] = h - l
        df['body'] = np.abs(c - o)
        df['body_ratio'] = df['body'] / (df['range'] + 1e-8)
        
        # Wicks
        df['upper_wick'] = h - np.maximum(c, o)
        df['lower_wick'] = np.minimum(c, o) - l
        df['upper_wick_ratio'] = df['upper_wick'] / (df['range'] + 1e-8)
        df['lower_wick_ratio'] = df['lower_wick'] / (df['range'] + 1e-8)
        
        # Position metrics
        df['close_position'] = (c - l) / (df['range'] + 1e-8)
        df['open_position'] = (o - l) / (df['range'] + 1e-8)
        
        # Direction
        df['candle_direction'] = np.sign(c - o)  # 1=bullish, -1=bearish
        
        # Symmetry
        df['candle_symmetry'] = 1 - np.abs(df['upper_wick'] - df['lower_wick']) / (df['range'] + 1e-8)
        
        # Body center
        df['body_center'] = (np.maximum(c, o) + np.minimum(c, o)) / 2
        
        # Wick imbalance
        df['wick_imbalance'] = (df['upper_wick'] - df['lower_wick']) / (df['range'] + 1e-8)
        
        # Body efficiency (how much of range is body)
        df['body_efficiency'] = df['body'] / (df['range'] + 1e-8)
        
        logger.info(f"Geometry features calculated for {self.symbol}")
        self.features_generated += 14
        
        return df
    
    # =========================================================================
    # MODULE 02: PRICE DYNAMICS
    # =========================================================================
    
    def calculate_price_dynamics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate price movement features"""
        
        c = df['close'].values
        h = df['high'].values
        l = df['low'].values
        
        # Price changes
        df['price_change'] = c - np.roll(c, 1)
        df['absolute_move'] = np.abs(df['price_change'])
        df['net_move'] = c - np.roll(c, 5)  # 5-candle move
        
        # Gaps
        df['gap'] = np.roll(l, 1) - h
        df['gap_ratio'] = df['gap'] / (np.roll(c, 1) + 1e-8)
        
        # Speed metrics
        df['expansion_speed'] = (df['range'] - df['range'].shift(1)) / (df['range'].shift(1) + 1e-8)
        df['compression_speed'] = -df['expansion_speed']
        
        # Rolling range
        window = self.config['feature_config'].get('volatility', {}).get('volatility_window', 20)
        df['rolling_range'] = df['range'].rolling(window).mean()
        df['range_acceleration'] = df['range'] - df['rolling_range']
        
        # Acceleration
        df['price_acceleration'] = df['price_change'].diff()
        df['price_velocity'] = df['price_change'].rolling(5).mean()
        
        # Efficiency
        df['price_efficiency'] = np.abs(df['net_move']) / (df['absolute_move'].rolling(5).sum() + 1e-8)
        
        # Move density
        df['move_density'] = df['absolute_move'] / (df['range'] + 1e-8)
        
        logger.info(f"Price dynamics calculated for {self.symbol}")
        self.features_generated += 11
        
        return df
    
    # =========================================================================
    # MODULE 03: VOLUME ENGINE
    # =========================================================================
    
    def calculate_volume_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate volume-based features"""
        
        v = df['volume'].values
        window = self.config['feature_config']['volume']['volume_window']
        percentile_window = self.config['feature_config']['volume']['volume_percentile_window']
        
        # Volume statistics
        df['rolling_volume_mean'] = df['volume'].rolling(window).mean()
        df['rolling_volume_std'] = df['volume'].rolling(window).std()
        
        # Percentile
        df['volume_percentile'] = df['volume'].rolling(percentile_window).apply(
            lambda x: (x.iloc[-1] > x).sum() / len(x) * 100
        )
        
        # Volume shock (Z-score like metric)
        df['volume_zscore'] = (df['volume'] - df['rolling_volume_mean']) / (df['rolling_volume_std'] + 1e-8)
        df['volume_shock'] = np.maximum(df['volume_zscore'], 0)
        
        # Volume rank
        df['volume_rank'] = df['volume'].rolling(100).apply(
            lambda x: (x.iloc[-1] > x).sum() / len(x) if len(x) > 0 else 0
        )
        
        # Volume gradient
        df['volume_gradient'] = (df['volume'] - df['volume'].shift(1)) / (df['volume'].shift(1) + 1e-8)
        df['volume_acceleration'] = df['volume_gradient'].diff()
        
        # Volume density
        df['volume_density'] = df['volume'] / (df['rolling_volume_mean'] + 1e-8)
        
        # Relative volume
        df['relative_volume'] = df['volume'] / df['rolling_volume_mean']
        
        logger.info(f"Volume features calculated for {self.symbol}")
        self.features_generated += 10
        
        return df
    
    # =========================================================================
    # MODULE 04: ENERGY ENGINE
    # =========================================================================
    
    def calculate_energy_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate energy (Volume × Range) features"""
        
        window = self.config['feature_config']['energy']['energy_window']
        
        # Base energy = Volume × Range
        df['energy'] = df['volume'] * df['range']
        
        # Energy statistics
        df['energy_ma'] = df['energy'].rolling(window).mean()
        df['energy_gradient'] = (df['energy'] - df['energy'].shift(1)) / (df['energy'].shift(1) + 1e-8)
        df['energy_acceleration'] = df['energy_gradient'].diff()
        
        # Energy decay
        df['energy_decay'] = df['energy'] / (df['energy'].shift(1) + 1e-8)
        
        # Energy density
        df['energy_density'] = df['energy'] / (df['energy_ma'] + 1e-8)
        
        # Energy efficiency
        df['energy_efficiency'] = np.abs(df['price_change']) / (df['energy'] + 1e-8)
        
        # Energy compression/release
        df['energy_compression'] = 1 - df['energy_density']
        df['energy_release'] = df['energy_density'] - 1
        
        # Energy rank
        df['energy_rank'] = df['energy'].rolling(100).apply(
            lambda x: (x.iloc[-1] > x).sum() / len(x) if len(x) > 0 else 0
        )
        
        logger.info(f"Energy features calculated for {self.symbol}")
        self.features_generated += 10
        
        return df
    
    # =========================================================================
    # MODULE 05: VOLATILITY ENGINE
    # =========================================================================
    
    def calculate_volatility_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate volatility features"""
        
        window = self.config['feature_config']['volatility']['volatility_window']
        
        # Volatility
        df['volatility'] = df['close'].pct_change().rolling(window).std()
        df['rolling_volatility'] = df['volatility'].rolling(window).mean()
        
        # Compression/Expansion
        df['compression_ratio'] = df['range'] / (df['range'].rolling(window).mean() + 1e-8)
        df['expansion_ratio'] = df['compression_ratio']
        
        # Range percentile
        df['range_percentile'] = df['range'].rolling(100).apply(
            lambda x: (x.iloc[-1] > x).sum() / len(x) * 100 if len(x) > 0 else 0
        )
        
        # Volatility gradient
        df['volatility_gradient'] = df['volatility'].diff()
        df['volatility_decay'] = -df['volatility_gradient']
        
        # Range cluster
        range_ma = df['range'].rolling(20).mean()
        df['range_cluster'] = df['range'] / (range_ma + 1e-8)
        
        logger.info(f"Volatility features calculated for {self.symbol}")
        self.features_generated += 7
        
        return df
    
    # =========================================================================
    # MODULE 06: LIQUIDITY ENGINE
    # =========================================================================
    
    def calculate_liquidity_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate liquidity-based features"""
        
        h = df['high'].values
        l = df['low'].values
        c = df['close'].values
        
        swing_lookback = self.config['feature_config']['liquidity']['lookback_swing']
        equal_lookback = self.config['feature_config']['liquidity']['lookback_equal']
        
        # Swing highs and lows
        df['swing_high'] = h.rolling(swing_lookback).max() if isinstance(h, pd.Series) else \
            pd.Series(h).rolling(swing_lookback).max().values
        df['swing_low'] = l.rolling(swing_lookback).min() if isinstance(l, pd.Series) else \
            pd.Series(l).rolling(swing_lookback).min().values
        
        # Equal highs/lows distance
        df['equal_high_distance'] = np.abs(h - h.shift(equal_lookback))
        df['equal_low_distance'] = np.abs(l - l.shift(equal_lookback))
        
        # Swing distance
        df['swing_high_distance'] = np.abs(h - df['swing_high'])
        df['swing_low_distance'] = np.abs(l - df['swing_low'])
        
        # Liquidity pool strength
        pool_window = 20
        df['liquidity_pool_strength'] = (df['equal_high_distance'] + df['equal_low_distance']) / 2
        
        # Liquidity density
        df['liquidity_density'] = df['volume'] / (df['liquidity_pool_strength'] + 1e-8)
        
        # Stop cluster score
        df['stop_cluster_score'] = (df['equal_high_distance'] + df['equal_low_distance']) / \
                                   (df['range'] + 1e-8)
        
        # Liquidity gaps
        df['liquidity_gap'] = df['swing_high_distance'] + df['swing_low_distance']
        
        # Liquidity balance
        df['liquidity_balance'] = (df['equal_high_distance'] - df['equal_low_distance']) / \
                                  (df['equal_high_distance'] + df['equal_low_distance'] + 1e-8)
        
        # Liquidity pressure
        df['liquidity_pressure'] = df['volume'] * df['range'] / (df['liquidity_gap'] + 1e-8)
        
        logger.info(f"Liquidity features calculated for {self.symbol}")
        self.features_generated += 9
        
        return df
    
    # =========================================================================
    # MODULE 07: MARKET MAKER ENGINE
    # =========================================================================
    
    def calculate_market_maker_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect smart money footprints"""
        
        # MM Absorption: High Volume + Small Body + Large Wicks
        df['mm_absorption'] = (
            (df['relative_volume'] > 1.2) &
            (df['body_ratio'] < 0.3) &
            ((df['upper_wick_ratio'] > 0.4) | (df['lower_wick_ratio'] > 0.4))
        ).astype(float)
        
        # Smooth with rolling average
        df['mm_absorption'] = df['mm_absorption'].rolling(3).mean()
        
        # MM Distribution: High Volume + High Body + Near High
        df['mm_distribution'] = (
            (df['relative_volume'] > 1.2) &
            (df['body_ratio'] > 0.6) &
            (df['close_position'] > 0.7)
        ).astype(float).rolling(3).mean()
        
        # MM Accumulation: Repeated Absorption + Energy Rising
        df['mm_accumulation'] = (
            (df['mm_absorption'] > 0.5) &
            (df['energy_gradient'] > 0)
        ).astype(float).rolling(3).mean()
        
        # MM Release: Distribution + Falling Energy
        df['mm_release'] = (
            (df['mm_distribution'] > 0.5) &
            (df['energy_gradient'] < 0)
        ).astype(float).rolling(3).mean()
        
        # MM Pressure: Combination of volume and direction
        df['mm_pressure'] = (df['volume_shock'] * df['energy_gradient']) / 2
        df['mm_pressure'] = np.tanh(df['mm_pressure'])  # Normalize to 0-1
        
        # MM Energy
        df['mm_energy'] = df['energy_density'] * df['volume_density']
        
        # MM Trap Score: Absorption + Opposite direction move
        df['mm_trap_score'] = df['mm_absorption'] * (1 + df['wick_imbalance'].abs())
        
        # MM Reversal Score
        df['mm_reversal_score'] = (
            (df['mm_absorption'] > 0.6) &
            (df['candle_direction'] * df['wick_imbalance'].shift(1) > 0)
        ).astype(float).rolling(2).mean()
        
        # MM Aggression: High relative volume
        df['mm_aggression'] = np.tanh(df['volume_shock'] / 2)
        
        # MM Exhaustion: Falling energy after distribution
        df['mm_exhaustion'] = (
            (df['mm_distribution'] > 0.5) &
            (df['energy_decay'] < 1.0)
        ).astype(float).rolling(3).mean()
        
        # Fill NaN values
        for col in df.columns:
            if col.startswith('mm_'):
                df[col] = df[col].fillna(0)
        
        logger.info(f"Market Maker features calculated for {self.symbol}")
        self.features_generated += 10
        
        return df
    
    # =========================================================================
    # MODULE 08: RETAIL ENGINE
    # =========================================================================
    
    def calculate_retail_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect retail behavior patterns"""
        
        # Retail FOMO: Price Expanding + Late Volume + Peak Buying
        df['retail_fomo'] = (
            (df['expansion_ratio'] > 1.2) &
            (df['volume_shock'] > 2) &
            (df['close_position'] > 0.6)
        ).astype(float).rolling(3).mean()
        
        # Retail Panic: Price Falling + Volume Exploding + Absorption
        df['retail_panic'] = (
            (df['price_change'] < 0) &
            (df['volume_shock'] > 2.5) &
            (df['mm_absorption'] > 0.5)
        ).astype(float).rolling(2).mean()
        
        # Late Buying: High volume + Near High + After expansion
        df['late_buying'] = (
            (df['relative_volume'] > 1.5) &
            (df['close_position'] > 0.65) &
            (df['expansion_ratio'] > 1.1)
        ).astype(float).rolling(3).mean()
        
        # Late Selling: High volume + Near Low + After compression
        df['late_selling'] = (
            (df['relative_volume'] > 1.5) &
            (df['close_position'] < 0.35) &
            (df['expansion_ratio'] < 0.9)
        ).astype(float).rolling(3).mean()
        
        # Emotional Volume: High volatility + High volume spike
        df['emotional_volume'] = df['volatility'] * df['volume_shock']
        df['emotional_volume'] = np.tanh(df['emotional_volume'] / 2)
        
        # Retail Aggression: Volume shock with small bodies
        df['retail_aggression'] = (df['volume_shock'] * (1 - df['body_ratio'])).rolling(3).mean()
        
        # Retail Exhaustion: After prolonged retail activity
        df['retail_exhaustion'] = (
            ((df['retail_fomo'] > 0.5) | (df['retail_panic'] > 0.5)) &
            (df['energy_decay'] < 1.0)
        ).astype(float).rolling(5).mean()
        
        # Fill NaN
        for col in df.columns:
            if col.startswith('retail_'):
                df[col] = df[col].fillna(0)
        
        logger.info(f"Retail features calculated for {self.symbol}")
        self.features_generated += 7
        
        return df
    
    # =========================================================================
    # MODULE 09: WHITE BAR ENGINE
    # =========================================================================
    
    def calculate_white_bar_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect institutional expansion candles"""
        
        # White Core: Large body + Direction
        df['white_core_score'] = (
            (df['body_ratio'] > 0.6) &
            (df['candle_direction'] > 0)
        ).astype(float) * df['body_efficiency']
        
        # White Body Score
        df['white_body_score'] = df['body_efficiency'] * df['candle_direction'].clip(0, 1)
        
        # White Volume Score: High volume + White body
        df['white_volume_score'] = (df['relative_volume'] > 1.0).astype(float) * df['white_core_score']
        
        # White Energy Score
        df['white_energy_score'] = (df['energy_density'] > 1.0).astype(float) * df['white_core_score']
        
        # White Breakout Score: New high + White bar
        high_20 = df['high'].rolling(20).max()
        df['white_breakout_score'] = (
            (df['high'] > high_20.shift(1)) &
            (df['white_core_score'] > 0.5)
        ).astype(float)
        
        # White Follow Through: After white breakout
        df['white_followthrough_score'] = df['white_breakout_score'].shift(1) * df['white_core_score']
        
        # White Failure: White bar but closes near low
        df['white_failure_score'] = (
            (df['white_core_score'] > 0.5) &
            (df['close_position'] < 0.3)
        ).astype(float)
        
        # White Rank
        df['white_rank'] = df['white_core_score'].rolling(100).apply(
            lambda x: (x.iloc[-1] > x).sum() / len(x) if len(x) > 0 else 0
        )
        
        # White Probability
        df['white_probability'] = (
            df['white_core_score'] * 0.3 +
            df['white_volume_score'] * 0.3 +
            df['white_energy_score'] * 0.4
        ).rolling(3).mean()
        
        # Fill NaN
        for col in df.columns:
            if col.startswith('white_'):
                df[col] = df[col].fillna(0)
        
        logger.info(f"White Bar features calculated for {self.symbol}")
        self.features_generated += 8
        
        return df
    
    # =========================================================================
    # MODULE 10: CONTEXT ENGINE
    # =========================================================================
    
    def calculate_context_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate market context features"""
        
        trend_window = self.config['feature_config']['context']['trend_window']
        
        # Compression Index: Low range relative to history
        mean_range = df['range'].rolling(trend_window).mean()
        df['compression_index'] = df['range'] / (mean_range + 1e-8)
        
        # Expansion Index: High range relative to history
        df['expansion_index'] = df['compression_index']  # Same metric
        
        # Trend Strength: Directional consistency
        close_diffs = df['close'].diff() > 0
        df['trend_strength'] = close_diffs.rolling(trend_window).sum() / trend_window
        
        # Trend Quality: Strong trend with high efficiency
        df['trend_quality'] = df['trend_strength'] * df['price_efficiency']
        
        # Trend Age: How many bars in current trend
        def trend_age(series):
            changes = (series.diff() != 0).astype(int)
            return changes.rolling(len(series)).sum()
        
        df['trend_age'] = trend_age(close_diffs)
        
        # Balance Index: Volume balance between bulls and bears
        up_volume = df['volume'] * (df['candle_direction'] > 0).astype(float)
        down_volume = df['volume'] * (df['candle_direction'] < 0).astype(float)
        df['balance_index'] = (up_volume.rolling(20).sum() - down_volume.rolling(20).sum()) / \
                              (up_volume.rolling(20).sum() + down_volume.rolling(20).sum() + 1e-8)
        
        # Imbalance Index
        df['imbalance_index'] = np.abs(df['balance_index'])
        
        logger.info(f"Context features calculated for {self.symbol}")
        self.features_generated += 7
        
        return df
    
    # =========================================================================
    # MAIN EXECUTION
    # =========================================================================
    
    def calculate_all_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all features"""
        
        logger.info(f"Starting Feature Engine for {self.symbol}")
        logger.info(f"Input data shape: {df.shape}")
        
        # Reset counter
        self.features_generated = 0
        
        # Execute all modules
        df = self.calculate_geometry_features(df)
        df = self.calculate_price_dynamics(df)
        df = self.calculate_volume_features(df)
        df = self.calculate_energy_features(df)
        df = self.calculate_volatility_features(df)
        df = self.calculate_liquidity_features(df)
        df = self.calculate_market_maker_features(df)
        df = self.calculate_retail_features(df)
        df = self.calculate_white_bar_features(df)
        df = self.calculate_context_features(df)
        
        # Fill NaN values
        df = df.fillna(0)
        
        logger.info(f"Total features generated: {self.features_generated}")
        logger.info(f"Output data shape: {df.shape}")
        
        return df
