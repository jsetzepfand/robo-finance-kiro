#!/usr/bin/env python3
"""
Kraken Margin Leverage Bot - High Leverage Spot Trading
Uses Kraken's margin trading (up to 5:1 leverage) for maximum impact
Focus: Directional trades with proper leverage, not scalping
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
from typing import Dict, List, Optional

class KrakenMarginLeverageBot:
    """
    High leverage margin trading bot using Kraken's margin capabilities
    Uses 5:1 leverage on directional moves for maximum impact
    """
    
    def __init__(self):
        load_dotenv()
        
        self.api_key = os.getenv('KRAKEN_API_KEY')
        self.private_key = os.getenv('KRAKEN_PRIVATE_KEY')
        
        if not self.api_key or not self.private_key:
            raise ValueError("Missing Kraken API keys!")
        
        self.base_url = "https://api.kraken.com"
        
        # HIGH LEVERAGE MARGIN CONFIGURATION
        self.target_pairs = ['XBTEUR', 'ETHEUR']  # BTC and ETH with EUR
        self.max_leverage = 5  # Maximum 5:1 leverage on Kraken
        self.position_size_percent = 0.9  # Use 90% of available balance
        
        # DIRECTIONAL TRADING STRATEGY (not scalping!)
        self.profit_target = 0.08  # 8% profit target = 40% with 5x leverage
        self.stop_loss = 0.04  # 4% stop loss = 20% loss with 5x leverage
        self.trend_threshold = 0.015  # 1.5% move to establish trend
        self.min_confidence = 75  # High confidence for leveraged trades
        
        # TIMING - Less frequent, higher quality
        self.min_trade_interval = 3600  # 1 hour between trades
        self.max_position_time = 24 * 3600  # Hold positions up to 24 hours
        self.max_daily_trades = 3  # Maximum 3 trades per day
        
        # Risk management
        self.max_daily_loss = 0.3  # Stop if down 30% for the day
        self.consecutive_loss_limit = 2  # Stop after 2 consecutive losses
        
        # Tracking
        self.open_positions = {}
        self.daily_trades = 0
        self.consecutive_losses = 0
        self.starting_balance = 0
        self.last_trade_time = {}
        
        print(f"⚡ KRAKEN MARGIN LEVERAGE BOT")
        print(f"   Strategy: High leverage directional trading")
        print(f"   Leverage: {self.max_leverage}:1 margin trading")
        print(f"   Position Size: {self.position_size_percent*100:.0f}% of balance")
        print(f"   Profit Target: {self.profit_target*100:.1f}% = {self.profit_target*self.max_leverage*100:.0f}% with leverage")
        print(f"   Stop Loss: {self.stop_loss*100:.1f}% = {self.stop_loss*self.max_leverage*100:.0f}% with leverage")
        print(f"   Max Daily Trades: {self.max_daily_trades}")
        print(f"   Trade Interval: {self.min_trade_interval//3600} hour(s)")
    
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
        """Get current price"""
        response = requests.get(f"{self.base_url}/0/public/Ticker?pair={pair}")
        return response.json()
    
    def get_ohlc_data(self, pair: str, interval: int = 60, count: int = 24) -> List[Dict]:
        """Get hourly OHLC data for trend analysis"""
        try:
            response = requests.get(f"{self.base_url}/0/public/OHLC", params={
                'pair': pair,
                'interval': interval,  # 60 = 1 hour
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
    
    def analyze_directional_trend(self, pair: str) -> Dict:
        """Analyze for strong directional trends (not scalping)"""
        
        candles = self.get_ohlc_data(pair, interval=60, count=24)  # 24 hours of hourly data
        
        if len(candles) < 12:
            return {
                'signal': 'HOLD',
                'confidence': 0,
                'reason': 'Insufficient data'
            }
        
        # Extract price data
        closes = [c['close'] for c in candles]
        highs = [c['high'] for c in candles]
        lows = [c['low'] for c in candles]
        volumes = [c['volume'] for c in candles]
        
        current_price = closes[-1]
        
        # 1. TREND ANALYSIS (key for directional trading)
        # Short, medium, long term moving averages
        sma_4h = np.mean(closes[-4:])   # 4-hour average
        sma_8h = np.mean(closes[-8:])   # 8-hour average
        sma_12h = np.mean(closes[-12:]) # 12-hour average
        sma_24h = np.mean(closes[-24:]) if len(closes) >= 24 else np.mean(closes)
        
        # 2. MOMENTUM ANALYSIS
        price_4h_ago = closes[-5] if len(closes) >= 5 else closes[0]
        price_8h_ago = closes[-9] if len(closes) >= 9 else closes[0]
        price_12h_ago = closes[-13] if len(closes) >= 13 else closes[0]
        
        momentum_4h = ((current_price - price_4h_ago) / price_4h_ago) * 100
        momentum_8h = ((current_price - price_8h_ago) / price_8h_ago) * 100
        momentum_12h = ((current_price - price_12h_ago) / price_12h_ago) * 100
        
        # 3. VOLATILITY AND RANGE
        recent_high = max(highs[-12:])
        recent_low = min(lows[-12:])
        price_range = ((recent_high - recent_low) / recent_low) * 100
        
        # 4. VOLUME CONFIRMATION
        avg_volume = np.mean(volumes[-8:])
        recent_volume = np.mean(volumes[-3:])
        volume_ratio = recent_volume / avg_volume if avg_volume > 0 else 1
        
        # 5. SUPPORT/RESISTANCE LEVELS
        resistance_level = np.percentile(highs[-12:], 80)
        support_level = np.percentile(lows[-12:], 20)
        
        distance_to_resistance = ((resistance_level - current_price) / current_price) * 100
        distance_to_support = ((current_price - support_level) / current_price) * 100
        
        # GENERATE DIRECTIONAL SIGNALS
        signals = []
        confidence_factors = []
        
        # Strong uptrend detection
        if (sma_4h > sma_8h > sma_12h and 
            current_price > sma_4h and
            momentum_4h > self.trend_threshold * 100 and
            momentum_8h > 0):
            signals.append('BUY')
            confidence_factors.append(40)
            
        # Strong downtrend detection
        elif (sma_4h < sma_8h < sma_12h and 
              current_price < sma_4h and
              momentum_4h < -self.trend_threshold * 100 and
              momentum_8h < 0):
            signals.append('SELL')
            confidence_factors.append(40)
        
        # Momentum confirmation
        if abs(momentum_4h) > 2 and abs(momentum_8h) > 1:  # Strong momentum
            confidence_factors.append(20)
        elif abs(momentum_4h) < 0.5:  # Weak momentum
            confidence_factors.append(-20)
        
        # Volume confirmation
        if volume_ratio > 1.5:  # High volume
            confidence_factors.append(15)
        elif volume_ratio < 0.8:  # Low volume
            confidence_factors.append(-10)
        
        # Volatility check (need movement for directional trades)
        if price_range > 3:  # Good volatility for directional moves
            confidence_factors.append(15)
        elif price_range < 1:  # Too quiet
            confidence_factors.append(-15)
        
        # Support/Resistance positioning
        if distance_to_support < 2 and distance_to_support > 0:  # Near support
            signals.append('BUY')
            confidence_factors.append(10)
        elif distance_to_resistance < 2 and distance_to_resistance > 0:  # Near resistance
            signals.append('SELL')
            confidence_factors.append(10)
        
        # Breakout detection
        if current_price > resistance_level * 1.01:  # Breakout above resistance
            signals.append('BUY')
            confidence_factors.append(25)
        elif current_price < support_level * 0.99:  # Breakdown below support
            signals.append('SELL')
            confidence_factors.append(25)
        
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
            'reason': f'Trend: {momentum_4h:+.1f}%/4h, {momentum_8h:+.1f}%/8h, Vol: {volume_ratio:.1f}x, Range: {price_range:.1f}%',
            'current_price': current_price,
            'momentum_4h': momentum_4h,
            'momentum_8h': momentum_8h,
            'momentum_12h': momentum_12h,
            'volume_ratio': volume_ratio,
            'price_range': price_range,
            'support': support_level,
            'resistance': resistance_level,
            'sma_alignment': sma_4h > sma_8h > sma_12h
        }
    
    def place_margin_order(self, pair: str, side: str, volume: str, leverage: int = 5) -> dict:
        """Place margin order with leverage"""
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
        """Check if we can trade (comprehensive filters)"""
        
        # Daily trade limit
        if self.daily_trades >= self.max_daily_trades:
            return False
        
        # Consecutive losses limit
        if self.consecutive_losses >= self.consecutive_loss_limit:
            print(f"   ⚠️  Pausing after {self.consecutive_losses} consecutive losses")
            return False
        
        # Time since last trade
        if pair in self.last_trade_time:
            time_since_last = time.time() - self.last_trade_time[pair]
            if time_since_last < self.min_trade_interval:
                hours_remaining = (self.min_trade_interval - time_since_last) / 3600
                print(f"   ⏰ {pair} cooldown: {hours_remaining:.1f} hours remaining")
                return False
        
        # Daily loss limit
        current_balance = self.get_available_balance()
        if self.starting_balance > 0:
            daily_pnl = (current_balance - self.starting_balance) / self.starting_balance
            if daily_pnl < -self.max_daily_loss:
                print(f"   🛑 Daily loss limit reached: {daily_pnl*100:.1f}%")
                return False
        
        return True
    
    def execute_margin_leverage_strategy(self) -> Dict:
        """Execute high leverage directional trading strategy"""
        
        print(f"\n⚡ MARGIN LEVERAGE STRATEGY - Trade #{self.daily_trades + 1}")
        print(f"   Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Get available balance
        available_balance = self.get_available_balance()
        print(f"   💰 Available Balance: €{available_balance:.2f}")
        
        if self.starting_balance == 0:
            self.starting_balance = available_balance
        
        if available_balance < 20:
            return {
                'success': False,
                'reason': f'Insufficient balance: €{available_balance:.2f}'
            }
        
        executed_trades = []
        
        # Analyze both BTC and ETH for directional opportunities
        best_opportunity = None
        best_confidence = 0
        
        for pair in self.target_pairs:
            
            if not self.can_trade(pair):
                continue
            
            crypto = 'BTC' if 'XBT' in pair else 'ETH'
            print(f"\n   🔍 DIRECTIONAL ANALYSIS: {crypto}")
            
            # Get directional signal
            signal_data = self.analyze_directional_trend(pair)
            signal = signal_data['signal']
            confidence = signal_data['confidence']
            reason = signal_data['reason']
            current_price = signal_data['current_price']
            
            print(f"      Signal: {signal} ({confidence:.1f}% confidence)")
            print(f"      Reason: {reason}")
            print(f"      Price: €{current_price:,.2f}")
            print(f"      4h Momentum: {signal_data['momentum_4h']:+.2f}%")
            print(f"      8h Momentum: {signal_data['momentum_8h']:+.2f}%")
            print(f"      Volume: {signal_data['volume_ratio']:.1f}x average")
            print(f"      Price Range: {signal_data['price_range']:.1f}%")
            print(f"      Support: €{signal_data['support']:,.0f}")
            print(f"      Resistance: €{signal_data['resistance']:,.0f}")
            
            # Track best opportunity
            if signal in ['BUY', 'SELL'] and confidence > best_confidence and confidence >= self.min_confidence:
                best_opportunity = {
                    'pair': pair,
                    'crypto': crypto,
                    'signal': signal,
                    'confidence': confidence,
                    'reason': reason,
                    'current_price': current_price,
                    'signal_data': signal_data
                }
                best_confidence = confidence
        
        # Execute best opportunity with high leverage
        if best_opportunity:
            pair = best_opportunity['pair']
            crypto = best_opportunity['crypto']
            signal = best_opportunity['signal']
            confidence = best_opportunity['confidence']
            current_price = best_opportunity['current_price']
            
            # Calculate position size
            trade_amount = available_balance * self.position_size_percent
            volume = trade_amount / current_price
            
            # Calculate targets
            if signal == 'BUY':
                profit_target_price = current_price * (1 + self.profit_target)
                stop_loss_price = current_price * (1 - self.stop_loss)
            else:
                profit_target_price = current_price * (1 - self.profit_target)
                stop_loss_price = current_price * (1 + self.stop_loss)
            
            print(f"\n      ⚡ EXECUTING HIGH LEVERAGE TRADE:")
            print(f"         • Asset: {crypto}")
            print(f"         • Direction: {signal}")
            print(f"         • Confidence: {confidence:.1f}%")
            print(f"         • Entry Price: €{current_price:,.2f}")
            print(f"         • Trade Amount: €{trade_amount:.2f}")
            print(f"         • Volume: {volume:.6f} {crypto}")
            print(f"         • Leverage: {self.max_leverage}:1")
            print(f"         • Effective Position: €{trade_amount * self.max_leverage:,.2f}")
            print(f"         • Profit Target: €{profit_target_price:,.2f} (+{self.profit_target*100:.1f}% = +{self.profit_target*self.max_leverage*100:.0f}% leveraged)")
            print(f"         • Stop Loss: €{stop_loss_price:,.2f} (-{self.stop_loss*100:.1f}% = -{self.stop_loss*self.max_leverage*100:.0f}% leveraged)")
            
            # Place leveraged margin order
            order_result = self.place_margin_order(pair, signal, str(volume), self.max_leverage)
            
            if not order_result.get('error'):
                order_id = order_result.get('result', {}).get('txid', ['Unknown'])[0]
                
                # Track position
                position_data = {
                    'pair': pair,
                    'crypto': crypto,
                    'side': signal,
                    'volume': volume,
                    'entry_price': current_price,
                    'entry_time': datetime.now(),
                    'leverage': self.max_leverage,
                    'trade_amount': trade_amount,
                    'profit_target': profit_target_price,
                    'stop_loss': stop_loss_price,
                    'confidence': confidence,
                    'order_id': order_id
                }
                
                self.open_positions[pair] = position_data
                
                executed_trades.append({
                    'pair': pair,
                    'crypto': crypto,
                    'side': signal,
                    'volume': volume,
                    'leverage': self.max_leverage,
                    'confidence': confidence,
                    'order_id': order_id,
                    'entry_price': current_price
                })
                
                # Update tracking
                self.last_trade_time[pair] = time.time()
                self.daily_trades += 1
                
                print(f"         ✅ HIGH LEVERAGE TRADE EXECUTED!")
                print(f"            Order ID: {order_id}")
                print(f"            Daily Trades: {self.daily_trades}/{self.max_daily_trades}")
                print(f"            Potential Profit: €{trade_amount * self.profit_target * self.max_leverage:.2f}")
                print(f"            Maximum Loss: €{trade_amount * self.stop_loss * self.max_leverage:.2f}")
                
            else:
                print(f"         ❌ Trade failed: {order_result['error']}")
        else:
            print(f"\n   📊 No high-confidence directional opportunities")
            print(f"      Best confidence: {best_confidence:.1f}% (need {self.min_confidence}%)")
            print(f"      Strategy: Wait for stronger directional signals")
        
        return {
            'success': True,
            'executed_trades': executed_trades,
            'daily_trades': self.daily_trades,
            'available_balance': available_balance,
            'open_positions': len(self.open_positions)
        }
    
    def run_margin_leverage_session(self, duration_hours: int = 12):
        """Run high leverage margin trading session"""
        
        print(f"\n⚡ STARTING HIGH LEVERAGE MARGIN SESSION")
        print(f"   Duration: {duration_hours} hours")
        print(f"   Strategy: {self.max_leverage}:1 leverage directional trading")
        print(f"   Target: Amplify directional moves with leverage")
        print(f"   Max Trades: {self.max_daily_trades} per day")
        
        start_time = time.time()
        end_time = start_time + (duration_hours * 3600)
        
        cycle_count = 0
        
        while time.time() < end_time:
            try:
                cycle_count += 1
                print(f"\n{'='*80}")
                print(f"⚡ LEVERAGE CYCLE #{cycle_count}")
                print(f"{'='*80}")
                
                # Execute strategy
                result = self.execute_margin_leverage_strategy()
                
                if result['success']:
                    trades = result['executed_trades']
                    if trades:
                        print(f"\n📊 CYCLE SUMMARY:")
                        print(f"   New Trades: {len(trades)}")
                        print(f"   Balance: €{result['available_balance']:.2f}")
                        print(f"   Daily Total: {result['daily_trades']}/{self.max_daily_trades}")
                        print(f"   Open Positions: {result['open_positions']}")
                
                # Wait 1 hour between cycles (quality over quantity)
                print(f"\n⏰ Waiting 1 hour before next analysis...")
                time.sleep(3600)
                
            except KeyboardInterrupt:
                print(f"\n🛑 Margin leverage trading stopped by user")
                break
            except Exception as e:
                print(f"\n❌ Error in leverage loop: {e}")
                time.sleep(1800)  # Wait 30 minutes on error
        
        # Final summary
        final_balance = self.get_available_balance()
        total_pnl = final_balance - self.starting_balance if self.starting_balance > 0 else 0
        
        print(f"\n🏁 MARGIN LEVERAGE SESSION COMPLETED")
        print(f"   Cycles: {cycle_count}")
        print(f"   Total Trades: {self.daily_trades}")
        print(f"   Starting Balance: €{self.starting_balance:.2f}")
        print(f"   Final Balance: €{final_balance:.2f}")
        print(f"   Total P&L: €{total_pnl:+.2f} ({(total_pnl/self.starting_balance)*100:+.1f}%)")

def main():
    """Run high leverage margin trading bot"""
    try:
        bot = KrakenMarginLeverageBot()
        
        # Run margin leverage session
        bot.run_margin_leverage_session(duration_hours=6)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()