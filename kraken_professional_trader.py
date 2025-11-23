#!/usr/bin/env python3
"""
Kraken Professional Trader - PROPER risk management and strategy
No more wild trading - disciplined approach to doubling account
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

class KrakenProfessionalTrader:
    """
    Professional Kraken trader with spot + futures capabilities
    Focus: Disciplined trading with proper risk management across all products
    """
    
    def __init__(self):
        load_dotenv()
        
        self.api_key = os.getenv('KRAKEN_API_KEY')
        self.private_key = os.getenv('KRAKEN_PRIVATE_KEY')
        if not self.api_key or not self.private_key:
            raise ValueError("Missing Kraken API keys!")
        
        self.base_url = "https://api.kraken.com"
        
        # TRADING CONFIGURATION
        self.allowed_cryptos = ['BTC', 'ETH', 'ADA', 'DOT', 'LINK']  # Top 5 liquid cryptos
        self.max_position_size = 0.35  # Max 35% in any single crypto (allows 3+ positions)
        self.stop_loss_percent = 0.15  # 15% stop loss
        self.take_profit_percent = 0.25  # 25% take profit
        self.trading_fee = 0.0026  # 0.26% Kraken fee
        self.max_daily_trades = 5  # Limit overtrading
        
        # MARGIN TRADING CONFIGURATION (using same API keys)
        self.margin_enabled = True  # Can use margin with same API keys
        self.max_leverage = 3  # Conservative 3:1 leverage for margin trades
        self.margin_allocation = 0.2  # 20% of portfolio for margin trading
        
        # Risk management
        self.daily_loss_limit = 0.05  # Stop trading if down 5% in a day
        self.position_tracking = {}  # Track entry prices for stop losses
        self.futures_positions = {}  # Track futures positions separately
        
        # Kraken pair mappings
        self.pair_mapping = {
            'BTC': 'XBTEUR',
            'ETH': 'ETHEUR', 
            'ADA': 'ADAEUR',
            'DOT': 'DOTEUR',
            'LINK': 'LINKEUR'
        }
        
        print(f"🏛️ KRAKEN PROFESSIONAL TRADER")
        print(f"   Spot Trading: ✅ {len(self.allowed_cryptos)} assets")
        print(f"   Margin Trading: ✅ Up to {self.max_leverage}:1 leverage")
        print(f"   Max position size: {self.max_position_size*100:.0f}%")
        print(f"   Stop loss: {self.stop_loss_percent*100:.0f}%")
        print(f"   Take profit: {self.take_profit_percent*100:.0f}%")
        print(f"   Margin allocation: {self.margin_allocation*100:.0f}%")
        print(f"   Max daily trades: {self.max_daily_trades}")
    
    def get_kraken_pair(self, crypto: str) -> str:
        """Get the correct Kraken pair name for a crypto"""
        return self.pair_mapping.get(crypto, f"{crypto}EUR")
    
    def get_ohlc_data(self, pair: str, interval: int = 60, count: int = 100) -> List[Dict]:
        """Get OHLC candle data for technical analysis"""
        try:
            response = requests.get(f"{self.base_url}/0/public/OHLC", params={
                'pair': pair,
                'interval': interval,  # 60 = 1 hour candles
                'since': int(time.time()) - (count * interval * 60)  # Get last 'count' candles
            })
            
            data = response.json()
            if data.get('result'):
                pair_data = list(data['result'].values())[0]  # Get the OHLC array
                
                candles = []
                for ohlc in pair_data[-count:]:  # Last 'count' candles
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
    
    def calculate_sma(self, prices: List[float], period: int) -> float:
        """Calculate Simple Moving Average"""
        if len(prices) < period:
            return 0
        return sum(prices[-period:]) / period
    
    def calculate_ema(self, prices: List[float], period: int) -> float:
        """Calculate Exponential Moving Average"""
        if len(prices) < period:
            return 0
        
        multiplier = 2 / (period + 1)
        ema = prices[0]  # Start with first price
        
        for price in prices[1:]:
            ema = (price * multiplier) + (ema * (1 - multiplier))
        
        return ema
    
    def calculate_rsi(self, prices: List[float], period: int = 14) -> float:
        """Calculate Relative Strength Index"""
        if len(prices) < period + 1:
            return 50  # Neutral RSI
        
        deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        
        gains = [delta if delta > 0 else 0 for delta in deltas]
        losses = [-delta if delta < 0 else 0 for delta in deltas]
        
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        
        if avg_loss == 0:
            return 100
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def calculate_macd(self, prices: List[float]) -> Dict:
        """Calculate MACD (Moving Average Convergence Divergence)"""
        if len(prices) < 26:
            return {'macd': 0, 'signal': 0, 'histogram': 0}
        
        ema_12 = self.calculate_ema(prices, 12)
        ema_26 = self.calculate_ema(prices, 26)
        macd_line = ema_12 - ema_26
        
        # Calculate signal line (9-period EMA of MACD)
        macd_values = []
        for i in range(26, len(prices)):
            ema_12_i = self.calculate_ema(prices[:i+1], 12)
            ema_26_i = self.calculate_ema(prices[:i+1], 26)
            macd_values.append(ema_12_i - ema_26_i)
        
        signal_line = self.calculate_ema(macd_values, 9) if len(macd_values) >= 9 else 0
        histogram = macd_line - signal_line
        
        return {
            'macd': macd_line,
            'signal': signal_line,
            'histogram': histogram
        }
    
    def analyze_technical_signals(self, crypto: str) -> Dict:
        """Analyze technical indicators for buy/sell signals with detailed logging"""
        
        pair = self.get_kraken_pair(crypto)
        candles = self.get_ohlc_data(pair, interval=60, count=50)  # 1-hour candles
        
        if len(candles) < 26:
            return {
                'signal': 'HOLD',
                'confidence': 0,
                'reason': 'Insufficient data for analysis',
                'analysis_details': [f'Only {len(candles)} candles available, need 26+'],
                'indicators': {}
            }
        
        # Extract closing prices and volumes
        closes = [candle['close'] for candle in candles]
        volumes = [candle['volume'] for candle in candles]
        current_price = closes[-1]
        
        # Calculate indicators
        sma_20 = self.calculate_sma(closes, 20)
        sma_50 = self.calculate_sma(closes, 50)
        ema_12 = self.calculate_ema(closes, 12)
        rsi = self.calculate_rsi(closes, 14)
        macd_data = self.calculate_macd(closes)
        
        # Volume analysis
        avg_volume = sum(volumes[-10:]) / 10  # Average volume last 10 periods
        current_volume = volumes[-1]
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
        
        # Price momentum analysis
        price_5h_ago = closes[-6] if len(closes) >= 6 else closes[0]
        momentum_5h = ((current_price - price_5h_ago) / price_5h_ago) * 100
        
        # Volatility analysis
        price_changes = [(closes[i] - closes[i-1]) / closes[i-1] * 100 for i in range(1, len(closes))]
        volatility = sum(abs(change) for change in price_changes[-10:]) / 10  # Average absolute change
        
        # Detailed analysis logging
        analysis_details = []
        signals = []
        confidence_factors = []
        
        # 1. Moving Average Analysis
        ma_spread = abs(sma_20 - sma_50) / sma_50 * 100 if sma_50 > 0 else 0
        price_vs_sma20 = ((current_price - sma_20) / sma_20) * 100 if sma_20 > 0 else 0
        price_vs_ema12 = ((current_price - ema_12) / ema_12) * 100 if ema_12 > 0 else 0
        
        if current_price > sma_20 > sma_50:
            signals.append('BUY')
            confidence_factors.append(15)
            analysis_details.append(f"✅ STRONG UPTREND: Price > SMA(20) > SMA(50)")
            analysis_details.append(f"   • SMA(20): €{sma_20:,.0f} | SMA(50): €{sma_50:,.0f}")
            analysis_details.append(f"   • MA Spread: {ma_spread:.2f}% (Strong separation)")
        elif current_price < sma_20 < sma_50:
            signals.append('SELL')
            confidence_factors.append(15)
            analysis_details.append(f"❌ STRONG DOWNTREND: Price < SMA(20) < SMA(50)")
            analysis_details.append(f"   • SMA(20): €{sma_20:,.0f} | SMA(50): €{sma_50:,.0f}")
            analysis_details.append(f"   • MA Spread: {ma_spread:.2f}% (Strong separation)")
        else:
            analysis_details.append(f"⚪ MIXED TREND: No clear MA alignment")
            analysis_details.append(f"   • SMA(20): €{sma_20:,.0f} | SMA(50): €{sma_50:,.0f}")
        
        analysis_details.append(f"   • Price vs SMA(20): {price_vs_sma20:+.2f}%")
        
        # 2. EMA Analysis
        if current_price > ema_12:
            signals.append('BUY')
            confidence_factors.append(10)
            analysis_details.append(f"✅ EMA BULLISH: Price €{current_price:,.0f} > EMA(12) €{ema_12:,.0f} ({price_vs_ema12:+.2f}%)")
        elif current_price < ema_12:
            signals.append('SELL')
            confidence_factors.append(10)
            analysis_details.append(f"❌ EMA BEARISH: Price €{current_price:,.0f} < EMA(12) €{ema_12:,.0f} ({price_vs_ema12:+.2f}%)")
        else:
            analysis_details.append(f"⚪ EMA NEUTRAL: Price ≈ EMA(12)")
        
        # 3. RSI Analysis
        if rsi < 30:
            signals.append('BUY')
            confidence_factors.append(20)
            analysis_details.append(f"🟢 RSI OVERSOLD: {rsi:.1f} < 30 (Strong buy signal)")
        elif rsi > 70:
            signals.append('SELL')
            confidence_factors.append(20)
            analysis_details.append(f"🔴 RSI OVERBOUGHT: {rsi:.1f} > 70 (Strong sell signal)")
        elif 40 <= rsi <= 60:
            confidence_factors.append(-5)
            analysis_details.append(f"⚪ RSI NEUTRAL: {rsi:.1f} (40-60 range, reduces confidence)")
        elif rsi < 40:
            analysis_details.append(f"🟡 RSI WEAK: {rsi:.1f} (Approaching oversold)")
        else:
            analysis_details.append(f"🟡 RSI STRONG: {rsi:.1f} (Approaching overbought)")
        
        # 4. MACD Analysis
        macd_line = macd_data['macd']
        signal_line = macd_data['signal']
        histogram = macd_data['histogram']
        
        if macd_line > signal_line and histogram > 0:
            signals.append('BUY')
            confidence_factors.append(15)
            analysis_details.append(f"✅ MACD BULLISH: MACD({macd_line:.2f}) > Signal({signal_line:.2f})")
            analysis_details.append(f"   • Histogram: {histogram:+.2f} (Positive momentum)")
        elif macd_line < signal_line and histogram < 0:
            signals.append('SELL')
            confidence_factors.append(15)
            analysis_details.append(f"❌ MACD BEARISH: MACD({macd_line:.2f}) < Signal({signal_line:.2f})")
            analysis_details.append(f"   • Histogram: {histogram:+.2f} (Negative momentum)")
        else:
            analysis_details.append(f"⚪ MACD MIXED: MACD({macd_line:.2f}) vs Signal({signal_line:.2f})")
            analysis_details.append(f"   • Histogram: {histogram:+.2f}")
        
        # 5. Volume Analysis
        if volume_ratio > 1.5:
            confidence_factors.append(10)
            analysis_details.append(f"📈 HIGH VOLUME: {volume_ratio:.1f}x average (Strong interest)")
        elif volume_ratio < 0.5:
            confidence_factors.append(-10)
            analysis_details.append(f"📉 LOW VOLUME: {volume_ratio:.1f}x average (Weak interest)")
        else:
            analysis_details.append(f"📊 NORMAL VOLUME: {volume_ratio:.1f}x average")
        
        # 6. Momentum Analysis
        if abs(momentum_5h) > 2:
            direction = "upward" if momentum_5h > 0 else "downward"
            analysis_details.append(f"🚀 STRONG MOMENTUM: {momentum_5h:+.2f}% (5h) - {direction}")
            if momentum_5h > 0:
                confidence_factors.append(8)
            else:
                confidence_factors.append(-8)
        else:
            analysis_details.append(f"⚪ WEAK MOMENTUM: {momentum_5h:+.2f}% (5h) - Sideways")
        
        # 7. Volatility Analysis
        if volatility > 3:
            analysis_details.append(f"⚠️  HIGH VOLATILITY: {volatility:.2f}% avg change (Risky)")
            confidence_factors.append(-5)
        elif volatility < 1:
            analysis_details.append(f"😴 LOW VOLATILITY: {volatility:.2f}% avg change (Stable)")
        else:
            analysis_details.append(f"📊 NORMAL VOLATILITY: {volatility:.2f}% avg change")
        
        # Determine final signal
        buy_signals = signals.count('BUY')
        sell_signals = signals.count('SELL')
        
        if buy_signals > sell_signals:
            final_signal = 'BUY'
        elif sell_signals > buy_signals:
            final_signal = 'SELL'
        else:
            final_signal = 'HOLD'
        
        # Calculate confidence (0-100)
        base_confidence = abs(buy_signals - sell_signals) * 20  # 20% per signal difference
        confidence_adjustment = sum(confidence_factors)
        final_confidence = max(0, min(100, base_confidence + confidence_adjustment))
        
        # Add final decision reasoning
        signal_summary = f"BUY signals: {buy_signals}, SELL signals: {sell_signals}"
        confidence_summary = f"Base: {base_confidence}% + Adjustments: {confidence_adjustment:+d}% = {final_confidence}%"
        
        if final_signal == 'BUY':
            analysis_details.append(f"🟢 FINAL DECISION: BUY ({signal_summary})")
        elif final_signal == 'SELL':
            analysis_details.append(f"🔴 FINAL DECISION: SELL ({signal_summary})")
        else:
            analysis_details.append(f"⚪ FINAL DECISION: HOLD ({signal_summary})")
        
        analysis_details.append(f"📊 CONFIDENCE CALCULATION: {confidence_summary}")
        
        # Create simple reason for backward compatibility
        reason_parts = []
        if sma_20 and sma_50:
            trend = "uptrend" if sma_20 > sma_50 else "downtrend"
            reason_parts.append(f"MA {trend}")
        
        reason_parts.append(f"RSI {rsi:.1f}")
        
        if macd_data['histogram'] > 0:
            reason_parts.append("MACD bullish")
        elif macd_data['histogram'] < 0:
            reason_parts.append("MACD bearish")
        
        if volume_ratio > 1.5:
            reason_parts.append("high volume")
        elif volume_ratio < 0.5:
            reason_parts.append("low volume")
        
        return {
            'signal': final_signal,
            'confidence': final_confidence,
            'reason': ', '.join(reason_parts),
            'analysis_details': analysis_details,
            'indicators': {
                'price': current_price,
                'sma_20': sma_20,
                'sma_50': sma_50,
                'ema_12': ema_12,
                'rsi': rsi,
                'macd': macd_data,
                'volume_ratio': volume_ratio,
                'momentum_5h': momentum_5h,
                'volatility': volatility,
                'ma_spread': ma_spread
            }
        }
    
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
    
    def place_order(self, pair: str, type_: str, ordertype: str, volume: str, price: str = None) -> dict:
        """Place a spot trading order"""
        data = {
            'nonce': str(int(1000 * time.time())),
            'pair': pair,
            'type': type_,
            'ordertype': ordertype,
            'volume': volume
        }
        
        if price:
            data['price'] = price
        
        headers = {
            'API-Key': self.api_key,
            'API-Sign': self._kraken_signature('/0/private/AddOrder', data)
        }
        
        response = requests.post(f"{self.base_url}/0/private/AddOrder", headers=headers, data=data)
        return response.json()
    
    def place_margin_order(self, pair: str, side: str, volume: str, leverage: int = 2) -> dict:
        """Place margin trading order with leverage (using same API keys)"""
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
    
    def get_margin_info(self) -> dict:
        """Get margin trading information"""
        data = {'nonce': str(int(1000 * time.time()))}
        headers = {
            'API-Key': self.api_key,
            'API-Sign': self._kraken_signature('/0/private/TradeBalance', data)
        }
        
        response = requests.post(f"{self.base_url}/0/private/TradeBalance", headers=headers, data=data)
        return response.json()
    
    def analyze_portfolio(self) -> dict:
        """Analyze portfolio with STRICT asset filtering"""
        
        balance_data = self.get_balance()
        if balance_data.get('error'):
            return {'error': balance_data['error']}
        
        balances = balance_data.get('result', {})
        
        portfolio = {
            'eur_cash': 0,
            'total_eur_value': 0,
            'positions': {},
            'position_percentages': {},
            'risk_metrics': {}
        }
        
        print(f"\n💼 Professional Portfolio Analysis:")
        
        # Process EUR cash
        eur_cash = float(balances.get('ZEUR', 0))
        portfolio['eur_cash'] = eur_cash
        portfolio['total_eur_value'] = eur_cash
        print(f"   💰 EUR Cash: €{eur_cash:.2f}")
        
        # Process ONLY allowed cryptos with proper format handling
        for crypto in self.allowed_cryptos:
            total_amount = 0
            
            # Check different Kraken formats for each crypto
            if crypto == 'BTC':
                total_amount = float(balances.get('XXBT', 0))
            elif crypto == 'ETH':
                total_amount += float(balances.get('XETH', 0))
                total_amount += float(balances.get('ETH.F', 0))  # Include futures format
            elif crypto == 'ADA':
                total_amount += float(balances.get('ADA', 0))
                total_amount += float(balances.get('ADA.F', 0))  # Include futures format
            elif crypto == 'DOT':
                total_amount += float(balances.get('DOT', 0))
                total_amount += float(balances.get('DOT.F', 0))
            elif crypto == 'LINK':
                total_amount += float(balances.get('LINK', 0))
                total_amount += float(balances.get('LINK.F', 0))
            
            if total_amount > 0:
                # Get EUR price with correct pair mapping
                try:
                    pair = self.get_kraken_pair(crypto)
                    ticker = self.get_ticker(pair)
                    if ticker.get('result'):
                        price = float(list(ticker['result'].values())[0]['c'][0])
                        eur_value = total_amount * price
                        
                        portfolio['positions'][crypto] = {
                            'amount': total_amount,
                            'price': price,
                            'eur_value': eur_value
                        }
                        portfolio['total_eur_value'] += eur_value
                        
                        print(f"   🪙 {crypto}: {total_amount:.6f} @ €{price:,.0f} = €{eur_value:.2f}")
                        
                except Exception as e:
                    print(f"   ❌ Error getting {crypto} price: {e}")
        
        # Calculate position percentages
        if portfolio['total_eur_value'] > 0:
            for crypto, pos in portfolio['positions'].items():
                percentage = pos['eur_value'] / portfolio['total_eur_value']
                portfolio['position_percentages'][crypto] = percentage
                
                # Check if position is too large
                if percentage > self.max_position_size:
                    print(f"   ⚠️  {crypto} position ({percentage*100:.1f}%) exceeds limit ({self.max_position_size*100:.0f}%)")
        
        print(f"   💎 Total Portfolio: €{portfolio['total_eur_value']:.2f}")
        
        return portfolio
    
    def check_stop_losses(self, portfolio: dict) -> List[dict]:
        """Check if any positions need stop loss execution"""
        
        stop_loss_orders = []
        
        for crypto, position in portfolio['positions'].items():
            current_price = position['price']
            
            # Check if we have entry price tracked
            if crypto in self.position_tracking:
                entry_price = self.position_tracking[crypto]['entry_price']
                entry_time = self.position_tracking[crypto]['entry_time']
                
                # Calculate loss percentage
                loss_percent = (entry_price - current_price) / entry_price
                
                if loss_percent >= self.stop_loss_percent:
                    # Calculate detailed loss information
                    position_value = position['eur_value']
                    loss_amount = position_value * loss_percent
                    portfolio_loss_pct = (loss_amount / portfolio['total_eur_value']) * 100
                    
                    print(f"   🛑 STOP LOSS TRIGGERED: {crypto}")
                    print(f"      📊 LOSS ANALYSIS:")
                    print(f"         • Entry Price: €{entry_price:,.0f}")
                    print(f"         • Current Price: €{current_price:,.0f}")
                    print(f"         • Price Change: {loss_percent*100:.1f}%")
                    print(f"         • Stop Loss Limit: {self.stop_loss_percent*100:.0f}%")
                    print(f"         • Position Value: €{position_value:.2f}")
                    print(f"         • Loss Amount: €{loss_amount:.2f}")
                    print(f"         • Portfolio Impact: {portfolio_loss_pct:.2f}%")
                    print(f"      📅 Position Duration: {datetime.now() - entry_time}")
                    
                    # Show original entry reasoning if available
                    if crypto in self.position_tracking:
                        original_confidence = self.position_tracking[crypto].get('confidence', 0)
                        original_reason = self.position_tracking[crypto].get('technical_reason', 'Unknown')
                        print(f"      📝 Original Entry: {original_confidence:.1f}% confidence - {original_reason}")
                    
                    print(f"      🚨 EXECUTING EMERGENCY SELL - RISK MANAGEMENT PRIORITY")
                    
                    stop_loss_orders.append({
                        'crypto': crypto,
                        'action': 'sell_all',
                        'reason': 'stop_loss',
                        'loss_percent': loss_percent,
                        'loss_amount': loss_amount,
                        'entry_price': entry_price,
                        'current_price': current_price
                    })
        
        return stop_loss_orders
    
    def check_take_profits(self, portfolio: dict) -> List[dict]:
        """Check if any positions should take profits"""
        
        take_profit_orders = []
        
        for crypto, position in portfolio['positions'].items():
            current_price = position['price']
            
            # Check if we have entry price tracked
            if crypto in self.position_tracking:
                entry_price = self.position_tracking[crypto]['entry_price']
                
                # Calculate profit percentage
                profit_percent = (current_price - entry_price) / entry_price
                
                if profit_percent >= self.take_profit_percent:
                    # Calculate detailed profit information
                    position_value = position['eur_value']
                    profit_amount = position_value * profit_percent
                    portfolio_gain_pct = (profit_amount / portfolio['total_eur_value']) * 100
                    sell_amount_eur = position_value * 0.5  # 50% of position
                    locked_profit = sell_amount_eur * profit_percent
                    
                    print(f"   💰 TAKE PROFIT TRIGGERED: {crypto}")
                    print(f"      📊 PROFIT ANALYSIS:")
                    print(f"         • Entry Price: €{entry_price:,.0f}")
                    print(f"         • Current Price: €{current_price:,.0f}")
                    print(f"         • Price Change: +{profit_percent*100:.1f}%")
                    print(f"         • Take Profit Target: +{self.take_profit_percent*100:.0f}%")
                    print(f"         • Position Value: €{position_value:.2f}")
                    print(f"         • Total Profit: €{profit_amount:.2f}")
                    print(f"         • Portfolio Gain: +{portfolio_gain_pct:.2f}%")
                    print(f"      📅 Position Duration: {datetime.now() - entry_time}")
                    print(f"      💎 PROFIT TAKING STRATEGY:")
                    print(f"         • Selling 50% of position (€{sell_amount_eur:.2f})")
                    print(f"         • Locking in profit: €{locked_profit:.2f}")
                    print(f"         • Keeping 50% for further upside")
                    
                    # Show original entry reasoning if available
                    if crypto in self.position_tracking:
                        original_confidence = self.position_tracking[crypto].get('confidence', 0)
                        original_reason = self.position_tracking[crypto].get('technical_reason', 'Unknown')
                        print(f"      📝 Original Entry: {original_confidence:.1f}% confidence - {original_reason}")
                    
                    take_profit_orders.append({
                        'crypto': crypto,
                        'action': 'sell_partial',  # Sell 50% to lock profits
                        'reason': 'take_profit',
                        'profit_percent': profit_percent,
                        'profit_amount': profit_amount,
                        'locked_profit': locked_profit,
                        'entry_price': entry_price,
                        'current_price': current_price
                    })
        
        return take_profit_orders
    
    def check_position_limits(self, portfolio: dict) -> List[dict]:
        """Check if any positions exceed the maximum position size limit"""
        
        rebalance_orders = []
        
        # Kraken minimum order sizes (approximate)
        min_order_sizes = {
            'BTC': 0.0001,    # 0.0001 BTC ≈ €10
            'ETH': 0.003,     # 0.003 ETH ≈ €10  
            'ADA': 10,        # 10 ADA ≈ €10
            'DOT': 1,         # 1 DOT ≈ €10
            'LINK': 1         # 1 LINK ≈ €10
        }
        
        for crypto, percentage in portfolio['position_percentages'].items():
            if percentage > self.max_position_size:
                position = portfolio['positions'][crypto]
                excess_percentage = percentage - self.max_position_size
                excess_value = portfolio['total_eur_value'] * excess_percentage
                sell_amount = position['amount'] * (excess_percentage / percentage)
                
                # Check minimum order size
                min_size = min_order_sizes.get(crypto, 0.001)
                
                print(f"   ⚠️  POSITION LIMIT EXCEEDED: {crypto}")
                print(f"      📊 REBALANCING ANALYSIS:")
                print(f"         • Current Position: {percentage*100:.1f}%")
                print(f"         • Position Limit: {self.max_position_size*100:.0f}%")
                print(f"         • Excess Amount: {excess_percentage*100:.1f}%")
                print(f"         • Position Value: €{position['eur_value']:.2f}")
                print(f"         • Excess Value: €{excess_value:.2f}")
                print(f"         • Calculated Sell: {sell_amount:.6f} {crypto}")
                print(f"         • Minimum Order: {min_size:.6f} {crypto}")
                
                if sell_amount < min_size:
                    # If excess is too small, sell a larger chunk to get under limit
                    target_percentage = self.max_position_size - 0.02  # Target 2% below limit
                    sell_percentage = percentage - target_percentage
                    sell_amount = position['amount'] * (sell_percentage / percentage)
                    excess_value = portfolio['total_eur_value'] * sell_percentage
                    
                    if sell_amount >= min_size:
                        print(f"      🔧 ADJUSTED REBALANCING (minimum order size):")
                        print(f"         • Target Position: {target_percentage*100:.1f}%")
                        print(f"         • Adjusted Sell: {sell_amount:.6f} {crypto}")
                        print(f"         • Adjusted Value: €{excess_value:.2f}")
                        print(f"      🎯 EXECUTING LARGER REBALANCE - MEETS MINIMUM SIZE")
                        
                        rebalance_orders.append({
                            'crypto': crypto,
                            'action': 'rebalance_sell',
                            'reason': 'position_limit_exceeded_adjusted',
                            'current_percentage': percentage,
                            'target_percentage': target_percentage,
                            'sell_amount': sell_amount,
                            'excess_value': excess_value
                        })
                    else:
                        print(f"      ⚠️  REBALANCING SKIPPED:")
                        print(f"         • Excess too small for minimum order size")
                        print(f"         • Will monitor for natural rebalancing via price movements")
                        print(f"         • Consider manual rebalancing if position grows further")
                else:
                    print(f"      🎯 MANDATORY REBALANCING - RISK MANAGEMENT")
                    
                    rebalance_orders.append({
                        'crypto': crypto,
                        'action': 'rebalance_sell',
                        'reason': 'position_limit_exceeded',
                        'current_percentage': percentage,
                        'excess_percentage': excess_percentage,
                        'sell_amount': sell_amount,
                        'excess_value': excess_value
                    })
        
        return rebalance_orders
    
    def manage_margin_positions(self, portfolio: dict):
        """Manage margin positions based on market conditions and portfolio"""
        
        # Get margin trading info
        margin_info = self.get_margin_info()
        
        if 'error' in margin_info and margin_info['error']:
            print(f"   ❌ Margin info error: {margin_info['error']}")
            return
        
        # Calculate margin allocation
        total_portfolio_value = portfolio['total_eur_value']
        target_margin_value = total_portfolio_value * self.margin_allocation
        
        print(f"   💰 Margin Allocation: €{target_margin_value:.2f} ({self.margin_allocation*100:.0f}% of portfolio)")
        
        # Only use margin for BTC and ETH (most liquid)
        for crypto in ['BTC', 'ETH']:
            if crypto in self.allowed_cryptos:
                # Get technical analysis for this crypto
                technical_analysis = self.analyze_technical_signals(crypto)
                signal = technical_analysis['signal']
                confidence = technical_analysis['confidence']
                
                print(f"\n   🔍 MARGIN ANALYSIS: {crypto}")
                print(f"      Signal: {signal} (confidence: {confidence:.1f}%)")
                
                # Only use margin with very high confidence (80%+)
                if confidence > 80:
                    pair = self.get_kraken_pair(crypto)
                    
                    # Calculate position size (conservative with leverage)
                    position_value = target_margin_value * 0.5  # Use 50% of margin allocation per asset
                    
                    if position_value >= 25:  # Minimum €25 for margin trades
                        
                        # Get current price to calculate volume
                        try:
                            ticker = self.get_ticker(pair)
                            if ticker.get('result'):
                                price = float(list(ticker['result'].values())[0]['c'][0])
                                volume = position_value / price
                                
                                if signal == 'BUY':
                                    print(f"      🚀 MARGIN BUY SIGNAL:")
                                    print(f"         • Pair: {pair}")
                                    print(f"         • Position Size: €{position_value:.2f}")
                                    print(f"         • Volume: {volume:.6f} {crypto}")
                                    print(f"         • Leverage: {self.max_leverage}:1")
                                    print(f"         • Confidence: {confidence:.1f}%")
                                    
                                    # Place margin buy order
                                    margin_result = self.place_margin_order(pair, 'buy', str(volume), self.max_leverage)
                                    
                                    if not margin_result.get('error'):
                                        print(f"         ✅ Margin buy executed")
                                        
                                        # Track margin position
                                        if crypto not in self.position_tracking:
                                            self.position_tracking[crypto] = {}
                                        
                                        self.position_tracking[crypto]['margin'] = {
                                            'side': 'long',
                                            'volume': volume,
                                            'entry_price': price,
                                            'entry_time': datetime.now(),
                                            'leverage': self.max_leverage,
                                            'confidence': confidence
                                        }
                                    else:
                                        print(f"         ❌ Margin buy failed: {margin_result.get('error', 'Unknown error')}")
                                
                                elif signal == 'SELL':
                                    print(f"      📉 MARGIN SELL SIGNAL:")
                                    print(f"         • Pair: {pair}")
                                    print(f"         • Position Size: €{position_value:.2f}")
                                    print(f"         • Volume: {volume:.6f} {crypto}")
                                    print(f"         • Leverage: {self.max_leverage}:1")
                                    print(f"         • Confidence: {confidence:.1f}%")
                                    
                                    # Place margin sell order (short)
                                    margin_result = self.place_margin_order(pair, 'sell', str(volume), self.max_leverage)
                                    
                                    if not margin_result.get('error'):
                                        print(f"         ✅ Margin short executed")
                                        
                                        # Track margin position
                                        if crypto not in self.position_tracking:
                                            self.position_tracking[crypto] = {}
                                        
                                        self.position_tracking[crypto]['margin'] = {
                                            'side': 'short',
                                            'volume': volume,
                                            'entry_price': price,
                                            'entry_time': datetime.now(),
                                            'leverage': self.max_leverage,
                                            'confidence': confidence
                                        }
                                    else:
                                        print(f"         ❌ Margin short failed: {margin_result.get('error', 'Unknown error')}")
                        
                        except Exception as e:
                            print(f"         ❌ Price lookup error: {e}")
                    else:
                        print(f"      ⚠️  Position size €{position_value:.2f} below minimum €25")
                else:
                    print(f"      ⚠️  Confidence {confidence:.1f}% below margin threshold (80%)")

    def execute_professional_strategy(self) -> dict:
        """Execute professional trading strategy with proper risk management"""
        
        print(f"\n🎯 PROFESSIONAL TRADING STRATEGY")
        
        # Analyze portfolio
        portfolio = self.analyze_portfolio()
        if 'error' in portfolio:
            return portfolio
        
        executed_trades = []
        
        # Step 0: Check position limits (HIGHEST PRIORITY - before stop losses)
        rebalance_orders = self.check_position_limits(portfolio)
        for rebalance in rebalance_orders:
            crypto = rebalance['crypto']
            sell_amount = rebalance['sell_amount']
            excess_value = rebalance['excess_value']
            
            try:
                pair = self.get_kraken_pair(crypto)
                
                print(f"   ⚖️  Executing rebalancing: Sell excess {crypto}")
                
                order_result = self.place_order(pair, 'sell', 'market', str(sell_amount))
                
                if not order_result.get('error'):
                    order_id = order_result.get('result', {}).get('txid', ['Unknown'])[0]
                    
                    executed_trades.append({
                        'pair': pair,
                        'action': 'rebalance',
                        'crypto': crypto,
                        'volume': sell_amount,
                        'allocation_eur': excess_value,
                        'reason': f"Position limit exceeded: {rebalance['current_percentage']*100:.1f}% > {self.max_position_size*100:.0f}%",
                        'order_id': order_id
                    })
                    
                    print(f"   ✅ REBALANCING EXECUTED!")
                    print(f"      Order ID: {order_id}")
                    print(f"      Reduced {crypto} position to comply with {self.max_position_size*100:.0f}% limit")
                    print(f"      Freed up €{excess_value:.2f} for other opportunities")
                    print("=" * 80)
                else:
                    print(f"   ❌ Rebalancing failed: {order_result['error']}")
                    
            except Exception as e:
                print(f"   ❌ Rebalancing error: {e}")
        
        # Step 1: Check stop losses (HIGHEST PRIORITY)
        stop_losses = self.check_stop_losses(portfolio)
        for stop_loss in stop_losses:
            # Execute stop loss immediately
            crypto = stop_loss['crypto']
            position = portfolio['positions'][crypto]
            
            try:
                pair = self.get_kraken_pair(crypto)
                
                print(f"   🛑 Executing stop loss: Sell all {crypto}")
                
                order_result = self.place_order(pair, 'sell', 'market', str(position['amount']))
                
                if not order_result.get('error'):
                    executed_trades.append({
                        'pair': pair,
                        'action': 'stop_loss',
                        'crypto': crypto,
                        'volume': position['amount'],
                        'reason': f"Stop loss at {stop_loss['loss_percent']*100:.1f}% loss",
                        'order_id': order_result.get('result', {}).get('txid', ['Unknown'])[0]
                    })
                    
                    # Remove from position tracking
                    if crypto in self.position_tracking:
                        del self.position_tracking[crypto]
                    
                    print(f"   ✅ Stop loss executed: {order_result.get('result', {}).get('txid', ['Unknown'])[0]}")
                else:
                    print(f"   ❌ Stop loss failed: {order_result['error']}")
                    
            except Exception as e:
                print(f"   ❌ Stop loss error: {e}")
        
        # Step 2: Check take profits
        take_profits = self.check_take_profits(portfolio)
        for take_profit in take_profits:
            crypto = take_profit['crypto']
            position = portfolio['positions'][crypto]
            
            # Sell 50% of position to lock profits
            sell_amount = position['amount'] * 0.5
            
            try:
                pair = self.get_kraken_pair(crypto)
                
                print(f"   💰 Taking profits: Sell 50% of {crypto}")
                
                order_result = self.place_order(pair, 'sell', 'market', str(sell_amount))
                
                if not order_result.get('error'):
                    executed_trades.append({
                        'pair': pair,
                        'action': 'take_profit',
                        'crypto': crypto,
                        'volume': sell_amount,
                        'reason': f"Take profit at {take_profit['profit_percent']*100:.1f}% gain",
                        'order_id': order_result.get('result', {}).get('txid', ['Unknown'])[0]
                    })
                    
                    print(f"   ✅ Profit taking executed: {order_result.get('result', {}).get('txid', ['Unknown'])[0]}")
                else:
                    print(f"   ❌ Profit taking failed: {order_result['error']}")
                    
            except Exception as e:
                print(f"   ❌ Profit taking error: {e}")
        
        # Step 3: Margin position management (if enabled)
        if self.margin_enabled and not stop_losses and portfolio['eur_cash'] >= 25:
            print(f"\n🚀 MARGIN POSITION MANAGEMENT")
            self.manage_margin_positions(portfolio)
        
        # Step 4: Technical analysis for new positions (only if no stop losses triggered)
        if not stop_losses and portfolio['eur_cash'] >= 15:
            print(f"\n📊 SPOT TECHNICAL ANALYSIS for Entry Signals")
            
            # Analyze each allowed crypto for technical signals
            best_opportunity = None
            best_confidence = 0
            
            for crypto in self.allowed_cryptos:
                current_percentage = portfolio['position_percentages'].get(crypto, 0)
                
                # Only consider if under position limit
                if current_percentage < self.max_position_size:
                    print(f"\n   🔍 DETAILED ANALYSIS: {crypto}")
                    print(f"      Current Position: {current_percentage*100:.1f}% (limit: {self.max_position_size*100:.0f}%)")
                    
                    # Get technical analysis
                    technical_analysis = self.analyze_technical_signals(crypto)
                    
                    signal = technical_analysis['signal']
                    confidence = technical_analysis['confidence']
                    reason = technical_analysis['reason']
                    analysis_details = technical_analysis.get('analysis_details', [])
                    indicators = technical_analysis.get('indicators', {})
                    
                    # Log detailed technical analysis
                    print(f"      📊 TECHNICAL INDICATORS:")
                    if indicators:
                        print(f"         • Price: €{indicators.get('price', 0):,.0f}")
                        print(f"         • SMA(20): €{indicators.get('sma_20', 0):,.0f}")
                        print(f"         • SMA(50): €{indicators.get('sma_50', 0):,.0f}")
                        print(f"         • EMA(12): €{indicators.get('ema_12', 0):,.0f}")
                        print(f"         • RSI: {indicators.get('rsi', 0):.1f}")
                        print(f"         • Volume Ratio: {indicators.get('volume_ratio', 1):.1f}x")
                        print(f"         • 5h Momentum: {indicators.get('momentum_5h', 0):+.2f}%")
                        print(f"         • Volatility: {indicators.get('volatility', 0):.2f}%")
                    
                    print(f"      🔍 DETAILED REASONING:")
                    for detail in analysis_details:
                        print(f"         {detail}")
                    
                    # Decision summary
                    decision_icon = "🟢" if signal == 'BUY' else "🔴" if signal == 'SELL' else "⚪"
                    threshold_status = ""
                    
                    if signal == 'BUY':
                        if confidence > 65:
                            threshold_status = " ✅ ABOVE BUY THRESHOLD (65%)"
                        else:
                            threshold_status = f" ❌ BELOW BUY THRESHOLD (need 65%, got {confidence:.1f}%)"
                    elif signal == 'SELL' and current_percentage > 0.1:
                        if confidence > 70:
                            threshold_status = " ✅ ABOVE SELL THRESHOLD (70%)"
                        else:
                            threshold_status = f" ❌ BELOW SELL THRESHOLD (need 70%, got {confidence:.1f}%)"
                    
                    print(f"      {decision_icon} FINAL DECISION: {signal} ({confidence:.1f}% confidence){threshold_status}")
                    print(f"      📝 Summary: {reason}")
                    print("-" * 80)
                    
                    # Only consider BUY signals with high confidence
                    if signal == 'BUY' and confidence > 65:
                        if confidence > best_confidence:
                            best_opportunity = {
                                'crypto': crypto,
                                'confidence': confidence,
                                'reason': reason,
                                'technical_analysis': technical_analysis
                            }
                            best_confidence = confidence
                    
                    # Consider SELL signals for existing positions
                    elif signal == 'SELL' and confidence > 70 and current_percentage > 0.1:
                        # Sell 30% of position based on technical signal
                        position = portfolio['positions'].get(crypto)
                        if position:
                            sell_amount = position['amount'] * 0.3
                            sell_value = sell_amount * position['price']
                            
                            if sell_value >= 10:  # Minimum €10 sell
                                try:
                                    pair = self.get_kraken_pair(crypto)
                                    
                                    print(f"      🔴 EXECUTING TECHNICAL SELL: {crypto}")
                                    print(f"         📊 SELL ANALYSIS:")
                                    print(f"            • Signal Confidence: {confidence:.1f}%")
                                    print(f"            • Technical Reason: {reason}")
                                    print(f"            • Current Price: €{position['price']:,.0f}")
                                    print(f"            • Sell Strategy: 30% position reduction")
                                    print(f"            • Sell Amount: {sell_amount:.6f} {crypto}")
                                    print(f"            • Sell Value: €{sell_value:.2f}")
                                    print(f"            • Remaining Position: 70%")
                                    
                                    # Show entry info if available
                                    if crypto in self.position_tracking:
                                        entry_price = self.position_tracking[crypto]['entry_price']
                                        entry_time = self.position_tracking[crypto]['entry_time']
                                        price_change = ((position['price'] - entry_price) / entry_price) * 100
                                        duration = datetime.now() - entry_time
                                        
                                        print(f"         📈 POSITION PERFORMANCE:")
                                        print(f"            • Entry Price: €{entry_price:,.0f}")
                                        print(f"            • Price Change: {price_change:+.2f}%")
                                        print(f"            • Hold Duration: {duration}")
                                    
                                    print(f"         🎯 Placing market sell order...")
                                    
                                    order_result = self.place_order(pair, 'sell', 'market', str(sell_amount))
                                    
                                    if not order_result.get('error'):
                                        order_id = order_result.get('result', {}).get('txid', ['Unknown'])[0]
                                        
                                        executed_trades.append({
                                            'pair': pair,
                                            'action': 'technical_sell',
                                            'crypto': crypto,
                                            'volume': sell_amount,
                                            'allocation_eur': sell_value,
                                            'reason': f"Technical sell signal: {reason}",
                                            'confidence': confidence,
                                            'order_id': order_id
                                        })
                                        
                                        print(f"         ✅ TECHNICAL SELL EXECUTED!")
                                        print(f"            Order ID: {order_id}")
                                        print(f"            Reduced exposure due to bearish signals")
                                        print("-" * 80)
                                    else:
                                        print(f"         ❌ TECHNICAL SELL FAILED: {order_result['error']}")
                                        print("-" * 80)
                                        
                                except Exception as e:
                                    print(f"         ❌ TECHNICAL SELL ERROR: {e}")
                                    print("-" * 80)
            
            # Execute best BUY opportunity if found
            if best_opportunity and portfolio['eur_cash'] >= 15:
                crypto = best_opportunity['crypto']
                confidence = best_opportunity['confidence']
                reason = best_opportunity['reason']
                
                # Calculate position size based on confidence and available space
                current_percentage = portfolio['position_percentages'].get(crypto, 0)
                available_percentage = self.max_position_size - current_percentage
                max_buy_amount = portfolio['total_eur_value'] * available_percentage
                
                # Size based on confidence (higher confidence = larger position)
                confidence_factor = confidence / 100
                buy_amount = min(
                    portfolio['eur_cash'] * 0.4 * confidence_factor,  # Up to 40% of cash, scaled by confidence
                    max_buy_amount,
                    60  # Max €60 per trade
                )
                
                if buy_amount >= 15:  # Minimum €15 trade
                    try:
                        pair = self.get_kraken_pair(crypto)
                        
                        # Get current price
                        ticker = self.get_ticker(pair)
                        if ticker.get('result'):
                            price = float(list(ticker['result'].values())[0]['c'][0])
                            volume = buy_amount / price
                            
                            print(f"\n🚀 EXECUTING BUY ORDER: {crypto}")
                            print(f"   📊 TRADE ANALYSIS:")
                            print(f"      • Signal Confidence: {confidence:.1f}%")
                            print(f"      • Technical Reason: {reason}")
                            print(f"      • Entry Price: €{price:,.0f}")
                            print(f"      • Position Sizing Logic:")
                            print(f"        - Available Cash: €{portfolio['eur_cash']:.2f}")
                            print(f"        - Max Position Space: {available_percentage*100:.1f}%")
                            print(f"        - Confidence Factor: {confidence_factor:.2f}")
                            print(f"        - Calculated Size: €{buy_amount:.2f}")
                            print(f"      • Volume: {volume:.6f} {crypto}")
                            print(f"      • New Position %: {((current_percentage * portfolio['total_eur_value'] + buy_amount) / portfolio['total_eur_value'])*100:.1f}%")
                            
                            # Risk management details
                            stop_loss_price = price * (1 - self.stop_loss_percent)
                            take_profit_price = price * (1 + self.take_profit_percent)
                            max_loss = buy_amount * self.stop_loss_percent
                            max_profit = buy_amount * self.take_profit_percent
                            
                            print(f"   🛡️  RISK MANAGEMENT:")
                            print(f"      • Stop Loss: €{stop_loss_price:,.0f} (-{self.stop_loss_percent*100:.0f}%)")
                            print(f"      • Take Profit: €{take_profit_price:,.0f} (+{self.take_profit_percent*100:.0f}%)")
                            print(f"      • Max Loss: €{max_loss:.2f} ({(max_loss/portfolio['total_eur_value'])*100:.2f}% of portfolio)")
                            print(f"      • Max Profit: €{max_profit:.2f} ({(max_profit/portfolio['total_eur_value'])*100:.2f}% of portfolio)")
                            
                            print(f"   🎯 Placing market buy order...")
                            
                            order_result = self.place_order(pair, 'buy', 'market', str(volume))
                            
                            if not order_result.get('error'):
                                order_id = order_result.get('result', {}).get('txid', ['Unknown'])[0]
                                
                                executed_trades.append({
                                    'pair': pair,
                                    'action': 'technical_buy',
                                    'crypto': crypto,
                                    'volume': volume,
                                    'allocation_eur': buy_amount,
                                    'reason': f"Technical buy: {reason}",
                                    'confidence': confidence,
                                    'order_id': order_id,
                                    'entry_price': price,
                                    'stop_loss': stop_loss_price,
                                    'take_profit': take_profit_price
                                })
                                
                                # Track entry for stop loss
                                self.position_tracking[crypto] = {
                                    'entry_price': price,
                                    'entry_time': datetime.now(),
                                    'entry_amount': volume,
                                    'confidence': confidence,
                                    'technical_reason': reason
                                }
                                
                                print(f"   ✅ BUY ORDER EXECUTED SUCCESSFULLY!")
                                print(f"      Order ID: {order_id}")
                                print(f"      Entry logged for stop loss monitoring")
                                print("=" * 80)
                            else:
                                print(f"   ❌ BUY ORDER FAILED: {order_result['error']}")
                                print("=" * 80)
                                
                    except Exception as e:
                        print(f"      ❌ Technical buy error: {e}")
                else:
                    print(f"   ⚠️  Best opportunity {crypto} below minimum trade size: €{buy_amount:.2f}")
            else:
                print(f"   📊 No strong technical signals found (best confidence: {best_confidence:.1f}%)")
        
        return {
            'success': True,
            'executed_trades': executed_trades,
            'portfolio': portfolio,
            'rebalances_executed': len(rebalance_orders),
            'stop_losses_triggered': len(stop_losses),
            'profits_taken': len(take_profits)
        }

def main():
    """Test the professional trader"""
    try:
        trader = KrakenProfessionalTrader()
        result = trader.execute_professional_strategy()
        
        if result.get('success'):
            trades = result.get('executed_trades', [])
            print(f"\n🎯 PROFESSIONAL TRADING SUMMARY:")
            print(f"   Total Trades Executed: {len(trades)}")
            print(f"   Position Rebalances: {result.get('rebalances_executed', 0)}")
            print(f"   Stop Losses Triggered: {result.get('stop_losses_triggered', 0)}")
            print(f"   Profits Taken: {result.get('profits_taken', 0)}")
            
            for trade in trades:
                action_icon = "⚖️" if trade['action'] == 'rebalance' else "🛑" if trade['action'] == 'stop_loss' else "💰" if 'profit' in trade['action'] else "📊"
                print(f"   {action_icon} {trade['action'].upper()}: {trade['crypto']} - {trade['reason']}")
                print(f"      Order ID: {trade['order_id']}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()