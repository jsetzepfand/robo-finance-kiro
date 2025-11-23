#!/usr/bin/env python3
"""
Kraken Micro Doubler - For small balances under €50
Uses only instruments with very low minimums
"""

from dotenv import load_dotenv
import os
import requests
import hashlib
import hmac
import base64
import time
from datetime import datetime

class KrakenMicroDoubler:
    """Special strategy for doubling very small Kraken balances"""
    
    def __init__(self):
        load_dotenv()
        
        self.api_key = os.getenv('KRAKEN_API_KEY')
        self.private_key = os.getenv('KRAKEN_PRIVATE_KEY')
        
        if not self.api_key or not self.private_key:
            raise ValueError("Missing Kraken API keys!")
        
        self.base_url = "https://api.kraken.com"
        
        print(f"🔬 KRAKEN MICRO DOUBLER")
        print(f"   Specialized for balances under €50")
        print(f"   Strategy: Find lowest minimum trades")
    
    def _kraken_signature(self, urlpath: str, data: dict) -> str:
        """Generate Kraken API signature"""
        postdata = '&'.join([f"{key}={data[key]}" for key in data])
        encoded = (str(data['nonce']) + postdata).encode()
        message = urlpath.encode() + hashlib.sha256(encoded).digest()
        
        mac = hmac.new(base64.b64decode(self.private_key), message, hashlib.sha512)
        return base64.b64encode(mac.digest()).decode()
    
    def get_balance(self) -> dict:
        """Get current Kraken balance"""
        data = {'nonce': str(int(1000 * time.time()))}
        headers = {
            'API-Key': self.api_key,
            'API-Sign': self._kraken_signature('/0/private/Balance', data)
        }
        
        response = requests.post(f"{self.base_url}/0/private/Balance", headers=headers, data=data)
        return response.json()
    
    def get_tradable_pairs(self) -> dict:
        """Get all tradable pairs and their minimums"""
        response = requests.get(f"{self.base_url}/0/public/AssetPairs")
        return response.json()
    
    def find_micro_opportunities(self) -> list:
        """Find trading opportunities for micro balances"""
        
        balance_data = self.get_balance()
        if balance_data.get('error'):
            print(f"❌ Balance error: {balance_data['error']}")
            return []
        
        balances = balance_data.get('result', {})
        eur_balance = float(balances.get('ZEUR', 0))
        
        print(f"\n💰 Current Balance Analysis:")
        print(f"   EUR: €{eur_balance:.2f}")
        
        # Check crypto balances
        crypto_balances = {}
        for asset, balance in balances.items():
            if float(balance) > 0 and asset != 'ZEUR':
                crypto_balances[asset] = float(balance)
                print(f"   {asset}: {balance}")
        
        opportunities = []
        
        # Strategy 1: If we have crypto, sell small amounts
        if crypto_balances:
            for asset, balance in crypto_balances.items():
                if balance > 0.001:  # Minimum crypto amount
                    opportunities.append({
                        'type': 'sell_crypto',
                        'asset': asset,
                        'balance': balance,
                        'action': f'Sell {asset} to increase EUR balance'
                    })
        
        # Strategy 2: Look for very low minimum pairs
        pairs_data = self.get_tradable_pairs()
        if pairs_data.get('result'):
            low_min_pairs = []
            for pair, info in pairs_data['result'].items():
                if 'EUR' in pair and not pair.endswith('.d'):
                    ordermin = float(info.get('ordermin', 999))
                    if ordermin <= eur_balance:
                        low_min_pairs.append({
                            'pair': pair,
                            'ordermin': ordermin,
                            'available_balance': eur_balance
                        })
            
            if low_min_pairs:
                # Sort by lowest minimum
                low_min_pairs.sort(key=lambda x: x['ordermin'])
                opportunities.extend(low_min_pairs[:3])  # Top 3 lowest minimums
        
        return opportunities
    
    def execute_micro_strategy(self) -> dict:
        """Execute micro doubling strategy"""
        
        print(f"\n🎯 EXECUTING MICRO STRATEGY")
        
        opportunities = self.find_micro_opportunities()
        
        if not opportunities:
            print(f"❌ No micro trading opportunities found")
            print(f"💡 Suggestions:")
            print(f"   • Deposit €20-50 to enable more trading")
            print(f"   • Wait for crypto price movements")
            print(f"   • Consider transferring crypto from other exchanges")
            return {'success': False, 'reason': 'No opportunities'}
        
        print(f"\n📊 Found {len(opportunities)} micro opportunities:")
        
        for i, opp in enumerate(opportunities, 1):
            print(f"\n{i}. {opp.get('type', 'trade')}:")
            if opp.get('type') == 'sell_crypto':
                print(f"   Asset: {opp['asset']}")
                print(f"   Balance: {opp['balance']}")
                print(f"   Action: {opp['action']}")
            else:
                print(f"   Pair: {opp['pair']}")
                print(f"   Minimum: €{opp['ordermin']:.2f}")
                print(f"   Available: €{opp['available_balance']:.2f}")
        
        # For now, just analyze - actual trading would need more careful implementation
        print(f"\n⚠️  Micro Strategy Analysis Complete")
        print(f"   Current balance too small for most Kraken trades")
        print(f"   Recommend depositing €50-100 for better opportunities")
        
        return {
            'success': True,
            'opportunities_found': len(opportunities),
            'recommendation': 'deposit_more_funds'
        }
    
    def run_micro_challenge(self):
        """Run micro doubling challenge"""
        
        print(f"\n🔬 MICRO DOUBLING CHALLENGE")
        print(f"=" * 50)
        
        balance_data = self.get_balance()
        if balance_data.get('error'):
            print(f"❌ Cannot access account: {balance_data['error']}")
            return
        
        balances = balance_data.get('result', {})
        eur_balance = float(balances.get('ZEUR', 0))
        
        print(f"💰 Starting EUR Balance: €{eur_balance:.2f}")
        
        if eur_balance < 10:
            print(f"\n⚠️  MICRO BALANCE DETECTED")
            print(f"   Your balance is below Kraken's typical minimums")
            print(f"   Most crypto pairs require €10-25 minimum orders")
            print(f"\n💡 RECOMMENDATIONS:")
            print(f"   1. Deposit €50-100 to enable proper trading")
            print(f"   2. Transfer crypto from other exchanges")
            print(f"   3. Use DCA (Dollar Cost Averaging) strategy")
            print(f"   4. Focus on accumulating before aggressive trading")
        
        # Execute micro strategy
        result = self.execute_micro_strategy()
        
        print(f"\n🎯 MICRO STRATEGY RESULTS:")
        print(f"   Success: {result['success']}")
        print(f"   Opportunities: {result.get('opportunities_found', 0)}")
        print(f"   Recommendation: {result.get('recommendation', 'N/A')}")

def main():
    """Run micro doubler"""
    try:
        doubler = KrakenMicroDoubler()
        doubler.run_micro_challenge()
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()