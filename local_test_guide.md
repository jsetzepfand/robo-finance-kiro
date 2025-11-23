# Local Testing Guide

## Quick Start

1. **Setup Environment**
   ```bash
   # Install dependencies
   pip install -r requirements.txt
   
   # Copy and configure environment
   cp .env.example .env
   # Edit .env with your Oanda demo credentials
   ```

2. **Test the Web Interface**
   ```bash
   python web_interface.py
   ```
   
   The bot will start at: http://localhost:8080

3. **Test Endpoints**
   ```bash
   # Check health
   curl http://localhost:8080/health
   
   # Check status
   curl http://localhost:8080/status
   
   # View configuration
   curl http://localhost:8080/config
   ```

## Testing Options

### Option 1: Web Interface (Recommended for AWS testing)
```bash
python web_interface.py
```
- Mimics AWS App Runner environment
- Access via browser at http://localhost:8080
- Bot auto-starts when web service starts

### Option 2: Direct Bot (Original method)
```bash
python main.py
```
- Runs bot directly without web interface
- Good for testing core trading logic
- Ctrl+C to stop

### Option 3: Test Individual Components
```bash
# Test API connection
python -c "
from oanda_client import OandaClient
client = OandaClient()
print('Account Info:', client.get_account_info())
print('Balance:', client.get_account_balance())
"

# Test strategy signals
python -c "
from oanda_client import OandaClient
from trading_strategy import MomentumStrategy
client = OandaClient()
strategy = MomentumStrategy(client)
signal = strategy.get_signal('EUR_USD')
print('EUR/USD Signal:', signal)
"
```

## Web Interface Testing

Once running at http://localhost:8080, you can:

**Browser Testing:**
- Visit http://localhost:8080/status for JSON status
- Visit http://localhost:8080/health for health check
- Visit http://localhost:8080/config for current settings

**API Testing with curl:**
```bash
# Get current status
curl http://localhost:8080/status

# Stop the bot
curl -X POST http://localhost:8080/stop

# Start the bot
curl -X POST http://localhost:8080/start

# Check health (what AWS App Runner uses)
curl http://localhost:8080/health
```

## Expected Output

**Successful startup should show:**
```
INFO - Starting trading bot loop...
INFO - Account connected. Balance: €100000.00
INFO - Target: €100.0/day
INFO - Trading pairs: EUR_USD, GBP_USD, USD_JPY, EUR_GBP
* Running on all addresses (0.0.0.0)
* Running on http://127.0.0.1:8080
* Running on http://[::1]:8080
```

**Status endpoint should return:**
```json
{
  "bot_running": true,
  "daily_summary": {
    "date": "2024-10-29",
    "total_profit": 0,
    "trade_count": 0,
    "target_progress": 0,
    "remaining_target": 100,
    "trades_remaining": 10
  },
  "active_positions": 0
}
```

## Troubleshooting

**"Invalid API Key"**
- Check your .env file has correct OANDA_API_KEY
- Verify you're using demo account credentials

**"Module not found"**
- Run: `pip install -r requirements.txt`

**"Port already in use"**
- Change port: `PORT=8081 python web_interface.py`
- Or kill existing process: `lsof -ti:8080 | xargs kill`

**Bot not trading**
- Markets might be closed (forex trades 24/5)
- Check logs for "No trading opportunities found"
- Verify demo account has sufficient balance

## Development Tips

**Watch logs in real-time:**
```bash
tail -f trading_bot.log
```

**Test with different settings:**
```bash
# Lower profit target for testing
DAILY_PROFIT_TARGET=10 python web_interface.py

# More aggressive risk
RISK_PER_TRADE=0.05 python web_interface.py
```

**Quick API test:**
```bash
# Test without starting full bot
python -c "
from config import Config
print('Config loaded:', Config().OANDA_API_KEY[:10] + '...')
"
```