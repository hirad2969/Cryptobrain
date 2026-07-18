"""
Configuration and Setup Guide for CoinEx Live Trading
======================================================
Complete setup instructions and configuration management

Author: CryptoBrain Research
"""

import os
import json
from pathlib import Path
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class TradingConfig:
    """Configuration manager for trading parameters"""
    
    def __init__(self, config_file: str = 'trading_config.json'):
        self.config_file = config_file
        self.config = self._load_or_create_config()
    
    def _load_or_create_config(self) -> Dict:
        """Load existing config or create default"""
        if Path(self.config_file).exists():
            with open(self.config_file, 'r') as f:
                return json.load(f)
        else:
            default_config = self._get_default_config()
            self._save_config(default_config)
            return default_config
    
    def _get_default_config(self) -> Dict:
        """Return default configuration"""
        return {
            'exchange': {
                'name': 'coinex',
                'api_key': 'YOUR_API_KEY_HERE',
                'api_secret': 'YOUR_API_SECRET_HERE',
                'sandbox': True
            },
            'trading': {
                'symbols': ['BTCUSDT', 'ZECUSDT'],
                'paper_trading': True,
                'initial_balance': 10000.0,
                'position_size_percent': 0.1,
                'max_positions': 2
            },
            'signals': {
                'BTCUSDT': {
                    'metrics': ['volume_ratio', 'rsi', 'macd'],
                    'confidence_threshold': 0.3
                },
                'ZECUSDT': {
                    'metrics': ['volume_ratio', 'rsi', 'trend'],
                    'confidence_threshold': 0.3
                }
            },
            'timing': {
                'interval_seconds': 300,
                'duration_hours': 24,
                'report_interval_minutes': 30
            },
            'monitoring': {
                'log_level': 'INFO',
                'save_reports': True,
                'alerts_enabled': True
            }
        }
    
    def _save_config(self, config: Dict = None) -> None:
        """Save configuration to file"""
        if config is None:
            config = self.config
        
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        logger.info(f"✓ Configuration saved to {self.config_file}")
    
    def update_api_credentials(self, api_key: str, api_secret: str) -> None:
        """Update API credentials"""
        self.config['exchange']['api_key'] = api_key
        self.config['exchange']['api_secret'] = api_secret
        self._save_config()
        logger.info("✓ API credentials updated")
    
    def get_best_metrics(self) -> Dict:
        """Get best metrics for each symbol"""
        metrics = {}
        for symbol in self.config['trading']['symbols']:
            if symbol in self.config['signals']:
                metrics[symbol] = tuple(
                    self.config['signals'][symbol]['metrics']
                )
        return metrics
    
    def display_config(self) -> None:
        """Display current configuration"""
        print("\n" + "="*70)
        print("CURRENT TRADING CONFIGURATION")
        print("="*70)
        
        print("\n📡 EXCHANGE SETTINGS:")
        print(f"  Exchange: {self.config['exchange']['name']}")
        print(f"  Sandbox: {self.config['exchange']['sandbox']}")
        print(f"  API Key: {self.config['exchange']['api_key'][:20]}...")
        
        print("\n💼 TRADING SETTINGS:")
        print(f"  Symbols: {', '.join(self.config['trading']['symbols'])}")
        print(f"  Paper Trading: {self.config['trading']['paper_trading']}")
        print(f"  Initial Balance: ${self.config['trading']['initial_balance']:,.2f}")
        print(f"  Position Size: {self.config['trading']['position_size_percent']*100:.1f}%")
        
        print("\n📊 SIGNAL METRICS:")
        for symbol, settings in self.config['signals'].items():
            print(f"  {symbol}:")
            print(f"    Metrics: {', '.join(settings['metrics'])}")
            print(f"    Confidence Threshold: {settings['confidence_threshold']}")
        
        print("\n⏱️  TIMING SETTINGS:")
        print(f"  Interval: {self.config['timing']['interval_seconds']}s")
        print(f"  Duration: {self.config['timing']['duration_hours']}h")
        print(f"  Report Interval: {self.config['timing']['report_interval_minutes']}m")
        
        print("="*70 + "\n")


class SetupGuide:
    """Step-by-step setup guide"""
    
    @staticmethod
    def print_requirements() -> None:
        """Print Python requirements"""
        print("\n" + "="*70)
        print("📋 PYTHON REQUIREMENTS")
        print("="*70)
        
        requirements = [
            "ccxt>=2.0.0          # Cryptocurrency exchange API",
            "pandas>=1.3.0         # Data analysis",
            "numpy>=1.20.0         # Numerical computing",
            "requests>=2.26.0      # HTTP library",
        ]
        
        for req in requirements:
            print(f"  {req}")
        
        print("\n💾 Installation:")
        print("  pip install -r requirements.txt")
        print("="*70 + "\n")
    
    @staticmethod
    def print_coinex_setup() -> None:
        """Print CoinEx API setup instructions"""
        print("\n" + "="*70)
        print("🔑 COINEX API SETUP")
        print("="*70)
        
        steps = [
            ("1. Create Account", "Visit https://www.coinex.com"),
            ("2. Enable 2FA", "Security > Two-Factor Authentication"),
            ("3. API Keys", "Account > API Management > Create API Key"),
            ("4. Permissions", "Enable: Trade, View Account"),
            ("5. IP Whitelist", "Add your server IP for security"),
            ("6. Copy Keys", "Copy API Key and Secret to trading_config.json"),
        ]
        
        for step, instruction in steps:
            print(f"\n  {step}")
            print(f"    → {instruction}")
        
        print("\n⚠️  IMPORTANT SECURITY NOTES:")
        print("  • NEVER commit API keys to repository")
        print("  • Use environment variables in production")
        print("  • Start with PAPER TRADING (sandbox mode)")
        print("  • Use small position sizes initially")
        print("  • Whitelist your server IP")
        
        print("="*70 + "\n")
    
    @staticmethod
    def print_quick_start() -> None:
        """Print quick start guide"""
        print("\n" + "="*70)
        print("🚀 QUICK START GUIDE")
        print("="*70)
        
        steps = [
            "1. Install dependencies:",
            "   pip install -r requirements.txt",
            "",
            "2. Configure API credentials:",
            "   • Edit trading_config.json",
            "   • Add your CoinEx API key and secret",
            "   • Ensure 'paper_trading': true",
            "",
            "3. Load optimization results:",
            "   • Place optimization_results/ in project directory",
            "   • Contains best metric combinations",
            "",
            "4. Start trading:",
            "   python run_live_trader.py",
            "",
            "5. Monitor performance:",
            "   • Check trading_reports/ directory",
            "   • Review coinex_trading.log",
            "   • Watch console output for signals",
            "",
            "6. Analyze results:",
            "   python analyze_trading_results.py",
        ]
        
        for step in steps:
            print(f"  {step}")
        
        print("="*70 + "\n")
    
    @staticmethod
    def print_file_structure() -> None:
        """Print expected file structure"""
        print("\n" + "="*70)
        print("📁 PROJECT FILE STRUCTURE")
        print("="*70)
        
        structure = """
  Cryptobrain/
  ├── feature_optimization_pipeline.py     # Core optimization engine
  ├── feature_optimization_examples.py     # Usage examples
  ├── coinex_live_trading.py               # Live trading engine
  ├── trading_config.json                  # ⚙️ Configuration file
  ├── run_live_trader.py                   # Main entry point
  ├── analyze_trading_results.py           # Results analyzer
  │
  ├── optimization_results/                # 📊 Optimization outputs
  │   ├── BTCUSDT_optimization_summary.csv
  │   ├── ZECUSDT_optimization_summary.csv
  │   ├── final_summary.json
  │   └── ...
  │
  ├── trading_reports/                     # 📈 Trading performance
  │   ├── trading_report_20260718_130000.json
  │   ├── trading_report_20260718_140000.json
  │   └── ...
  │
  ├── Data/
  │   ├── Models/
  │   │   ├── BTCUSDT_market_data_with_explosions.csv
  │   │   ├── ZECUSDT_market_data_with_explosions.csv
  │   │   └── ...
  │   └── ...
  │
  ├── coinex_trading.log                   # 📝 Trading logs
  ├── requirements.txt                     # Python dependencies
  └── README.md                            # Documentation
        """
        
        print(structure)
        print("="*70 + "\n")


class EnvironmentSetup:
    """Environment variable management"""
    
    @staticmethod
    def setup_env_file() -> None:
        """Create .env file template"""
        env_content = """# CoinEx API Credentials
# ⚠️ NEVER commit this file to version control
# Add .env to .gitignore

COINEX_API_KEY=your_api_key_here
COINEX_API_SECRET=your_api_secret_here

# Trading Settings
PAPER_TRADING=true
INITIAL_BALANCE=10000
POSITION_SIZE_PERCENT=0.1

# Timing
TRADE_INTERVAL_SECONDS=300
DURATION_HOURS=24

# Symbols
TRADING_SYMBOLS=BTCUSDT,ZECUSDT
"""
        
        env_file = Path('.env')
        if not env_file.exists():
            with open(env_file, 'w') as f:
                f.write(env_content)
            
            print("✓ Created .env file template")
            print("  → Edit .env with your actual credentials")
        else:
            print("ℹ .env file already exists")
    
    @staticmethod
    def setup_gitignore() -> None:
        """Add sensitive files to .gitignore"""
        gitignore_entries = [
            ".env",
            ".env.local",
            "trading_config.json",
            "*.log",
            "trading_reports/",
            "__pycache__/",
            "*.pyc",
            ".DS_Store",
        ]
        
        gitignore_file = Path('.gitignore')
        
        if gitignore_file.exists():
            with open(gitignore_file, 'r') as f:
                existing = f.read()
        else:
            existing = ""
        
        for entry in gitignore_entries:
            if entry not in existing:
                existing += f"\n{entry}"
        
        with open(gitignore_file, 'w') as f:
            f.write(existing.lstrip())
        
        print("✓ Updated .gitignore with sensitive files")


def main():
    """Main setup function"""
    
    print("\n" + "🔧 "*20)
    print("CRYPTOBRAIN LIVE TRADING SETUP")
    print("🔧 "*20)
    
    while True:
        print("\n📋 SETUP MENU:")
        print("  1. View Python Requirements")
        print("  2. CoinEx API Setup Instructions")
        print("  3. Quick Start Guide")
        print("  4. Project File Structure")
        print("  5. Create Configuration File")
        print("  6. Setup Environment Variables")
        print("  7. View Current Configuration")
        print("  8. Update API Credentials")
        print("  9. Exit")
        
        choice = input("\nSelect option (1-9): ").strip()
        
        if choice == '1':
            SetupGuide.print_requirements()
        
        elif choice == '2':
            SetupGuide.print_coinex_setup()
        
        elif choice == '3':
            SetupGuide.print_quick_start()
        
        elif choice == '4':
            SetupGuide.print_file_structure()
        
        elif choice == '5':
            config = TradingConfig()
            print("✓ Configuration file created: trading_config.json")
        
        elif choice == '6':
            EnvironmentSetup.setup_env_file()
            EnvironmentSetup.setup_gitignore()
        
        elif choice == '7':
            config = TradingConfig()
            config.display_config()
        
        elif choice == '8':
            api_key = input("Enter CoinEx API Key: ").strip()
            api_secret = input("Enter CoinEx API Secret: ").strip()
            config = TradingConfig()
            config.update_api_credentials(api_key, api_secret)
        
        elif choice == '9':
            print("\n✓ Setup complete! Ready to start trading.")
            break
        
        else:
            print("❌ Invalid option. Try again.")


if __name__ == "__main__":
    main()
