#!/usr/bin/env python3
"""
Kraken Active Trader - Actually executes aggressive trades
Fixed version that properly calculates portfolio and executes real trades
"""

from dotenv import load_dotenv
import os
import requests
import hashlib
import hmac
import base64
import time
from datetime import datetime

class KrakenActiveTrader:
    """Active Kraken trader that actually executes trades"""
    
    def __init__(self):
        load_dotenv()
        
        self.api_key = os.getenv('KRAKEN_API_KEY')
        self.private_key = os.getenv('KRAKEN_PRIVATE_KEY')
        
        if not self.api_key or not self.private_key:
            raise ValueError("Missing Kraken API keys!")
        
        self.base_url = "https://api.kraken.com"
        
        # Kraken trading fees (approximate)
        self.trading_fee = 0.0026  # 0.26% (conservative estimate)
        self.min_profit_threshold = 0.03  # Need 3% move to break even after fees
        
        print(f"🚀 KRAKEN ACTIVE TRADER")
        print(f"   Real trading with portfolio-based strategy")
        print(f"   Trading fee: {self.trading_fee*100:.2f}%")
        print(f"   Min profit threshold: {self.min_profit_threshold*100:.1f}%")
    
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
    
    def place_order(self, pair: str, type_: str, ordertype: str, volume: str, price: str = None) -> dict:
        """Place an order"""
        data = {
            'nonce': str(int(1000 * time.time())),
            'pair': pair,
            'type': type_,
            'ordertype': ordertype,
            'volume': volume
        }
        
        if price:
            data['price'] = price
        
        headers = {
            'API-Key': self.api_key,
            'API-Sign': self._kraken_signature('/0/private/AddOrder', data)
        }
        
        response = requests.post(f"{self.base_url}/0/private/AddOrder", headers=headers, data=data)
        return response.json()
    
    def analyze_portfolio(self) -> dict:
        """Analyze complete portfolio with EUR values - handles ANY crypto asset"""
        
        balance_data = self.get_balance()
        if balance_data.get('error'):
            return {'error': balance_data['error']}
        
        balances = balance_data.get('result', {})
        
        # Asset mapping for common Kraken codes (including .F futures formats)
        asset_mapping = {
            'ZEUR': 'EUR',
            'XXBT': 'BTC', 
            'XETH': 'ETH',
            'ETH.F': 'ETH',
            'ADA': 'ADA',
            'ADA.F': 'ADA',  # Add ADA futures format
            'DOT': 'DOT',
            'DOT.F': 'DOT',
            'LINK': 'LINK',
            'LINK.F': 'LINK',
            'ATOM': 'ATOM',
            'ATOM.F': 'ATOM',
            'ALGO': 'ALGO',
            'ALGO.F': 'ALGO',
            'MATIC': 'MATIC',
            'MATIC.F': 'MATIC',
            'SOL': 'SOL',
            'SOL.F': 'SOL',
            'AVAX': 'AVAX',
            'AVAX.F': 'AVAX',
            'XLTC': 'LTC',
            'LTC.F': 'LTC',
            'XXRP': 'XRP',
            'XRP.F': 'XRP'
        }
        
        # EUR pair mapping for price lookups
        eur_pairs = {
            'BTC': 'XBTEUR',
            'ETH': 'ETHEUR', 
            'LTC': 'LTCEUR',
            'XRP': 'XRPEUR',
            'ADA': 'ADAEUR',
            'DOT': 'DOTEUR',
            'LINK': 'LINKEUR',
            'ATOM': 'ATOMEUR',
            'ALGO': 'ALGOEUR',
            'MATIC': 'MATICEUR',
            'SOL': 'SOLEUR',
            'AVAX': 'AVAXEUR'
        }
        
        portfolio = {
            'eur_cash': 0,
            'total_eur_value': 0,
            'positions': {},
            'raw_balances': balances
        }
        
        print(f"\n💼 Analyzing Portfolio:")
        
        # Process all balances
        for kraken_asset, amount_str in balances.items():
            amount = float(amount_str)
            
            if amount <= 0:
                continue
                
            # Map to standard asset name
            standard_asset = asset_mapping.get(kraken_asset, kraken_asset)
            
            if standard_asset == 'EUR':
                portfolio['eur_cash'] = amount
                portfolio['total_eur_value'] += amount
                print(f"   💰 EUR Cash: €{amount:.2f}")
                continue
            
            # Skip dust amounts and test assets
            if amount < 0.000001 or kraken_asset in ['SGB']:
                continue
            
            # Try to get EUR price
            eur_value = 0
            price = 0
            
            if standard_asset in eur_pairs:
                try:
                    ticker = self.get_ticker(eur_pairs[standard_asset])
                    if ticker.get('result'):
                        price = float(list(ticker['result'].values())[0]['c'][0])
                        eur_value = amount * price
                        print(f"   🪙 {standard_asset}: {amount:.6f} @ €{price:,.2f} = €{eur_value:.2f}")
                except Exception as e:
                    print(f"   ❓ {standard_asset}: {amount:.6f} (price lookup failed)")
            else:
                print(f"   ❓ {kraken_asset}: {amount:.6f} (unknown asset)")
            
            # Add to positions
            if standard_asset in portfolio['positions']:
                # Combine if we already have this asset (e.g., XETH + ETH.F)
                portfolio['positions'][standard_asset]['amount'] += amount
                portfolio['positions'][standard_asset]['eur_value'] += eur_value
            else:
                portfolio['positions'][standard_asset] = {
                    'amount': amount,
                    'price': price,
                    'eur_value': eur_value,
                    'kraken_code': kraken_asset
                }
            
            portfolio['total_eur_value'] += eur_value
        
        print(f"   💎 Total Portfolio: €{portfolio['total_eur_value']:.2f}")
        
        # Calculate estimated fees paid (rough estimate)
        total_crypto_value = sum(pos['eur_value'] for pos in portfolio['positions'].values())
        estimated_fees_paid = total_crypto_value * self.trading_fee
        
        print(f"   💸 Estimated fees paid: €{estimated_fees_paid:.2f}")
        print(f"   📊 Net portfolio (after fees): €{portfolio['total_eur_value'] - estimated_fees_paid:.2f}")
        
        # Add convenience fields for backward compatibility
        portfolio['btc_amount'] = portfolio['positions'].get('BTC', {}).get('amount', 0)
        portfolio['eth_amount'] = portfolio['positions'].get('ETH', {}).get('amount', 0)
        portfolio['ada_amount'] = portfolio['positions'].get('ADA', {}).get('amount', 0)
        portfolio['estimated_fees'] = estimated_fees_paid
        
        return portfolio
    
    def execute_aggressive_trades(self) -> dict:
        """Execute aggressive trading strategy"""
        
        print(f"\n🎯 EXECUTING AGGRESSIVE TRADES")
        
        # Get current portfolio
        portfolio = self.analyze_portfolio()
        if 'error' in portfolio:
            return portfolio
        
        total_value = portfolio['total_eur_value']
        eur_cash = portfolio['eur_cash']
        
        print(f"\n🎯 Trading Strategy Analysis:")
        print(f"   Total Portfolio: €{total_value:.2f}")
        print(f"   Available EUR: €{eur_cash:.2f}")
        
        # Show current positions
        for crypto, pos in portfolio['positions'].items():
            if pos['eur_value'] > 0.1:  # Only show meaningful positions
                print(f"   {crypto}: {pos['amount']:.6f} = €{pos['eur_value']:.2f}")
        
        executed_trades = []
        
        # Strategy 1: If we have meaningful EUR cash, make ONE smart trade
        if eur_cash >= 5:
            print(f"\n🚀 Strategy: Smart single trade with available EUR")
            
            # Determine which crypto to buy based on current portfolio balance
            eth_value = portfolio['positions'].get('ETH', {}).get('eur_value', 0)
            btc_value = portfolio['positions'].get('BTC', {}).get('eur_value', 0)
            
            # Calculate trade amount accounting for fees
            # Need to leave buffer for trading fees (0.26% each way = 0.52% total)
            fee_buffer = eur_cash * (self.trading_fee * 2)  # Round-trip fee
            trade_amount = (eur_cash - fee_buffer) * 0.9  # 90% of net amount
            
            print(f"   Fee estimate: €{fee_buffer:.2f} ({self.trading_fee*200:.1f}% round-trip)")
            print(f"   Net tradeable: €{trade_amount:.2f}")
            
            # Choose which crypto to buy based on portfolio balance
            if eth_value < btc_value * 0.7:  # If ETH is less than 70% of BTC value
                target_crypto = 'ETH'
                target_pair = 'ETHEUR'
            elif eur_cash >= 8:  # If we have good cash, try ADA for diversification
                target_crypto = 'ADA'
                target_pair = 'ADAEUR'
            else:  # Default to ETH
                target_crypto = 'ETH'
                target_pair = 'ETHEUR'
            
            print(f"   Target: {target_crypto}")
            print(f"   Trade Amount: €{trade_amount:.2f} (85% of €{eur_cash:.2f})")
            
            try:
                # Get current price
                if target_crypto == 'ETH':
                    ticker = self.get_ticker('ETHEUR')
                elif target_crypto == 'ADA':
                    ticker = self.get_ticker('ADAEUR')
                
                if ticker.get('result'):
                    price = float(list(ticker['result'].values())[0]['c'][0])
                    volume = trade_amount / price
                    
                    print(f"   Buying {target_crypto}: €{trade_amount:.2f} = {volume:.6f} {target_crypto}")
                    
                    order_result = self.place_order(target_pair, 'buy', 'market', str(volume))
                    
                    if not order_result.get('error'):
                        executed_trades.append({
                            'pair': target_pair,
                            'action': 'buy',
                            'allocation_eur': trade_amount,
                            'volume': volume,
                            'order_id': order_result.get('result', {}).get('txid', ['Unknown'])[0]
                        })
                        print(f"   ✅ {target_crypto} order placed: {order_result.get('result', {}).get('txid', ['Unknown'])[0]}")
                    else:
                        print(f"   ❌ {target_crypto} order failed: {order_result['error']}")
                        
                        # If the order failed, try with a smaller amount
                        if 'Insufficient funds' in str(order_result['error']):
                            smaller_amount = eur_cash * 0.7  # Try with 70%
                            smaller_volume = smaller_amount / price
                            
                            print(f"   🔄 Retrying with smaller amount: €{smaller_amount:.2f}")
                            
                            retry_result = self.place_order(target_pair, 'buy', 'market', str(smaller_volume))
                            
                            if not retry_result.get('error'):
                                executed_trades.append({
                                    'pair': target_pair,
                                    'action': 'buy',
                                    'allocation_eur': smaller_amount,
                                    'volume': smaller_volume,
                                    'order_id': retry_result.get('result', {}).get('txid', ['Unknown'])[0]
                                })
                                print(f"   ✅ {target_crypto} retry successful: {retry_result.get('result', {}).get('txid', ['Unknown'])[0]}")
                            else:
                                print(f"   ❌ {target_crypto} retry also failed: {retry_result['error']}")
                        
            except Exception as e:
                print(f"   ❌ {target_crypto} trade error: {e}")
        
        # Strategy 2: If low EUR cash, sell some profitable positions
        elif eur_cash < 8:
            print(f"\n💱 Strategy: Rebalance portfolio - sell profitable positions")
            
            # Find the largest position to partially sell
            largest_position = None
            largest_value = 0
            
            for crypto, pos in portfolio['positions'].items():
                if pos['eur_value'] > largest_value and pos['eur_value'] > 20:
                    largest_position = crypto
                    largest_value = pos['eur_value']
            
            if largest_position:
                pos = portfolio['positions'][largest_position]
                
                # Sell 20% of the largest position
                sell_percentage = 0.2
                sell_amount = pos['amount'] * sell_percentage
                sell_eur_value = sell_amount * pos['price']
                
                # Determine the correct Kraken pair
                kraken_pair = None
                if largest_position == 'BTC':
                    kraken_pair = 'XBTEUR'
                elif largest_position == 'ETH':
                    kraken_pair = 'ETHEUR'
                elif largest_position == 'ADA':
                    kraken_pair = 'ADAEUR'
                elif largest_position == 'DOT':
                    kraken_pair = 'DOTEUR'
                # Add more pairs as needed
                
                if kraken_pair and sell_eur_value >= 5:
                    try:
                        print(f"   Selling {largest_position}: {sell_amount:.6f} = €{sell_eur_value:.2f}")
                        
                        order_result = self.place_order(kraken_pair, 'sell', 'market', str(sell_amount))
                        
                        if not order_result.get('error'):
                            executed_trades.append({
                                'pair': kraken_pair,
                                'action': 'sell',
                                'allocation_eur': sell_eur_value,
                                'volume': sell_amount,
                                'order_id': order_result.get('result', {}).get('txid', ['Unknown'])[0]
                            })
                            print(f"   ✅ {largest_position} sell order placed: {order_result.get('result', {}).get('txid', ['Unknown'])[0]}")
                        else:
                            print(f"   ❌ {largest_position} sell failed: {order_result['error']}")
                            
                    except Exception as e:
                        print(f"   ❌ {largest_position} sell error: {e}")
                else:
                    print(f"   ⚠️  Cannot sell {largest_position}: unsupported pair or amount too small")
        
        else:
            print(f"\n⏳ Strategy: Hold positions, insufficient cash for new trades")
        
        return {
            'success': True,
            'executed_trades': executed_trades,
            'portfolio': portfolio,
            'strategy': 'aggressive_multi_crypto'
        }

def main():
    """Test the active trader"""
    try:
        trader = KrakenActiveTrader()
        result = trader.execute_aggressive_trades()
        
        if result.get('success'):
            trades = result.get('executed_trades', [])
            print(f"\n🎯 TRADING SUMMARY:")
            print(f"   Trades Executed: {len(trades)}")
            
            for trade in trades:
                print(f"   ✅ {trade['action'].upper()} {trade['pair']}: €{trade['allocation_eur']:.2f}")
                print(f"      Order ID: {trade['order_id']}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()