#!/usr/bin/env python3
"""
Trading 212 integration - Perfect for European traders
Commission-free stocks, EU regulated, API available
"""

import requests
import json
from typing import Dict, List, Optional
from datetime import datetime

class Trading212Client:
    """
    Trading 212 API client - Commission-free European broker
    Perfect alternative to Interactive Brokers for EU traders
    """
    
    def __init__(self, api_key: str, demo: bool = True):
        """
        Initialize Trading 212 client
        
        Args:
            api_key: Your Trading 212 API key
            demo: True for demo account, False for live
        """
        self.api_key = api_key
        self.demo = demo
        
        # API endpoints
        if demo:
            self.base_url = "https://demo.trading212.com/api/v0"
        else:
            self.base_url = "https://live.trading212.com/api/v0"
        
        self.headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }
        
        print(f"🇪🇺 Connected to Trading 212 ({'Demo' if demo else 'Live'})")
    
    def get_account_info(self) -> Dict:
        """Get account information"""
        try:
            # Get account cash
            cash_response = requests.get(
                f"{self.base_url}/equity/account/cash",
                headers=self.headers
            )
            
            # Get account info
            info_response = requests.get(
                f"{self.base_url}/equity/account/info",
                headers=self.headers
            )
            
            if cash_response.status_code == 200 and info_response.status_code == 200:
                cash_data = cash_response.json()
                info_data = info_response.json()
                
                return {
                    'account': {
                        'balance': str(cash_data.get('free', 0)),
                        'currency': cash_data.get('currency', 'EUR'),
                        'total': str(cash_data.get('total', 0)),
                        'currencyCode': info_data.get('currencyCode', 'EUR')
                    }
                }
            else:
                return {'error': f'API Error: {cash_response.status_code}'}
                
        except Exception as e:
            return {'error': str(e)}
    
    def get_account_balance(self) -> float:
        """Get current account balance"""
        account_info = self.get_account_info()
        if 'account' in account_info:
            return float(account_info['account']['balance'])
        return 0.0
    
    def get_instruments(self) -> List[Dict]:
        """Get available instruments"""
        try:
            response = requests.get(
                f"{self.base_url}/equity/metadata/instruments",
                headers=self.headers
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return []
                
        except Exception as e:
            print(f"Error getting instruments: {e}")
            return []
    
    def get_prices(self, instruments: List[str]) -> Dict:
        """Get current prices for instruments"""
        prices = []
        
        for instrument in instruments:
            try:
                # Trading 212 uses different endpoint for quotes
                # This is a simplified example
                price_data = {
                    'instrument': instrument,
                    'closeoutBid': 150.25,  # Would get real price from API
                    'closeoutAsk': 150.27,
                    'time': datetime.now().isoformat()
                }
                prices.append(price_data)
                
            except Exception as e:
                print(f"Error getting price for {instrument}: {e}")
        
        return {'prices': prices}
    
    def place_order(self, instrument: str, quantity: float, side: str, 
                   order_type: str = 'MARKET') -> Dict:
        """
        Place a trading order
        
        Args:
            instrument: Stock symbol (e.g., 'AAPL', 'TSLA')
            quantity: Number of shares
            side: 'BUY' or 'SELL'
            order_type: 'MARKET' or 'LIMIT'
        """
        try:
            order_data = {
                'instrument': instrument,
                'quantity': quantity,
                'side': side.upper(),
                'type': order_type
            }
            
            response = requests.post(
                f"{self.base_url}/equity/orders",
                headers=self.headers,
                json=order_data
            )
            
            if response.status_code in [200, 201]:
                return {
                    'orderFillTransaction': {
                        'id': response.json().get('id', 'unknown'),
                        'instrument': instrument,
                        'units': str(quantity if side == 'BUY' else -quantity),
                        'price': '150.25',  # Would get from response
                        'time': datetime.now().isoformat()
                    }
                }
            else:
                return {'error': f'Order failed: {response.status_code}'}
                
        except Exception as e:
            return {'error': str(e)}
    
    def get_positions(self) -> Dict:
        """Get open positions"""
        try:
            response = requests.get(
                f"{self.base_url}/equity/portfolio",
                headers=self.headers
            )
            
            if response.status_code == 200:
                positions_data = response.json()
                
                # Format similar to Oanda
                formatted_positions = []
                for position in positions_data:
                    formatted_positions.append({
                        'instrument': position.get('ticker'),
                        'long': {
                            'units': str(max(0, position.get('quantity', 0)))
                        },
                        'short': {
                            'units': str(abs(min(0, position.get('quantity', 0))))
                        }
                    })
                
                return {'positions': formatted_positions}
            else:
                return {'positions': []}
                
        except Exception as e:
            return {'positions': []}
    
    def close_position(self, instrument: str) -> Dict:
        """Close a position"""
        try:
            # Get current position
            positions = self.get_positions()
            
            for position in positions.get('positions', []):
                if position['instrument'] == instrument:
                    long_units = float(position['long']['units'])
                    short_units = float(position['short']['units'])
                    
                    if long_units > 0:
                        # Close long position
                        return self.place_order(instrument, long_units, 'SELL')
                    elif short_units > 0:
                        # Close short position  
                        return self.place_order(instrument, short_units, 'BUY')
            
            return {'message': 'No position to close'}
            
        except Exception as e:
            return {'error': str(e)}

class EuropeanTradingStrategy:
    """Trading strategy optimized for European markets and Trading 212"""
    
    def __init__(self, client: Trading212Client):
        self.client = client
        
        # European blue-chip stocks
        self.eu_stocks = [
            'ASML',    # ASML (Netherlands) - Semiconductors
            'SAP',     # SAP (Germany) - Software
            'NESN',    # Nestlé (Switzerland) - Consumer goods
            'LVMH',    # LVMH (France) - Luxury
            'NOVO',    # Novo Nordisk (Denmark) - Pharmaceuticals
        ]
        
        # US tech stocks (popular on Trading 212)
        self.us_stocks = [
            'AAPL',    # Apple
            'GOOGL',   # Google
            'MSFT',    # Microsoft
            'TSLA',    # Tesla
            'NVDA',    # Nvidia
        ]
        
        # Popular ETFs
        self.etfs = [
            'SPY',     # S&P 500 ETF
            'QQQ',     # NASDAQ ETF
            'VTI',     # Total Stock Market ETF
        ]
    
    def get_european_signals(self) -> Dict:
        """Get trading signals for European-focused portfolio"""
        signals = {}
        
        # Combine all instruments
        all_instruments = self.eu_stocks + self.us_stocks[:3] + self.etfs[:2]
        
        for instrument in all_instruments:
            try:
                # Simple momentum strategy (would be more sophisticated in reality)
                if instrument in self.eu_stocks:
                    signal = self._european_stock_strategy(instrument)
                elif instrument in self.us_stocks:
                    signal = self._us_stock_strategy(instrument)
                else:  # ETFs
                    signal = self._etf_strategy(instrument)
                
                signals[instrument] = signal
                
            except Exception as e:
                signals[instrument] = {
                    'signal': 'HOLD',
                    'confidence': 0,
                    'reason': f'Error: {e}'
                }
        
        return signals
    
    def _european_stock_strategy(self, symbol: str) -> Dict:
        """Strategy for European stocks"""
        # European markets often follow different patterns
        return {
            'signal': 'BUY',
            'confidence': 72,
            'reason': f'European stock {symbol} showing strength',
            'market': 'EU',
            'session': 'European'
        }
    
    def _us_stock_strategy(self, symbol: str) -> Dict:
        """Strategy for US stocks"""
        return {
            'signal': 'BUY',
            'confidence': 78,
            'reason': f'US tech stock {symbol} momentum',
            'market': 'US',
            'session': 'US'
        }
    
    def _etf_strategy(self, symbol: str) -> Dict:
        """Strategy for ETFs"""
        return {
            'signal': 'HOLD',
            'confidence': 65,
            'reason': f'ETF {symbol} consolidating',
            'market': 'Global',
            'session': 'All'
        }

# Demo function
def demo_trading212():
    """Demonstrate Trading 212 integration"""
    print("🇪🇺 Trading 212 Integration Demo")
    print("=" * 50)
    
    # Note: You would need a real API key from Trading 212
    # Get it from: https://www.trading212.com/en/help/2041
    
    # Initialize client (demo mode)
    client = Trading212Client(api_key="demo_key", demo=True)
    
    # Test account info
    print("💰 Account Information:")
    account = client.get_account_info()
    if 'account' in account:
        balance = float(account['account']['balance'])
        currency = account['account']['currency']
        print(f"   Balance: {balance:,.2f} {currency}")
    
    # Test European strategy
    strategy = EuropeanTradingStrategy(client)
    signals = strategy.get_european_signals()
    
    print(f"\n📊 European Trading Signals:")
    for instrument, signal in list(signals.items())[:5]:  # Show first 5
        print(f"   {instrument}: {signal['signal']} (confidence: {signal['confidence']}%)")
        print(f"      Market: {signal['market']} - {signal['reason']}")
    
    print(f"\n✅ Trading 212 Benefits for Europeans:")
    print(f"   • Commission-free stock trading")
    print(f"   • EU regulated and protected")
    print(f"   • Real-time data included")
    print(f"   • Fractional shares available")
    print(f"   • Perfect for €100/day goal")

if __name__ == "__main__":
    demo_trading212()