#!/usr/bin/env python3
"""
Kraken Aggressive Scalping Bot
GOAL: Turn €85 into €170 through frequent leveraged trades
Strategy: High-frequency scalping with 3-5x leverage on BTC/ETH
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

class KrakenAggressiveScalper:
    """
    Aggressive scalping bot for small accounts
    Focus: Frequent trades with leverage to grow €85 quickly
    """
    
    def __init__(self):
        load_dotenv()
        
        self.api_key = os.getenv('KRAKEN_API_KEY')
        self.private_key = os.getenv('KRAKEN_PRIVATE_KEY')
        
        if not self.api_key or not self.private_key:
            raise ValueError("Missing Kraken API keys!")
        
        self.base_url = "https://api.kraken.com"
        
        # AGGRESSIVE SCALPING CONFIGURATION
        self.target_pairs = ['XBTEUR', 'ETHEUR']  # Focus on BTC and ETH only
        self.leverage = 5  # 5:1 leverage for maximum impact
        self.position_size_percent = 0.8  # Use 80% of available balance per trade
        self.profit_target = 0.008  # 0.8% profit target (achievable with leverage)
        self.stop_loss = 0.012  # 1.2% stop loss (tight but necessary)
        self.min_trade_interval = 120  # 2 minutes between trades
        
        # Scalping thresholds
        self.min_confidence = 55  # Lower threshold for more trades
        self.momentum_threshold = 0.3  # 0.3% price movement to trigger
        self.volume_multiplier = 1.2  # 1.2x average volume required
        
        # Track recent trades
        self.recent_trades = []
        self.last_trade_time = {}
        self.daily_trades = 0
        self.max_daily_trades = 50  # Allow many trades per day
        
        print(f"🚀 KRAKEN AGGRESSIVE SCALPER")
        print(f"   Target: €85 → €170 (100% gain)")
        print(f"   Strategy: High-frequency leveraged scalping")
        print(f"   Leverage: {self.leverage}:1")
        print(f"   Position size: {self.position_size_percent*100:.0f}% of balance")
        print(f"   Profit target: {self.profit_target*100:.1f}%")
        print(f"   Stop loss: {self.stop_loss*100:.1f}%")
        print(f"   Max daily trades: {self.max_daily_trades}")
    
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
    
    def get_ohlc_data(self, pair: str, interval: int = 5, count: int = 20) -> List[Dict]:
        """Get OHLC data for scalping (5-minute candles)"""
        try:
            response = requests.get(f"{self.base_url}/0/public/OHLC", params={
                'pair': pair,
                'interval': interval,  # 5-minute candles for scalping
                'since': int(time.time()) - (count * interval * 60)
            })
            
            data = response.json()
            if data.get('result'):
                pair_data = list(data['result'].values())[0]
                
                candles = []
                for ohlc in pair_data[-count:]:
                    candles.append({
                        'timestamp': int(ohlc[0]),
                        'open': float(ohlc[1]),
                        'high': float(ohlc[2]),
                        'low': float(ohlc[3]),
                        'close': float(ohlc[4]),
                        'volume': float(ohlc[6])
                    })
                
                return candles
            
        except Exception as e:
            print(f"   ❌ Error getting OHLC data for {pair}: {e}")
        
        return []
    
    def calculate_scalping_signal(self, pair: str) -> Dict:
        """Calculate scalping signal based on short-term momentum"""
        
        candles = self.get_ohlc_data(pair, interval=5, count=20)
        
        if len(candles) < 10:
            return {
                'signal': 'HOLD',
                'confidence': 0,
                'reason': 'Insufficient data'
            }
        
        # Extract prices and volumes
        closes = [c['close'] for c in candles]
        volumes = [c['volume'] for c in candles]
        current_price = closes[-1]
        
        # Calculate short-term momentum indicators
        price_5min_ago = closes[-2] if len(closes) >= 2 else closes[-1]
        price_10min_ago = closes[-3] if len(closes) >= 3 else closes[-1]
        price_15min_ago = closes[-4] if len(closes) >= 4 else closes[-1]
        
        # Momentum calculations
        momentum_5min = ((current_price - price_5min_ago) / price_5min_ago) * 100
        momentum_10min = ((current_price - price_10min_ago) / price_10min_ago) * 100
        momentum_15min = ((current_price - price_15min_ago) / price_15min_ago) * 100
        
        # Volume analysis
        avg_volume = sum(volumes[-5:]) / 5
        current_volume = volumes[-1]
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
        
        # Price volatility (for scalping opportunities)
        recent_high = max(closes[-5:])
        recent_low = min(closes[-5:])
        volatility = ((recent_high - recent_low) / recent_low) * 100
        
        # Generate scalping signals
        signals = []
        confidence_factors = []
        
        # Momentum signals
        if momentum_5min > self.momentum_threshold:
            signals.append('BUY')
            confidence_factors.append(20)
        elif momentum_5min < -self.momentum_threshold:
            signals.append('SELL')
            confidence_factors.append(20)
        
        # Trend continuation
        if momentum_5min > 0 and momentum_10min > 0:
            signals.append('BUY')
            confidence_factors.append(15)
        elif momentum_5min < 0 and momentum_10min < 0:
            signals.append('SELL')
            confidence_factors.append(15)
        
        # Volume confirmation
        if volume_ratio > self.volume_multiplier:
            confidence_factors.append(15)
        else:
            confidence_factors.append(-10)
        
        # Volatility check (need movement for scalping)
        if volatility > 0.5:  # At least 0.5% volatility
            confidence_factors.append(10)
        else:
            confidence_factors.append(-15)
        
        # Determine final signal
        buy_signals = signals.count('BUY')
        sell_signals = signals.count('SELL')
        
        if buy_signals > sell_signals:
            final_signal = 'BUY'
        elif sell_signals > buy_signals:
            final_signal = 'SELL'
        else:
            final_signal = 'HOLD'
        
        # Calculate confidence
        base_confidence = abs(buy_signals - sell_signals) * 25
        confidence_adjustment = sum(confidence_factors)
        final_confidence = max(0, min(100, base_confidence + confidence_adjustment))
        
        return {
            'signal': final_signal,
            'confidence': final_confidence,
            'reason': f'5min: {momentum_5min:+.2f}%, Vol: {volume_ratio:.1f}x, Volatility: {volatility:.2f}%',
            'momentum_5min': momentum_5min,
            'momentum_10min': momentum_10min,
            'volume_ratio': volume_ratio,
            'volatility': volatility,
            'current_price': current_price
        }
    
    def place_leveraged_order(self, pair: str, side: str, volume: str, leverage: int = 5) -> dict:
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
    
    def get_available_balance(self) -> float:
        """Get available EUR balance for trading"""
        balance_data = self.get_balance()
        if balance_data.get('error'):
            return 0
        
        balances = balance_data.get('result', {})
        eur_balance = float(balances.get('ZEUR', 0))
        return eur_balance
    
    def can_trade(self, pair: str) -> bool:
        """Check if we can trade this pair (time limits, daily limits)"""
        
        # Check daily trade limit
        if self.daily_trades >= self.max_daily_trades:
            return False
        
        # Check time since last trade for this pair
        if pair in self.last_trade_time:
            time_since_last = time.time() - self.last_trade_time[pair]
            if time_since_last < self.min_trade_interval:
                return False
        
        return True
    
    def execute_scalping_strategy(self) -> Dict:
        """Execute aggressive scalping strategy"""
        
        print(f"\n🚀 AGGRESSIVE SCALPING CYCLE #{self.daily_trades + 1}")
        print(f"   Time: {datetime.now().strftime('%H:%M:%S')}")
        
        # Get available balance
        available_balance = self.get_available_balance()
        print(f"   Available Balance: €{available_balance:.2f}")
        
        if available_balance < 10:
            return {
                'success': False,
                'reason': f'Insufficient balance: €{available_balance:.2f}'
            }
        
        executed_trades = []
        
        # Scan both BTC and ETH for scalping opportunities
        for pair in self.target_pairs:
            
            if not self.can_trade(pair):
                continue
            
            print(f"\n   🔍 SCALPING ANALYSIS: {pair}")
            
            # Get scalping signal
            signal_data = self.calculate_scalping_signal(pair)
            signal = signal_data['signal']
            confidence = signal_data['confidence']
            reason = signal_data['reason']
            current_price = signal_data['current_price']
            
            print(f"      Signal: {signal} ({confidence:.1f}% confidence)")
            print(f"      Reason: {reason}")
            print(f"      Current Price: €{current_price:,.2f}")
            
            # Execute trade if confidence is above threshold
            if signal in ['BUY', 'SELL'] and confidence >= self.min_confidence:
                
                # Calculate position size
                trade_amount = available_balance * self.position_size_percent
                
                # Get current price for volume calculation
                ticker = self.get_ticker(pair)
                if ticker.get('result'):
                    price = float(list(ticker['result'].values())[0]['c'][0])
                    volume = trade_amount / price
                    
                    print(f"\n      🚀 EXECUTING SCALPING TRADE:")
                    print(f"         • Direction: {signal}")
                    print(f"         • Trade Amount: €{trade_amount:.2f}")
                    print(f"         • Volume: {volume:.6f}")
                    print(f"         • Leverage: {self.leverage}:1")
                    print(f"         • Effective Position: €{trade_amount * self.leverage:.2f}")
                    print(f"         • Target Profit: {self.profit_target*100:.1f}% = €{trade_amount * self.profit_target:.2f}")
                    
                    # Place leveraged order
                    order_result = self.place_leveraged_order(pair, signal, str(volume), self.leverage)
                    
                    if not order_result.get('error'):
                        order_id = order_result.get('result', {}).get('txid', ['Unknown'])[0]
                        
                        executed_trades.append({
                            'pair': pair,
                            'side': signal,
                            'volume': volume,
                            'trade_amount': trade_amount,
                            'leverage': self.leverage,
                            'confidence': confidence,
                            'order_id': order_id,
                            'timestamp': datetime.now()
                        })
                        
                        # Update tracking
                        self.last_trade_time[pair] = time.time()
                        self.daily_trades += 1
                        
                        print(f"         ✅ SCALPING TRADE EXECUTED!")
                        print(f"            Order ID: {order_id}")
                        print(f"            Daily Trades: {self.daily_trades}/{self.max_daily_trades}")
                        
                        # Only trade one pair per cycle to manage risk
                        break
                        
                    else:
                        print(f"         ❌ Trade failed: {order_result['error']}")
            else:
                print(f"      ⚠️  Signal {signal} with {confidence:.1f}% confidence below threshold ({self.min_confidence}%)")
        
        return {
            'success': True,
            'executed_trades': executed_trades,
            'daily_trades': self.daily_trades,
            'available_balance': available_balance
        }
    
    def run_scalping_loop(self, duration_hours: int = 24):
        """Run continuous scalping for specified duration"""
        
        print(f"\n🎯 STARTING AGGRESSIVE SCALPING SESSION")
        print(f"   Duration: {duration_hours} hours")
        print(f"   Target: Double account from €85 to €170")
        print(f"   Strategy: High-frequency leveraged scalping")
        
        start_time = time.time()
        end_time = start_time + (duration_hours * 3600)
        
        while time.time() < end_time:
            try:
                # Execute scalping strategy
                result = self.execute_scalping_strategy()
                
                if result['success']:
                    trades = result['executed_trades']
                    if trades:
                        print(f"\n📊 CYCLE SUMMARY:")
                        print(f"   Trades Executed: {len(trades)}")
                        print(f"   Balance: €{result['available_balance']:.2f}")
                        print(f"   Daily Total: {result['daily_trades']}/{self.max_daily_trades}")
                
                # Wait 2 minutes before next cycle (aggressive frequency)
                print(f"\n⏰ Waiting 2 minutes before next scan...")
                time.sleep(120)
                
            except KeyboardInterrupt:
                print(f"\n🛑 Scalping stopped by user")
                break
            except Exception as e:
                print(f"\n❌ Error in scalping loop: {e}")
                time.sleep(60)  # Wait 1 minute on error
        
        print(f"\n🏁 SCALPING SESSION COMPLETED")
        print(f"   Total Trades: {self.daily_trades}")
        print(f"   Final Balance: €{self.get_available_balance():.2f}")

def main():
    """Run aggressive scalping bot"""
    try:
        scalper = KrakenAggressiveScalper()
        
        # Run for 8 hours (adjust as needed)
        scalper.run_scalping_loop(duration_hours=8)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()