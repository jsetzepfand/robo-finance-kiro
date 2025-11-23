#!/usr/bin/env python3
"""
Check current trading conditions and when we might expect trades
"""

from oanda_client import OandaClient
from trading_strategy import MomentumStrategy
from config import Config
import datetime

def check_market_status():
    """Check if markets are open and trading conditions"""
    print("🔍 Checking Trading Conditions...")
    print("=" * 50)
    
    # Check current time
    now = datetime.datetime.now()
    print(f"Current Time: {now.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    
    # Forex market hours (roughly)
    weekday = now.weekday()  # 0=Monday, 6=Sunday
    hour = now.hour
    
    if weekday >= 5:  # Weekend
        print("📅 Market Status: CLOSED (Weekend)")
        print("   Forex markets are closed on weekends")
        next_open = "Monday 00:00 UTC"
        print(f"   Next open: {next_open}")
        return False
    elif weekday == 4 and hour >= 22:  # Friday after 10 PM
        print("📅 Market Status: CLOSING SOON (Friday evening)")
        return False
    else:
        print("📅 Market Status: OPEN ✅")
    
    print()
    
    # Test API connection and get current signals
    try:
        client = OandaClient()
        strategy = MomentumStrategy(client)
        config = Config()
        
        print("💰 Account Status:")
        balance = client.get_account_balance()
        print(f"   Balance: €{balance:,.2f}")
        
        print("\n📊 Current Market Signals:")
        
        for instrument in config.CURRENCY_PAIRS:
            try:
                signal_data = strategy.get_signal(instrument)
                
                signal = signal_data['signal']
                confidence = signal_data['confidence']
                reason = signal_data['reason']
                
                status_emoji = "🟢" if signal == "BUY" else "🔴" if signal == "SELL" else "⚪"
                
                print(f"   {status_emoji} {instrument}: {signal} (confidence: {confidence:.1f}%)")
                print(f"      Reason: {reason}")
                
                if signal != 'HOLD' and confidence > 60:
                    print(f"      🎯 TRADEABLE! This could trigger a trade soon.")
                
            except Exception as e:
                print(f"   ❌ {instrument}: Error - {e}")
        
        print("\n⏰ Trading Timeline:")
        print("   • Bot scans every 5 minutes")
        print("   • Trades when confidence > 70%")
        print("   • Needs clear momentum signals")
        
        # Count tradeable opportunities
        tradeable_count = 0
        for instrument in config.CURRENCY_PAIRS:
            try:
                signal_data = strategy.get_signal(instrument)
                if signal_data['signal'] != 'HOLD' and signal_data['confidence'] > 60:
                    tradeable_count += 1
            except:
                pass
        
        if tradeable_count > 0:
            print(f"\n🚀 GOOD NEWS: {tradeable_count} instruments showing trading potential!")
            print("   First trade could happen within the next 5-30 minutes")
        else:
            print("\n⏳ Currently no strong signals. This is normal!")
            print("   • Markets need momentum to generate signals")
            print("   • Best trading times: London (8-12 UTC) & NY (13-17 UTC) sessions")
            print("   • Could take 30 minutes to several hours for first trade")
        
        return True
        
    except Exception as e:
        print(f"❌ Error checking conditions: {e}")
        return False

if __name__ == "__main__":
    check_market_status()