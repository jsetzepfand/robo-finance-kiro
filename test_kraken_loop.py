#!/usr/bin/env python3
"""
Test what's happening in the Kraken trading loop
"""

from kraken_active_trader import KrakenActiveTrader
import time

def test_trading_loop():
    print("🧪 TESTING KRAKEN TRADING LOOP")
    print("=" * 50)
    
    try:
        # Initialize trader
        trader = KrakenActiveTrader()
        
        # Run 3 cycles like the web interface does
        for cycle in range(3):
            print(f"\n🔄 Cycle {cycle + 1}/3")
            print("-" * 30)
            
            # Execute aggressive trading (same as web interface)
            result = trader.execute_aggressive_trades()
            
            if result.get('success'):
                executed_trades = result.get('executed_trades', [])
                print(f"✅ Cycle {cycle + 1}: {len(executed_trades)} trades executed")
                
                for trade in executed_trades:
                    print(f"   {trade['action'].upper()} {trade['pair']}: €{trade['allocation_eur']:.2f}")
                    print(f"   Order ID: {trade['order_id']}")
            else:
                print(f"❌ Cycle {cycle + 1}: No trades executed")
                print(f"   Reason: {result}")
            
            # Wait 10 seconds between cycles (instead of 3 minutes)
            if cycle < 2:
                print(f"⏳ Waiting 10 seconds...")
                time.sleep(10)
        
        print(f"\n🏁 Test completed!")
        
    except Exception as e:
        print(f"❌ Error in trading loop: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_trading_loop()