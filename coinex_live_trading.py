"""
CoinEx Live Trading Integration
================================
Real-time trading simulation on BTCUSDT and ZECUSDT using CoinEx API
Paper trading mode for performance testing

Author: CryptoBrain Research
"""

import ccxt
import pandas as pd
import numpy as np
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
import threading
import time
from pathlib import Path
import requests

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('coinex_trading.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class TradeSignal:
    """Data class for trade signals"""
    timestamp: datetime
    symbol: str
    direction: int  # 1 = BUY, 0 = SELL/HOLD
    confidence: float
    metrics_used: Tuple[str, ...]
    price: float
    magnitude: float


@dataclass
class TradeResult:
    """Data class for trade results"""
    symbol: str
    entry_price: float
    exit_price: float
    entry_time: datetime
    exit_time: datetime
    profit_loss: float
    profit_loss_percent: float
    direction: int
    position_size: float


class CoinExPaperTrader:
    """
    Paper trading simulator for backtesting signals without real money
    """
    
    def __init__(self, initial_balance: float = 10000.0):
        """
        Initialize paper trader
        
        Args:
            initial_balance: Starting balance in USDT
        """
        self.initial_balance = initial_balance
        self.current_balance = initial_balance
        self.open_positions = {}  # {symbol: {'entry_price', 'size', 'timestamp'}}
        self.closed_trades = []
        self.trade_history = []
        logger.info(f"✓ Paper Trading initialized with ${initial_balance:,.2f}")
    
    def open_position(self, signal: TradeSignal, position_size_percent: float = 0.1) -> bool:
        """
        Open a paper position
        
        Args:
            signal: TradeSignal object
            position_size_percent: % of balance to use for position
            
        Returns:
            Success status
        """
        try:
            if signal.symbol in self.open_positions:
                logger.warning(f"⚠ Position already open for {signal.symbol}")
                return False
            
            position_size = self.current_balance * position_size_percent
            quantity = position_size / signal.price
            
            self.open_positions[signal.symbol] = {
                'entry_price': signal.price,
                'size': quantity,
                'timestamp': signal.timestamp,
                'direction': signal.direction,
                'metrics': signal.metrics_used,
                'magnitude_expected': signal.magnitude
            }
            
            logger.info(
                f"📈 OPEN POSITION - {signal.symbol} | "
                f"Price: ${signal.price:,.2f} | "
                f"Size: {quantity:.6f} | "
                f"Position: {'BUY' if signal.direction == 1 else 'SELL'}"
            )
            
            self.trade_history.append({
                'type': 'OPEN',
                'symbol': signal.symbol,
                'timestamp': signal.timestamp,
                'price': signal.price,
                'size': quantity,
                'direction': 'BUY' if signal.direction == 1 else 'SELL'
            })
            
            return True
        
        except Exception as e:
            logger.error(f"✗ Error opening position: {str(e)}")
            return False
    
    def close_position(self, symbol: str, current_price: float, 
                      exit_reason: str = "SIGNAL") -> Optional[TradeResult]:
        """
        Close an open position
        
        Args:
            symbol: Trading symbol
            current_price: Current market price
            exit_reason: Reason for exit
            
        Returns:
            TradeResult or None
        """
        try:
            if symbol not in self.open_positions:
                logger.warning(f"⚠ No open position for {symbol}")
                return None
            
            position = self.open_positions[symbol]
            entry_price = position['entry_price']
            quantity = position['size']
            
            if position['direction'] == 1:  # Long position
                profit_loss = (current_price - entry_price) * quantity
            else:  # Short position
                profit_loss = (entry_price - current_price) * quantity
            
            profit_loss_percent = (profit_loss / (entry_price * quantity)) * 100
            
            result = TradeResult(
                symbol=symbol,
                entry_price=entry_price,
                exit_price=current_price,
                entry_time=position['timestamp'],
                exit_time=datetime.now(),
                profit_loss=profit_loss,
                profit_loss_percent=profit_loss_percent,
                direction=position['direction'],
                position_size=quantity
            )
            
            self.current_balance += profit_loss
            del self.open_positions[symbol]
            self.closed_trades.append(result)
            
            emoji = "✅" if profit_loss > 0 else "❌"
            logger.info(
                f"{emoji} CLOSE POSITION - {symbol} | "
                f"Entry: ${entry_price:,.2f} | "
                f"Exit: ${current_price:,.2f} | "
                f"P&L: ${profit_loss:,.2f} ({profit_loss_percent:+.2f}%) | "
                f"Balance: ${self.current_balance:,.2f}"
            )
            
            self.trade_history.append({
                'type': 'CLOSE',
                'symbol': symbol,
                'timestamp': datetime.now(),
                'price': current_price,
                'profit_loss': profit_loss,
                'profit_loss_percent': profit_loss_percent,
                'reason': exit_reason
            })
            
            return result
        
        except Exception as e:
            logger.error(f"✗ Error closing position: {str(e)}")
            return None
    
    def get_portfolio_summary(self) -> Dict:
        """Get current portfolio statistics"""
        total_open_pl = 0
        for symbol, position in self.open_positions.items():
            # This would need live prices in real implementation
            pass
        
        closed_pl = sum([t.profit_loss for t in self.closed_trades])
        total_pl = closed_pl + total_open_pl
        roi = (total_pl / self.initial_balance) * 100
        
        return {
            'initial_balance': self.initial_balance,
            'current_balance': self.current_balance,
            'total_pnl': total_pl,
            'total_pnl_percent': roi,
            'closed_trades': len(self.closed_trades),
            'open_positions': len(self.open_positions),
            'win_rate': self._calculate_win_rate()
        }
    
    def _calculate_win_rate(self) -> float:
        """Calculate win rate from closed trades"""
        if not self.closed_trades:
            return 0.0
        
        wins = sum(1 for t in self.closed_trades if t.profit_loss > 0)
        return (wins / len(self.closed_trades)) * 100


class CoinExLiveTrader:
    """
    Main trading engine connecting to CoinEx API
    Generates signals and executes paper trades
    """
    
    def __init__(self, api_key: str, api_secret: str, 
                 paper_trading: bool = True, 
                 initial_balance: float = 10000.0):
        """
        Initialize CoinEx trader
        
        Args:
            api_key: CoinEx API key
            api_secret: CoinEx API secret
            paper_trading: Use paper trading mode
            initial_balance: Starting balance for paper trading
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.paper_trading = paper_trading
        self.symbols = ['BTCUSDT', 'ZECUSDT']
        
        # Initialize CoinEx exchange
        try:
            self.exchange = ccxt.coinex({
                'apiKey': api_key,
                'secret': api_secret,
                'enableRateLimit': True
            })
            logger.info("✓ CoinEx API connected")
        except Exception as e:
            logger.error(f"✗ Failed to connect CoinEx API: {str(e)}")
            raise
        
        # Initialize paper trader
        self.paper_trader = CoinExPaperTrader(initial_balance)
        
        # Market data storage
        self.market_data = {symbol: [] for symbol in self.symbols}
        self.current_prices = {}
        
        # Signal history
        self.signal_history = []
        
        logger.info(f"✓ Trader initialized - Paper Trading: {paper_trading}")
    
    def fetch_market_data(self, symbol: str, limit: int = 100) -> pd.DataFrame:
        """
        Fetch candlestick data from CoinEx
        
        Args:
            symbol: Trading symbol (BTCUSDT, ZECUSDT)
            limit: Number of candles to fetch
            
        Returns:
            DataFrame with OHLCV data
        """
        try:
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe='5m', limit=limit)
            
            df = pd.DataFrame(
                ohlcv,
                columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
            )
            
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df['symbol'] = symbol
            
            # Calculate technical indicators
            df = self._calculate_indicators(df)
            
            logger.info(f"✓ Fetched {len(df)} candles for {symbol}")
            return df
        
        except Exception as e:
            logger.error(f"✗ Error fetching {symbol} data: {str(e)}")
            return pd.DataFrame()
    
    def _calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate technical indicators for feature generation
        
        Args:
            df: DataFrame with OHLCV data
            
        Returns:
            DataFrame with additional indicator columns
        """
        # Volume indicators
        df['volume_ma_20'] = df['volume'].rolling(20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_ma_20']
        
        # Price momentum
        df['returns'] = df['close'].pct_change()
        df['returns_ma'] = df['returns'].rolling(5).mean()
        df['volatility'] = df['close'].rolling(20).std() / df['close'].rolling(20).mean()
        
        # Trend
        df['sma_5'] = df['close'].rolling(5).mean()
        df['sma_20'] = df['close'].rolling(20).mean()
        df['trend'] = (df['close'] > df['sma_20']).astype(int)
        
        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        # MACD
        df['ema_12'] = df['close'].ewm(span=12).mean()
        df['ema_26'] = df['close'].ewm(span=26).mean()
        df['macd'] = df['ema_12'] - df['ema_26']
        
        return df
    
    def generate_signal(self, df: pd.DataFrame, 
                       best_metrics: Tuple[str, ...] = None) -> Optional[TradeSignal]:
        """
        Generate trading signal from market data
        
        Args:
            df: DataFrame with market data and indicators
            best_metrics: Best metric combination from optimization
            
        Returns:
            TradeSignal or None
        """
        try:
            if df.empty or len(df) < 5:
                return None
            
            latest = df.iloc[-1]
            symbol = latest['symbol']
            
            # Default metrics if not provided
            if best_metrics is None:
                best_metrics = ('volume_ratio', 'rsi', 'macd')
            
            # Calculate signal strength
            signals = []
            
            # Volume analysis
            if 'volume_ratio' in best_metrics:
                vol_signal = 1 if latest['volume_ratio'] > 1.2 else 0
                signals.append(vol_signal)
            
            # RSI analysis
            if 'rsi' in best_metrics:
                rsi_signal = 1 if latest['rsi'] < 30 else (0 if latest['rsi'] > 70 else 0.5)
                signals.append(rsi_signal)
            
            # Trend analysis
            if 'trend' in best_metrics:
                signals.append(latest['trend'])
            
            # MACD analysis
            if 'macd' in best_metrics:
                macd_signal = 1 if latest['macd'] > 0 else 0
                signals.append(macd_signal)
            
            # Momentum analysis
            if 'returns_ma' in best_metrics:
                mom_signal = 1 if latest['returns_ma'] > 0 else 0
                signals.append(mom_signal)
            
            # Calculate final direction
            if signals:
                direction = 1 if np.mean(signals) > 0.5 else 0
                confidence = np.std(signals)  # Higher std = more confident
            else:
                direction = 0
                confidence = 0
            
            # Calculate expected magnitude
            magnitude = abs(latest.get('volatility', 0)) * 100
            
            signal = TradeSignal(
                timestamp=latest['timestamp'],
                symbol=symbol,
                direction=direction,
                confidence=confidence,
                metrics_used=best_metrics,
                price=latest['close'],
                magnitude=magnitude
            )
            
            return signal if confidence > 0 else None
        
        except Exception as e:
            logger.error(f"✗ Error generating signal: {str(e)}")
            return None
    
    def execute_trade_cycle(self, best_metrics: Dict[str, Tuple] = None,
                           position_size: float = 0.1) -> Dict:
        """
        Execute complete trade cycle for both symbols
        
        Args:
            best_metrics: Best metrics for each symbol
            position_size: % of balance per position
            
        Returns:
            Summary of executed trades
        """
        results = {
            'timestamp': datetime.now(),
            'signals': {},
            'trades': {}
        }
        
        if best_metrics is None:
            best_metrics = {
                'BTCUSDT': ('volume_ratio', 'rsi', 'macd'),
                'ZECUSDT': ('volume_ratio', 'rsi', 'trend')
            }
        
        for symbol in self.symbols:
            try:
                logger.info(f"\n{'='*70}")
                logger.info(f"PROCESSING {symbol}")
                logger.info(f"{'='*70}")
                
                # Fetch market data
                df = self.fetch_market_data(symbol)
                if df.empty:
                    continue
                
                # Store current price
                self.current_prices[symbol] = df.iloc[-1]['close']
                
                # Generate signal
                signal = self.generate_signal(df, best_metrics.get(symbol))
                
                if signal:
                    results['signals'][symbol] = {
                        'direction': 'BUY' if signal.direction == 1 else 'SELL/HOLD',
                        'confidence': signal.confidence,
                        'price': signal.price,
                        'magnitude': signal.magnitude,
                        'metrics': signal.metrics_used
                    }
                    
                    logger.info(
                        f"📊 SIGNAL - {symbol} | "
                        f"Direction: {'BUY' if signal.direction == 1 else 'SELL'} | "
                        f"Price: ${signal.price:,.2f} | "
                        f"Confidence: {signal.confidence:.3f}"
                    )
                    
                    # Execute paper trade
                    if signal.direction == 1 and symbol not in self.paper_trader.open_positions:
                        self.paper_trader.open_position(signal, position_size)
                    
                    elif signal.direction == 0 and symbol in self.paper_trader.open_positions:
                        trade_result = self.paper_trader.close_position(
                            symbol, signal.price, "SIGNAL"
                        )
                        if trade_result:
                            results['trades'][symbol] = asdict(trade_result)
                    
                    self.signal_history.append(signal)
                
                else:
                    logger.info(f"⚠ No signal generated for {symbol}")
                
            except Exception as e:
                logger.error(f"✗ Error in trade cycle for {symbol}: {str(e)}")
                continue
        
        return results
    
    def start_live_trading(self, best_metrics: Dict[str, Tuple] = None,
                          interval_seconds: int = 300,
                          duration_hours: int = 24):
        """
        Start continuous live trading loop
        
        Args:
            best_metrics: Best metrics for each symbol
            interval_seconds: Time between trade cycles (default 5 min)
            duration_hours: Duration to run trading (0 = infinite)
        """
        logger.info(f"\n{'='*70}")
        logger.info("🚀 STARTING LIVE TRADING")
        logger.info(f"{'='*70}")
        logger.info(f"Interval: {interval_seconds}s | Duration: {duration_hours}h")
        
        start_time = datetime.now()
        cycle_count = 0
        
        try:
            while True:
                cycle_count += 1
                
                # Check duration limit
                if duration_hours > 0:
                    elapsed = (datetime.now() - start_time).total_seconds() / 3600
                    if elapsed > duration_hours:
                        logger.info(f"⏰ Duration limit reached ({duration_hours}h)")
                        break
                
                logger.info(f"\n{'#'*70}")
                logger.info(f"TRADE CYCLE {cycle_count} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                logger.info(f"{'#'*70}")
                
                # Execute trade cycle
                cycle_results = self.execute_trade_cycle(best_metrics)
                
                # Print portfolio summary
                summary = self.paper_trader.get_portfolio_summary()
                logger.info(f"\n💰 PORTFOLIO SUMMARY:")
                logger.info(f"  Balance: ${summary['current_balance']:,.2f}")
                logger.info(f"  Total P&L: ${summary['total_pnl']:,.2f} ({summary['total_pnl_percent']:+.2f}%)")
                logger.info(f"  Win Rate: {summary['win_rate']:.1f}%")
                logger.info(f"  Open Positions: {summary['open_positions']}")
                logger.info(f"  Closed Trades: {summary['closed_trades']}")
                
                # Save periodic report
                if cycle_count % 6 == 0:  # Every 30 minutes with 5-min intervals
                    self._save_trading_report()
                
                # Wait for next cycle
                logger.info(f"\n⏳ Next cycle in {interval_seconds}s...")
                time.sleep(interval_seconds)
        
        except KeyboardInterrupt:
            logger.info("\n⛔ Trading stopped by user")
        except Exception as e:
            logger.error(f"✗ Critical error in trading loop: {str(e)}")
        finally:
            self._save_trading_report(final=True)
    
    def _save_trading_report(self, final: bool = False):
        """Save trading report to file"""
        try:
            report_dir = Path('trading_reports')
            report_dir.mkdir(exist_ok=True)
            
            summary = self.paper_trader.get_portfolio_summary()
            
            report = {
                'timestamp': datetime.now().isoformat(),
                'final_report': final,
                'portfolio_summary': summary,
                'signals_count': len(self.signal_history),
                'trades': [asdict(t) for t in self.paper_trader.closed_trades],
                'open_positions': self.paper_trader.open_positions,
                'trade_history': self.paper_trader.trade_history
            }
            
            filename = f"trading_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            filepath = report_dir / filename
            
            with open(filepath, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            logger.info(f"✓ Report saved: {filepath}")
        
        except Exception as e:
            logger.error(f"✗ Error saving report: {str(e)}")


def main():
    """
    Main entry point for CoinEx live trading
    """
    
    # Configuration
    API_KEY = "your_coinex_api_key"  # Replace with actual API key
    API_SECRET = "your_coinex_api_secret"  # Replace with actual API secret
    
    PAPER_TRADING = True  # Set to False for real trading
    INITIAL_BALANCE = 10000.0  # USDT
    
    # Best metrics from optimization (example)
    BEST_METRICS = {
        'BTCUSDT': ('volume_ratio', 'rsi', 'macd'),
        'ZECUSDT': ('volume_ratio', 'rsi', 'trend')
    }
    
    try:
        # Initialize trader
        trader = CoinExLiveTrader(
            api_key=API_KEY,
            api_secret=API_SECRET,
            paper_trading=PAPER_TRADING,
            initial_balance=INITIAL_BALANCE
        )
        
        # Start live trading
        trader.start_live_trading(
            best_metrics=BEST_METRICS,
            interval_seconds=300,  # 5 minutes
            duration_hours=24  # Run for 24 hours
        )
    
    except Exception as e:
        logger.error(f"✗ Fatal error: {str(e)}")
        raise


if __name__ == "__main__":
    main()
