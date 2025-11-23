#!/usr/bin/env python3
"""
Kraken Liquidate & Scalp Bot
Step 1: Liquidate all positions to get cash
Step 2: Use cash for aggressive leveraged scalping
"""

from dotenv import load_dotenv
import os
import requests
import hashlib
import hmac
import base64
import time
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional

class KrakenLiquidateAndScalp:
    """
    Liquidate existing positions and use cash for aggressive scalping
    """
    
    def __init__(self):
        load_dotenv()
        
        self.api_key = os.getenv('KRAKEN_API_KEY')
        self.private_key = os.getenv('KRAKEN_PRIVATE_KEY')
        
        if not self.api_key or not self.private_key:
            raise ValueError("Missing Kraken API keys!")
        
        self.base_url = "https://api.kraken.com"
        
        # Kraken asset mappings
        self.asset_mapping = {
            'BTC': 'XXBT',
            'ETH': 'XETH', 
            'ADA': 'ADA',
            'DOT': 'DOT',
            'LINK': 'LINK'
        }
        
        # Pair mappings for selling
        self.pair_mapping = {
            'BTC': 'XBTEUR',
            'ETH': 'ETHEUR',
            'ADA': 'ADAEUR', 
            'DOT': 'DOTEUR',
            'LINK': 'LINKEUR'
        }
        
        print(f"💰 KRAKEN LIQUIDATE & SCALP BOT")
        print(f"   Step 1: Liquidate all crypto positions")
        print(f"   Step 2: Use cash for aggressive scalping")
        print(f"   Goal: Turn €85 into €170 through active trading")
    
    def _kraken_signature(self, urlpath: str, data: dict) -> str:
        """Generate Kraken API signature"""
        postdata = '&'.join([f"{key}={data[key]}" for key in data])
        encoded = (str(data['nonce']) + postdata).encode()
        message = urlpath.encode() + hashlib.sha256(encoded).digest()
        
        mac = hmac.new(base64.b64decode(self.private_key), message, hashlib.sha512)
        return base64.b64encode(mac.digest()).decode()
    
    def get_balance(self) -> dict:
        """Get current balance"""
        data = {'nonce': str(int(1000 * time.time()))}
        headers = {
            'API-Key': self.api_key,
            'API-Sign': self._kraken_signature('/0/private/Balance', data)
        }
        
        response = requests.post(f"{self.base_url}/0/private/Balance", headers=headers, data=data)
        return response.json()
    
    def get_ticker(self, pair: str) -> dict:
        """Get current price for a pair"""
        response = requests.get(f"{self.base_url}/0/public/Ticker?pair={pair}")
        return response.json()
    
    def place_order(self, pair: str, side: str, volume: str) -> dict:
        """Place market order"""
        data = {
            'nonce': str(int(1000 * time.time())),
            'pair': pair,
            'type': side.lower(),
            'ordertype': 'market',
            'volume': volume
        }
        
        headers = {
            'API-Key': self.api_key,
            'API-Sign': self._kraken_signature('/0/private/AddOrder', data)
        }
        
        response = requests.post(f"{self.base_url}/0/private/AddOrder", headers=headers, data=data)
        return response.json()
    
    def analyze_current_portfolio(self) -> Dict:
        """Analyze current portfolio and calculate liquidation plan"""
        
        balance_data = self.get_balance()
        if balance_data.get('error'):
            return {'error': balance_data['error']}
        
        balances = balance_data.get('result', {})
        
        portfolio = {
            'eur_cash': float(balances.get('ZEUR', 0)),
            'positions': {},
            'total_value': 0,
            'liquidation_plan': []
        }
        
        print(f"\n💼 CURRENT PORTFOLIO ANALYSIS:")
        print(f"   💰 EUR Cash: €{portfolio['eur_cash']:.2f}")
        
        # Check each crypto position
        for crypto, kraken_asset in self.asset_mapping.items():
            amount = 0
            
            # Check different formats
            if kraken_asset in balances:
                amount += float(balances[kraken_asset])
            
            # Check futures format
            futures_key = f"{kraken_asset}.F"
            if futures_key in balances:
                amount += float(balances[futures_key])
            
            if amount > 0:
                # Get current price
                try:
                    pair = self.pair_mapping[crypto]
                    ticker = self.get_ticker(pair)
                    if ticker.get('result'):
                        price = float(list(ticker['result'].values())[0]['c'][0])
                        eur_value = amount * price
                        
                        portfolio['positions'][crypto] = {
                            'amount': amount,
                            'price': price,
                            'eur_value': eur_value,
                            'pair': pair
                        }
                        
                        portfolio['total_value'] += eur_value
                        
                        print(f"   🪙 {crypto}: {amount:.6f} @ €{price:,.0f} = €{eur_value:.2f}")
                        
                        # Add to liquidation plan if significant amount
                        if eur_value >= 5:  # Only liquidate positions worth €5+
                            portfolio['liquidation_plan'].append({
                                'crypto': crypto,
                                'amount': amount,
                                'eur_value': eur_value,
                                'pair': pair
                            })
                        
                except Exception as e:
                    print(f"   ❌ Error getting {crypto} price: {e}")
        
        portfolio['total_value'] += portfolio['eur_cash']
        print(f"   💎 Total Portfolio Value: €{portfolio['total_value']:.2f}")
        
        return portfolio
    
    def liquidate_positions(self, portfolio: Dict) -> List[Dict]:
        """Liquidate all crypto positions to get cash"""
        
        liquidation_plan = portfolio.get('liquidation_plan', [])
        
        if not liquidation_plan:
            print(f"\n✅ No positions to liquidate")
            return []
        
        print(f"\n🔥 LIQUIDATING {len(liquidation_plan)} POSITIONS:")
        
        executed_liquidations = []
        
        for position in liquidation_plan:
            crypto = position['crypto']
            amount = position['amount']
            eur_value = position['eur_value']
            pair = position['pair']
            
            print(f"\n   💸 Liquidating {crypto}:")
            print(f"      Amount: {amount:.6f} {crypto}")
            print(f"      Value: €{eur_value:.2f}")
            print(f"      Pair: {pair}")
            
            try:
                # Place market sell order
                order_result = self.place_order(pair, 'sell', str(amount))
                
                if not order_result.get('error'):
                    order_id = order_result.get('result', {}).get('txid', ['Unknown'])[0]
                    
                    executed_liquidations.append({
                        'crypto': crypto,
                        'amount': amount,
                        'eur_value': eur_value,
                        'order_id': order_id
                    })
                    
                    print(f"      ✅ LIQUIDATED!")
                    print(f"         Order ID: {order_id}")
                    print(f"         Freed up: €{eur_value:.2f}")
                    
                else:
                    print(f"      ❌ Liquidation failed: {order_result['error']}")
                    
            except Exception as e:
                print(f"      ❌ Liquidation error: {e}")
        
        return executed_liquidations
    
    def wait_for_liquidation_settlement(self, liquidations: List[Dict]):
        """Wait for liquidation orders to settle"""
        
        if not liquidations:
            return
        
        print(f"\n⏰ Waiting for liquidation settlement...")
        print(f"   Liquidated {len(liquidations)} positions")
        print(f"   Expected cash: €{sum(l['eur_value'] for l in liquidations):.2f}")
        
        # Wait 30 seconds for orders to settle
        time.sleep(30)
        
        # Check new balance
        balance_data = self.get_balance()
        if balance_data.get('result'):
            new_eur_balance = float(balance_data['result'].get('ZEUR', 0))
            print(f"   💰 New EUR Balance: €{new_eur_balance:.2f}")
            return new_eur_balance
        
        return 0
    
    def start_aggressive_scalping(self, available_cash: float):
        """Start aggressive scalping with available cash"""
        
        if available_cash < 20:
            print(f"\n❌ Insufficient cash for scalping: €{available_cash:.2f}")
            print(f"   Need at least €20 for meaningful leveraged trades")
            return
        
        print(f"\n🚀 STARTING AGGRESSIVE SCALPING")
        print(f"   Available Cash: €{available_cash:.2f}")
        print(f"   Strategy: 5:1 leveraged scalping on BTC/ETH")
        print(f"   Target: Double money through frequent trades")
        
        # Scalping configuration
        leverage = 5
        position_size_percent = 0.9  # Use 90% of cash per trade
        target_pairs = ['XBTEUR', 'ETHEUR']
        
        trades_executed = 0
        max_trades = 20  # Limit for demo
        
        while trades_executed < max_trades:
            try:
                print(f"\n🎯 SCALPING CYCLE #{trades_executed + 1}")
                
                # Check current balance
                current_balance = self.get_available_eur_balance()
                if current_balance < 15:
                    print(f"   ⚠️  Balance too low: €{current_balance:.2f}")
                    break
                
                # Simple scalping logic: trade BTC with leverage
                pair = 'XBTEUR'
                trade_amount = current_balance * position_size_percent
                
                # Get current price
                ticker = self.get_ticker(pair)
                if ticker.get('result'):
                    price = float(list(ticker['result'].values())[0]['c'][0])
                    volume = trade_amount / price
                    
                    print(f"   📊 BTC Scalping Trade:")
                    print(f"      Price: €{price:,.0f}")
                    print(f"      Trade Amount: €{trade_amount:.2f}")
                    print(f"      Volume: {volume:.6f} BTC")
                    print(f"      Leverage: {leverage}:1")
                    print(f"      Effective Position: €{trade_amount * leverage:.2f}")
                    
                    # For demo, alternate between buy and sell
                    side = 'buy' if trades_executed % 2 == 0 else 'sell'
                    
                    # Place leveraged order
                    order_result = self.place_leveraged_order(pair, side, str(volume), leverage)
                    
                    if not order_result.get('error'):
                        order_id = order_result.get('result', {}).get('txid', ['Unknown'])[0]
                        print(f"      ✅ SCALPING TRADE EXECUTED!")
                        print(f"         Direction: {side.upper()}")
                        print(f"         Order ID: {order_id}")
                        
                        trades_executed += 1
                        
                        # Wait 2 minutes between trades
                        print(f"      ⏰ Waiting 2 minutes...")
                        time.sleep(120)
                        
                    else:
                        print(f"      ❌ Trade failed: {order_result['error']}")
                        break
                
            except KeyboardInterrupt:
                print(f"\n🛑 Scalping stopped by user")
                break
            except Exception as e:
                print(f"\n❌ Scalping error: {e}")
                break
        
        print(f"\n🏁 SCALPING SESSION COMPLETED")
        print(f"   Trades Executed: {trades_executed}")
        print(f"   Final Balance: €{self.get_available_eur_balance():.2f}")
    
    def place_leveraged_order(self, pair: str, side: str, volume: str, leverage: int) -> dict:
        """Place leveraged order"""
        data = {
            'nonce': str(int(1000 * time.time())),
            'pair': pair,
            'type': side.lower(),
            'ordertype': 'market',
            'volume': volume,
            'leverage': str(leverage)
        }
        
        headers = {
            'API-Key': self.api_key,
            'API-Sign': self._kraken_signature('/0/private/AddOrder', data)
        }
        
        response = requests.post(f"{self.base_url}/0/private/AddOrder", headers=headers, data=data)
        return response.json()
    
    def get_available_eur_balance(self) -> float:
        """Get current EUR balance"""
        balance_data = self.get_balance()
        if balance_data.get('result'):
            return float(balance_data['result'].get('ZEUR', 0))
        return 0
    
    def execute_full_strategy(self):
        """Execute complete liquidate and scalp strategy"""
        
        print(f"\n🎯 EXECUTING COMPLETE LIQUIDATE & SCALP STRATEGY")
        
        # Step 1: Analyze current portfolio
        portfolio = self.analyze_current_portfolio()
        if 'error' in portfolio:
            print(f"❌ Portfolio analysis failed: {portfolio['error']}")
            return
        
        # Step 2: Liquidate positions
        liquidations = self.liquidate_positions(portfolio)
        
        # Step 3: Wait for settlement
        final_cash = self.wait_for_liquidation_settlement(liquidations)
        
        # Step 4: Start aggressive scalping
        if final_cash > 0:
            self.start_aggressive_scalping(final_cash)
        else:
            print(f"❌ No cash available for scalping")

def main():
    """Run liquidate and scalp strategy"""
    try:
        bot = KrakenLiquidateAndScalp()
        bot.execute_full_strategy()
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()