#!/usr/bin/env python3
"""
Check full Kraken portfolio including all crypto positions
"""

from dotenv import load_dotenv
import os
import requests
import hashlib
import hmac
import base64
import time

load_dotenv()

api_key = os.getenv('KRAKEN_API_KEY')
private_key = os.getenv('KRAKEN_PRIVATE_KEY')
base_url = "https://api.kraken.com"

def kraken_signature(urlpath: str, data: dict) -> str:
    postdata = '&'.join([f"{key}={data[key]}" for key in data])
    encoded = (str(data['nonce']) + postdata).encode()
    message = urlpath.encode() + hashlib.sha256(encoded).digest()
    
    mac = hmac.new(base64.b64decode(private_key), message, hashlib.sha512)
    return base64.b64encode(mac.digest()).decode()

def get_balance():
    data = {'nonce': str(int(1000 * time.time()))}
    headers = {
        'API-Key': api_key,
        'API-Sign': kraken_signature('/0/private/Balance', data)
    }
    
    response = requests.post(f"{base_url}/0/private/Balance", headers=headers, data=data)
    return response.json()

def get_ticker(pair):
    response = requests.get(f"{base_url}/0/public/Ticker?pair={pair}")
    return response.json()

if __name__ == "__main__":
    print("💼 FULL KRAKEN PORTFOLIO ANALYSIS")
    print("=" * 50)
    
    balance = get_balance()
    if balance.get('result'):
        balances = balance['result']
        total_eur_value = 0
        
        print("💰 Current Holdings:")
        
        for asset, amount in balances.items():
            amount_float = float(amount)
            if amount_float > 0:
                print(f"   {asset}: {amount}")
                
                # Calculate EUR value
                if asset == 'ZEUR':
                    eur_value = amount_float
                    total_eur_value += eur_value
                    print(f"      EUR Value: €{eur_value:.2f}")
                    
                elif asset == 'XXBT':  # Bitcoin
                    try:
                        btc_ticker = get_ticker('XBTEUR')
                        if btc_ticker.get('result'):
                            btc_price = float(list(btc_ticker['result'].values())[0]['c'][0])
                            eur_value = amount_float * btc_price
                            total_eur_value += eur_value
                            print(f"      BTC Price: €{btc_price:,.0f}")
                            print(f"      EUR Value: €{eur_value:.2f}")
                    except:
                        print(f"      EUR Value: Unable to calculate")
                        
                elif asset == 'XETH':  # Ethereum
                    try:
                        eth_ticker = get_ticker('ETHEUR')
                        if eth_ticker.get('result'):
                            eth_price = float(list(eth_ticker['result'].values())[0]['c'][0])
                            eur_value = amount_float * eth_price
                            total_eur_value += eur_value
                            print(f"      ETH Price: €{eth_price:,.0f}")
                            print(f"      EUR Value: €{eur_value:.2f}")
                    except:
                        print(f"      EUR Value: Unable to calculate")
        
        print(f"\n💎 TOTAL PORTFOLIO VALUE: €{total_eur_value:.2f}")
        print(f"🎯 Doubling Target: €{total_eur_value * 2:.2f}")
        print(f"📈 Daily Target: €{total_eur_value * 0.15:.2f} (15%)")
        
        if total_eur_value >= 50:
            print(f"\n✅ EXCELLENT! Portfolio ready for aggressive trading")
        else:
            print(f"\n⚠️  Portfolio value low - consider different strategy")
            
    else:
        print(f"❌ Error: {balance.get('error')}")