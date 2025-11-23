#!/usr/bin/env python3
"""
Kraken Bot Integration - Connect to your existing Kraken account
This will trade on your behalf using your API keys
"""

import os
from datetime import datetime
from kraken_futures_bot import KrakenAdvancedClient, KrakenMultiProductStrategy
from risk_manager import RiskManager
import logging

class PersonalKrakenBot:
    """
    Personal Kraken trading bot that trades on your behalf
    Uses your API keys to execute trades on your account
    """
    
    def __init__(self):
        """Initialize the bot with your Kraken API credentials"""
        
        # Load your API credentials from environment
        self.api_key = os.getenv('KRAKEN_API_KEY')
        self.private_key = os.getenv('KRAKEN_PRIVATE_KEY')
        self.futures_api_key = os.getenv('KRAKEN_FUTURES_API_KEY', '')
        self.futures_private_key = os.getenv('KRAKEN_FUTURES_PRIVATE_KEY', '')
        
        # Trading configuration
        self.daily_target = float(os.getenv('DAILY_PROFIT_TARGET', 100))
        self.starting_capital = float(os.getenv('STARTING_CAPITAL', 5000))
        self.risk_level = os.getenv('RISK_LEVEL', 'moderate')  # conservative, moderate, aggressive
        
        # Validate credentials
        if not self.api_key or not self.private_key:
            raise ValueError("Missing Kraken API credentials! Please set KRAKEN_API_KEY and KRAKEN_PRIVATE_KEY")
        
        # Initialize Kraken client with your credentials
        self.kraken = KrakenAdvancedClient(
            api_key=self.api_key,
            private_key=self.private_key,
            futures_api_key=self.futures_api_key,
            futures_secret=self.futures_private_key,
            sandbox=False  # LIVE TRADING on your account
        )
        
        # Initialize trading strategy
        self.strategy = KrakenMultiProductStrategy(self.kraken)
        
        # Initialize risk manager
        self.risk_manager = RiskManager(
            daily_profit_target=self.daily_target,
            max_daily_trades=10
        )
        
        print(f"🐙 Personal Kraken Bot Initialized")
        print(f"   Account: Connected to your Kraken account")
        print(f"   Target: €{self.daily_target}/day")
        print(f"   Capital: €{self.starting_capital:,.0f}")
        print(f"   Risk Level: {self.risk_level}")
    
    def verify_account_access(self) -> bool:
        """Verify we can access your Kraken account"""
        try:
            print("\n🔍 Verifying Account Access...")
            
            # Test spot balance
            spot_balance = self.kraken.get_spot_balance()
            if spot_balance.get('error'):
                print(f"❌ Spot API Error: {spot_balance['error']}")
                return False
            
            # Calculate total EUR balance
            balances = spot_balance.get('result', {})
            eur_balance = float(balances.get('ZEUR', 0))
            
            print(f"✅ Spot Account Connected")
            print(f"   EUR Balance: €{eur_balance:,.2f}")
            
            # Test futures if available
            if self.futures_api_key:
                futures_balance = self.kraken.get_futures_balance()
                if futures_balance.get('result') == 'success':
                    print(f"✅ Futures Account Connected")
                else:
                    print(f"⚠️  Futures API not working (optional)")
            
            # Check if sufficient balance
            if eur_balance < 100:
                print(f"⚠️  Low balance: €{eur_balance:.2f} (recommend €1,000+ for trading)")
            
            return True
            
        except Exception as e:
            print(f"❌ Account verification failed: {e}")
            return False
    
    def get_account_summary(self) -> dict:
        """Get complete summary of your Kraken account"""
        try:
            # Get all balances and positions
            spot_balance = self.kraken.get_spot_balance()
            margin_info = self.kraken.get_margin_info()
            
            summary = {
                'timestamp': datetime.now().isoformat(),
                'spot_balances': spot_balance.get('result', {}),
                'margin_info': margin_info.get('result', {}),
                'total_eur_value': 0.0
            }
            
            # Calculate total EUR value (simplified)
            balances = spot_balance.get('result', {})
            eur_balance = float(balances.get('ZEUR', 0))
            
            # Add crypto values (would need current prices for accuracy)
            btc_balance = float(balances.get('XXBT', 0))
            eth_balance = float(balances.get('XETH', 0))
            
            # Estimate total value (using approximate prices)
            btc_eur_value = btc_balance * 42000  # Approximate BTC price
            eth_eur_value = eth_balance * 2500   # Approximate ETH price
            
            total_value = eur_balance + btc_eur_value + eth_eur_value
            summary['total_eur_value'] = total_value
            
            return summary
            
        except Exception as e:
            return {'error': str(e)}
    
    def execute_trading_session(self) -> dict:
        """Execute one complete trading session on your account"""
        
        print(f"\n🎯 Starting Trading Session...")
        print(f"   Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Check if we can trade today
        trade_check = self.risk_manager.can_trade()
        if not trade_check['can_trade']:
            print(f"🛑 Trading paused: {trade_check['reason']}")
            return {'status': 'paused', 'reason': trade_check['reason']}
        
        # Get account summary
        account_summary = self.get_account_summary()
        if 'error' in account_summary:
            print(f"❌ Could not get account info: {account_summary['error']}")
            return {'status': 'error', 'reason': account_summary['error']}
        
        current_balance = account_summary['total_eur_value']
        print(f"💰 Current Portfolio Value: €{current_balance:,.2f}")
        
        # Execute multi-product strategy
        try:
            # Use current balance or starting capital, whichever is appropriate
            trading_capital = min(current_balance * 0.9, self.starting_capital)  # Use 90% of balance, max starting capital
            
            print(f"📊 Executing strategy with €{trading_capital:,.0f}")
            
            # Execute the strategy on your account
            strategy_results = self.strategy.execute_multi_product_strategy(trading_capital)
            
            # Log the results
            print(f"✅ Strategy executed successfully")
            print(f"   Trades placed: {len(strategy_results['trades_executed'])}")
            
            # Update risk manager (simplified - would track actual P&L)
            # self.risk_manager.record_trade(...) # Would implement with real trade results
            
            return {
                'status': 'success',
                'strategy_results': strategy_results,
                'account_summary': account_summary
            }
            
        except Exception as e:
            print(f"❌ Trading session failed: {e}")
            return {'status': 'error', 'reason': str(e)}
    
    def start_automated_trading(self):
        """Start automated trading on your Kraken account"""
        
        print(f"\n🚀 Starting Automated Trading on Your Kraken Account")
        print(f"=" * 60)
        
        # Verify account access first
        if not self.verify_account_access():
            print(f"❌ Cannot start trading - account verification failed")
            return
        
        print(f"\n✅ Account verified - starting automated trading...")
        print(f"   Target: €{self.daily_target}/day")
        print(f"   Risk Level: {self.risk_level}")
        print(f"   Products: Spot + Margin + Futures (if available)")
        
        # Main trading loop
        session_count = 0
        
        try:
            while True:
                session_count += 1
                print(f"\n" + "="*40)
                print(f"Trading Session #{session_count}")
                print(f"="*40)
                
                # Execute trading session
                session_result = self.execute_trading_session()
                
                if session_result['status'] == 'success':
                    print(f"✅ Session completed successfully")
                elif session_result['status'] == 'paused':
                    print(f"⏸️  Trading paused: {session_result['reason']}")
                else:
                    print(f"❌ Session failed: {session_result['reason']}")
                
                # Get daily summary
                daily_summary = self.risk_manager.get_daily_summary()
                print(f"\n📈 Daily Progress:")
                print(f"   Profit: €{daily_summary['total_profit']:.2f}")
                print(f"   Target: €{daily_summary['remaining_target']:.2f} remaining")
                print(f"   Progress: {daily_summary['target_progress']:.1f}%")
                
                # Wait 5 minutes before next session
                print(f"\n⏳ Waiting 5 minutes before next session...")
                import time
                time.sleep(300)  # 5 minutes
                
        except KeyboardInterrupt:
            print(f"\n🛑 Automated trading stopped by user")
        except Exception as e:
            print(f"\n❌ Automated trading error: {e}")

def main():
    """Main function to start your personal Kraken bot"""
    
    print("🐙 Personal Kraken Trading Bot")
    print("=" * 50)
    print("This bot will trade on YOUR Kraken account")
    print("Make sure you have set your API keys in .env file")
    print()
    
    try:
        # Initialize your personal bot
        bot = PersonalKrakenBot()
        
        # Start automated trading
        bot.start_automated_trading()
        
    except ValueError as e:
        print(f"❌ Configuration Error: {e}")
        print(f"\nPlease set up your Kraken API keys:")
        print(f"1. Create API keys in your Kraken account")
        print(f"2. Add them to your .env file:")
        print(f"   KRAKEN_API_KEY=your_api_key")
        print(f"   KRAKEN_PRIVATE_KEY=your_private_key")
        
    except Exception as e:
        print(f"❌ Startup Error: {e}")

if __name__ == "__main__":
    main()