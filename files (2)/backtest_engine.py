# =============================================================================
# CryptoBrainLive V4 - Backtest Engine
# =============================================================================

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple
import logging

logger = logging.getLogger(__name__)

class BacktestEngine:
    """
    Backtest Engine evaluates strategy performance
    """
    
    def __init__(self, symbol: str, config: dict):
        self.symbol = symbol
        self.config = config
        self.initial_capital = config['backtest_config']['initial_capital']
        self.max_position_size = config['backtest_config']['max_position_size']
        self.commission = config['backtest_config']['commission']
        self.slippage = config['backtest_config']['slippage']
        self.risk_per_trade = config['backtest_config']['risk_per_trade']
        self.max_daily_loss = config['backtest_config']['max_daily_loss']
    
    # =========================================================================
    # SIGNAL FILTERING
    # =========================================================================
    
    def filter_signals(self, df: pd.DataFrame, min_quality: str = 'BBB') -> pd.DataFrame:
        """
        Filter signals by quality grade
        Grades: AAA > AA > A > BBB > BB > REJECTED
        """
        
        quality_order = {'AAA': 6, 'AA': 5, 'A': 4, 'BBB': 3, 'BB': 2, 'REJECTED': 1}
        min_level = quality_order.get(min_quality, 1)
        
        df['signal_quality_level'] = df['signal_quality'].map(quality_order).fillna(0)
        df['is_valid_signal'] = df['signal_quality_level'] >= min_level
        
        valid_signals = df[df['is_valid_signal']].copy()
        
        logger.info(f"Filtered signals: {len(valid_signals)} valid signals from {len(df)} total")
        logger.info(f"Signal quality distribution:")
        logger.info(df['signal_quality'].value_counts())
        
        return valid_signals
    
    # =========================================================================
    # TRADE EXECUTION
    # =========================================================================
    
    def execute_trade(self, df: pd.DataFrame, entry_idx: int,
                     signal: Dict, capital: float) -> Dict:
        """
        Execute a trade from entry signal
        Returns: trade dictionary
        """
        
        entry_price = df.iloc[entry_idx]['close']
        entry_price_with_slippage = entry_price * (1 + self.slippage * np.sign(signal['direction']))
        
        # Determine position direction
        direction = 1 if signal['direction'] == 'LONG' else -1
        
        # Calculate position size based on risk
        position_size = (capital * self.risk_per_trade) / self.initial_capital
        position_size = min(position_size, self.max_position_size)
        
        # Stop loss and take profit
        stop_distance = entry_price * 0.02  # 2% stop
        take_profit_distance = stop_distance * signal.get('expected_rr', 2.0)
        
        stop_price = entry_price - (direction * stop_distance)
        tp_price = entry_price + (direction * take_profit_distance)
        
        trade = {
            'entry_idx': entry_idx,
            'entry_time': df.iloc[entry_idx]['time'] if 'time' in df.columns else entry_idx,
            'entry_price': entry_price_with_slippage,
            'direction': signal['direction'],
            'position_size': position_size,
            'stop_loss': stop_price,
            'take_profit': tp_price,
            'dna_score': signal['dna_score'],
            'confidence': signal['confidence'],
            'quality': signal['quality_grade'],
            'state': signal['state'],
            'exit_idx': None,
            'exit_time': None,
            'exit_price': None,
            'profit': 0,
            'profit_pct': 0,
            'max_profit': 0,
            'max_loss': 0,
            'holding_bars': 0,
            'exit_reason': None,
        }
        
        return trade
    
    def close_trade(self, trade: Dict, exit_idx: int, df: pd.DataFrame) -> Dict:
        """Close a trade and calculate P&L"""
        
        exit_price = df.iloc[exit_idx]['close']
        exit_price_with_slippage = exit_price * (1 + self.slippage)
        
        direction = 1 if trade['direction'] == 'LONG' else -1
        
        # Calculate P&L
        price_diff = (exit_price_with_slippage - trade['entry_price']) * direction
        profit = price_diff * trade['position_size']
        profit_pct = (price_diff / trade['entry_price']) * 100
        
        # Commission
        commission_cost = (trade['entry_price'] * trade['position_size'] + 
                          exit_price_with_slippage * trade['position_size']) * self.commission / 2
        
        profit -= commission_cost
        profit_pct -= (commission_cost / trade['entry_price']) * 100
        
        # Update trade
        trade['exit_idx'] = exit_idx
        trade['exit_time'] = df.iloc[exit_idx]['time'] if 'time' in df.columns else exit_idx
        trade['exit_price'] = exit_price_with_slippage
        trade['profit'] = profit
        trade['profit_pct'] = profit_pct
        trade['holding_bars'] = exit_idx - trade['entry_idx']
        
        return trade
    
    def check_trade_exit(self, trade: Dict, current_price: float, 
                         current_idx: int, max_holding: int = 100) -> Tuple[bool, str]:
        """
        Check if trade should be exited
        Returns: (should_exit, reason)
        """
        
        direction = 1 if trade['direction'] == 'LONG' else -1
        price_change = (current_price - trade['entry_price']) * direction
        
        # Stop loss
        if trade['stop_loss'] is not None:
            if direction == 1 and current_price <= trade['stop_loss']:
                return True, 'STOP_LOSS'
            elif direction == -1 and current_price >= trade['stop_loss']:
                return True, 'STOP_LOSS'
        
        # Take profit
        if trade['take_profit'] is not None:
            if direction == 1 and current_price >= trade['take_profit']:
                return True, 'TAKE_PROFIT'
            elif direction == -1 and current_price <= trade['take_profit']:
                return True, 'TAKE_PROFIT'
        
        # Max holding time
        if current_idx - trade['entry_idx'] > max_holding:
            return True, 'MAX_HOLDING'
        
        # Trailing stop (close on reversal)
        if price_change < 0 and (current_idx - trade['entry_idx']) > 5:
            if abs(price_change) > abs(trade['entry_price'] * 0.01):
                return True, 'TRAILING_STOP'
        
        return False, None
    
    # =========================================================================
    # BACKTEST EXECUTION
    # =========================================================================
    
    def run_backtest(self, df: pd.DataFrame, min_signal_quality: str = 'BBB') -> Dict:
        """Run complete backtest"""
        
        logger.info(f"Starting backtest for {self.symbol}")
        
        # Filter signals
        valid_signals = self.filter_signals(df, min_signal_quality)
        
        # Initialize
        capital = self.initial_capital
        trades = []
        open_trade = None
        daily_capital = {}
        
        for idx in range(len(df)):
            current_price = df.iloc[idx]['close']
            current_date = df.iloc[idx]['time'].date() if 'time' in df.columns else idx
            
            # Track daily capital for max daily loss
            if current_date not in daily_capital:
                daily_capital[current_date] = capital
            
            # Check if open trade should close
            if open_trade is not None:
                should_exit, reason = self.check_trade_exit(open_trade, current_price, idx)
                
                if should_exit:
                    open_trade = self.close_trade(open_trade, idx, df)
                    open_trade['exit_reason'] = reason
                    
                    # Update capital
                    capital += open_trade['profit']
                    
                    # Check daily loss limit
                    if (capital / daily_capital[current_date] - 1) < -self.max_daily_loss:
                        logger.warning(f"Max daily loss reached on {current_date}")
                        break
                    
                    trades.append(open_trade)
                    open_trade = None
            
            # Check for new signal
            if open_trade is None and idx in valid_signals.index:
                signal_row = df.loc[idx]
                signal = {
                    'direction': signal_row.get('signal_direction', 'NEUTRAL'),
                    'dna_score': signal_row.get('dna_score', 0),
                    'confidence': signal_row.get('state_confidence', 0),
                    'quality_grade': signal_row.get('signal_quality', 'REJECTED'),
                    'state': signal_row.get('state', 'STATE_00'),
                    'expected_rr': signal_row.get('expected_rr', 2.0),
                }
                
                if signal['direction'] != 'NEUTRAL':
                    open_trade = self.execute_trade(df, idx, signal, capital)
        
        # Close remaining trade
        if open_trade is not None:
            open_trade = self.close_trade(open_trade, len(df) - 1, df)
            open_trade['exit_reason'] = 'END_OF_DATA'
            trades.append(open_trade)
        
        # Calculate statistics
        stats = self.calculate_statistics(trades, capital)
        
        logger.info(f"Backtest complete: {len(trades)} trades")
        
        return {
            'trades': trades,
            'statistics': stats,
            'final_capital': capital,
        }
    
    # =========================================================================
    # STATISTICS CALCULATION
    # =========================================================================
    
    def calculate_statistics(self, trades: List[Dict], final_capital: float) -> Dict:
        """Calculate backtest statistics"""
        
        if not trades:
            return {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0,
                'profit_factor': 0,
                'avg_trade': 0,
                'avg_winner': 0,
                'avg_loser': 0,
                'largest_win': 0,
                'largest_loss': 0,
                'total_profit': 0,
                'sharpe_ratio': 0,
                'max_drawdown': 0,
                'return_pct': 0,
            }
        
        trades_df = pd.DataFrame(trades)
        
        # Basic metrics
        total_trades = len(trades)
        winning_trades = (trades_df['profit'] > 0).sum()
        losing_trades = (trades_df['profit'] < 0).sum()
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        # Profit factor
        winning_profit = trades_df[trades_df['profit'] > 0]['profit'].sum()
        losing_profit = abs(trades_df[trades_df['profit'] < 0]['profit'].sum())
        profit_factor = winning_profit / losing_profit if losing_profit > 0 else 0
        
        # Averages
        avg_trade = trades_df['profit'].mean()
        avg_winner = trades_df[trades_df['profit'] > 0]['profit'].mean() if winning_trades > 0 else 0
        avg_loser = trades_df[trades_df['profit'] < 0]['profit'].mean() if losing_trades > 0 else 0
        
        # Extremes
        largest_win = trades_df['profit'].max()
        largest_loss = trades_df['profit'].min()
        
        # Total profit
        total_profit = trades_df['profit'].sum()
        
        # Sharpe ratio
        returns = trades_df['profit_pct'].values
        if len(returns) > 1:
            sharpe_ratio = np.mean(returns) / (np.std(returns) + 1e-8)
        else:
            sharpe_ratio = 0
        
        # Max drawdown
        cumulative_profit = trades_df['profit'].cumsum()
        running_max = cumulative_profit.expanding().max()
        drawdown = (cumulative_profit - running_max) / (running_max + 1e-8)
        max_drawdown = drawdown.min()
        
        # Return percentage
        return_pct = (total_profit / self.initial_capital) * 100
        
        stats = {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'avg_trade': avg_trade,
            'avg_winner': avg_winner,
            'avg_loser': avg_loser,
            'largest_win': largest_win,
            'largest_loss': largest_loss,
            'total_profit': total_profit,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'return_pct': return_pct,
        }
        
        return stats
    
    def print_backtest_report(self, backtest_result: Dict):
        """Print formatted backtest report"""
        
        stats = backtest_result['statistics']
        trades = backtest_result['trades']
        
        report = f"""
╔════════════════════════════════════════════════════════════════╗
║         CRYPTOBRAIN V4 BACKTEST REPORT - {self.symbol}
╚════════════════════════════════════════════════════════════════╝

📊 TRADE STATISTICS
├─ Total Trades: {stats['total_trades']}
├─ Winning: {stats['winning_trades']} | Losing: {stats['losing_trades']}
├─ Win Rate: {stats['win_rate']:.2%}
└─ Profit Factor: {stats['profit_factor']:.2f}

💰 FINANCIAL METRICS
├─ Initial Capital: ${self.initial_capital:,.2f}
├─ Final Capital: ${backtest_result['final_capital']:,.2f}
├─ Total Profit: ${stats['total_profit']:,.2f}
├─ Return: {stats['return_pct']:.2f}%
├─ Avg Trade: ${stats['avg_trade']:,.2f}
├─ Avg Winner: ${stats['avg_winner']:,.2f}
└─ Avg Loser: ${stats['avg_loser']:,.2f}

📈 RISK METRICS
├─ Largest Win: ${stats['largest_win']:,.2f}
├─ Largest Loss: ${stats['largest_loss']:,.2f}
├─ Max Drawdown: {stats['max_drawdown']:.2%}
└─ Sharpe Ratio: {stats['sharpe_ratio']:.2f}

═════════════════════════════════════════════════════════════════
        """
        
        print(report)
        logger.info(report)
