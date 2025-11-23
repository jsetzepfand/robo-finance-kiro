#!/usr/bin/env python3
"""
Script to update your trading bot with expanded instrument universe
"""

import shutil
from expanded_config import ExpandedConfig

def update_config():
    """Update the main config with expanded trading options"""
    
    print("🚀 Updating Trading Bot Configuration...")
    print("=" * 50)
    
    # Backup original config
    shutil.copy('config.py', 'config_backup.py')
    print("✅ Backed up original config to config_backup.py")
    
    # Read current config
    with open('config.py', 'r') as f:
        content = f.read()
    
    # Replace the CURRENCY_PAIRS section
    old_pairs = "CURRENCY_PAIRS = ['EUR_USD', 'GBP_USD', 'USD_JPY', 'EUR_GBP']"
    
    new_pairs = """# EXPANDED TRADING UNIVERSE - Choose your strategy:
    
    # Option 1: Diversified Portfolio (RECOMMENDED)
    CURRENCY_PAIRS = [
        # Major Forex (high liquidity)
        'EUR_USD', 'GBP_USD', 'USD_JPY', 'AUD_USD',
        
        # Precious Metals (safe haven)
        'XAU_USD',  # Gold
        'XAG_USD',  # Silver
        
        # Major Indices (equity exposure)
        'SPX500_USD',  # S&P 500
        'NAS100_USD',  # NASDAQ
        
        # Commodities (inflation hedge)
        'BCO_USD',     # Brent Oil
    ]
    
    # Option 2: Forex Only (original strategy)
    # CURRENCY_PAIRS = ['EUR_USD', 'GBP_USD', 'USD_JPY', 'EUR_GBP']
    
    # Option 3: Metals Focus (safe haven strategy)
    # CURRENCY_PAIRS = ['XAU_USD', 'XAG_USD', 'EUR_USD', 'USD_JPY']
    
    # Option 4: Indices Focus (equity strategy)
    # CURRENCY_PAIRS = ['SPX500_USD', 'NAS100_USD', 'UK100_GBP', 'DE30_EUR']"""
    
    # Update content
    updated_content = content.replace(old_pairs, new_pairs)
    
    # Write updated config
    with open('config.py', 'w') as f:
        f.write(updated_content)
    
    print("✅ Updated config.py with expanded trading options")
    print("\n📊 New Trading Universe:")
    
    config = ExpandedConfig()
    for i, pair in enumerate(config.CURRENCY_PAIRS, 1):
        print(f"   {i:2d}. {pair}")
    
    print(f"\n🎯 Total Instruments: {len(config.CURRENCY_PAIRS)}")
    print("\n💡 To customize further:")
    print("   • Edit config.py and uncomment your preferred strategy")
    print("   • Restart the bot: python3 web_interface.py")
    
    print("\n⚠️  Important Notes:")
    print("   • More instruments = more opportunities but also more complexity")
    print("   • Gold/Silver often move opposite to USD")
    print("   • Stock indices follow market hours (less 24/7 than forex)")
    print("   • Oil can be very volatile - higher risk/reward")

if __name__ == "__main__":
    update_config()