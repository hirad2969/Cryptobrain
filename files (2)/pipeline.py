# =============================================================================
# CryptoBrainLive V4 - Main Pipeline
# =============================================================================

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from datetime import datetime
import json

# Import all engines
from config import *
from feature_engine import FeatureEngine
from state_engine import StateEngine
from decision_dna import KnowledgeEngine, DecisionDNA
from backtest_engine import BacktestEngine

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOGGING_CONFIG['log_file']),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class CryptoBrainPipeline:
    """
    Main pipeline that orchestrates all engines
    """
    
    def __init__(self, symbol: str = 'BTCUSDT'):
        self.symbol = symbol
        self.config = {
            'feature_config': FEATURE_CONFIG,
            'state_config': STATE_CONFIG,
            'dna_config': DNA_CONFIG,
            'backtest_config': BACKTEST_CONFIG,
            'asset_dna': ASSET_DNA,
        }
        
        # Initialize all engines
        self.feature_engine = FeatureEngine(symbol, self.config)
        self.state_engine = StateEngine(symbol, self.config)
        self.knowledge_engine = KnowledgeEngine(symbol, self.config)
        self.dna_engine = DecisionDNA(symbol, self.config)
        self.backtest_engine = BacktestEngine(symbol, self.config)
        
        logger.info(f"CryptoBrainLive V4 initialized for {symbol}")
    
    # =========================================================================
    # DATA LOADING & VALIDATION
    # =========================================================================
    
    def load_data(self, filepath: str) -> pd.DataFrame:
        """Load OHLCV data"""
        
        logger.info(f"Loading data from {filepath}")
        
        # Detect format
        if filepath.endswith('.parquet'):
            df = pd.read_parquet(filepath)
        elif filepath.endswith('.csv'):
            df = pd.read_csv(filepath)
        elif filepath.endswith('.feather'):
            df = pd.read_feather(filepath)
        else:
            raise ValueError(f"Unsupported format: {filepath}")
        
        # Validate columns
        required = DATA_CONFIG['required_columns']
        missing = [col for col in required if col not in df.columns]
        
        if missing:
            raise ValueError(f"Missing required columns: {missing}")
        
        # Ensure proper data types
        df['time'] = pd.to_datetime(df['time'])
        for col in ['open', 'high', 'low', 'close', 'volume']:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Sort by time
        df = df.sort_values('time').reset_index(drop=True)
        
        # Check minimum candles
        if len(df) < DATA_CONFIG['min_candles']:
            raise ValueError(f"Insufficient data: {len(df)} candles, need {DATA_CONFIG['min_candles']}")
        
        logger.info(f"Data loaded: {len(df)} candles from {df['time'].min()} to {df['time'].max()}")
        
        return df
    
    def validate_data(self, df: pd.DataFrame) -> bool:
        """Validate data quality"""
        
        logger.info("Validating data...")
        
        # Check for NaN
        nan_count = df[['open', 'high', 'low', 'close', 'volume']].isna().sum()
        if nan_count.sum() > 0:
            logger.warning(f"Found {nan_count.sum()} NaN values, filling...")
            df = df.fillna(method='ffill').fillna(method='bfill')
        
        # Check for zeros
        zero_count = (df['volume'] == 0).sum()
        if zero_count > 0:
            logger.warning(f"Found {zero_count} candles with zero volume")
        
        # Check high >= low
        invalid = (df['high'] < df['low']).sum()
        if invalid > 0:
            logger.error(f"Invalid OHLC: {invalid} candles with high < low")
            return False
        
        logger.info("Data validation complete")
        return True
    
    # =========================================================================
    # FEATURE EXTRACTION
    # =========================================================================
    
    def extract_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extract all features"""
        
        logger.info("Starting feature extraction...")
        
        df = self.feature_engine.calculate_all_features(df)
        
        # Save features
        output_path = Path(DIRS['exports']) / f"{self.symbol}_features.parquet"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(output_path)
        
        logger.info(f"Features saved to {output_path}")
        
        return df
    
    # =========================================================================
    # STATE DETECTION
    # =========================================================================
    
    def detect_states(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect market states"""
        
        logger.info("Detecting market states...")
        
        df = self.state_engine.detect_states(df)
        
        # Save states
        output_path = Path(DIRS['exports']) / f"{self.symbol}_states.parquet"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(output_path)
        
        logger.info(f"States saved to {output_path}")
        
        return df
    
    # =========================================================================
    # SIGNAL GENERATION
    # =========================================================================
    
    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate trading signals"""
        
        logger.info("Generating trading signals...")
        
        signals = []
        
        for idx in range(len(df)):
            row = df.iloc[idx]
            
            # Find similar patterns
            current_features = {
                'mm_absorption': row['mm_absorption'],
                'mm_accumulation': row['mm_accumulation'],
                'retail_panic': row['retail_panic'],
                'volume_shock': row['volume_shock'],
            }
            similar_patterns = self.knowledge_engine.find_similar_patterns(current_features)
            
            # Generate signal
            signal = self.dna_engine.generate_signal(row, similar_patterns)
            signal['index'] = idx
            
            # Add expected metrics
            expected = self.dna_engine.calculate_expected_metrics(similar_patterns)
            signal.update(expected)
            
            signals.append(signal)
        
        # Create signals dataframe
        signals_df = pd.DataFrame(signals)
        
        # Merge with main df
        for col in signals_df.columns:
            if col not in df.columns:
                df[col] = signals_df[col].values
        
        # Save signals
        output_path = Path(DIRS['exports']) / f"{self.symbol}_signals.parquet"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        signals_df.to_parquet(output_path)
        
        logger.info(f"Signals generated: {len(signals_df)} total")
        logger.info(f"Signal quality distribution:\n{signals_df['quality_grade'].value_counts()}")
        
        return df
    
    # =========================================================================
    # BACKTESTING
    # =========================================================================
    
    def run_backtest(self, df: pd.DataFrame, min_quality: str = 'BBB') -> Dict:
        """Run backtest"""
        
        logger.info(f"Running backtest with min quality: {min_quality}")
        
        backtest_result = self.backtest_engine.run_backtest(df, min_quality)
        
        # Save backtest results
        trades_df = pd.DataFrame(backtest_result['trades'])
        output_path = Path(DIRS['backtest']) / f"{self.symbol}_trades.parquet"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        trades_df.to_parquet(output_path)
        
        # Save statistics
        stats_path = Path(DIRS['backtest']) / f"{self.symbol}_stats.json"
        with open(stats_path, 'w') as f:
            json.dump(backtest_result['statistics'], f, indent=2)
        
        # Print report
        self.backtest_engine.print_backtest_report(backtest_result)
        
        return backtest_result
    
    # =========================================================================
    # FULL PIPELINE EXECUTION
    # =========================================================================
    
    def run_complete_pipeline(self, data_path: str, min_signal_quality: str = 'BBB'):
        """Execute complete pipeline"""
        
        print("""
╔════════════════════════════════════════════════════════════════╗
║                  CryptoBrainLive V4
║            Institutional Grade Market Physics Engine
╚════════════════════════════════════════════════════════════════╝
        """)
        
        logger.info("Starting complete pipeline...")
        
        try:
            # Load data
            df = self.load_data(data_path)
            
            # Validate
            if not self.validate_data(df):
                logger.error("Data validation failed")
                return None
            
            # Feature extraction
            df = self.extract_features(df)
            
            # State detection
            df = self.detect_states(df)
            
            # Signal generation
            df = self.generate_signals(df)
            
            # Save processed data
            output_path = Path(DIRS['exports']) / f"{self.symbol}_complete.parquet"
            df.to_parquet(output_path)
            logger.info(f"Complete data saved to {output_path}")
            
            # Backtest
            backtest_result = self.run_backtest(df, min_signal_quality)
            
            logger.info("Pipeline complete!")
            
            return {
                'dataframe': df,
                'backtest': backtest_result,
            }
            
        except Exception as e:
            logger.error(f"Pipeline error: {str(e)}", exc_info=True)
            return None
    
    # =========================================================================
    # LIVE EXECUTION
    # =========================================================================
    
    def get_live_signal(self, latest_ohlcv: Dict) -> Dict:
        """Get signal for latest candle (live trading)"""
        
        logger.info("Generating live signal...")
        
        # Convert to dataframe
        df = pd.DataFrame([latest_ohlcv])
        
        # Calculate features
        df = self.feature_engine.calculate_all_features(df)
        
        # Detect state
        df = self.state_engine.detect_states(df)
        
        # Generate signal
        row = df.iloc[0]
        similar_patterns = self.knowledge_engine.find_similar_patterns({
            'mm_absorption': row['mm_absorption'],
            'mm_accumulation': row['mm_accumulation'],
            'retail_panic': row['retail_panic'],
            'volume_shock': row['volume_shock'],
        })
        
        signal = self.dna_engine.generate_signal(row, similar_patterns)
        
        return signal


# =============================================================================
# EXAMPLE USAGE
# =============================================================================

if __name__ == "__main__":
    
    # Initialize pipeline
    pipeline = CryptoBrainPipeline(symbol='BTCUSDT')
    
    # Example data path (user should provide actual data)
    data_path = '/mnt/user-data/uploads/BTCUSDT_5m.parquet'
    
    # Run complete pipeline
    result = pipeline.run_complete_pipeline(data_path, min_signal_quality='BBB')
    
    if result:
        print("\n✅ Pipeline completed successfully!")
        print(f"\nBacktest Statistics:")
        print(json.dumps(result['backtest']['statistics'], indent=2))
