#!/usr/bin/env python3
"""
Crypto Paper Trading Simulator
Test crypto strategies with real market data but virtual money
Perfect for testing before live trading on Kraken
"""

import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from kraken_integration import KrakenClient, CryptoTradingStrategy

class CryptoPaperTrader:
    """
    Paper trading simulator for cryptocurrency
    Uses real Kraken market data but trades with virtual money
    """
    
    def __init__(self, initial_balance: float = 10000.0, currency: str = "EUR"):
        """
        Initialize paper trader
        
        Args:
            initial_balance: Starting virtual balance
            currency: Base currency (EUR, USD)
        """
        self.initial_balance = initial_balance
        self.currency = currency
        self.balance = initial_balance
        self.positions = {}  # {symbol: quantity}
        self.trades = []
        self.daily_pnl = 0.0
        
        # Initialize Kraken client for market data (no API key needed)
        self.kraken = KrakenClient(sandbox=True)
        self.strategy = CryptoTradingStrategy(self.kraken)
        
        print(f"🧪 Crypto Paper Trader Initialized")
        print(f"   Virtual Balance: {self.balance:,.2f} {self.currency}")
        print(f"   Ready to test crypto strategies!")
    
    def get_portfolio_value(self) -> float:
        """Calculate total portfolio value in base currency"""
        total_value = self.balance
        
        if self.positions:
            # Get current prices for all positions
            symbols = list(self.positions.keys())
            prices_data = self.kraken.get_prices(symbols)
            
            if "prices" in prices_data:
                for price_info in prices_data["prices"]:
                    symbol = price_info["instrument"]
                    current_price = price_info["closeoutBid"]
                    
                    if symbol in self.positions:
                        position_value = self.positions[symbol] * current_price
                        total_value += position_value
        
        return total_value
    
    def place_paper_order(self, symbol: str, amount_eur: float, side: str) -> Dict:
        """
        Place a paper trading order
        
        Args:
            symbol: Crypto pair (e.g., 'BTC/EUR')
            amount_eur: Amount in EUR to trade
            side: 'BUY' or 'SELL'
        """
        try:
            # Get current price
            prices_data = self.kraken.get_prices([symbol])
            
            if "prices" not in prices_data or not prices_data["prices"]:
                return {"error": "Could not get price data"}
            
            price_info = prices_data["prices"][0]
            
            if side.upper() == "BUY":
                price = price_info["closeoutAsk"]  # Buy at ask price
                quantity = amount_eur / price
                
                if amount_eur > self.balance:
                    return {"error": f"Insufficient balance: {self.balance:.2f} {self.currency}"}
                
                # Execute buy
                self.balance -= amount_eur
                if symbol in self.positions:
                    self.positions[symbol] += quantity
                else:
                    self.positions[symbol] = quantity
                
            else:  # SELL
                price = price_info["closeoutBid"]  # Sell at bid price
                
                if symbol not in self.positions:
                    return {"error": f"No position in {symbol} to sell"}
                
                available_quantity = self.positions[symbol]
                max_eur_value = available_quantity * price
                
                if amount_eur > max_eur_value:
                    # Sell all available
                    amount_eur = max_eur_value
                    quantity = available_quantity
                    self.positions[symbol] = 0
                else:
                    quantity = amount_eur / price
                    self.positions[symbol] -= quantity
                
                # Execute sell
                self.balance += amount_eur
            
            # Record trade
            trade = {
                "timestamp": datetime.now().isoformat(),
                "symbol": symbol,
                "side": side.upper(),
                "quantity": quantity,
                "price": price,
                "amount_eur": amount_eur,
                "balance_after": self.balance
            }
            
            self.trades.append(trade)
            
            print(f"📝 Paper Trade Executed:")
            print(f"   {side.upper()} {quantity:.6f} {symbol.split('/')[0]} at €{price:,.2f}")
            print(f"   Amount: €{amount_eur:.2f}")
            print(f"   New Balance: €{self.balance:.2f}")
            
            return {
                "success": True,
                "trade": trade,
                "portfolio_value": self.get_portfolio_value()
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def run_trading_cycle(self) -> Dict:
        """Run one trading cycle with paper money"""
        print(f"\n🔄 Running Crypto Paper Trading Cycle...")
        
        # Get trading signals
        signals = self.strategy.get_crypto_signals()
        
        results = []
        
        for symbol, signal_data in signals.items():
            signal = signal_data["signal"]
            confidence = signal_data["confidence"]
            
            print(f"\n📊 {symbol}: {signal} (confidence: {confidence:.1f}%)")
            print(f"   Reason: {signal_data['reason']}")
            
            # Only trade if confidence > 70%
            if confidence > 70:
                # Calculate position size (2% of portfolio)
                portfolio_value = self.get_portfolio_value()
                risk_amount = portfolio_value * 0.02  # 2% risk
                
                if signal == "BUY" and risk_amount <= self.balance:
                    result = self.place_paper_order(symbol, risk_amount, "BUY")
                    results.append({"symbol": symbol, "action": "BUY", "result": result})
                    
                elif signal == "SELL" and symbol in self.positions and self.positions[symbol] > 0:
                    # Sell 50% of position
                    current_prices = self.kraken.get_prices([symbol])
                    if "prices" in current_prices and current_prices["prices"]:
                        current_price = current_prices["prices"][0]["closeoutBid"]
                        position_value = self.positions[symbol] * current_price
                        sell_amount = position_value * 0.5  # Sell 50%
                        
                        result = self.place_paper_order(symbol, sell_amount, "SELL")
                        results.append({"symbol": symbol, "action": "SELL", "result": result})
            else:
                print(f"   ⏸️  Confidence too low, holding position")
        
        return {
            "cycle_results": results,
            "portfolio_summary": self.get_portfolio_summary()
        }
    
    def get_portfolio_summary(self) -> Dict:
        """Get current portfolio summary"""
        portfolio_value = self.get_portfolio_value()
        total_pnl = portfolio_value - self.initial_balance
        pnl_percentage = (total_pnl / self.initial_balance) * 100
        
        return {
            "cash_balance": self.balance,
            "portfolio_value": portfolio_value,
            "total_pnl": total_pnl,
            "pnl_percentage": pnl_percentage,
            "positions": self.positions,
            "total_trades": len(self.trades)
        }
    
    def print_portfolio_status(self):
        """Print current portfolio status"""
        summary = self.get_portfolio_summary()
        
        print(f"\n💼 Portfolio Status:")
        print(f"   Cash Balance: €{summary['cash_balance']:,.2f}")
        print(f"   Portfolio Value: €{summary['portfolio_value']:,.2f}")
        print(f"   Total P&L: €{summary['total_pnl']:,.2f} ({summary['pnl_percentage']:+.2f}%)")
        print(f"   Total Trades: {summary['total_trades']}")
        
        if self.positions:
            print(f"\n📈 Current Positions:")
            for symbol, quantity in self.positions.items():
                if quantity > 0:
                    # Get current price
                    prices = self.kraken.get_prices([symbol])
                    if "prices" in prices and prices["prices"]:
                        current_price = prices["prices"][0]["closeoutBid"]
                        position_value = quantity * current_price
                        print(f"   {symbol}: {quantity:.6f} (€{position_value:,.2f})")
    
    def save_results(self, filename: str = "paper_trading_results.json"):
        """Save paper trading results to file"""
        results = {
            "initial_balance": self.initial_balance,
            "final_summary": self.get_portfolio_summary(),
            "all_trades": self.trades,
            "timestamp": datetime.now().isoformat()
        }
        
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"💾 Results saved to {filename}")

def run_paper_trading_demo():
    """Run a demo of crypto paper trading"""
    print("🧪 Crypto Paper Trading Demo")
    print("=" * 50)
    
    # Initialize paper trader with €10,000 virtual money
    trader = CryptoPaperTrader(initial_balance=10000.0)
    
    # Run a few trading cycles
    for cycle in range(3):
        print(f"\n🔄 Trading Cycle {cycle + 1}/3")
        print("-" * 30)
        
        # Run trading cycle
        results = trader.run_trading_cycle()
        
        # Show portfolio status
        trader.print_portfolio_status()
        
        # Wait a bit (in real usage, this would be 5 minutes)
        print(f"\n⏳ Waiting for next cycle...")
        time.sleep(2)  # Short wait for demo
    
    # Final results
    print(f"\n🏁 Paper Trading Demo Complete!")
    print("=" * 50)
    trader.print_portfolio_status()
    
    # Save results
    trader.save_results("demo_paper_trading.json")
    
    print(f"\n✅ Paper Trading Benefits:")
    print(f"   • Test strategies risk-free")
    print(f"   • Real market data from Kraken")
    print(f"   • Track performance over time")
    print(f"   • Perfect for strategy development")

if __name__ == "__main__":
    run_paper_trading_demo()