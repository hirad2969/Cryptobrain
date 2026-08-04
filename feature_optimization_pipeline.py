"""
Feature Optimization Pipeline for Market Explosion Prediction
Combines feature importance ranking, error analysis, and combinatorial optimization
for BTCUSDT and ZECUSDT market data.

Author: CryptoBrain Research
"""

import pandas as pd
import numpy as np
from itertools import combinations
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import mutual_info_classif
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, 
    f1_score, confusion_matrix, roc_auc_score
)
import warnings
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Union
import json
from datetime import datetime

warnings.filterwarnings('ignore')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('feature_optimization.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class FeatureOptimizationPipeline:
    """
    Complete pipeline for feature ranking, error analysis, and optimization.
    """
    
    def __init__(self, random_state: int = 42):
        """Initialize pipeline with random state for reproducibility."""
        self.random_state = random_state
        self.feature_importance_scores = {}
        self.error_metrics = {}
        self.best_combinations = {}
        self.scaler = StandardScaler()
        
    def load_dataset(self, filepath: str, asset_name: str) -> Tuple[pd.DataFrame, str]:
        """
        Load and validate dataset.
        
        Args:
            filepath: Path to CSV/parquet file
            asset_name: Asset identifier (BTCUSDT, ZECUSDT, etc.)
            
        Returns:
            DataFrame and asset name
        """
        try:
            if filepath.endswith('.parquet'):
                df = pd.read_parquet(filepath)
            else:
                df = pd.read_csv(filepath)
            
            logger.info(f"✓ Loaded {asset_name}: {df.shape[0]} rows × {df.shape[1]} columns")
            return df, asset_name
        except Exception as e:
            logger.error(f"✗ Failed to load {filepath}: {str(e)}")
            raise
    
    def validate_and_prepare_data(
        self, 
        df: pd.DataFrame,
        target_col: str = 'explosion_direction',
        magnitude_col: str = 'explosion_magnitude'
    ) -> Tuple[pd.DataFrame, np.ndarray, np.ndarray]:
        """
        Validate data structure and prepare features/targets.
        
        Args:
            df: Input DataFrame
            target_col: Name of direction target column
            magnitude_col: Name of magnitude target column
            
        Returns:
            Features DataFrame, direction targets, magnitude targets
        """
        # Check for required columns
        if target_col not in df.columns:
            raise ValueError(f"Target column '{target_col}' not found in dataset")
        
        # Remove rows with NaN in target
        df_clean = df.dropna(subset=[target_col])
        
        # Separate features and targets
        feature_cols = [col for col in df_clean.columns 
                       if col not in [target_col, magnitude_col, 'timestamp', 'date']]
        
        X = df_clean[feature_cols].fillna(0)
        y_direction = df_clean[target_col].values
        y_magnitude = df_clean[magnitude_col].values if magnitude_col in df_clean.columns else None
        
        logger.info(f"✓ Prepared data: {X.shape[0]} samples × {X.shape[1]} features")
        logger.info(f"  Target distribution: {np.bincount(y_direction.astype(int))}")
        
        return X, y_direction, y_magnitude, feature_cols
    
    def rank_features_random_forest(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        top_n: int = 20
    ) -> Dict[str, float]:
        """
        Rank features using Random Forest importance.
        
        Args:
            X: Feature matrix
            y: Target vector
            top_n: Number of top features to return
            
        Returns:
            Dictionary of feature names to importance scores
        """
        logger.info("🔍 Running Random Forest feature importance analysis...")
        
        rf = RandomForestClassifier(
            n_estimators=200,
            max_depth=15,
            min_samples_split=10,
            random_state=self.random_state,
            n_jobs=-1
        )
        
        rf.fit(X, y)
        
        importances = pd.Series(
            rf.feature_importances_,
            index=X.columns
        ).sort_values(ascending=False)
        
        top_features = dict(importances.head(top_n))
        
        logger.info(f"✓ Top {top_n} features by Random Forest importance:")
        for i, (feat, score) in enumerate(top_features.items(), 1):
            logger.info(f"  {i:2d}. {feat:30s} → {score:.6f}")
        
        return top_features
    
    def rank_features_mutual_information(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        top_n: int = 20
    ) -> Dict[str, float]:
        """
        Rank features using Mutual Information.
        
        Args:
            X: Feature matrix
            y: Target vector
            top_n: Number of top features to return
            
        Returns:
            Dictionary of feature names to mutual information scores
        """
        logger.info("🔍 Running Mutual Information feature ranking...")
        
        mi_scores = mutual_info_classif(X, y, random_state=self.random_state)
        
        mi_series = pd.Series(
            mi_scores,
            index=X.columns
        ).sort_values(ascending=False)
        
        top_features = dict(mi_series.head(top_n))
        
        logger.info(f"✓ Top {top_n} features by Mutual Information:")
        for i, (feat, score) in enumerate(top_features.items(), 1):
            logger.info(f"  {i:2d}. {feat:30s} → {score:.6f}")
        
        return top_features
    
    def ensemble_feature_ranking(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        top_n: int = 20
    ) -> List[str]:
        """
        Combine RF and MI rankings for robust feature selection.
        
        Args:
            X: Feature matrix
            y: Target vector
            top_n: Number of top features to return
            
        Returns:
            List of top feature names
        """
        rf_ranks = self.rank_features_random_forest(X, y, top_n=len(X.columns))
        mi_ranks = self.rank_features_mutual_information(X, y, top_n=len(X.columns))
        
        # Assign positions in ranking
        rf_positions = {feat: i for i, feat in enumerate(rf_ranks.keys())}
        mi_positions = {feat: i for i, feat in enumerate(mi_ranks.keys())}
        
        # Calculate average position
        combined_scores = {}
        for feat in X.columns:
            rf_pos = rf_positions.get(feat, len(X.columns))
            mi_pos = mi_positions.get(feat, len(X.columns))
            combined_scores[feat] = (rf_pos + mi_pos) / 2
        
        top_features = sorted(combined_scores.items(), key=lambda x: x[1])[:top_n]
        
        logger.info(f"\n✓ Ensemble-ranked top {top_n} features:")
        for i, (feat, score) in enumerate(top_features, 1):
            logger.info(f"  {i:2d}. {feat:30s} (avg rank: {score:.1f})")
        
        return [feat for feat, _ in top_features]
    
    def calculate_error_metrics(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        feature_subset: List[str],
        test_size: float = 0.2
    ) -> Dict[str, float]:
        """
        Calculate win rate, false positive rate, and false negative rate.
        
        Args:
            X: Feature matrix
            y: Target vector
            feature_subset: List of features to use
            test_size: Test set size fraction
            
        Returns:
            Dictionary of error metrics
        """
        X_subset = X[feature_subset]
        X_train, X_test, y_train, y_test = train_test_split(
            X_subset, y, test_size=test_size, random_state=self.random_state
        )
        
        # Train simple classifier
        clf = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=self.random_state,
            n_jobs=-1
        )
        clf.fit(X_train, y_train)
        y_pred = clf.predict(X_test)
        
        # Calculate metrics
        tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()
        
        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred, zero_division=0)
        recall = recall_score(y_test, y_pred, zero_division=0)
        f1 = f1_score(y_test, y_pred, zero_division=0)
        
        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0
        fnr = fn / (fn + tp) if (fn + tp) > 0 else 0
        
        return {
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1_score': f1,
            'fpr': fpr,  # False Positive Rate
            'fnr': fnr,  # False Negative Rate
            'tp': int(tp),
            'fp': int(fp),
            'tn': int(tn),
            'fn': int(fn)
        }
    
    def analyze_top_features(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        top_features: List[str]
    ) -> pd.DataFrame:
        """
        Calculate individual error metrics for each top feature.
        
        Args:
            X: Feature matrix
            y: Target vector
            top_features: List of top feature names
            
        Returns:
            DataFrame with metrics for each feature
        """
        logger.info("\n📊 Analyzing individual feature performance...")
        
        results = []
        for feature in top_features:
            metrics = self.calculate_error_metrics(X, y, [feature])
            results.append({
                'Feature': feature,
                'Accuracy': metrics['accuracy'],
                'Precision': metrics['precision'],
                'Recall': metrics['recall'],
                'F1-Score': metrics['f1_score'],
                'FPR': metrics['fpr'],
                'FNR': metrics['fnr'],
            })
        
        results_df = pd.DataFrame(results).sort_values('F1-Score', ascending=False)
        
        logger.info("\n✓ Individual feature performance:")
        logger.info(results_df.to_string(index=False))
        
        return results_df
    
    def grid_search_combinations(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        top_features: List[str],
        min_size: int = 2,
        max_size: int = 4,
        max_combinations: int = 500
    ) -> List[Dict]:
        """
        Test combinations of features to find optimal subset.
        
        Args:
            X: Feature matrix
            y: Target vector
            top_features: List of top features to combine
            min_size: Minimum combination size
            max_size: Maximum combination size
            max_combinations: Maximum combinations to test
            
        Returns:
            List of results sorted by F1-score
        """
        logger.info(f"\n🔬 Grid searching feature combinations ({min_size}-{max_size} metrics)...")
        
        results = []
        combo_count = 0
        
        for size in range(min_size, max_size + 1):
            for combo in combinations(top_features, size):
                if combo_count >= max_combinations:
                    logger.warning(f"⚠ Reached max combinations limit ({max_combinations})")
                    break
                
                try:
                    metrics = self.calculate_error_metrics(X, y, list(combo))
                    
                    results.append({
                        'combination': combo,
                        'size': len(combo),
                        'accuracy': metrics['accuracy'],
                        'precision': metrics['precision'],
                        'recall': metrics['recall'],
                        'f1_score': metrics['f1_score'],
                        'fpr': metrics['fpr'],
                        'fnr': metrics['fnr'],
                        'tp': metrics['tp'],
                        'fp': metrics['fp'],
                        'tn': metrics['tn'],
                        'fn': metrics['fn']
                    })
                    
                    combo_count += 1
                    
                    if combo_count % 50 == 0:
                        logger.info(f"  Tested {combo_count} combinations...")
                
                except Exception as e:
                    logger.warning(f"  Skipped combination {combo}: {str(e)}")
                    continue
            
            if combo_count >= max_combinations:
                break
        
        results_df = pd.DataFrame(results).sort_values('f1_score', ascending=False)
        
        logger.info(f"\n✓ Tested {len(results_df)} combinations")
        logger.info("\nTop 10 combinations by F1-Score:")
        
        for idx, row in results_df.head(10).iterrows():
            logger.info(
                f"  {row['combination']} | "
                f"F1: {row['f1_score']:.4f} | "
                f"Acc: {row['accuracy']:.4f} | "
                f"FPR: {row['fpr']:.4f}"
            )
        
        return results_df.to_dict('records')
    
    def generate_summary_report(
        self,
        asset_name: str,
        top_features: List[str],
        feature_analysis: pd.DataFrame,
        combinations_results: List[Dict],
        output_dir: str = 'optimization_results'
    ) -> Dict:
        """
        Generate comprehensive summary report.
        
        Args:
            asset_name: Asset identifier
            top_features: Top ranked features
            feature_analysis: Individual feature metrics
            combinations_results: Grid search results
            output_dir: Directory to save reports
            
        Returns:
            Summary dictionary
        """
        Path(output_dir).mkdir(exist_ok=True)
        
        # Best combination
        best_combo = combinations_results[0]
        best_metrics = {
            'Best_Metric_Combination': best_combo['combination'],
            'Combination_Size': best_combo['size'],
            'Combined_Win_Rate': best_combo['accuracy'],
            'Combined_Precision': best_combo['precision'],
            'Combined_Recall': best_combo['recall'],
            'Combined_F1_Score': best_combo['f1_score'],
            'False_Positive_Rate': best_combo['fpr'],
            'False_Negative_Rate': best_combo['fnr'],
            'Average_Error_Percent': (best_combo['fpr'] + best_combo['fnr']) * 100 / 2
        }
        
        # Create summary DataFrame
        summary_df = pd.DataFrame([{
            'Asset': asset_name,
            **best_metrics
        }])
        
        # Save reports
        summary_path = f"{output_dir}/{asset_name}_optimization_summary.csv"
        summary_df.to_csv(summary_path, index=False)
        
        features_path = f"{output_dir}/{asset_name}_feature_analysis.csv"
        feature_analysis.to_csv(features_path, index=False)
        
        combinations_path = f"{output_dir}/{asset_name}_combinations_results.csv"
        pd.DataFrame(combinations_results[:100]).to_csv(combinations_path, index=False)
        
        logger.info(f"\n✓ Reports saved to {output_dir}/")
        logger.info(f"\n{'='*70}")
        logger.info(f"OPTIMIZATION SUMMARY FOR {asset_name}")
        logger.info(f"{'='*70}")
        logger.info(summary_df.to_string(index=False))
        logger.info(f"{'='*70}")
        
        return best_metrics
    
    def print_historical_signals(
        self,
        df: pd.DataFrame,
        best_combination: Tuple[str, ...],
        num_signals: int = 5,
        target_col: str = 'explosion_direction'
    ) -> None:
        """
        Print historical signals where best combination triggered successfully.
        
        Args:
            df: Original DataFrame with all data
            best_combination: Best feature combination tuple
            num_signals: Number of historical signals to display
            target_col: Target column name
        """
        logger.info(f"\n📈 Last {num_signals} historical signals (Best Combination: {best_combination}):")
        logger.info("="*100)
        
        # Display latest successful signals
        display_cols = list(best_combination) + [target_col, 'timestamp'] \
            if 'timestamp' in df.columns else list(best_combination) + [target_col]
        
        display_df = df[display_cols].dropna().tail(num_signals)
        
        logger.info(display_df.to_string(index=False))
        logger.info("="*100)


def run_complete_optimization(
    btc_filepath: str,
    zec_filepath: str,
    target_col: str = 'explosion_direction',
    magnitude_col: str = 'explosion_magnitude',
    top_n_features: int = 20,
    output_dir: str = 'optimization_results'
) -> Dict:
    """
    Run complete optimization pipeline for both assets.
    
    Args:
        btc_filepath: Path to BTCUSDT data
        zec_filepath: Path to ZECUSDT data
        target_col: Target column name
        magnitude_col: Magnitude column name
        top_n_features: Number of top features to select
        output_dir: Output directory for results
        
    Returns:
        Dictionary with results for both assets
    """
    logger.info("="*70)
    logger.info("FEATURE OPTIMIZATION PIPELINE - STARTING")
    logger.info(f"Timestamp: {datetime.now().isoformat()}")
    logger.info("="*70)
    
    pipeline = FeatureOptimizationPipeline()
    results = {}
    
    # Process each asset
    for filepath, asset_name in [
        (btc_filepath, 'BTCUSDT'),
        (zec_filepath, 'ZECUSDT')
    ]:
        try:
            logger.info(f"\n{'*'*70}")
            logger.info(f"PROCESSING {asset_name}")
            logger.info(f"{'*'*70}")
            
            # Load and prepare data
            df, asset = pipeline.load_dataset(filepath, asset_name)
            X, y_dir, y_mag, feature_cols = pipeline.validate_and_prepare_data(
                df, target_col, magnitude_col
            )
            
            # Rank features
            top_features = pipeline.ensemble_feature_ranking(X, y_dir, top_n=top_n_features)
            
            # Analyze individual features
            feature_analysis = pipeline.analyze_top_features(X, y_dir, top_features)
            
            # Grid search combinations
            combinations = pipeline.grid_search_combinations(
                X, y_dir, top_features,
                min_size=2, max_size=4,
                max_combinations=500
            )
            
            # Generate report
            summary = pipeline.generate_summary_report(
                asset_name, top_features, feature_analysis, combinations, output_dir
            )
            
            # Print historical signals
            pipeline.print_historical_signals(df, combinations[0]['combination'], num_signals=5)
            
            results[asset_name] = {
                'summary': summary,
                'top_features': top_features,
                'best_combination': combinations[0]['combination'],
                'feature_analysis': feature_analysis.to_dict('records'),
                'all_combinations': combinations
            }
            
        except Exception as e:
            logger.error(f"✗ Error processing {asset_name}: {str(e)}")
            continue
    
    logger.info(f"\n{'='*70}")
    logger.info("OPTIMIZATION PIPELINE - COMPLETED")
    logger.info(f"Timestamp: {datetime.now().isoformat()}")
    logger.info(f"{'='*70}\n")
    
    return results


if __name__ == "__main__":
    # Configuration
    BTC_DATA_PATH = "Data/Models/BTCUSDT_market_data_with_explosions.csv"  # Update path
    ZEC_DATA_PATH = "Data/Models/ZECUSDT_market_data_with_explosions.csv"  # Update path
    
    # Run optimization
    results = run_complete_optimization(
        btc_filepath=BTC_DATA_PATH,
        zec_filepath=ZEC_DATA_PATH,
        target_col='explosion_direction',
        magnitude_col='explosion_magnitude',
        top_n_features=20,
        output_dir='optimization_results'
    )
    
    # Summary JSON export
    summary_json = {
        'timestamp': datetime.now().isoformat(),
        'results': {
            asset: {
                'best_combination': result['best_combination'],
                'summary': result['summary']
            }
            for asset, result in results.items()
        }
    }
    
    with open('optimization_results/final_summary.json', 'w') as f:
        json.dump(summary_json, f, indent=2, default=str)
    
    logger.info("✓ Final summary saved to optimization_results/final_summary.json")
