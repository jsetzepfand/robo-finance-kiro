#!/usr/bin/env python3
"""
Interactive Brokers integration example for your trading bot
This shows how to adapt your current Oanda bot to work with IBKR
"""

from typing import Dict, List, Optional
import logging
from datetime import datetime

# Note: You would need to install: pip install ib_insync
# from ib_insync import IB, Stock, Forex, Future, Option, MarketOrder, LimitOrder

class IBKRClient:
    """Interactive Brokers client - professional upgrade from Oanda"""
    
    def __init__(self, host='127.0.0.1', port=7497, client_id=1):
        """
        Initialize IBKR connection
        
        Args:
            host: TWS/Gateway host (usually localhost)
            port: 7497 for TWS, 7496 for Gateway
            client_id: Unique client identifier
        """
        # self.ib = IB()
        self.host = host
        self.port = port
        self.client_id = client_id
        self.connected = False
        
        # For demo purposes, we'll simulate the connection
        print(f"🔌 Connecting to IBKR TWS at {host}:{port}")
        self.connected = True
        print("✅ Connected to Interactive Brokers")
    
    def get_account_info(self) -> Dict:
        """Get account information - similar to Oanda"""
        # In real implementation:
        # account_summary = self.ib.accountSummary()
        # return self._format_account_info(account_summary)
        
        # Demo response
        return {
            'account': {
                'accountId': 'DU123456',
                'balance': '50000.00',
                'currency': 'USD',
                'netLiquidation': '50000.00',
                'availableFunds': '45000.00',
                'buyingPower': '180000.00'  # 4:1 margin
            }
        }
    
    def get_account_balance(self) -> float:
        """Get current account balance"""
        account_info = self.get_account_info()
        return float(account_info['account']['balance'])
    
    def get_prices(self, instruments: List[str]) -> Dict:
        """
        Get current prices for instruments
        IBKR supports: stocks, forex, futures, options, bonds
        """
        prices = []
        
        for instrument in instruments:
            # Determine instrument type and create contract
            if self._is_stock(instrument):
                # Stock: AAPL, GOOGL, etc.
                price_data = {
                    'instrument': instrument,
                    'type': 'stock',
                    'bid': 150.25,
                    'ask': 150.27,
                    'closeoutBid': 150.25,
                    'closeoutAsk': 150.27
                }
            elif self._is_forex(instrument):
                # Forex: EUR.USD, GBP.USD (IBKR uses dots)
                price_data = {
                    'instrument': instrument,
                    'type': 'forex',
                    'bid': 1.0850,
                    'ask': 1.0852,
                    'closeoutBid': 1.0850,
                    'closeoutAsk': 1.0852
                }
            elif self._is_future(instrument):
                # Futures: ES (S&P 500), CL (Oil), etc.
                price_data = {
                    'instrument': instrument,
                    'type': 'future',
                    'bid': 4200.25,
                    'ask': 4200.50,
                    'closeoutBid': 4200.25,
                    'closeoutAsk': 4200.50
                }
            
            prices.append(price_data)
        
        return {'prices': prices}
    
    def get_candles(self, instrument: str, count: int = 100, granularity: str = '5 mins') -> Dict:
        """
        Get historical candle data
        IBKR has extensive historical data
        """
        # In real implementation:
        # contract = self._create_contract(instrument)
        # bars = self.ib.reqHistoricalData(
        #     contract, endDateTime='', durationStr=f'{count} D',
        #     barSizeSetting=granularity, whatToShow='MIDPOINT'
        # )
        
        # Demo response
        candles = []
        for i in range(count):
            candle = {
                'time': f"2024-10-29T{10+i//12:02d}:{(i*5)%60:02d}:00.000000Z",
                'mid': {
                    'o': '150.00',
                    'h': '150.50',
                    'l': '149.80',
                    'c': '150.25'
                },
                'complete': True
            }
            candles.append(candle)
        
        return {'candles': candles}
    
    def place_order(self, instrument: str, units: int, order_type: str = 'MKT',
                   stop_loss: Optional[float] = None, take_profit: Optional[float] = None) -> Dict:
        """
        Place a trading order
        IBKR supports: MKT, LMT, STP, complex orders
        """
        # Determine order side
        side = 'BUY' if units > 0 else 'SELL'
        quantity = abs(units)
        
        # In real implementation:
        # contract = self._create_contract(instrument)
        # order = MarketOrder(side, quantity)
        # 
        # if stop_loss:
        #     order.stopPrice = stop_loss
        # if take_profit:
        #     order.takeProfitPrice = take_profit
        #
        # trade = self.ib.placeOrder(contract, order)
        
        # Demo response
        return {
            'orderFillTransaction': {
                'id': '12345',
                'instrument': instrument,
                'units': str(units),
                'price': '150.25',
                'time': datetime.now().isoformat(),
                'type': 'ORDER_FILL'
            }
        }
    
    def get_open_positions(self) -> Dict:
        """Get all open positions"""
        # In real implementation:
        # positions = self.ib.positions()
        # return self._format_positions(positions)
        
        # Demo response
        return {
            'positions': [
                {
                    'instrument': 'AAPL',
                    'long': {'units': '100'},
                    'short': {'units': '0'}
                }
            ]
        }
    
    def close_position(self, instrument: str, units: str = 'ALL') -> Dict:
        """Close a position"""
        # In real implementation would close the position
        return {'closeTransaction': {'id': '67890'}}
    
    # Helper methods
    def _is_stock(self, instrument: str) -> bool:
        """Check if instrument is a stock"""
        # Simple heuristic - stocks are usually 1-5 uppercase letters
        return instrument.isupper() and len(instrument) <= 5 and '.' not in instrument
    
    def _is_forex(self, instrument: str) -> bool:
        """Check if instrument is forex"""
        # IBKR forex format: EUR.USD, GBP.USD
        return '.' in instrument and len(instrument.split('.')) == 2
    
    def _is_future(self, instrument: str) -> bool:
        """Check if instrument is a future"""
        # Common futures: ES, CL, GC, etc.
        futures_symbols = ['ES', 'CL', 'GC', 'SI', 'NQ', 'YM']
        return instrument in futures_symbols

class IBKRTradingStrategy:
    """Enhanced trading strategy for IBKR multi-asset trading"""
    
    def __init__(self, client: IBKRClient):
        self.client = client
    
    def get_multi_asset_signals(self, instruments: List[str]) -> Dict:
        """Get trading signals across multiple asset classes"""
        signals = {}
        
        for instrument in instruments:
            try:
                # Get price data
                prices_data = self.client.get_prices([instrument])
                if not prices_data['prices']:
                    continue
                
                price_info = prices_data['prices'][0]
                instrument_type = price_info['type']
                
                # Apply different strategies based on asset type
                if instrument_type == 'stock':
                    signal = self._stock_strategy(instrument)
                elif instrument_type == 'forex':
                    signal = self._forex_strategy(instrument)
                elif instrument_type == 'future':
                    signal = self._futures_strategy(instrument)
                else:
                    signal = {'signal': 'HOLD', 'confidence': 0}
                
                signals[instrument] = signal
                
            except Exception as e:
                signals[instrument] = {'signal': 'HOLD', 'confidence': 0, 'error': str(e)}
        
        return signals
    
    def _stock_strategy(self, symbol: str) -> Dict:
        """Stock-specific trading strategy"""
        # Example: Momentum strategy for stocks
        return {
            'signal': 'BUY',
            'confidence': 75,
            'reason': 'Stock momentum bullish',
            'asset_type': 'stock'
        }
    
    def _forex_strategy(self, pair: str) -> Dict:
        """Forex-specific strategy (similar to your current Oanda strategy)"""
        return {
            'signal': 'SELL',
            'confidence': 68,
            'reason': 'Forex trend bearish',
            'asset_type': 'forex'
        }
    
    def _futures_strategy(self, symbol: str) -> Dict:
        """Futures-specific strategy"""
        return {
            'signal': 'BUY',
            'confidence': 82,
            'reason': 'Futures breakout pattern',
            'asset_type': 'future'
        }

# Example usage
def demo_ibkr_integration():
    """Demonstrate IBKR integration"""
    print("🚀 Interactive Brokers Integration Demo")
    print("=" * 50)
    
    # Initialize IBKR client
    client = IBKRClient()
    
    # Test account info
    account = client.get_account_info()
    balance = client.get_account_balance()
    print(f"💰 Account Balance: ${balance:,.2f}")
    print(f"💳 Buying Power: ${float(account['account']['buyingPower']):,.2f}")
    
    # Test multi-asset pricing
    instruments = ['AAPL', 'EUR.USD', 'ES']  # Stock, Forex, Future
    prices = client.get_prices(instruments)
    
    print(f"\n📊 Current Prices:")
    for price in prices['prices']:
        print(f"   {price['instrument']} ({price['type']}): {price['bid']}")
    
    # Test trading strategy
    strategy = IBKRTradingStrategy(client)
    signals = strategy.get_multi_asset_signals(instruments)
    
    print(f"\n🎯 Trading Signals:")
    for instrument, signal in signals.items():
        print(f"   {instrument}: {signal['signal']} (confidence: {signal['confidence']}%)")
        print(f"      Reason: {signal['reason']}")
    
    print(f"\n✅ IBKR Integration Ready!")
    print(f"   • Multi-asset trading: Stocks, Forex, Futures")
    print(f"   • Professional execution: Direct market access")
    print(f"   • Global markets: 150+ exchanges worldwide")

if __name__ == "__main__":
    demo_ibkr_integration()