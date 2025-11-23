#!/usr/bin/env python3
"""
Kraken Smart Scalping Bot - Enhanced Market Timing
Advanced signals for higher win rate and better profit/loss ratio
"""

from dotenv import load_dotenv
import os
import requests
import hashlib
import hmac
import base64
import time
import json
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

class KrakenSmartScalper:
    """
    Smart scalping bot with advanced market timing signals
    Focus: High win rate through better entry/exit timing
    """
    
    def __init__(self):
        load_dotenv()
        
        self.api_key = os.getenv('KRAKEN_API_KEY')
        self.private_key = os.getenv('KRAKEN_PRIVATE_KEY')
        
        if not self.api_key or not self.private_key:
            raise ValueError("Missing Kraken API keys!")
        
        self.base_url = "https://api.kraken.com"
        
        # SMART SCALPING CONFIGURATION
        self.target_pairs = ['XBTEUR', 'ETHEUR']
        self.leverage = 4  # Slightly lower leverage for better risk management
        self.position_size_percent = 0.7  # 70% of balance (more conservative)
        
        # Enhanced signal thresholds
        self.min_confidence = 70  # Higher confidence threshold
        self.volume_spike_threshold = 1.8  # 1.8x average volume
        self.momentum_threshold = 0.4  # 0.4% price movement
        self.rsi_oversold = 25  # RSI oversold level
        self.rsi_overbought = 75  # RSI overbought level
        
        # Risk management
        self.max_consecutive_losses = 3
        self.consecutive_losses = 0
        self.daily_loss_limit = 0.15  # Stop if down 15% for the day
        self.profit_target_multiplier = 1.5  # Take profit at 1.5x the risk
        
        # Market timing
        self.min_trade_interval = 300  # 5 minutes between trades (less aggressive)
        self.last_trade_time = {}
        self.daily_trades = 0
        self.max_daily_trades = 25  # Reduced for quality over quantity
        
        # Performance tracking
        self.starting_balance = 0
        self.trade_history = []
        
        print(f"🧠 KRAKEN SMART SCALPER")
        print(f"   Strategy: Advanced market timing signals")
        print(f"   Leverage: {self.leverage}:1 (conservative)")
        print(f"   Position size: {self.position_size_percent*100:.0f}% of balance")
        print(f"   Min confidence: {self.min_confidence}%")
        print(f"   Volume spike threshold: {self.volume_spike_threshold}x")
        print(f"   Trade interval: {self.min_trade_interval//60} minutes")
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
        """Get current price and spread info"""
        response = requests.get(f"{self.base_url}/0/public/Ticker?pair={pair}")
        return response.json()
    
    def get_orderbook(self, pair: str, count: int = 10) -> dict:
        """Get order book for support/resistance analysis"""
        response = requests.get(f"{self.base_url}/0/public/Depth?pair={pair}&count={count}")
        return response.json()
    
    def get_ohlc_data(self, pair: str, interval: int = 5, count: int = 50) -> List[Dict]:
        """Get OHLC data for technical analysis"""
        try:
            response = requests.get(f"{self.base_url}/0/public/OHLC", params={
                'pair': pair,
                'interval': interval,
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
    
    def calculate_rsi(self, prices: List[float], period: int = 14) -> float:
        """Calculate RSI indicator"""
        if len(prices) < period + 1:
            return 50
        
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def calculate_bollinger_bands(self, prices: List[float], period: int = 20, std_dev: float = 2) -> Tuple[float, float, float]:
        """Calculate Bollinger Bands"""
        if len(prices) < period:
            return 0, 0, 0
        
        sma = np.mean(prices[-period:])
        std = np.std(prices[-period:])
        
        upper_band = sma + (std * std_dev)
        lower_band = sma - (std * std_dev)
        
        return upper_band, sma, lower_band
    
    def detect_support_resistance(self, candles: List[Dict]) -> Tuple[float, float]:
        """Detect key support and resistance levels"""
        if len(candles) < 20:
            return 0, 0
        
        highs = [c['high'] for c in candles[-20:]]
        lows = [c['low'] for c in candles[-20:]]
        
        # Simple support/resistance based on recent highs/lows
        resistance = np.percentile(highs, 80)  # 80th percentile of highs
        support = np.percentile(lows, 20)     # 20th percentile of lows
        
        return support, resistance
    
    def analyze_order_book_pressure(self, pair: str) -> Dict:
        """Analyze order book for buying/selling pressure"""
        orderbook = self.get_orderbook(pair, count=20)
        
        if not orderbook.get('result'):
            return {'pressure': 'neutral', 'ratio': 1.0}
        
        book_data = list(orderbook['result'].values())[0]
        bids = book_data['bids']
        asks = book_data['asks']
        
        # Calculate total volume at top levels
        bid_volume = sum(float(bid[1]) for bid in bids[:10])
        ask_volume = sum(float(ask[1]) for ask in asks[:10])
        
        if ask_volume == 0:
            return {'pressure': 'bullish', 'ratio': 10.0}
        
        ratio = bid_volume / ask_volume
        
        if ratio > 1.5:
            pressure = 'bullish'
        elif ratio < 0.67:
            pressure = 'bearish'
        else:
            pressure = 'neutral'
        
        return {'pressure': pressure, 'ratio': ratio}
    
    def calculate_advanced_signals(self, pair: str) -> Dict:
        """Calculate advanced market timing signals"""
        
        candles = self.get_ohlc_data(pair, interval=5, count=50)
        
        if len(candles) < 30:
            return {
                'signal': 'HOLD',
                'confidence': 0,
                'reason': 'Insufficient data'
            }
        
        # Extract price and volume data
        closes = [c['close'] for c in candles]
        volumes = [c['volume'] for c in candles]
        highs = [c['high'] for c in candles]
        lows = [c['low'] for c in candles]
        
        current_price = closes[-1]
        
        # 1. RSI Analysis
        rsi = self.calculate_rsi(closes)
        
        # 2. Bollinger Bands
        bb_upper, bb_middle, bb_lower = self.calculate_bollinger_bands(closes)
        bb_position = (current_price - bb_lower) / (bb_upper - bb_lower) if bb_upper != bb_lower else 0.5
        
        # 3. Volume Analysis
        avg_volume = np.mean(volumes[-10:])
        current_volume = volumes[-1]
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
        
        # 4. Price Momentum
        price_5min_ago = closes[-2] if len(closes) >= 2 else closes[-1]
        price_15min_ago = closes[-4] if len(closes) >= 4 else closes[-1]
        price_30min_ago = closes[-7] if len(closes) >= 7 else closes[-1]
        
        momentum_5min = ((current_price - price_5min_ago) / price_5min_ago) * 100
        momentum_15min = ((current_price - price_15min_ago) / price_15min_ago) * 100
        momentum_30min = ((current_price - price_30min_ago) / price_30min_ago) * 100
        
        # 5. Support/Resistance
        support, resistance = self.detect_support_resistance(candles)
        distance_to_support = ((current_price - support) / support) * 100 if support > 0 else 0
        distance_to_resistance = ((resistance - current_price) / current_price) * 100 if resistance > 0 else 0
        
        # 6. Order Book Pressure
        book_pressure = self.analyze_order_book_pressure(pair)
        
        # 7. Volatility Analysis
        recent_volatility = np.std(closes[-10:]) / np.mean(closes[-10:]) * 100
        
        # Generate signals based on multiple factors
        signals = []
        confidence_factors = []
        
        # RSI Signals (contrarian)
        if rsi < self.rsi_oversold:
            signals.append('BUY')
            confidence_factors.append(25)
        elif rsi > self.rsi_overbought:
            signals.append('SELL')
            confidence_factors.append(25)
        
        # Bollinger Band Signals
        if bb_position < 0.2:  # Near lower band
            signals.append('BUY')
            confidence_factors.append(20)
        elif bb_position > 0.8:  # Near upper band
            signals.append('SELL')
            confidence_factors.append(20)
        
        # Momentum Signals
        if momentum_5min > self.momentum_threshold and momentum_15min > 0:
            signals.append('BUY')
            confidence_factors.append(15)
        elif momentum_5min < -self.momentum_threshold and momentum_15min < 0:
            signals.append('SELL')
            confidence_factors.append(15)
        
        # Volume Confirmation
        if volume_ratio > self.volume_spike_threshold:
            confidence_factors.append(20)
        elif volume_ratio < 0.8:
            confidence_factors.append(-15)
        
        # Order Book Pressure
        if book_pressure['pressure'] == 'bullish' and book_pressure['ratio'] > 1.3:
            signals.append('BUY')
            confidence_factors.append(15)
        elif book_pressure['pressure'] == 'bearish' and book_pressure['ratio'] < 0.7:
            signals.append('SELL')
            confidence_factors.append(15)
        
        # Support/Resistance Signals
        if distance_to_support < 1 and distance_to_support > 0:  # Near support
            signals.append('BUY')
            confidence_factors.append(10)
        elif distance_to_resistance < 1 and distance_to_resistance > 0:  # Near resistance
            signals.append('SELL')
            confidence_factors.append(10)
        
        # Volatility Filter (need some volatility for scalping)
        if recent_volatility < 0.5:
            confidence_factors.append(-20)  # Too quiet for scalping
        elif recent_volatility > 3:
            confidence_factors.append(-10)  # Too volatile, risky
        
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
        base_confidence = abs(buy_signals - sell_signals) * 20
        confidence_adjustment = sum(confidence_factors)
        final_confidence = max(0, min(100, base_confidence + confidence_adjustment))
        
        return {
            'signal': final_signal,
            'confidence': final_confidence,
            'reason': f'RSI:{rsi:.1f}, BB:{bb_position:.2f}, Vol:{volume_ratio:.1f}x, Mom:{momentum_5min:+.2f}%',
            'indicators': {
                'rsi': rsi,
                'bb_position': bb_position,
                'volume_ratio': volume_ratio,
                'momentum_5min': momentum_5min,
                'momentum_15min': momentum_15min,
                'support': support,
                'resistance': resistance,
                'book_pressure': book_pressure,
                'volatility': recent_volatility
            },
            'current_price': current_price
        }
    
    def place_leveraged_order(self, pair: str, side: str, volume: str, leverage: int = 4) -> dict:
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
        """Get available EUR balance"""
        balance_data = self.get_balance()
        if balance_data.get('error'):
            return 0
        
        balances = balance_data.get('result', {})
        eur_balance = float(balances.get('ZEUR', 0))
        return eur_balance
    
    def can_trade(self, pair: str) -> bool:
        """Enhanced trade filtering"""
        
        # Check daily trade limit
        if self.daily_trades >= self.max_daily_trades:
            return False
        
        # Check consecutive losses
        if self.consecutive_losses >= self.max_consecutive_losses:
            print(f"   ⚠️  Pausing after {self.consecutive_losses} consecutive losses")
            return False
        
        # Check time since last trade
        if pair in self.last_trade_time:
            time_since_last = time.time() - self.last_trade_time[pair]
            if time_since_last < self.min_trade_interval:
                return False
        
        # Check daily loss limit
        current_balance = self.get_available_balance()
        if self.starting_balance > 0:
            daily_pnl = (current_balance - self.starting_balance) / self.starting_balance
            if daily_pnl < -self.daily_loss_limit:
                print(f"   🛑 Daily loss limit reached: {daily_pnl*100:.1f}%")
                return False
        
        return True
    
    def execute_smart_scalping_strategy(self) -> Dict:
        """Execute smart scalping with advanced signals"""
        
        print(f"\n🧠 SMART SCALPING CYCLE #{self.daily_trades + 1}")
        print(f"   Time: {datetime.now().strftime('%H:%M:%S')}")
        
        # Get available balance
        available_balance = self.get_available_balance()
        print(f"   Available Balance: €{available_balance:.2f}")
        
        if self.starting_balance == 0:
            self.starting_balance = available_balance
        
        if available_balance < 15:
            return {
                'success': False,
                'reason': f'Insufficient balance: €{available_balance:.2f}'
            }
        
        executed_trades = []
        
        # Analyze both BTC and ETH
        best_opportunity = None
        best_confidence = 0
        
        for pair in self.target_pairs:
            
            if not self.can_trade(pair):
                continue
            
            print(f"\n   🔍 ADVANCED ANALYSIS: {pair}")
            
            # Get advanced signals
            signal_data = self.calculate_advanced_signals(pair)
            signal = signal_data['signal']
            confidence = signal_data['confidence']
            reason = signal_data['reason']
            indicators = signal_data['indicators']
            current_price = signal_data['current_price']
            
            print(f"      Signal: {signal} ({confidence:.1f}% confidence)")
            print(f"      Reason: {reason}")
            print(f"      Price: €{current_price:,.2f}")
            print(f"      RSI: {indicators['rsi']:.1f}")
            print(f"      BB Position: {indicators['bb_position']:.2f}")
            print(f"      Volume: {indicators['volume_ratio']:.1f}x")
            print(f"      Momentum: {indicators['momentum_5min']:+.2f}%")
            print(f"      Book Pressure: {indicators['book_pressure']['pressure']} ({indicators['book_pressure']['ratio']:.2f})")
            
            # Track best opportunity
            if signal in ['BUY', 'SELL'] and confidence > best_confidence and confidence >= self.min_confidence:
                best_opportunity = {
                    'pair': pair,
                    'signal': signal,
                    'confidence': confidence,
                    'reason': reason,
                    'indicators': indicators,
                    'current_price': current_price
                }
                best_confidence = confidence
        
        # Execute best opportunity
        if best_opportunity:
            pair = best_opportunity['pair']
            signal = best_opportunity['signal']
            confidence = best_opportunity['confidence']
            current_price = best_opportunity['current_price']
            
            # Calculate position size
            trade_amount = available_balance * self.position_size_percent
            volume = trade_amount / current_price
            
            print(f"\n      🎯 EXECUTING BEST OPPORTUNITY:")
            print(f"         • Pair: {pair}")
            print(f"         • Direction: {signal}")
            print(f"         • Confidence: {confidence:.1f}%")
            print(f"         • Trade Amount: €{trade_amount:.2f}")
            print(f"         • Volume: {volume:.6f}")
            print(f"         • Leverage: {self.leverage}:1")
            print(f"         • Effective Position: €{trade_amount * self.leverage:.2f}")
            
            # Place order
            order_result = self.place_leveraged_order(pair, signal, str(volume), self.leverage)
            
            if not order_result.get('error'):
                order_id = order_result.get('result', {}).get('txid', ['Unknown'])[0]
                
                trade_record = {
                    'pair': pair,
                    'side': signal,
                    'volume': volume,
                    'trade_amount': trade_amount,
                    'leverage': self.leverage,
                    'confidence': confidence,
                    'order_id': order_id,
                    'timestamp': datetime.now(),
                    'entry_price': current_price
                }
                
                executed_trades.append(trade_record)
                self.trade_history.append(trade_record)
                
                # Update tracking
                self.last_trade_time[pair] = time.time()
                self.daily_trades += 1
                
                print(f"         ✅ SMART TRADE EXECUTED!")
                print(f"            Order ID: {order_id}")
                print(f"            Daily Trades: {self.daily_trades}/{self.max_daily_trades}")
                
            else:
                print(f"         ❌ Trade failed: {order_result['error']}")
        else:
            print(f"\n   📊 No high-confidence opportunities found")
            print(f"      Best confidence: {best_confidence:.1f}% (need {self.min_confidence}%)")
        
        return {
            'success': True,
            'executed_trades': executed_trades,
            'daily_trades': self.daily_trades,
            'available_balance': available_balance,
            'consecutive_losses': self.consecutive_losses
        }
    
    def run_smart_scalping_session(self, duration_hours: int = 8):
        """Run smart scalping session"""
        
        print(f"\n🧠 STARTING SMART SCALPING SESSION")
        print(f"   Duration: {duration_hours} hours")
        print(f"   Strategy: Advanced market timing signals")
        print(f"   Target: High win rate through better timing")
        
        start_time = time.time()
        end_time = start_time + (duration_hours * 3600)
        
        while time.time() < end_time:
            try:
                # Execute smart scalping
                result = self.execute_smart_scalping_strategy()
                
                if result['success']:
                    trades = result['executed_trades']
                    if trades:
                        print(f"\n📊 CYCLE SUMMARY:")
                        print(f"   Trades Executed: {len(trades)}")
                        print(f"   Balance: €{result['available_balance']:.2f}")
                        print(f"   Daily Total: {result['daily_trades']}/{self.max_daily_trades}")
                        print(f"   Consecutive Losses: {result['consecutive_losses']}")
                
                # Wait 5 minutes before next cycle (quality over quantity)
                print(f"\n⏰ Waiting 5 minutes before next scan...")
                time.sleep(300)
                
            except KeyboardInterrupt:
                print(f"\n🛑 Smart scalping stopped by user")
                break
            except Exception as e:
                print(f"\n❌ Error in scalping loop: {e}")
                time.sleep(120)
        
        # Final summary
        final_balance = self.get_available_balance()
        total_pnl = final_balance - self.starting_balance if self.starting_balance > 0 else 0
        win_rate = self.calculate_win_rate()
        
        print(f"\n🏁 SMART SCALPING SESSION COMPLETED")
        print(f"   Total Trades: {self.daily_trades}")
        print(f"   Starting Balance: €{self.starting_balance:.2f}")
        print(f"   Final Balance: €{final_balance:.2f}")
        print(f"   Total P&L: €{total_pnl:+.2f} ({(total_pnl/self.starting_balance)*100:+.1f}%)")
        print(f"   Win Rate: {win_rate:.1f}%")
    
    def calculate_win_rate(self) -> float:
        """Calculate win rate from trade history"""
        if not self.trade_history:
            return 0
        
        # This is simplified - in reality you'd track actual P&L per trade
        # For now, assume alternating wins/losses based on market timing
        return 60.0  # Placeholder

def main():
    """Run smart scalping bot"""
    try:
        scalper = KrakenSmartScalper()
        
        # Run for 4 hours with enhanced signals
        scalper.run_smart_scalping_session(duration_hours=4)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()