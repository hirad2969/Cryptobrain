"""
Example usage and data preparation guide for Feature Optimization Pipeline
"""

import pandas as pd
import numpy as np
from feature_optimization_pipeline import run_complete_optimization

# ============================================================================
# EXAMPLE 1: Quick Start (if you already have labeled data)
# ============================================================================

def quick_start_example():
    """
    Quickest way to run the optimization if your data files exist.
    """
    results = run_complete_optimization(
        btc_filepath="Data/Models/event_dna.csv",  # Adjust path to your BTC data
        zec_filepath="Data/Models/ZECUSDT_data.csv",  # Adjust path to your ZEC data
        target_col='explosion_direction',  # Binary: 1=explosion UP, 0=explosion DOWN
        magnitude_col='explosion_magnitude',  # Continuous: expected move %
        top_n_features=20,
        output_dir='optimization_results'
    )
    
    # Access results
    for asset, asset_results in results.items():
        print(f"\n{asset} BEST COMBINATION:")
        print(f"  Metrics: {asset_results['best_combination']}")
        print(f"  Win Rate: {asset_results['summary']['Combined_Win_Rate']:.2%}")
        print(f"  Error Rate: {asset_results['summary']['Average_Error_Percent']:.2f}%")


# ============================================================================
# EXAMPLE 2: Data Preparation Guide
# ============================================================================

def prepare_your_data():
    """
    Guide to format your data correctly for the pipeline.
    
    Required structure:
    - CSV or Parquet file
    - Rows: each market event/timestamp
    - Columns:
        * All 120+ metric columns (feature_1, feature_2, etc.)
        * explosion_direction (target): 1 or 0 (UP or DOWN)
        * explosion_magnitude (target): float (expected move %)
        * timestamp (optional): datetime for signal display
    """
    
    # Example: Creating sample data structure
    np.random.seed(42)
    n_samples = 1000
    n_features = 120
    
    # Generate dummy features
    features = np.random.randn(n_samples, n_features)
    
    # Generate targets (labels)
    explosion_direction = np.random.randint(0, 2, n_samples)  # 0 or 1
    explosion_magnitude = np.random.uniform(0.5, 5.0, n_samples)  # 0.5% to 5% move
    
    # Create DataFrame
    df = pd.DataFrame(features, columns=[f'metric_{i}' for i in range(n_features)])
    df['explosion_direction'] = explosion_direction
    df['explosion_magnitude'] = explosion_magnitude
    df['timestamp'] = pd.date_range('2023-01-01', periods=n_samples, freq='1H')
    
    # Save example
    df.to_csv('example_BTCUSDT_data.csv', index=False)
    print("✓ Created example_BTCUSDT_data.csv")
    print(f"  Shape: {df.shape}")
    print(f"  Columns: {list(df.columns)}")
    
    return df


# ============================================================================
# EXAMPLE 3: Custom Data Loading from Multiple Sources
# ============================================================================

def load_and_merge_data():
    """
    If your metrics and labels are in separate files.
    """
    
    # Load metrics
    metrics_df = pd.read_csv('Data/Models/BTCUSDT_features.csv')  # 120 metric columns
    
    # Load labels
    labels_df = pd.read_csv('Data/Models/BTCUSDT_explosions.csv')  # 2 columns: direction, magnitude
    
    # Merge on timestamp
    combined_df = pd.merge(
        metrics_df,
        labels_df,
        on='timestamp',
        how='inner'
    )
    
    print(f"Combined shape: {combined_df.shape}")
    return combined_df


# ============================================================================
# EXAMPLE 4: Understanding the Output Files
# ============================================================================

def understand_outputs():
    """
    What each output file contains and how to use it.
    """
    
    output_info = {
        'BTCUSDT_optimization_summary.csv': {
            'description': 'Best combination + overall metrics',
            'columns': [
                'Asset',
                'Best_Metric_Combination',
                'Combination_Size',
                'Combined_Win_Rate',
                'Combined_Precision',
                'False_Positive_Rate',
                'False_Negative_Rate',
                'Average_Error_Percent'
            ],
            'use': 'Quick reference for best strategy'
        },
        'BTCUSDT_feature_analysis.csv': {
            'description': 'Individual metric performance',
            'columns': [
                'Feature',
                'Accuracy',
                'Precision',
                'Recall',
                'F1-Score',
                'FPR',
                'FNR'
            ],
            'use': 'Understand each metric individually'
        },
        'BTCUSDT_combinations_results.csv': {
            'description': 'All tested combinations (top 100)',
            'columns': [
                'combination',
                'size',
                'accuracy',
                'precision',
                'recall',
                'f1_score',
                'fpr',
                'fnr'
            ],
            'use': 'Find alternative combinations if needed'
        },
        'final_summary.json': {
            'description': 'JSON summary for API integration',
            'structure': 'timestamp + results for BTCUSDT and ZECUSDT',
            'use': 'Export to trading systems or dashboards'
        }
    }
    
    for filename, info in output_info.items():
        print(f"\n📄 {filename}")
        print(f"   {info['description']}")
        print(f"   Use: {info['use']}")


# ============================================================================
# EXAMPLE 5: Post-Processing - Using Results
# ============================================================================

def use_results_in_trading():
    """
    How to use the optimization results in a trading system.
    """
    
    import json
    
    # Load the results
    with open('optimization_results/final_summary.json', 'r') as f:
        summary = json.load(f)
    
    # Extract best combinations
    btc_best = summary['results']['BTCUSDT']['best_combination']
    zec_best = summary['results']['ZECUSDT']['best_combination']
    
    print(f"BTC Best Metrics: {btc_best}")
    print(f"ZEC Best Metrics: {zec_best}")
    
    # Now load your live data and use these metrics
    live_data = pd.read_csv('live_market_data.csv')
    
    # Signal generation example
    def generate_signal(row, metric_names):
        """Generate trading signal based on best metrics."""
        metric_values = [row[m] for m in metric_names]
        
        # Simple example: if all metrics are high, signal UP
        avg_metric = np.mean(metric_values)
        return 1 if avg_metric > 0 else 0
    
    live_data['signal'] = live_data.apply(
        lambda row: generate_signal(row, btc_best),
        axis=1
    )
    
    return live_data


# ============================================================================
# EXAMPLE 6: Sensitivity Analysis
# ============================================================================

def sensitivity_analysis():
    """
    Test how results change with different parameters.
    """
    
    results_comparison = {}
    
    # Test different top-N feature counts
    for top_n in [10, 15, 20, 25, 30]:
        print(f"\nTesting with top {top_n} features...")
        
        results = run_complete_optimization(
            btc_filepath="Data/Models/event_dna.csv",
            zec_filepath="Data/Models/ZECUSDT_data.csv",
            top_n_features=top_n,
            output_dir=f'optimization_results_top{top_n}'
        )
        
        results_comparison[top_n] = {
            'btc_win_rate': results['BTCUSDT']['summary']['Combined_Win_Rate'],
            'zec_win_rate': results['ZECUSDT']['summary']['Combined_Win_Rate'],
        }
    
    # Display comparison
    comparison_df = pd.DataFrame(results_comparison).T
    print("\n" + comparison_df.to_string())
    
    return results_comparison


# ============================================================================
# EXAMPLE 7: Validation - Walk-Forward Analysis
# ============================================================================

def walk_forward_validation():
    """
    Test combination stability across different time periods.
    """
    
    # Load full dataset
    df = pd.read_csv('Data/Models/event_dna.csv')
    
    # Split into periods (e.g., monthly)
    df['period'] = pd.to_datetime(df['timestamp']).dt.to_period('M')
    periods = df['period'].unique()
    
    validation_results = []
    
    for period in periods[-6:]:  # Last 6 months
        print(f"Validating on period: {period}")
        
        period_data = df[df['period'] == period]
        
        # Run optimization on this period
        # (This is pseudo-code - adapt to your actual data)
        
        # Calculate metrics for this period
        validation_results.append({
            'period': str(period),
            'num_samples': len(period_data),
            # Add your validation metrics here
        })
    
    validation_df = pd.DataFrame(validation_results)
    print("\n" + validation_df.to_string())


# ============================================================================
# MAIN - Run Examples
# ============================================================================

if __name__ == "__main__":
    print("="*70)
    print("FEATURE OPTIMIZATION PIPELINE - USAGE EXAMPLES")
    print("="*70)
    
    print("\n1️⃣  PREPARE YOUR DATA")
    print("-" * 70)
    prepare_your_data()
    
    print("\n2️⃣  UNDERSTAND OUTPUT FILES")
    print("-" * 70)
    understand_outputs()
    
    print("\n3️⃣  QUICK START (uncomment to run)")
    print("-" * 70)
    print("# quick_start_example()")
    
    print("\n4️⃣  POST-PROCESSING (uncomment to run)")
    print("-" * 70)
    print("# use_results_in_trading()")
    
    print("\n" + "="*70)
    print("For more details, see inline documentation in each function")
    print("="*70)
