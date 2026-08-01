# =============================================================================
# CryptoBrainLive V4 - State Engine
# =============================================================================

import pandas as pd
import numpy as np
from typing import Tuple, Dict, List
import logging

logger = logging.getLogger(__name__)

class StateEngine:
    """
    State Engine detects current market regime/condition
    """
    
    def __init__(self, symbol: str, config: dict):
        self.symbol = symbol
        self.config = config
        self.state_map = config['state_config']['states']
        self.valid_transitions = config['state_config']['valid_transitions']
        self.current_state = 'STATE_00'
        self.current_confidence = 0.0
    
    # =========================================================================
    # STATE DETECTION LOGIC
    # =========================================================================
    
    def detect_quiet(self, df: pd.DataFrame, idx: int) -> Tuple[float, str]:
        """
        STATE_01: QUIET
        Low Volume, Low Energy, Balanced Market
        """
        volume_shock = df['volume_shock'].iloc[idx]
        energy_density = df['energy_density'].iloc[idx]
        imbalance = df['imbalance_index'].iloc[idx]
        compression = df['compression_index'].iloc[idx]
        
        score = 0.0
        
        # Low volume shock
        if volume_shock < 1.0:
            score += 0.3
        
        # Low energy
        if energy_density < 1.2:
            score += 0.3
        
        # Balanced (not too imbalanced)
        if imbalance < 0.3:
            score += 0.2
        
        # Some compression
        if compression > 0.6 and compression < 1.0:
            score += 0.2
        
        confidence = np.clip(score, 0, 1)
        return confidence, 'STATE_01'
    
    def detect_compression(self, df: pd.DataFrame, idx: int) -> Tuple[float, str]:
        """
        STATE_02: COMPRESSION
        Low Range, Increasing Energy, Liquidity Building
        """
        compression_index = df['compression_index'].iloc[idx]
        volume_shock = df['volume_shock'].iloc[idx]
        energy_gradient = df['energy_gradient'].iloc[idx]
        liquidity_pressure = df['liquidity_pressure'].iloc[idx]
        
        score = 0.0
        
        # Low range relative to history
        if compression_index < 0.8:
            score += 0.3
        
        # Building energy
        if volume_shock > 0.5 and volume_shock < 2.0:
            score += 0.25
        
        # Positive energy gradient
        if energy_gradient > 0:
            score += 0.25
        
        # Liquidity pressure building
        if liquidity_pressure > 0:
            score += 0.2
        
        confidence = np.clip(score, 0, 1)
        return confidence, 'STATE_02'
    
    def detect_accumulation(self, df: pd.DataFrame, idx: int) -> Tuple[float, str]:
        """
        STATE_03: ACCUMULATION
        Institution Buying, Retail Selling, Absorption Active
        """
        mm_absorption = df['mm_absorption'].iloc[idx]
        mm_accumulation = df['mm_accumulation'].iloc[idx]
        retail_panic = df['retail_panic'].iloc[idx]
        volume_shock = df['volume_shock'].iloc[idx]
        
        score = 0.0
        
        # MM absorption active
        if mm_absorption > 0.5:
            score += 0.35
        
        # MM accumulation pattern
        if mm_accumulation > 0.4:
            score += 0.3
        
        # Retail panic (institutions absorbing)
        if retail_panic > 0.5:
            score += 0.2
        
        # High volume
        if volume_shock > 2.0:
            score += 0.15
        
        confidence = np.clip(score, 0, 1)
        return confidence, 'STATE_03'
    
    def detect_distribution(self, df: pd.DataFrame, idx: int) -> Tuple[float, str]:
        """
        STATE_04: DISTRIBUTION
        Institution Selling, Retail Buying, High Volume
        """
        mm_distribution = df['mm_distribution'].iloc[idx]
        retail_fomo = df['retail_fomo'].iloc[idx]
        volume_shock = df['volume_shock'].iloc[idx]
        close_position = df['close_position'].iloc[idx]
        
        score = 0.0
        
        # MM distribution active
        if mm_distribution > 0.5:
            score += 0.35
        
        # Retail FOMO (institutions selling)
        if retail_fomo > 0.5:
            score += 0.3
        
        # High volume
        if volume_shock > 2.0:
            score += 0.2
        
        # Near high
        if close_position > 0.7:
            score += 0.15
        
        confidence = np.clip(score, 0, 1)
        return confidence, 'STATE_04'
    
    def detect_expansion(self, df: pd.DataFrame, idx: int) -> Tuple[float, str]:
        """
        STATE_05: EXPANSION
        Energy Released, Trend Starting
        """
        energy_gradient = df['energy_gradient'].iloc[idx]
        energy_release = df['energy_release'].iloc[idx]
        expansion_ratio = df['expansion_ratio'].iloc[idx]
        white_probability = df['white_probability'].iloc[idx]
        
        score = 0.0
        
        # Strong energy gradient
        if energy_gradient > 1.5:
            score += 0.3
        
        # Energy release
        if energy_release > 0.2:
            score += 0.25
        
        # Expansion candles
        if expansion_ratio > 1.3:
            score += 0.25
        
        # White bar probability
        if white_probability > 0.5:
            score += 0.2
        
        confidence = np.clip(score, 0, 1)
        return confidence, 'STATE_05'
    
    def detect_trend(self, df: pd.DataFrame, idx: int) -> Tuple[float, str]:
        """
        STATE_06: TREND
        Directional Flow, High Efficiency
        """
        trend_strength = df['trend_strength'].iloc[idx]
        trend_quality = df['trend_quality'].iloc[idx]
        price_efficiency = df['price_efficiency'].iloc[idx]
        balance_index = abs(df['balance_index'].iloc[idx])
        
        score = 0.0
        
        # Strong trend
        if trend_strength > 0.6 or trend_strength < 0.4:
            score += 0.3
        
        # High quality trend
        if trend_quality > 0.3:
            score += 0.3
        
        # High efficiency
        if price_efficiency > 0.5:
            score += 0.2
        
        # Clear direction (imbalance)
        if balance_index > 0.4:
            score += 0.2
        
        confidence = np.clip(score, 0, 1)
        return confidence, 'STATE_06'
    
    def detect_exhaustion(self, df: pd.DataFrame, idx: int) -> Tuple[float, str]:
        """
        STATE_07: EXHAUSTION
        Movement Weakening, Energy Fragmentation
        """
        energy_decay = df['energy_decay'].iloc[idx]
        mm_exhaustion = df['mm_exhaustion'].iloc[idx]
        retail_exhaustion = df['retail_exhaustion'].iloc[idx]
        volatility_gradient = df['volatility_gradient'].iloc[idx]
        
        score = 0.0
        
        # Energy decay
        if energy_decay < 1.0:
            score += 0.35
        
        # MM exhaustion
        if mm_exhaustion > 0.4:
            score += 0.25
        
        # Retail exhaustion
        if retail_exhaustion > 0.4:
            score += 0.2
        
        # Falling volatility
        if volatility_gradient < 0:
            score += 0.2
        
        confidence = np.clip(score, 0, 1)
        return confidence, 'STATE_07'
    
    def detect_reversal(self, df: pd.DataFrame, idx: int) -> Tuple[float, str]:
        """
        STATE_08: REVERSAL
        Direction Changes, Institution Dominates
        """
        mm_reversal_score = df['mm_reversal_score'].iloc[idx]
        mm_trap_score = df['mm_trap_score'].iloc[idx]
        wick_imbalance = abs(df['wick_imbalance'].iloc[idx])
        mm_absorption = df['mm_absorption'].iloc[idx]
        
        score = 0.0
        
        # MM reversal signal
        if mm_reversal_score > 0.5:
            score += 0.35
        
        # MM trap score high
        if mm_trap_score > 0.6:
            score += 0.3
        
        # Wick imbalance (opposite side)
        if wick_imbalance > 0.5:
            score += 0.2
        
        # Absorption at reversal
        if mm_absorption > 0.5:
            score += 0.15
        
        confidence = np.clip(score, 0, 1)
        return confidence, 'STATE_08'
    
    # =========================================================================
    # STATE DETERMINATION
    # =========================================================================
    
    def get_state_scores(self, df: pd.DataFrame, idx: int) -> Dict[str, float]:
        """Calculate scores for all possible states"""
        
        scores = {}
        
        # Skip if not enough data
        if idx < 5:
            scores['STATE_00'] = 1.0
            for state in self.state_map.keys():
                if state != 'STATE_00':
                    scores[state] = 0.0
            return scores
        
        scores['STATE_01'], _ = self.detect_quiet(df, idx)
        scores['STATE_02'], _ = self.detect_compression(df, idx)
        scores['STATE_03'], _ = self.detect_accumulation(df, idx)
        scores['STATE_04'], _ = self.detect_distribution(df, idx)
        scores['STATE_05'], _ = self.detect_expansion(df, idx)
        scores['STATE_06'], _ = self.detect_trend(df, idx)
        scores['STATE_07'], _ = self.detect_exhaustion(df, idx)
        scores['STATE_08'], _ = self.detect_reversal(df, idx)
        scores['STATE_00'] = 0.0
        
        return scores
    
    def get_best_state(self, scores: Dict[str, float]) -> Tuple[str, float]:
        """Get highest scoring state"""
        best_state = max(scores, key=scores.get)
        best_score = scores[best_state]
        
        # Apply confidence threshold
        threshold = self.config['state_config']['confidence_threshold']
        if best_score < threshold:
            best_state = 'STATE_00'
            best_score = best_score * 0.5  # Reduce confidence
        
        return best_state, best_score
    
    def is_valid_transition(self, from_state: str, to_state: str) -> bool:
        """Check if transition is valid"""
        if from_state == 'STATE_00' or to_state == 'STATE_00':
            return True  # Allow transitions to/from UNKNOWN
        
        return (from_state, to_state) in self.valid_transitions
    
    # =========================================================================
    # TRANSITION ENGINE
    # =========================================================================
    
    def calculate_transition_scores(self, df: pd.DataFrame, idx: int,
                                   prev_state: str, curr_state: str) -> Dict[str, float]:
        """Calculate transition quality metrics"""
        
        transition_scores = {}
        
        # Is this a valid transition?
        transition_scores['is_valid'] = float(
            self.is_valid_transition(prev_state, curr_state)
        )
        
        # Transition strength: How different are the states?
        prev_priority = self.state_map.get(prev_state, {}).get('priority', 0)
        curr_priority = self.state_map.get(curr_state, {}).get('priority', 0)
        transition_scores['transition_strength'] = abs(curr_priority - prev_priority) / 8.0
        
        # Transition speed: How fast is the change?
        if idx > 0:
            energy_gradient = df['energy_gradient'].iloc[idx]
            volume_shock = df['volume_shock'].iloc[idx]
            transition_scores['transition_speed'] = min(
                (abs(energy_gradient) + volume_shock) / 5.0, 1.0
            )
        else:
            transition_scores['transition_speed'] = 0.0
        
        # State age (how many bars in current state)
        min_bars = self.config['state_config']['min_state_bars']
        if idx > min_bars:
            transition_scores['state_age'] = min_bars
        else:
            transition_scores['state_age'] = idx
        
        return transition_scores
    
    # =========================================================================
    # MAIN EXECUTION
    # =========================================================================
    
    def detect_states(self, df: pd.DataFrame) -> pd.DataFrame:
        """Detect states for entire dataframe"""
        
        logger.info(f"Starting State Engine for {self.symbol}")
        
        states = []
        confidences = []
        prev_states = []
        transition_strengths = []
        
        prev_state = 'STATE_00'
        
        for idx in range(len(df)):
            # Get state scores
            scores = self.get_state_scores(df, idx)
            
            # Get best state
            curr_state, confidence = self.get_best_state(scores)
            
            # Calculate transition
            transition = self.calculate_transition_scores(
                df, idx, prev_state, curr_state
            )
            
            # Store results
            states.append(curr_state)
            confidences.append(confidence)
            prev_states.append(prev_state)
            transition_strengths.append(transition['transition_strength'])
            
            prev_state = curr_state
        
        # Add to dataframe
        df['state'] = states
        df['state_confidence'] = confidences
        df['prev_state'] = prev_states
        df['transition_strength'] = transition_strengths
        
        logger.info(f"State detection completed")
        logger.info(f"State distribution:\n{pd.Series(states).value_counts()}")
        
        return df
    
    def get_state_info(self, state_code: str) -> Dict:
        """Get information about a state"""
        return self.state_map.get(state_code, {})
