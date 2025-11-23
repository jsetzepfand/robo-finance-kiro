#!/usr/bin/env python3
"""
Quick check of current Kraken balance after XLM sale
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

if __name__ == "__main__":
    print("💰 Checking Kraken Balance After XLM Sale...")
    
    balance = get_balance()
    if balance.get('result'):
        balances = balance['result']
        eur_balance = float(balances.get('ZEUR', 0))
        xlm_balance = float(balances.get('XXLM', 0))
        
        print(f"✅ EUR Balance: €{eur_balance:.2f}")
        print(f"📊 XLM Remaining: {xlm_balance:.2f}")
        print(f"🎯 Ready for aggressive trading: {'YES' if eur_balance > 50 else 'NO'}")
        
        if eur_balance > 50:
            print(f"\n🚀 PERFECT! €{eur_balance:.2f} is excellent for doubling strategy!")
            print(f"   Target: €{eur_balance * 2:.2f}")
            print(f"   Daily target: €{eur_balance * 0.15:.2f} (15% daily)")
        
    else:
        print(f"❌ Error: {balance.get('error')}")