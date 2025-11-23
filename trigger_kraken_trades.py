#!/usr/bin/env python3
"""
Manual trigger to start aggressive Kraken trading immediately
"""

from kraken_xlm_doubler import KrakenXLMDoubler

def trigger_aggressive_trading():
    print("🚀 TRIGGERING AGGRESSIVE KRAKEN TRADING")
    print("=" * 50)
    
    try:
        # Initialize Kraken doubler
        doubler = KrakenXLMDoubler()
        
        # Get current portfolio
        portfolio = doubler.analyze_portfolio()
        current_balance = portfolio.get('total_eur_value', 0)
        
        print(f"💰 Current EUR Balance: €{current_balance:.2f}")
        
        if current_balance >= 50:
            print(f"✅ Sufficient balance for aggressive trading!")
            
            # Execute doubling strategy immediately
            result = doubler.execute_doubling_strategy(current_balance)
            
            if result.get('success'):
                executed = result.get('executed_trades', [])
                print(f"\n🎯 TRADES EXECUTED: {len(executed)}")
                
                for trade in executed:
                    print(f"   ✅ {trade['pair']}: €{trade['allocation']:.2f} - {trade['strategy']}")
                    print(f"      Volume: {trade['volume']:.6f} - Order: {trade['order_id']}")
                
                print(f"\n🚀 Aggressive trading started!")
                print(f"   Target: €{current_balance * 2:.2f} (double in 5 days)")
                print(f"   Daily target: €{current_balance * 0.15:.2f}")
                
            else:
                print(f"❌ Strategy execution failed")
        else:
            print(f"⚠️  Balance too low: €{current_balance:.2f}")
            print(f"   Need at least €50 for aggressive trading")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    trigger_aggressive_trading()