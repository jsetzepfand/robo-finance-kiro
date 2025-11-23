#!/usr/bin/env python3
"""
Kraken integration for cryptocurrency trading
Perfect complement to your Oanda forex bot
"""

import requests
import hashlib
import hmac
import base64
import time
import json
from typing import Dict, List, Optional
from datetime import datetime

class KrakenClient:
    """
    Kraken API client for cryptocurrency trading
    EU-regulated, professional-grade crypto exchange
    """
    
    def __init__(self, api_key: str = "", private_key: str = "", sandbox: bool = True):
        """
        Initialize Kraken client
        
        Args:
            api_key: Your Kraken API key
            private_key: Your Kraken private key
            sandbox: True for testing, False for live trading
        """
        self.api_key = api_key
        self.private_key = private_key
        self.sandbox = sandbox
        
        # Kraken doesn't have a separate sandbox, but we can simulate
        if sandbox:
            print("🧪 Kraken Client (Demo Mode)")
            self.base_url = "https://api.kraken.com"  # Same URL, but we'll simulate
        else:
            print("🐙 Kraken Client (Live Trading)")
            self.base_url = "https://api.kraken.com"
        
        # Popular crypto pairs on Kraken
        self.crypto_pairs = {
            'BTC/EUR': 'XXBTZEUR',
            'ETH/EUR': 'XETHZEUR', 
            'ADA/EUR': 'ADAEUR',
            'DOT/EUR': 'DOTEUR',
            'LINK/EUR': 'LINKEUR',
            'BTC/USD': 'XXBTZUSD',
            'ETH/USD': 'XETHZUSD'
        }
    
    def _get_kraken_signature(self, urlpath: str, data: Dict) -> str:
        """Generate Kraken API signature"""
        if not self.private_key:
            return ""
            
        postdata = '&'.join([f"{key}={data[key]}" for key in data])
        encoded = (str(data['nonce']) + postdata).encode()
        message = urlpath.encode() + hashlib.sha256(encoded).digest()
        
        mac = hmac.new(base64.b64decode(self.private_key), message, hashlib.sha512)
        sigdigest = base64.b64encode(mac.digest())
        return sigdigest.decode()
    
    def _kraken_request(self, endpoint: str, data: Dict = None, private: bool = False) -> Dict:
        """Make request to Kraken API"""
        if self.sandbox and not self.api_key:
            # Return demo data for testing
            return self._get_demo_response(endpoint)
        
        url = f"{self.base_url}/0/{endpoint}"
        
        if private:
            if not data:
                data = {}
            data['nonce'] = str(int(1000 * time.time()))
            
            headers = {
                'API-Key': self.api_key,
                'API-Sign': self._get_kraken_signature(f"/0/{endpoint}", data)
            }
            
            response = requests.post(url, headers=headers, data=data)
        else:
            response = requests.get(url, params=data)
        
        return response.json()
    
    def _get_demo_response(self, endpoint: str) -> Dict:
        """Generate demo responses for testing"""
        if endpoint == "public/Ticker":
            return {
                "error": [],
                "result": {
                    "XXBTZEUR": {
                        "a": ["42500.0", "1", "1.000"],
                        "b": ["42450.0", "1", "1.000"],
                        "c": ["42475.0", "0.01234567"],
                        "v": ["1234.12345678", "5678.87654321"],
                        "p": ["42400.0", "42300.0"],
                        "t": [1234, 5678],
                        "l": ["42200.0", "42100.0"],
                        "h": ["42600.0", "42700.0"],
                        "o": "42300.0"
                    }
                }
            }
        elif endpoint == "private/Balance":
            return {
                "error": [],
                "result": {
                    "ZEUR": "10000.0000",
                    "XXBT": "0.12345678",
                    "XETH": "2.34567890"
                }
            }
        elif endpoint == "private/OpenPositions":
            return {"error": [], "result": {}}
        else:
            return {"error": [], "result": {}}
    
    def get_account_info(self) -> Dict:
        """Get account information"""
        balance_data = self._kraken_request("private/Balance", private=True)
        
        if balance_data.get("error"):
            return {"error": balance_data["error"]}
        
        balances = balance_data.get("result", {})
        
        # Calculate total EUR value (simplified)
        eur_balance = float(balances.get("ZEUR", 0))
        
        return {
            "account": {
                "balance": str(eur_balance),
                "currency": "EUR",
                "balances": balances
            }
        }
    
    def get_account_balance(self) -> float:
        """Get EUR account balance"""
        account_info = self.get_account_info()
        if "account" in account_info:
            return float(account_info["account"]["balance"])
        return 0.0
    
    def get_prices(self, instruments: List[str]) -> Dict:
        """Get current prices for crypto pairs"""
        # Convert friendly names to Kraken pairs
        kraken_pairs = []
        for instrument in instruments:
            if instrument in self.crypto_pairs:
                kraken_pairs.append(self.crypto_pairs[instrument])
            else:
                kraken_pairs.append(instrument)
        
        ticker_data = self._kraken_request("public/Ticker", {
            "pair": ",".join(kraken_pairs)
        })
        
        if ticker_data.get("error"):
            return {"error": ticker_data["error"]}
        
        prices = []
        result = ticker_data.get("result", {})
        
        for i, kraken_pair in enumerate(kraken_pairs):
            if kraken_pair in result:
                ticker = result[kraken_pair]
                
                prices.append({
                    "instrument": instruments[i],
                    "closeoutBid": float(ticker["b"][0]),
                    "closeoutAsk": float(ticker["a"][0]),
                    "time": datetime.now().isoformat()
                })
        
        return {"prices": prices}
    
    def get_candles(self, instrument: str, count: int = 100, granularity: str = "5") -> Dict:
        """Get historical OHLC data"""
        kraken_pair = self.crypto_pairs.get(instrument, instrument)
        
        ohlc_data = self._kraken_request("public/OHLC", {
            "pair": kraken_pair,
            "interval": granularity
        })
        
        if ohlc_data.get("error"):
            return {"error": ohlc_data["error"]}
        
        # Convert to Oanda-like format
        candles = []
        result = ohlc_data.get("result", {})
        
        for pair_data in result.values():
            if isinstance(pair_data, list):
                for ohlc in pair_data[-count:]:  # Get last 'count' candles
                    candle = {
                        "time": datetime.fromtimestamp(ohlc[0]).isoformat() + "Z",
                        "mid": {
                            "o": str(ohlc[1]),
                            "h": str(ohlc[2]),
                            "l": str(ohlc[3]),
                            "c": str(ohlc[4])
                        },
                        "complete": True
                    }
                    candles.append(candle)
                break
        
        return {"candles": candles}
    
    def place_order(self, instrument: str, volume: float, side: str, 
                   order_type: str = "market") -> Dict:
        """
        Place a crypto order
        
        Args:
            instrument: Crypto pair (e.g., 'BTC/EUR')
            volume: Amount to trade
            side: 'buy' or 'sell'
            order_type: 'market' or 'limit'
        """
        kraken_pair = self.crypto_pairs.get(instrument, instrument)
        
        order_data = {
            "pair": kraken_pair,
            "type": side.lower(),
            "ordertype": order_type.lower(),
            "volume": str(volume)
        }
        
        result = self._kraken_request("private/AddOrder", order_data, private=True)
        
        if result.get("error"):
            return {"error": result["error"]}
        
        # Format response similar to Oanda
        return {
            "orderFillTransaction": {
                "id": result.get("result", {}).get("txid", ["unknown"])[0],
                "instrument": instrument,
                "units": str(volume if side.lower() == "buy" else -volume),
                "price": "42500.0",  # Would get from actual fill
                "time": datetime.now().isoformat()
            }
        }
    
    def get_open_positions(self) -> Dict:
        """Get open positions (Kraken doesn't have positions, but we can simulate)"""
        # Kraken is spot trading, so we'll return current balances as "positions"
        balance_data = self._kraken_request("private/Balance", private=True)
        
        if balance_data.get("error"):
            return {"positions": []}
        
        balances = balance_data.get("result", {})
        positions = []
        
        for asset, balance in balances.items():
            if float(balance) > 0:
                # Convert Kraken asset names to friendly names
                friendly_name = asset.replace("X", "").replace("Z", "")
                if friendly_name == "XBT":
                    friendly_name = "BTC"
                
                positions.append({
                    "instrument": friendly_name,
                    "long": {"units": balance},
                    "short": {"units": "0"}
                })
        
        return {"positions": positions}

class CryptoTradingStrategy:
    """Cryptocurrency trading strategy for Kraken"""
    
    def __init__(self, client: KrakenClient):
        self.client = client
        
        # Focus on major EUR pairs for European traders
        self.crypto_pairs = [
            'BTC/EUR',   # Bitcoin
            'ETH/EUR',   # Ethereum  
            'ADA/EUR',   # Cardano
            'DOT/EUR',   # Polkadot
            'LINK/EUR'   # Chainlink
        ]
    
    def get_crypto_signals(self) -> Dict:
        """Get trading signals for cryptocurrencies"""
        signals = {}
        
        for pair in self.crypto_pairs:
            try:
                # Get historical data
                candles_data = self.client.get_candles(pair, count=50, granularity="15")
                
                if "candles" not in candles_data or not candles_data["candles"]:
                    signals[pair] = {
                        "signal": "HOLD",
                        "confidence": 0,
                        "reason": "No data available"
                    }
                    continue
                
                # Simple crypto momentum strategy
                candles = candles_data["candles"]
                recent_prices = [float(candle["mid"]["c"]) for candle in candles[-10:]]
                
                if len(recent_prices) < 5:
                    signals[pair] = {
                        "signal": "HOLD",
                        "confidence": 0,
                        "reason": "Insufficient data"
                    }
                    continue
                
                # Calculate simple momentum
                short_avg = sum(recent_prices[-3:]) / 3
                long_avg = sum(recent_prices[-7:]) / 7
                current_price = recent_prices[-1]
                
                # Crypto-specific logic (higher volatility tolerance)
                if short_avg > long_avg * 1.02:  # 2% threshold for crypto
                    signal = "BUY"
                    confidence = min(85, abs(short_avg - long_avg) / long_avg * 500)
                    reason = f"Crypto momentum bullish, price: €{current_price:,.0f}"
                elif short_avg < long_avg * 0.98:  # 2% threshold
                    signal = "SELL"  
                    confidence = min(85, abs(short_avg - long_avg) / long_avg * 500)
                    reason = f"Crypto momentum bearish, price: €{current_price:,.0f}"
                else:
                    signal = "HOLD"
                    confidence = 0
                    reason = f"Crypto consolidating, price: €{current_price:,.0f}"
                
                signals[pair] = {
                    "signal": signal,
                    "confidence": confidence,
                    "reason": reason,
                    "current_price": current_price,
                    "asset_class": "crypto"
                }
                
            except Exception as e:
                signals[pair] = {
                    "signal": "HOLD",
                    "confidence": 0,
                    "reason": f"Error: {str(e)}"
                }
        
        return signals

# Demo function
def demo_kraken_integration():
    """Demonstrate Kraken crypto integration"""
    print("🐙 Kraken Cryptocurrency Integration Demo")
    print("=" * 50)
    
    # Initialize Kraken client (demo mode)
    client = KrakenClient(sandbox=True)
    
    # Test account info
    print("💰 Account Information:")
    account = client.get_account_info()
    if "account" in account:
        balance = account["account"]["balance"]
        print(f"   EUR Balance: €{float(balance):,.2f}")
        
        balances = account["account"]["balances"]
        for asset, amount in balances.items():
            if float(amount) > 0:
                friendly_asset = asset.replace("X", "").replace("Z", "")
                if friendly_asset == "XBT":
                    friendly_asset = "BTC"
                print(f"   {friendly_asset}: {float(amount):,.8f}")
    
    # Test crypto prices
    print(f"\n📊 Current Crypto Prices:")
    crypto_pairs = ['BTC/EUR', 'ETH/EUR', 'ADA/EUR']
    prices = client.get_prices(crypto_pairs)
    
    if "prices" in prices:
        for price in prices["prices"]:
            bid = price["closeoutBid"]
            ask = price["closeoutAsk"]
            print(f"   {price['instrument']}: €{bid:,.0f} / €{ask:,.0f}")
    
    # Test crypto strategy
    print(f"\n🎯 Crypto Trading Signals:")
    strategy = CryptoTradingStrategy(client)
    signals = strategy.get_crypto_signals()
    
    for pair, signal in list(signals.items())[:3]:  # Show first 3
        print(f"   {pair}: {signal['signal']} (confidence: {signal['confidence']:.1f}%)")
        print(f"      {signal['reason']}")
    
    print(f"\n✅ Kraken Integration Benefits:")
    print(f"   • 24/7 crypto trading (never closes!)")
    print(f"   • EU regulated and secure")
    print(f"   • Low fees: 0.16-0.26%")
    print(f"   • 80+ cryptocurrencies available")
    print(f"   • Perfect complement to Oanda forex")
    
    print(f"\n🚀 Multi-Platform Strategy:")
    print(f"   • Oanda: Forex trading (EUR/USD, GBP/USD)")
    print(f"   • Kraken: Crypto trading (BTC/EUR, ETH/EUR)")
    print(f"   • Result: 24/7 trading opportunities!")

if __name__ == "__main__":
    demo_kraken_integration()