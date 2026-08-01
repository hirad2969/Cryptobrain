# =============================================================================
# CryptoBrainLive V4 - Knowledge Engine & Decision DNA
# =============================================================================

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)

class KnowledgeEngine:
    """
    Knowledge Engine learns from historical successful trades
    NO Machine Learning - only Rule Compression
    """
    
    def __init__(self, symbol: str, config: dict):
        self.symbol = symbol
        self.config = config
        self.rule_database = pd.DataFrame()
        self.known_patterns = {}
    
    def extract_rules(self, df: pd.DataFrame, trades: List[Dict]) -> pd.DataFrame:
        """
        Extract rules from successful historical trades
        trades format: [{'entry_idx': i, 'exit_idx': j, 'profit': p, 'direction': d}, ...]
        """
        
        rules = []
        
        for trade in trades:
            entry_idx = trade['entry_idx']
            exit_idx = trade['exit_idx']
            profit = trade['profit']
            direction = trade['direction']
            
            if entry_idx >= len(df) or exit_idx >= len(df):
                continue
            
            # Extract conditions at entry
            entry_row = df.iloc[entry_idx]
            
            # Conditions
            rule = {
                'rule_id': len(rules),
                'direction': direction,
                'profit': profit,
                'profit_pct': (profit / 100.0) * 100,
                'entry_price': entry_row['close'],
                'exit_price': df.iloc[exit_idx]['close'],
                'holding_bars': exit_idx - entry_idx,
                
                # Feature conditions at entry
                'mm_absorption': entry_row['mm_absorption'],
                'mm_accumulation': entry_row['mm_accumulation'],
                'mm_distribution': entry_row['mm_distribution'],
                'retail_panic': entry_row['retail_panic'],
                'retail_fomo': entry_row['retail_fomo'],
                'volume_shock': entry_row['volume_shock'],
                'energy_gradient': entry_row['energy_gradient'],
                'state': entry_row['state'],
                'trend_strength': entry_row['trend_strength'],
                'white_probability': entry_row['white_probability'],
            }
            
            rules.append(rule)
        
        self.rule_database = pd.DataFrame(rules)
        logger.info(f"Extracted {len(rules)} rules")
        
        return self.rule_database
    
    def calculate_rule_scores(self) -> pd.DataFrame:
        """Calculate statistical metrics for each rule"""
        
        if len(self.rule_database) == 0:
            logger.warning("No rules in database")
            return pd.DataFrame()
        
        df = self.rule_database.copy()
        
        # Win rate
        df['is_winning'] = (df['profit'] > 0).astype(int)
        df['win_rate'] = df['is_winning'].rolling(50).mean()
        
        # Profit factor
        winning_trades = df[df['is_winning'] == 1]['profit'].sum()
        losing_trades = abs(df[df['is_winning'] == 0]['profit'].sum())
        if losing_trades > 0:
            df['profit_factor'] = winning_trades / losing_trades
        else:
            df['profit_factor'] = 0
        
        # Average return
        df['avg_return'] = df['profit'].rolling(50).mean()
        
        # Average drawdown
        df['avg_drawdown'] = df[df['is_winning'] == 0]['profit'].rolling(50).mean()
        
        # Sharpe (simplified)
        df['sharpe'] = df['profit'].rolling(50).mean() / (df['profit'].rolling(50).std() + 1e-8)
        
        # Support and Confidence
        df['support'] = df.index / len(df)  # Position in sequence
        df['confidence'] = df['is_winning'].rolling(50).sum() / 50.0
        
        logger.info(f"Rule scores calculated")
        
        return df
    
    def find_similar_patterns(self, current_features: Dict) -> List[Dict]:
        """Find similar historical patterns to current market"""
        
        if len(self.rule_database) == 0:
            return []
        
        similar_rules = []
        threshold = 0.75  # 75% similarity
        
        for idx, rule in self.rule_database.iterrows():
            # Calculate similarity
            mm_abs_sim = 1 - abs(rule['mm_absorption'] - current_features.get('mm_absorption', 0))
            mm_acc_sim = 1 - abs(rule['mm_accumulation'] - current_features.get('mm_accumulation', 0))
            retail_pan_sim = 1 - abs(rule['retail_panic'] - current_features.get('retail_panic', 0))
            volume_sim = 1 - min(abs(rule['volume_shock'] - current_features.get('volume_shock', 0)) / 5, 1)
            
            overall_similarity = np.mean([mm_abs_sim, mm_acc_sim, retail_pan_sim, volume_sim])
            
            if overall_similarity > threshold and rule['profit'] > 0:
                similar_rules.append({
                    'rule_id': rule['rule_id'],
                    'similarity': overall_similarity,
                    'profit': rule['profit'],
                    'direction': rule['direction'],
                    'expected_bars': rule['holding_bars'],
                })
        
        return sorted(similar_rules, key=lambda x: x['similarity'], reverse=True)[:5]


class DecisionDNA:
    """
    Decision DNA compresses entire market into one explainable score
    Measures similarity to historically profitable situations
    """
    
    def __init__(self, symbol: str, config: dict):
        self.symbol = symbol
        self.config = config
        self.weights = config['dna_config']['component_weights']
        self.signal_grades = config['dna_config']['signal_quality_grades']
    
    # =========================================================================
    # COMPONENT SCORES
    # =========================================================================
    
    def calculate_geometry_score(self, row: pd.Series) -> float:
        """Score based on candle geometry"""
        score = 0.0
        
        # Efficient candles
        if row['body_efficiency'] > 0.7:
            score += 0.4
        
        # Good wick balance for reversals
        if abs(row['wick_imbalance']) > 0.5:
            score += 0.3
        
        # Symmetry
        if row['candle_symmetry'] > 0.7:
            score += 0.3
        
        return np.clip(score / 1.0, 0, 1)
    
    def calculate_volume_score(self, row: pd.Series) -> float:
        """Score based on volume characteristics"""
        score = 0.0
        
        # Significant volume shock
        if row['volume_shock'] > 2.0:
            score += 0.5
        elif row['volume_shock'] > 1.0:
            score += 0.3
        
        # Volume density
        if row['volume_density'] > 1.0:
            score += 0.5
        
        return np.clip(score / 1.0, 0, 1)
    
    def calculate_energy_score(self, row: pd.Series) -> float:
        """Score based on energy (Volume × Range)"""
        score = 0.0
        
        # Energy density
        if row['energy_density'] > 1.2:
            score += 0.4
        
        # Energy gradient (direction)
        if row['energy_gradient'] > 1.0:
            score += 0.3
        elif row['energy_gradient'] < 0:
            score += 0.1
        
        # Energy rank (percentile position)
        if row['energy_rank'] > 0.7:
            score += 0.3
        
        return np.clip(score / 1.0, 0, 1)
    
    def calculate_liquidity_score(self, row: pd.Series) -> float:
        """Score based on liquidity indicators"""
        score = 0.0
        
        # Liquidity pressure
        if row['liquidity_pressure'] > 0:
            score += 0.3
        
        # Stop cluster detection
        if row['stop_cluster_score'] > 0.5:
            score += 0.3
        
        # Liquidity gap
        if row['liquidity_gap'] > 0:
            score += 0.2
        
        # Pool strength
        if row['liquidity_pool_strength'] > 0:
            score += 0.2
        
        return np.clip(score / 1.0, 0, 1)
    
    def calculate_mm_score(self, row: pd.Series) -> float:
        """Score based on Market Maker footprints"""
        score = 0.0
        
        # MM Absorption
        if row['mm_absorption'] > 0.6:
            score += 0.25
        
        # MM Accumulation
        if row['mm_accumulation'] > 0.5:
            score += 0.25
        
        # MM Trap score
        if row['mm_trap_score'] > 0.65:
            score += 0.25
        
        # MM Reversal
        if row['mm_reversal_score'] > 0.5:
            score += 0.25
        
        return np.clip(score / 1.0, 0, 1)
    
    def calculate_retail_score(self, row: pd.Series) -> float:
        """Score based on retail behavior"""
        score = 0.0
        
        # Retail Panic
        if row['retail_panic'] > 0.6:
            score += 0.35
        
        # Retail FOMO
        if row['retail_fomo'] > 0.6:
            score += 0.35
        
        # Exhaustion
        if row['retail_exhaustion'] > 0.5:
            score += 0.3
        
        return np.clip(score / 1.0, 0, 1)
    
    def calculate_white_bar_score(self, row: pd.Series) -> float:
        """Score based on white bar (institutional expansion) detection"""
        
        # Direct white bar probability
        score = row['white_probability'] * 1.0
        
        return np.clip(score, 0, 1)
    
    def calculate_knowledge_score(self, similar_patterns: List[Dict]) -> float:
        """Score based on similarity to historical profitable patterns"""
        
        if not similar_patterns:
            return 0.0
        
        # Average similarity of top patterns, weighted by profit
        total_weight = sum(p['similarity'] * abs(p['profit']) for p in similar_patterns)
        total_similarity = sum(p['similarity'] for p in similar_patterns)
        
        if total_similarity == 0:
            return 0.0
        
        score = total_weight / total_similarity
        return np.clip(score, 0, 1)
    
    def calculate_state_score(self, row: pd.Series) -> float:
        """Score based on current market state"""
        
        state = row['state']
        confidence = row['state_confidence']
        
        # Good states for trading
        good_states = ['STATE_03', 'STATE_05', 'STATE_06', 'STATE_08']
        
        if state in good_states:
            return confidence
        else:
            return (1 - confidence) * 0.3
    
    def calculate_transition_score(self, row: pd.Series) -> float:
        """Score based on state transition quality"""
        
        # Valid transition increases score
        score = row['transition_strength'] * 0.5
        
        # Add confidence
        score += row['state_confidence'] * 0.5
        
        return np.clip(score, 0, 1)
    
    # =========================================================================
    # DNA CALCULATION
    # =========================================================================
    
    def calculate_dna_score(self, row: pd.Series, similar_patterns: List[Dict]) -> float:
        """Calculate overall Decision DNA score"""
        
        scores = {
            'geometry_score': self.calculate_geometry_score(row),
            'volume_score': self.calculate_volume_score(row),
            'energy_score': self.calculate_energy_score(row),
            'liquidity_score': self.calculate_liquidity_score(row),
            'market_maker_score': self.calculate_mm_score(row),
            'retail_score': self.calculate_retail_score(row),
            'white_bar_score': self.calculate_white_bar_score(row),
            'knowledge_score': self.calculate_knowledge_score(similar_patterns),
            'state_score': self.calculate_state_score(row),
            'transition_score': self.calculate_transition_score(row),
        }
        
        # Weighted sum
        dna_score = sum(
            scores[component] * weight
            for component, weight in self.weights.items()
        )
        
        return np.clip(dna_score, 0, 1), scores
    
    def get_signal_quality(self, dna_score: float, confidence: float) -> str:
        """Determine signal quality grade"""
        
        for grade, criteria in self.signal_grades.items():
            if dna_score >= criteria['dna_min'] and confidence >= criteria['confidence_min']:
                return grade
        
        return 'REJECTED'
    
    # =========================================================================
    # SIGNAL GENERATION
    # =========================================================================
    
    def generate_signal(self, row: pd.Series, similar_patterns: List[Dict]) -> Dict:
        """Generate trading signal from DNA"""
        
        dna_score, component_scores = self.calculate_dna_score(row, similar_patterns)
        confidence = row['state_confidence']
        
        signal = {
            'timestamp': row['time'] if 'time' in row else None,
            'price': row['close'],
            'dna_score': dna_score,
            'confidence': confidence,
            'quality_grade': self.get_signal_quality(dna_score, confidence),
            'component_scores': component_scores,
            'state': row['state'],
            'direction': self._determine_direction(row, component_scores),
        }
        
        return signal
    
    def _determine_direction(self, row: pd.Series, component_scores: Dict) -> str:
        """Determine signal direction (LONG/SHORT/NEUTRAL)"""
        
        # LONG conditions
        long_score = (
            component_scores['market_maker_score'] * 0.3 +
            (1 - component_scores['retail_score']) * 0.2 +
            component_scores['state_score'] * 0.3 +
            row['candle_direction'].clip(-1, 1) * 0.2
        )
        
        # SHORT conditions
        short_score = (
            component_scores['retail_score'] * 0.3 +
            (1 - component_scores['market_maker_score']) * 0.2 +
            component_scores['energy_score'] * 0.3 +
            (-row['candle_direction']).clip(-1, 1) * 0.2
        )
        
        if long_score > short_score and long_score > 0.5:
            return 'LONG'
        elif short_score > long_score and short_score > 0.5:
            return 'SHORT'
        else:
            return 'NEUTRAL'
    
    def calculate_expected_metrics(self, similar_patterns: List[Dict]) -> Dict:
        """Calculate expected metrics based on similar patterns"""
        
        if not similar_patterns:
            return {
                'expected_pf': 1.0,
                'expected_rr': 1.0,
                'expected_duration': 10,
            }
        
        avg_profit = np.mean([p['profit'] for p in similar_patterns])
        avg_bars = np.mean([p['expected_bars'] for p in similar_patterns])
        
        return {
            'expected_pf': 2.0 if avg_profit > 0 else 0.5,
            'expected_rr': 2.0,  # Default 2:1 RR
            'expected_duration': int(avg_bars),
        }
