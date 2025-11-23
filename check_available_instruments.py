#!/usr/bin/env python3
"""
Check what instruments are available for trading on Oanda
"""

from oanda_client import OandaClient
import json

def get_available_instruments():
    """Get all available trading instruments from Oanda"""
    print("🔍 Checking Available Instruments on Oanda...")
    print("=" * 60)
    
    try:
        client = OandaClient()
        
        # Get account instruments
        url = f"{client.base_url}/v3/accounts/{client.config.OANDA_ACCOUNT_ID}/instruments"
        import requests
        response = requests.get(url, headers=client.headers)
        
        if response.status_code != 200:
            print(f"❌ Error: {response.status_code} - {response.text}")
            return
        
        data = response.json()
        instruments = data.get('instruments', [])
        
        # Categorize instruments
        categories = {
            'forex': [],
            'metals': [],
            'commodities': [],
            'indices': [],
            'bonds': [],
            'crypto': []
        }
        
        for instrument in instruments:
            name = instrument['name']
            display_name = instrument['displayName']
            type_info = instrument['type']
            
            # Categorize based on name patterns
            if '_' in name and len(name.split('_')) == 2:
                # Forex pairs
                if any(curr in name for curr in ['USD', 'EUR', 'GBP', 'JPY', 'AUD', 'CAD', 'CHF', 'NZD']):
                    categories['forex'].append((name, display_name))
            elif any(metal in name for metal in ['XAU', 'XAG', 'XPD', 'XPT']):
                categories['metals'].append((name, display_name))
            elif any(commodity in name for commodity in ['OIL', 'NATGAS', 'CORN', 'WHEAT', 'SUGAR']):
                categories['commodities'].append((name, display_name))
            elif any(index in name for index in ['SPX', 'NAS', 'UK100', 'DE30', 'FR40', 'JP225']):
                categories['indices'].append((name, display_name))
            elif any(bond in name for bond in ['USB', 'DE10YB']):
                categories['bonds'].append((name, display_name))
            elif any(crypto in name for crypto in ['BTC', 'ETH', 'LTC', 'BCH']):
                categories['crypto'].append((name, display_name))
            else:
                # Check type for better categorization
                if 'CFD' in type_info:
                    categories['indices'].append((name, display_name))
                else:
                    categories['forex'].append((name, display_name))
        
        # Display results
        print(f"📊 Total Instruments Available: {len(instruments)}")
        print()
        
        for category, items in categories.items():
            if items:
                print(f"🏷️  {category.upper()} ({len(items)} instruments):")
                for name, display in sorted(items)[:10]:  # Show first 10
                    print(f"   • {name} - {display}")
                if len(items) > 10:
                    print(f"   ... and {len(items) - 10} more")
                print()
        
        # Show what we can add to our bot
        print("🤖 TRADING BOT EXPANSION OPTIONS:")
        print("-" * 40)
        
        if categories['metals']:
            print("✅ METALS (Gold, Silver, etc.):")
            for name, display in categories['metals'][:5]:
                print(f"   {name} - {display}")
        
        if categories['indices']:
            print("\n✅ STOCK INDICES (S&P 500, NASDAQ, etc.):")
            for name, display in categories['indices'][:5]:
                print(f"   {name} - {display}")
        
        if categories['commodities']:
            print("\n✅ COMMODITIES (Oil, Gas, etc.):")
            for name, display in categories['commodities'][:5]:
                print(f"   {name} - {display}")
        
        if categories['crypto']:
            print("\n✅ CRYPTO (Bitcoin, Ethereum, etc.):")
            for name, display in categories['crypto']:
                print(f"   {name} - {display}")
        else:
            print("\n❌ CRYPTO: Not available on Oanda")
        
        print("\n❌ OPTIONS & FUTURES: Not available on Oanda")
        print("   Oanda focuses on CFDs (Contracts for Difference)")
        
        return categories
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def suggest_expanded_config(categories):
    """Suggest expanded instrument list for the trading bot"""
    if not categories:
        return
    
    print("\n" + "=" * 60)
    print("🚀 SUGGESTED EXPANDED TRADING LIST:")
    print("=" * 60)
    
    suggested = []
    
    # Add top forex pairs
    if categories['forex']:
        suggested.extend([name for name, _ in categories['forex'][:8]])
    
    # Add metals
    if categories['metals']:
        suggested.extend([name for name, _ in categories['metals'][:2]])
    
    # Add major indices
    if categories['indices']:
        major_indices = [name for name, display in categories['indices'] 
                        if any(idx in name for idx in ['SPX500', 'NAS100', 'UK100', 'DE30'])]
        suggested.extend(major_indices[:3])
    
    # Add oil
    if categories['commodities']:
        oil_instruments = [name for name, display in categories['commodities'] 
                          if 'OIL' in name.upper()]
        if oil_instruments:
            suggested.append(oil_instruments[0])
    
    print("Recommended instruments for your bot:")
    for i, instrument in enumerate(suggested, 1):
        print(f"{i:2d}. {instrument}")
    
    print(f"\nTo add these to your bot, update config.py:")
    print("CURRENCY_PAIRS = [")
    for instrument in suggested:
        print(f"    '{instrument}',")
    print("]")

if __name__ == "__main__":
    categories = get_available_instruments()
    if categories:
        suggest_expanded_config(categories)