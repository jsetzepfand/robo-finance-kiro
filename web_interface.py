#!/usr/bin/env python3
"""
Kraken Major Crash Detector Web Interface - FINAL VERSION
STRATEGY: Only trade on massive market moves (10-20% swings)
FREQUENCY: 1-3 trades per MONTH maximum
GOAL: Make fees irrelevant through large gains
"""

import json
import threading
import time
import os
from flask import Flask, jsonify, request, render_template
try:
    from kraken_crash_detector import KrakenCrashDetector
except ImportError:
    print("Error: Kraken crash detector not available")
    KrakenCrashDetector = None
import logging

app = Flask(__name__)

# Bot instances
kraken_bot_instance = None
kraken_thread = None
bot_running = False

# Trading status
trading_status = {
    'kraken': {'running': False, 'balance': 0, 'daily_pnl': 0, 'trades': 0}
}

@app.route('/')
def dashboard():
    """Main dashboard page"""
    return render_template('dashboard.html')

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'kraken_running': trading_status['kraken']['running'],
        'timestamp': time.time()
    })

@app.route('/status')
def get_status():
    """Get Kraken bot status"""
    try:
        # Get Kraken status
        kraken_summary = {}
        if kraken_bot_instance:
            kraken_portfolio = kraken_bot_instance.analyze_portfolio()
            kraken_summary = {
                'total_value': kraken_portfolio.get('total_eur_value', 0),
                'eur_cash': kraken_portfolio.get('eur_cash', 0),
                'positions': kraken_portfolio.get('positions', {}),
                'position_percentages': kraken_portfolio.get('position_percentages', {})
            }
        
        return jsonify({
            'timestamp': time.time(),
            'bot_running': bot_running,
            'kraken': {
                'running': trading_status['kraken']['running'],
                'summary': kraken_summary
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/start', methods=['POST'])
def start_bot():
    """Start Kraken trading bot"""
    global bot_running
    
    if bot_running:
        return jsonify({'message': 'Bot is already running'})
    
    try:
        start_kraken_bot()
        return jsonify({'message': 'Kraken professional trader started successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/execute', methods=['POST'])
def execute_strategy():
    """Manually execute Kraken professional trading strategy"""
    try:
        if not kraken_bot_instance:
            return jsonify({'error': 'Kraken bot not initialized'}), 400
        
        # Execute professional strategy
        result = kraken_bot_instance.execute_professional_strategy()
        
        if result.get('success'):
            executed_trades = result.get('executed_trades', [])
            portfolio = result.get('portfolio', {})
            
            return jsonify({
                'message': f'Professional strategy executed: {len(executed_trades)} trades',
                'trades': executed_trades,
                'rebalances': result.get('rebalances_executed', 0),
                'stop_losses': result.get('stop_losses_triggered', 0),
                'profits_taken': result.get('profits_taken', 0),
                'portfolio': portfolio
            })
        else:
            return jsonify({'error': 'Trading strategy failed', 'details': result}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/trade/kraken', methods=['POST'])
def trigger_kraken_trades():
    """Manually trigger Kraken aggressive trading"""
    try:
        if not kraken_bot_instance:
            return jsonify({'error': 'Kraken bot not initialized'}), 400
        
        # Get current balance
        portfolio = kraken_bot_instance.analyze_portfolio()
        current_balance = portfolio.get('total_eur_value', 0)
        
        if current_balance < 10:
            return jsonify({'error': f'Insufficient balance: €{current_balance:.2f}'}), 400
        
        # Execute professional strategy
        result = kraken_bot_instance.execute_professional_strategy()
        
        if result.get('success'):
            executed_trades = result.get('executed_trades', [])
            portfolio = result.get('portfolio', {})
            current_balance = portfolio.get('total_eur_value', 0)
            
            return jsonify({
                'message': f'Kraken trading executed: {len(executed_trades)} trades',
                'trades': executed_trades,
                'balance': current_balance,
                'target': current_balance * 2,
                'portfolio': portfolio
            })
        else:
            return jsonify({'error': 'Trading strategy failed', 'details': result}), 400
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def start_kraken_bot():
    """Start Kraken CRASH DETECTOR (FINAL VERSION)"""
    global kraken_bot_instance, kraken_thread, bot_running
    
    if trading_status['kraken']['running']:
        return
    
    try:
        if KrakenCrashDetector is None:
            raise ImportError("KrakenCrashDetector not available")
        
        kraken_bot_instance = KrakenCrashDetector()
        kraken_thread = threading.Thread(target=run_kraken_loop, daemon=True)
        kraken_thread.start()
        trading_status['kraken']['running'] = True
        bot_running = True
        logging.info("🚨 Kraken CRASH DETECTOR started (FINAL VERSION)")
    except Exception as e:
        logging.error(f"Failed to start Kraken bot: {e}")
        raise

@app.route('/stop', methods=['POST'])
def stop_bot():
    """Stop Kraken trading bot"""
    global bot_running
    
    bot_running = False
    trading_status['kraken']['running'] = False
    return jsonify({'message': 'Kraken professional trader stop signal sent'})

@app.route('/config')
def get_config():
    """Get current Kraken configuration"""
    # Check if Kraken keys are configured
    kraken_configured = bool(os.getenv('KRAKEN_API_KEY') and os.getenv('KRAKEN_PRIVATE_KEY'))
    
    return jsonify({
        'kraken': {
            'configured': kraken_configured,
            'strategy': 'MAJOR_CRASH_DETECTOR (FINAL)',
            'version': 'Fee-optimized for small accounts',
            'allowed_cryptos': ['BTC', 'ETH'],
            'leverage': '8:1',
            'crash_threshold': '10% drop',
            'pump_threshold': '15% rise',
            'scan_interval': '30 minutes',
            'max_monthly_trades': 3,
            'target': 'Make fees irrelevant through massive gains'
        }
    })



def run_kraken_loop():
    """Run the Kraken CRASH DETECTOR (FINAL VERSION) in a separate thread"""
    global kraken_bot_instance
    
    logging.info("🚨 Starting Kraken CRASH DETECTOR (FINAL VERSION)...")
    
    # Get starting balance
    starting_balance = kraken_bot_instance.get_available_balance()
    logging.info(f"Starting balance: €{starting_balance:.2f}")
    logging.info("Strategy: Wait for 10-20% market crashes/pumps")
    logging.info("Frequency: Maximum 3 trades per month")
    
    # Main detection loop
    scan_count = 0
    while trading_status['kraken']['running']:
        try:
            scan_count += 1
            logging.info(f"🔍 Crash detection scan #{scan_count}")
            
            # Scan for major opportunities
            result = kraken_bot_instance.scan_for_major_opportunities()
            
            if result.get('executed'):
                trade_record = result.get('trade_record')
                logging.info(f"🚨 MAJOR OPPORTUNITY EXECUTED!")
                logging.info(f"  Type: {trade_record['move_type']}")
                logging.info(f"  Magnitude: {trade_record['magnitude']*100:.1f}%")
                logging.info(f"  Trade Amount: €{trade_record['trade_amount']:.2f}")
                logging.info(f"  Expected Profit: €{trade_record['expected_profit']:.2f}")
                logging.info(f"  Order ID: {trade_record['order_id']}")
                
                trading_status['kraken']['trades'] += 1
                
                # Wait 1 hour after executing a trade
                logging.info("Waiting 1 hour after major trade...")
                for _ in range(3600):
                    if not trading_status['kraken']['running']:
                        break
                    time.sleep(1)
            else:
                opportunities = result.get('opportunities_found', 0)
                reason = result.get('reason', 'No major moves')
                logging.info(f"  Opportunities found: {opportunities}")
                logging.info(f"  Status: {reason}")
                
                # Wait 30 minutes before next scan
                logging.info("Waiting 30 minutes before next scan...")
                for _ in range(1800):  # 1800 seconds = 30 minutes
                    if not trading_status['kraken']['running']:
                        break
                    time.sleep(1)
                
        except Exception as e:
            logging.error(f"Crash detector error: {e}")
            time.sleep(600)  # Wait 10 minutes on error
    
    logging.info("🚨 Kraken CRASH DETECTOR stopped")

if __name__ == '__main__':
    import os
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Get port first
    port = int(os.environ.get('PORT', 8080))
    
    logging.info("🚨 Starting Kraken CRASH DETECTOR Web Interface (FINAL VERSION)")
    logging.info("   Strategy: Only trade on massive market moves")
    logging.info("   Frequency: Maximum 3 trades per month")
    logging.info("   Goal: Make fees irrelevant through large gains")
    
    # Auto-start Kraken bot when the web service starts
    try:
        start_kraken_bot()
    except Exception as e:
        logging.error(f"Failed to auto-start Kraken bot: {e}")
    
    logging.info(f"🌐 Web interface available at: http://localhost:{port}")
    logging.info("📊 Endpoints:")
    logging.info("   /status - Bot status and portfolio")
    logging.info("   /config - Trading configuration")
    logging.info("   /execute - Manual strategy execution")
    
    # Run Flask app
    app.run(host='0.0.0.0', port=port, debug=False)