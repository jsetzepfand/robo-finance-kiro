#!/usr/bin/env python3
"""
Crypto Capital Requirements Calculator
Calculate how much starting capital needed for €100/day on Kraken
"""

import math
from typing import Dict, Tuple

class CryptoCapitalCalculator:
    """Calculate capital requirements for crypto trading targets"""
    
    def __init__(self):
        # Kraken trading parameters
        self.kraken_fee = 0.0016  # 0.16% trading fee (maker/taker average)
        self.crypto_volatility = {
            'BTC': 0.04,    # 4% daily volatility
            'ETH': 0.05,    # 5% daily volatility
            'ADA': 0.08,    # 8% daily volatility
            'DOT': 0.07,    # 7% daily volatility
            'LINK': 0.09    # 9% daily volatility
        }
        
        # Risk management parameters
        self.risk_per_trade = 0.02      # 2% risk per trade
        self.win_rate = 0.55            # 55% win rate (realistic)
        self.risk_reward_ratio = 1.5    # 1.5:1 reward to risk
        self.max_daily_trades = 8       # Max trades per day
        
    def calculate_capital_needed(self, daily_target: float, approach: str = "conservative") -> Dict:
        """
        Calculate capital needed for daily profit target
        
        Args:
            daily_target: Target daily profit in EUR
            approach: 'conservative', 'moderate', or 'aggressive'
        """
        
        if approach == "conservative":
            risk_per_trade = 0.015      # 1.5% risk
            target_daily_return = 0.02  # 2% daily return
            trades_per_day = 4
            
        elif approach == "moderate":
            risk_per_trade = 0.02       # 2% risk
            target_daily_return = 0.03  # 3% daily return
            trades_per_day = 6
            
        else:  # aggressive
            risk_per_trade = 0.025      # 2.5% risk
            target_daily_return = 0.05  # 5% daily return
            trades_per_day = 8
        
        # Method 1: Based on daily return percentage
        capital_method1 = daily_target / target_daily_return
        
        # Method 2: Based on risk per trade and win rate
        avg_profit_per_trade = daily_target / trades_per_day
        
        # Account for win rate and risk/reward
        expected_profit_per_trade = (
            self.win_rate * (risk_per_trade * self.risk_reward_ratio) - 
            (1 - self.win_rate) * risk_per_trade
        )
        
        capital_method2 = avg_profit_per_trade / expected_profit_per_trade
        
        # Method 3: Monte Carlo simulation approach
        capital_method3 = self._monte_carlo_capital(daily_target, risk_per_trade, trades_per_day)
        
        # Take the most conservative estimate
        recommended_capital = max(capital_method1, capital_method2, capital_method3)
        
        # Add safety buffer (20-50% depending on approach)
        safety_buffers = {"conservative": 1.5, "moderate": 1.3, "aggressive": 1.2}
        final_capital = recommended_capital * safety_buffers[approach]
        
        return {
            "approach": approach,
            "daily_target": daily_target,
            "recommended_capital": final_capital,
            "daily_return_needed": (daily_target / final_capital) * 100,
            "risk_per_trade": risk_per_trade * 100,
            "trades_per_day": trades_per_day,
            "monthly_target": daily_target * 22,  # 22 trading days
            "calculations": {
                "method1_daily_return": capital_method1,
                "method2_risk_based": capital_method2,
                "method3_monte_carlo": capital_method3
            }
        }
    
    def _monte_carlo_capital(self, daily_target: float, risk_per_trade: float, trades_per_day: int) -> float:
        """Monte Carlo simulation for capital requirements"""
        
        # Simulate 1000 trading days
        total_capital_needed = []
        
        for simulation in range(100):  # Simplified for demo
            capital = 1000  # Starting assumption
            
            for day in range(30):  # 30 day simulation
                daily_pnl = 0
                
                for trade in range(trades_per_day):
                    # Random win/loss based on win rate
                    import random
                    if random.random() < self.win_rate:
                        # Win: gain risk_per_trade * risk_reward_ratio
                        profit = capital * risk_per_trade * self.risk_reward_ratio
                    else:
                        # Loss: lose risk_per_trade
                        profit = -capital * risk_per_trade
                    
                    daily_pnl += profit
                
                capital += daily_pnl
                
                # If we can't make daily target, we need more capital
                if daily_pnl < daily_target and capital > 0:
                    required_multiplier = daily_target / max(daily_pnl, 1)
                    total_capital_needed.append(capital * required_multiplier)
        
        return sum(total_capital_needed) / len(total_capital_needed) if total_capital_needed else 5000
    
    def analyze_crypto_pairs(self, capital: float) -> Dict:
        """Analyze which crypto pairs work best with given capital"""
        
        results = {}
        
        for crypto, volatility in self.crypto_volatility.items():
            # Calculate position size for 2% risk
            risk_amount = capital * self.risk_per_trade
            
            # Assume 20% stop loss (typical for crypto)
            stop_loss_percent = 0.20
            max_position_size = risk_amount / stop_loss_percent
            
            # Daily profit potential based on volatility
            daily_profit_potential = max_position_size * volatility * 0.3  # Capture 30% of daily move
            
            # Account for fees
            daily_profit_after_fees = daily_profit_potential - (max_position_size * self.kraken_fee * 2)
            
            results[crypto] = {
                "max_position_size": max_position_size,
                "daily_profit_potential": daily_profit_after_fees,
                "volatility": volatility * 100,
                "suitable_for_target": daily_profit_after_fees >= 20  # €20+ per trade
            }
        
        return results
    
    def get_capital_recommendations(self, daily_target: float = 100) -> Dict:
        """Get comprehensive capital recommendations"""
        
        recommendations = {}
        
        for approach in ["conservative", "moderate", "aggressive"]:
            calc = self.calculate_capital_needed(daily_target, approach)
            recommendations[approach] = calc
        
        return recommendations

def analyze_capital_requirements():
    """Analyze capital requirements for €100/day crypto trading"""
    
    print("💰 Crypto Capital Requirements Analysis")
    print("=" * 60)
    print("Target: €100/day on Kraken")
    print()
    
    calculator = CryptoCapitalCalculator()
    
    # Get recommendations for different approaches
    recommendations = calculator.get_capital_recommendations(100)
    
    print("📊 Capital Requirements by Approach:")
    print("-" * 40)
    
    for approach, data in recommendations.items():
        print(f"\n🎯 {approach.upper()} APPROACH:")
        print(f"   Required Capital: €{data['recommended_capital']:,.0f}")
        print(f"   Daily Return Needed: {data['daily_return_needed']:.2f}%")
        print(f"   Risk per Trade: {data['risk_per_trade']:.1f}%")
        print(f"   Trades per Day: {data['trades_per_day']}")
        print(f"   Monthly Target: €{data['monthly_target']:,.0f}")
    
    # Analyze specific capital amounts
    print(f"\n" + "=" * 60)
    print("💡 REALISTIC CAPITAL SCENARIOS:")
    print("=" * 60)
    
    scenarios = [
        (2000, "Minimum Starting Capital"),
        (5000, "Comfortable Starting Capital"), 
        (10000, "Ideal Starting Capital"),
        (20000, "Professional Level Capital")
    ]
    
    for capital, description in scenarios:
        print(f"\n💼 {description}: €{capital:,.0f}")
        
        # Calculate realistic daily profit
        conservative_daily = capital * 0.02  # 2% daily return
        moderate_daily = capital * 0.03      # 3% daily return
        aggressive_daily = capital * 0.05    # 5% daily return
        
        print(f"   Conservative (2%/day): €{conservative_daily:.0f}/day")
        print(f"   Moderate (3%/day): €{moderate_daily:.0f}/day")
        print(f"   Aggressive (5%/day): €{aggressive_daily:.0f}/day")
        
        # Check if it meets €100/day target
        if moderate_daily >= 100:
            print(f"   ✅ Can achieve €100/day target")
        elif conservative_daily >= 100:
            print(f"   ⚠️  Can achieve target with higher risk")
        else:
            needed_capital = 100 / 0.03  # 3% daily return
            print(f"   ❌ Need €{needed_capital:,.0f} for €100/day")
    
    # Crypto pair analysis
    print(f"\n" + "=" * 60)
    print("🪙 CRYPTO PAIR ANALYSIS (€5,000 capital):")
    print("=" * 60)
    
    crypto_analysis = calculator.analyze_crypto_pairs(5000)
    
    for crypto, data in crypto_analysis.items():
        suitable = "✅" if data["suitable_for_target"] else "❌"
        print(f"\n{suitable} {crypto}/EUR:")
        print(f"   Max Position: €{data['max_position_size']:,.0f}")
        print(f"   Daily Potential: €{data['daily_profit_potential']:.0f}")
        print(f"   Volatility: {data['volatility']:.1f}%")
    
    # Final recommendations
    print(f"\n" + "=" * 60)
    print("🎯 FINAL RECOMMENDATIONS:")
    print("=" * 60)
    
    print(f"\n💡 For €100/day crypto trading on Kraken:")
    print(f"   • MINIMUM: €3,500 (high risk, 3-5%/day needed)")
    print(f"   • RECOMMENDED: €5,000 (moderate risk, 2-3%/day)")
    print(f"   • IDEAL: €8,000+ (conservative, 1.5-2%/day)")
    
    print(f"\n⚠️  Risk Considerations:")
    print(f"   • Crypto is highly volatile (4-9% daily swings)")
    print(f"   • 55% win rate is realistic for good strategies")
    print(f"   • Always use stop losses (10-20% max)")
    print(f"   • Start small and scale up")
    
    print(f"\n🚀 Scaling Strategy:")
    print(f"   • Month 1: €2,000 → €30-50/day target")
    print(f"   • Month 2: €3,500 → €70-80/day target") 
    print(f"   • Month 3: €5,000+ → €100+/day target")

if __name__ == "__main__":
    analyze_capital_requirements()