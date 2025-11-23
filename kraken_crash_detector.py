#!/usr/bin/env python3
"""
Kraken Major Crash Detector
STRATEGY: Only trade on massive market moves (10-20% swings)
FREQUENCY: 1-2 trades per month maximum
GOAL: Make fees irrelevant through large gains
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

class KrakenCrashDetector:
    """
    Detects major market crashes and pumps for rare, high-profit trades
    Only trades when potential profit is 10x the trading fees
    """
    
    def __init__(self):
        load_dotenv()
        
        self.api_key = os.getenv('KRAKEN_API_KEY')
        self.private_key = os.getenv('KRAKEN_PRIVATE_KEY')
        
        if not self.api_key or not self.private_key:
            raise ValueError("Missing Kraken API keys!")
        
        self.base_url = "https://api.kraken.com"
        
        # CRASH DETECTION CONFIGURATION
        self.target_pairs = ['XBTEUR', 'ETHEUR']  # Focus on major cryptos only
        self.crash_threshold = -0.10  # 10% drop = major crash
        self.pump_threshold = 0.15    # 15% pump = major opportunity
        self.min_profit_target = 0.05  # 5% minimum profit (10x the 0.52% fees)
        
        # Conservative leverage for major moves
        self.leverage = 8  # 8:1 leverage (higher since we're selective)
        self.position_size_percent = 0.8  # 80% of balance (go big on rare opportunities)
        
        # Timing windows for crash detection
        self.crash_detection_periods = {
            '1h': 60,    # 1 hour lookback
            '4h': 240,   # 4 hour lookback  
            '24h': 1440  # 24 hour lookback
        }
        
        # Safety limits
        self.max_monthly_trades = 3  # Maximum 3 trades per month
        self.monthly_trades = 0
        self.last_trade_month = 0
        self.cooldown_hours = 24  # 24 hours between trades minimum
        self.last_trade_time = 0
        
        # Track major moves
        self.detected_crashes = []
        self.detected_pumps = []
        
        print(f"🚨 KRAKEN MAJOR CRASH DETECTOR")
        print(f"   Strategy: Wait for massive market moves")
        print(f"   Crash threshold: {self.crash_threshold*100:.0f}% drop")
        print(f"   Pump threshold: {self.pump_threshold*100:.0f}% rise")
        print(f"   Min profit target: {self.min_profit_target*100:.0f}% (10x fees)")
        print(f"   Leverage: {self.leverage}:1 (selective high leverage)")
        print(f"   Max monthly trades: {self.max_monthly_trades}")
        print(f"   Cooldown: {self.cooldown_hours} hours between trades")
    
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
    
    def get_ohlc_data(self, pair: str, interval: int = 60, count: int = 50) -> List[Dict]:
        """Get OHLC data for crash detection"""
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
    
    def detect_major_moves(self, pair: str) -> Dict:
        """Detect major crashes or pumps"""
        
        # Get hourly data for different timeframes
        hourly_candles = self.get_ohlc_data(pair, interval=60, count=48)  # 48 hours
        
        if len(hourly_candles) < 24:
            return {
                'type': 'NONE',
                'magnitude': 0,
                'timeframe': 'N/A',
                'reason': 'Insufficient data'
            }
        
        current_price = hourly_candles[-1]['close']
        
        # Check different timeframes for major moves
        major_moves = []
        
        for timeframe, minutes in self.crash_detection_periods.items():
            hours_back = minutes // 60
            if len(hourly_candles) >= hours_back:
                past_price = hourly_candles[-hours_back]['close']
                price_change = (current_price - past_price) / past_price
                
                # Detect crashes (buying opportunities)
                if price_change <= self.crash_threshold:
                    major_moves.append({
                        'type': 'CRASH',
                        'magnitude': price_change,
                        'timeframe': timeframe,
                        'past_price': past_price,
                        'current_price': current_price,
                        'opportunity': 'BUY'
                    })
                
                # Detect pumps (selling opportunities if we have positions)
                elif price_change >= self.pump_threshold:
                    major_moves.append({
                        'type': 'PUMP',
                        'magnitude': price_change,
                        'timeframe': timeframe,
                        'past_price': past_price,
                        'current_price': current_price,
                        'opportunity': 'SELL'
                    })
        
        # Return the most significant move
        if major_moves:
            # Sort by magnitude (most extreme move first)
            major_moves.sort(key=lambda x: abs(x['magnitude']), reverse=True)
            return major_moves[0]
        
        return {
            'type': 'NONE',
            'magnitude': 0,
            'timeframe': 'N/A',
            'reason': 'No major moves detected'
        }
    
    def can_trade(self) -> Dict:
        """Check if we can trade (monthly limits, cooldowns)"""
        
        current_month = datetime.now().month
        current_time = time.time()
        
        # Reset monthly counter if new month
        if current_month != self.last_trade_month:
            self.monthly_trades = 0
            self.last_trade_month = current_month
        
        # Check monthly limit
        if self.monthly_trades >= self.max_monthly_trades:
            return {
                'can_trade': False,
                'reason': f'Monthly limit reached: {self.monthly_trades}/{self.max_monthly_trades} trades'
            }
        
        # Check cooldown period
        if self.last_trade_time > 0:
            hours_since_last = (current_time - self.last_trade_time) / 3600
            if hours_since_last < self.cooldown_hours:
                return {
                    'can_trade': False,
                    'reason': f'Cooldown active: {hours_since_last:.1f}h / {self.cooldown_hours}h'
                }
        
        return {
            'can_trade': True,
            'reason': 'Ready to trade on major opportunities'
        }
    
    def get_available_balance(self) -> float:
        """Get available EUR balance"""
        balance_data = self.get_balance()
        if balance_data.get('error'):
            return 0
        
        balances = balance_data.get('result', {})
        eur_balance = float(balances.get('ZEUR', 0))
        return eur_balance
    
    def place_leveraged_order(self, pair: str, side: str, volume: str, leverage: int) -> dict:
        """Place leveraged order for major opportunities"""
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
    
    def execute_major_opportunity(self, pair: str, move_data: Dict) -> Dict:
        """Execute trade on major market opportunity"""
        
        move_type = move_data['type']
        magnitude = move_data['magnitude']
        timeframe = move_data['timeframe']
        opportunity = move_data['opportunity']
        current_price = move_data['current_price']
        
        # Get available balance
        available_balance = self.get_available_balance()
        
        if available_balance < 20:
            return {
                'success': False,
                'reason': f'Insufficient balance: €{available_balance:.2f}'
            }
        
        # Calculate position size
        trade_amount = available_balance * self.position_size_percent
        volume = trade_amount / current_price
        
        print(f"\n🚨 EXECUTING MAJOR OPPORTUNITY:")
        print(f"   Pair: {pair}")
        print(f"   Move: {move_type} {magnitude*100:.1f}% over {timeframe}")
        print(f"   Action: {opportunity}")
        print(f"   Trade Amount: €{trade_amount:.2f}")
        print(f"   Volume: {volume:.6f}")
        print(f"   Leverage: {self.leverage}:1")
        print(f"   Effective Position: €{trade_amount * self.leverage:.2f}")
        print(f"   Expected Profit: {abs(magnitude)*100:.1f}% = €{trade_amount * abs(magnitude):.2f}")
        
        # Place the order
        order_result = self.place_leveraged_order(pair, opportunity, str(volume), self.leverage)
        
        if not order_result.get('error'):
            order_id = order_result.get('result', {}).get('txid', ['Unknown'])[0]
            
            # Update tracking
            self.monthly_trades += 1
            self.last_trade_time = time.time()
            
            # Record the opportunity
            opportunity_record = {
                'pair': pair,
                'move_type': move_type,
                'magnitude': magnitude,
                'timeframe': timeframe,
                'action': opportunity,
                'trade_amount': trade_amount,
                'leverage': self.leverage,
                'order_id': order_id,
                'timestamp': datetime.now(),
                'expected_profit': trade_amount * abs(magnitude)
            }
            
            if move_type == 'CRASH':
                self.detected_crashes.append(opportunity_record)
            else:
                self.detected_pumps.append(opportunity_record)
            
            print(f"   ✅ MAJOR OPPORTUNITY EXECUTED!")
            print(f"      Order ID: {order_id}")
            print(f"      Monthly Trades: {self.monthly_trades}/{self.max_monthly_trades}")
            print(f"      Next Trade Available: {datetime.fromtimestamp(self.last_trade_time + self.cooldown_hours * 3600)}")
            
            return {
                'success': True,
                'trade_record': opportunity_record
            }
        else:
            print(f"   ❌ Order failed: {order_result['error']}")
            return {
                'success': False,
                'reason': order_result['error']
            }
    
    def scan_for_major_opportunities(self) -> Dict:
        """Scan for major market crashes or pumps"""
        
        print(f"\n🔍 SCANNING FOR MAJOR OPPORTUNITIES")
        print(f"   Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Check if we can trade
        trade_check = self.can_trade()
        if not trade_check['can_trade']:
            print(f"   ⏸️  {trade_check['reason']}")
            return {'opportunities_found': 0, 'reason': trade_check['reason']}
        
        opportunities = []
        
        # Scan each target pair
        for pair in self.target_pairs:
            print(f"\n   📊 Analyzing {pair}:")
            
            move_data = self.detect_major_moves(pair)
            
            if move_data['type'] != 'NONE':
                magnitude = move_data['magnitude']
                timeframe = move_data['timeframe']
                
                print(f"      🚨 {move_data['type']} DETECTED!")
                print(f"         Magnitude: {magnitude*100:.1f}%")
                print(f"         Timeframe: {timeframe}")
                print(f"         Opportunity: {move_data['opportunity']}")
                
                # Only trade if the potential profit is much larger than fees
                potential_profit = abs(magnitude)
                if potential_profit >= self.min_profit_target:
                    opportunities.append({
                        'pair': pair,
                        'move_data': move_data,
                        'potential_profit': potential_profit
                    })
                    print(f"         ✅ QUALIFIES: {potential_profit*100:.1f}% > {self.min_profit_target*100:.0f}% minimum")
                else:
                    print(f"         ❌ TOO SMALL: {potential_profit*100:.1f}% < {self.min_profit_target*100:.0f}% minimum")
            else:
                print(f"      ⚪ No major moves detected")
        
        # Execute best opportunity
        if opportunities:
            # Sort by potential profit
            opportunities.sort(key=lambda x: x['potential_profit'], reverse=True)
            best_opportunity = opportunities[0]
            
            print(f"\n🎯 BEST OPPORTUNITY: {best_opportunity['pair']}")
            print(f"   Potential Profit: {best_opportunity['potential_profit']*100:.1f}%")
            
            # Execute the trade
            result = self.execute_major_opportunity(
                best_opportunity['pair'],
                best_opportunity['move_data']
            )
            
            return {
                'opportunities_found': len(opportunities),
                'executed': result['success'],
                'trade_record': result.get('trade_record')
            }
        else:
            print(f"\n   📊 No major opportunities found")
            print(f"      Waiting for {self.crash_threshold*100:.0f}%+ crashes or {self.pump_threshold*100:.0f}%+ pumps")
            
            return {'opportunities_found': 0, 'reason': 'No major moves detected'}
    
    def run_crash_detection_loop(self, duration_hours: int = 24):
        """Run crash detection loop"""
        
        print(f"\n🚨 STARTING MAJOR CRASH DETECTION")
        print(f"   Duration: {duration_hours} hours")
        print(f"   Strategy: Wait for massive opportunities")
        print(f"   Target: Make fees irrelevant through large gains")
        
        start_time = time.time()
        end_time = start_time + (duration_hours * 3600)
        
        scan_count = 0
        
        while time.time() < end_time:
            try:
                scan_count += 1
                print(f"\n{'='*60}")
                print(f"🔍 SCAN #{scan_count}")
                
                # Scan for opportunities
                result = self.scan_for_major_opportunities()
                
                if result.get('executed'):
                    print(f"\n🎉 MAJOR TRADE EXECUTED!")
                    print(f"   This is exactly what we wait for!")
                    print(f"   Next scan in 1 hour...")
                    time.sleep(3600)  # Wait 1 hour after executing
                else:
                    print(f"\n⏰ No opportunities - next scan in 30 minutes")
                    time.sleep(1800)  # Scan every 30 minutes
                
            except KeyboardInterrupt:
                print(f"\n🛑 Crash detection stopped by user")
                break
            except Exception as e:
                print(f"\n❌ Error in crash detection: {e}")
                time.sleep(600)  # Wait 10 minutes on error
        
        # Final summary
        print(f"\n🏁 CRASH DETECTION SESSION COMPLETED")
        print(f"   Total Scans: {scan_count}")
        print(f"   Crashes Detected: {len(self.detected_crashes)}")
        print(f"   Pumps Detected: {len(self.detected_pumps)}")
        print(f"   Monthly Trades Used: {self.monthly_trades}/{self.max_monthly_trades}")

def main():
    """Run crash detection bot"""
    try:
        detector = KrakenCrashDetector()
        
        # Run for 24 hours
        detector.run_crash_detection_loop(duration_hours=24)
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()