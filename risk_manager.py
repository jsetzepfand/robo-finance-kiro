from typing import Dict, List
from datetime import datetime, timedelta
import json
import os

class RiskManager:
    def __init__(self, daily_profit_target: float = 100, max_daily_trades: int = 10):
        self.daily_profit_target = daily_profit_target
        self.max_daily_trades = max_daily_trades
        self.trades_file = 'daily_trades.json'
        self.daily_trades = self.load_daily_trades()
    
    def load_daily_trades(self) -> Dict:
        """Load today's trades from file"""
        if os.path.exists(self.trades_file):
            with open(self.trades_file, 'r') as f:
                data = json.load(f)
                # Check if data is from today
                if data.get('date') == datetime.now().strftime('%Y-%m-%d'):
                    return data
        
        # Return fresh data for today
        return {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'trades': [],
            'total_profit': 0,
            'trade_count': 0
        }
    
    def save_daily_trades(self):
        """Save daily trades to file"""
        with open(self.trades_file, 'w') as f:
            json.dump(self.daily_trades, f, indent=2)
    
    def can_trade(self) -> Dict:
        """Check if we can make another trade today"""
        # Check if we've reached daily profit target
        if self.daily_trades['total_profit'] >= self.daily_profit_target:
            return {
                'can_trade': False,
                'reason': f'Daily profit target of €{self.daily_profit_target} reached'
            }
        
        # Check if we've reached max daily trades
        if self.daily_trades['trade_count'] >= self.max_daily_trades:
            return {
                'can_trade': False,
                'reason': f'Maximum daily trades ({self.max_daily_trades}) reached'
            }
        
        # Check if we're in a losing streak (risk management)
        recent_trades = self.daily_trades['trades'][-5:]  # Last 5 trades
        if len(recent_trades) >= 3:
            losing_streak = all(trade['profit'] < 0 for trade in recent_trades[-3:])
            if losing_streak:
                return {
                    'can_trade': False,
                    'reason': 'Losing streak detected - pausing trading'
                }
        
        return {'can_trade': True, 'reason': 'All checks passed'}
    
    def calculate_position_size(self, account_balance: float, confidence: float, 
                              base_risk: float = 0.02) -> int:
        """Calculate position size based on confidence and risk"""
        # Adjust risk based on confidence (50-100% confidence range)
        confidence_factor = max(0.5, min(1.0, confidence / 100))
        adjusted_risk = base_risk * confidence_factor
        
        # Reduce risk if we've had recent losses
        recent_losses = sum(1 for trade in self.daily_trades['trades'][-3:] if trade['profit'] < 0)
        if recent_losses > 0:
            adjusted_risk *= (1 - recent_losses * 0.2)  # Reduce by 20% per recent loss
        
        # Calculate position size (simplified)
        risk_amount = account_balance * adjusted_risk
        position_size = int(risk_amount * 100)  # Convert to units
        
        return max(1000, min(position_size, 50000))  # Between 1k and 50k units
    
    def record_trade(self, instrument: str, units: int, entry_price: float, 
                    exit_price: float, profit: float):
        """Record a completed trade"""
        trade = {
            'timestamp': datetime.now().isoformat(),
            'instrument': instrument,
            'units': units,
            'entry_price': entry_price,
            'exit_price': exit_price,
            'profit': profit
        }
        
        self.daily_trades['trades'].append(trade)
        self.daily_trades['total_profit'] += profit
        self.daily_trades['trade_count'] += 1
        self.save_daily_trades()
    
    def get_daily_summary(self) -> Dict:
        """Get summary of today's trading"""
        return {
            'date': self.daily_trades['date'],
            'total_profit': self.daily_trades['total_profit'],
            'trade_count': self.daily_trades['trade_count'],
            'target_progress': (self.daily_trades['total_profit'] / self.daily_profit_target) * 100,
            'remaining_target': max(0, self.daily_profit_target - self.daily_trades['total_profit']),
            'trades_remaining': max(0, self.max_daily_trades - self.daily_trades['trade_count'])
        }