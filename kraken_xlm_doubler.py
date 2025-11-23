#!/usr/bin/env python3
"""
Kraken XLM Doubler Strategy
1. Sell XLM to increase EUR balance
2. Use larger EUR balance for aggressive doubling strategy
"""

from dotenv import load_dotenv
import os
import requests
import hashlib
import hmac
import base64
import time
from datetime import datetime

class KrakenXLMDoubler:
    """Strategy to liquidate XLM and double the resulting EUR balance"""
    
    def __init__(self):
        load_dotenv()
        
        self.api_key = os.getenv('KRAKEN_API_KEY')
        self.private_key = os.getenv('KRAKEN_PRIVATE_KEY')
        
        if not self.api_key or not self.private_key:
            raise ValueError("Missing Kraken API keys!")
        
        self.base_url = "https://api.kraken.com"
        
        print(f"🌟 KRAKEN XLM DOUBLER STRATEGY")
        print(f"   Step 1: Liquidate XLM holdings")
        print(f"   Step 2: Aggressive EUR doubling")
    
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
        """Analyze current portfolio and calculate total value"""
        
        balance_data = self.get_balance()
        if balance_data.get('error'):
            return {'error': balance_data['error']}
        
        balances = balance_data.get('result', {})
        
        portfolio = {
            'eur_cash': float(balances.get('ZEUR', 0)),
            'xlm_amount': float(balances.get('XXLM', 0)),
            'btc_amount': float(balances.get('XXBT', 0)),
            'xrp_amount': float(balances.get('XXRP', 0)),
            'total_eur_value': 0
        }
        
        # Get XLM price
        if portfolio['xlm_amount'] > 0:
            xlm_ticker = self.get_ticker('XLMEUR')
            if xlm_ticker.get('result'):
                xlm_price = float(list(xlm_ticker['result'].values())[0]['c'][0])
                portfolio['xlm_eur_value'] = portfolio['xlm_amount'] * xlm_price
                portfolio['xlm_price'] = xlm_price
            else:
                portfolio['xlm_eur_value'] = 0
                portfolio['xlm_price'] = 0
        else:
            portfolio['xlm_eur_value'] = 0
            portfolio['xlm_price'] = 0
        
        # Calculate total EUR value
        portfolio['total_eur_value'] = (
            portfolio['eur_cash'] + 
            portfolio['xlm_eur_value']
            # BTC and XRP amounts are too small to matter
        )
        
        return portfolio
    
    def liquidate_xlm(self) -> dict:
        """Sell all XLM for EUR"""
        
        portfolio = self.analyze_portfolio()
        if 'error' in portfolio:
            return portfolio
        
        xlm_amount = portfolio['xlm_amount']
        
        if xlm_amount < 1:
            return {'error': 'No significant XLM balance to sell'}
        
        print(f"\n💰 LIQUIDATING XLM HOLDINGS")
        print(f"   XLM Amount: {xlm_amount:.2f}")
        print(f"   XLM Price: €{portfolio['xlm_price']:.4f}")
        print(f"   EUR Value: €{portfolio['xlm_eur_value']:.2f}")
        
        # Place market sell order for all XLM
        try:
            order_result = self.place_order(
                pair='XLMEUR',
                type_='sell',
                ordertype='market',
                volume=str(xlm_amount)
            )
            
            if order_result.get('error'):
                print(f"❌ XLM sell order failed: {order_result['error']}")
                return {'success': False, 'error': order_result['error']}
            else:
                print(f"✅ XLM sell order placed successfully!")
                print(f"   Order ID: {order_result.get('result', {}).get('txid', ['Unknown'])[0]}")
                return {'success': True, 'order_result': order_result}
                
        except Exception as e:
            print(f"❌ Error placing XLM sell order: {e}")
            return {'success': False, 'error': str(e)}
    
    def execute_doubling_strategy(self, total_portfolio_value: float) -> dict:
        """Execute aggressive doubling strategy with EUR balance"""
        
        print(f"\n🚀 EXECUTING DOUBLING STRATEGY")
        print(f"   Total Portfolio: €{total_portfolio_value:.2f}")
        print(f"   Target: €{total_portfolio_value * 2:.2f} (100% gain)")
        print(f"   Daily Target: €{total_portfolio_value * 0.15:.2f} (15% daily)")
        
        # Get current EUR cash for trading
        portfolio = self.analyze_portfolio()
        eur_cash = portfolio.get('eur_cash', 0)
        
        print(f"   Available EUR Cash: €{eur_cash:.2f}")
        
        if eur_cash < 10:
            print(f"⚠️  Balance still low for aggressive trading")
            print(f"   Consider depositing more for better opportunities")
            print(f"⚠️  Insufficient EUR cash for new trades")
            print(f"   Need to sell some positions or wait for more EUR")
            return {'success': False, 'reason': f'Insufficient EUR cash: €{eur_cash:.2f}'}
        
        # Strategy: Use available EUR cash for new positions
        # Only trade if we have meaningful EUR cash available
        if eur_cash >= 20:
            trading_opportunities = [
                {
                    'pair': 'ETHEUR', 
                    'strategy': 'swing_trading',
                    'allocation_eur': min(eur_cash * 0.4, 25),  # 40% of cash or €25 max
                    'target_return': 0.04  # 4% per trade
                },
                {
                    'pair': 'ADAEUR',
                    'strategy': 'volatility_trading',
                    'allocation_eur': min(eur_cash * 0.3, 20),  # 30% of cash or €20 max
                    'target_return': 0.06  # 6% per trade
                }
            ]
        else:
            # If low EUR cash, focus on selling some BTC for more trading capital
            trading_opportunities = [
                {
                    'pair': 'BTCEUR',
                    'strategy': 'profit_taking',
                    'action': 'sell',
                    'allocation_eur': 15,  # Sell €15 worth of BTC
                    'target_return': 0.02
                }
            ]
        
        print(f"\n📊 TRADING PLAN:")
        for i, opp in enumerate(trading_opportunities, 1):
            allocation_eur = eur_balance * opp['allocation']
            target_profit = allocation_eur * opp['target_return']
            
            print(f"   {i}. {opp['pair']}:")
            print(f"      Strategy: {opp['strategy']}")
            print(f"      Allocation: €{allocation_eur:.2f}")
            print(f"      Target Profit: €{target_profit:.2f}")
        
        # Execute actual trades
        executed_trades = []
        
        for opp in trading_opportunities:
            allocation_eur = eur_balance * opp['allocation']
            
            if allocation_eur >= 10:  # Only trade if allocation is >= €10
                try:
                    # Calculate volume based on current price (simplified)
                    if 'BTC' in opp['pair']:
                        volume = allocation_eur / 42000  # Approximate BTC price
                    elif 'ETH' in opp['pair']:
                        volume = allocation_eur / 2500   # Approximate ETH price
                    elif 'ADA' in opp['pair']:
                        volume = allocation_eur / 0.35   # Approximate ADA price
                    else:
                        volume = allocation_eur / 100    # Default
                    
                    # Place market buy order
                    order_result = self.place_order(
                        pair=opp['pair'],
                        type_='buy',
                        ordertype='market',
                        volume=str(volume)
                    )
                    
                    if not order_result.get('error'):
                        executed_trades.append({
                            'pair': opp['pair'],
                            'allocation': allocation_eur,
                            'volume': volume,
                            'strategy': opp['strategy'],
                            'order_id': order_result.get('result', {}).get('txid', ['Unknown'])[0]
                        })
                        print(f"✅ Executed: {opp['pair']} - €{allocation_eur:.2f}")
                    else:
                        print(f"❌ Failed: {opp['pair']} - {order_result['error']}")
                        
                except Exception as e:
                    print(f"❌ Error trading {opp['pair']}: {e}")
        
        return {
            'success': True,
            'strategy': 'aggressive_multi_pair',
            'opportunities': trading_opportunities,
            'executed_trades': executed_trades,
            'total_allocation': sum(opp['allocation'] for opp in trading_opportunities)
        }
    
    def run_xlm_doubling_challenge(self):
        """Run the complete XLM doubling challenge"""
        
        print(f"\n🌟 XLM DOUBLING CHALLENGE")
        print(f"=" * 60)
        
        # Step 1: Analyze current portfolio
        print(f"📊 STEP 1: Portfolio Analysis")
        portfolio = self.analyze_portfolio()
        
        if 'error' in portfolio:
            print(f"❌ Portfolio analysis failed: {portfolio['error']}")
            return
        
        print(f"   EUR Cash: €{portfolio['eur_cash']:.2f}")
        print(f"   XLM Holdings: {portfolio['xlm_amount']:.2f} XLM")
        print(f"   XLM EUR Value: €{portfolio['xlm_eur_value']:.2f}")
        print(f"   Total Portfolio Value: €{portfolio['total_eur_value']:.2f}")
        
        # Step 2: Liquidate XLM if significant amount
        if portfolio['xlm_amount'] > 10:  # Only if we have meaningful XLM
            print(f"\n💱 STEP 2: XLM Liquidation")
            
            # Ask for confirmation before selling
            print(f"⚠️  READY TO SELL {portfolio['xlm_amount']:.2f} XLM for ~€{portfolio['xlm_eur_value']:.2f}")
            print(f"   This will increase your EUR trading balance significantly")
            
            # For safety, let's simulate the sale first
            print(f"🧪 SIMULATING XLM SALE...")
            projected_eur = portfolio['eur_cash'] + portfolio['xlm_eur_value']
            print(f"   Projected EUR Balance: €{projected_eur:.2f}")
            
            # Uncomment below to actually execute the sale
            # liquidation_result = self.liquidate_xlm()
            # if liquidation_result.get('success'):
            #     print(f"✅ XLM liquidation successful!")
            #     time.sleep(5)  # Wait for order to fill
            #     updated_portfolio = self.analyze_portfolio()
            #     projected_eur = updated_portfolio['eur_cash']
            # else:
            #     print(f"❌ XLM liquidation failed")
            #     return
            
        else:
            projected_eur = portfolio['eur_cash']
        
        # Step 3: Execute doubling strategy
        print(f"\n🚀 STEP 3: Doubling Strategy")
        strategy_result = self.execute_doubling_strategy(projected_eur)
        
        if strategy_result.get('success'):
            print(f"✅ Doubling strategy prepared!")
            print(f"   Strategy: {strategy_result['strategy']}")
            print(f"   Opportunities: {len(strategy_result['opportunities'])}")
        else:
            print(f"❌ Strategy preparation failed: {strategy_result.get('reason')}")
        
        print(f"\n🎯 CHALLENGE SUMMARY:")
        print(f"   Starting Value: €{portfolio['total_eur_value']:.2f}")
        print(f"   Projected EUR: €{projected_eur:.2f}")
        print(f"   Doubling Target: €{projected_eur * 2:.2f}")
        print(f"   Required Gain: €{projected_eur:.2f}")
        
        if projected_eur >= 30:
            print(f"✅ Sufficient balance for aggressive doubling strategy!")
        else:
            print(f"⚠️  Consider depositing more for better opportunities")

def main():
    """Run XLM doubler"""
    try:
        doubler = KrakenXLMDoubler()
        doubler.run_xlm_doubling_challenge()
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()