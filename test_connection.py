#!/usr/bin/env python3
"""
Simple test script to verify Oanda API connection
"""

import sys
from config import Config
from oanda_client import OandaClient

def test_connection():
    """Test the Oanda API connection"""
    print("Testing Oanda API connection...")
    print("-" * 40)
    
    # Test configuration
    config = Config()
    print(f"API Key: {config.OANDA_API_KEY[:10]}..." if config.OANDA_API_KEY else "No API key found")
    print(f"Account ID: {config.OANDA_ACCOUNT_ID}")
    print(f"Environment: {config.OANDA_ENVIRONMENT}")
    print(f"API URL: {config.api_url}")
    print()
    
    if not config.OANDA_API_KEY or not config.OANDA_ACCOUNT_ID:
        print("❌ Missing API credentials in .env file")
        return False
    
    # Test API connection
    try:
        client = OandaClient()
        print("Testing account info...")
        
        account_info = client.get_account_info()
        print(f"Response keys: {list(account_info.keys())}")
        
        if 'account' in account_info:
            account = account_info['account']
            print(f"✅ Account connected successfully!")
            print(f"   Balance: {account.get('balance', 'N/A')}")
            print(f"   Currency: {account.get('currency', 'N/A')}")
            print(f"   Margin Available: {account.get('marginAvailable', 'N/A')}")
            
            # Test getting prices
            print("\nTesting price data...")
            prices = client.get_prices(['EUR_USD'])
            if 'prices' in prices and prices['prices']:
                price_data = prices['prices'][0]
                print(f"✅ EUR/USD Price: {price_data.get('closeoutBid', 'N/A')}")
            else:
                print(f"⚠️  Price data response: {prices}")
            
            return True
        else:
            print(f"❌ Account info error: {account_info}")
            return False
            
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False

if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)