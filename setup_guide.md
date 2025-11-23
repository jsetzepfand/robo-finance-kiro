# Oanda Robo Trader Setup Guide

## Prerequisites

1. **Oanda Demo Account**
   - Sign up at https://www.oanda.com/demo-account/
   - Get your API key and account ID from the account dashboard

2. **Python 3.8+**
   - Install from https://python.org or use your system package manager

## Step-by-Step Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
# Copy the example environment file
cp .env.example .env

# Edit with your credentials
nano .env  # or use your preferred editor
```

Required settings in `.env`:
```env
OANDA_API_KEY=your_demo_api_key_here
OANDA_ACCOUNT_ID=your_demo_account_id_here
OANDA_ENVIRONMENT=practice
DAILY_PROFIT_TARGET=100
```

### 3. Test Connection
```bash
python -c "from oanda_client import OandaClient; print(OandaClient().get_account_info())"
```

### 4. Start Trading
```bash
python main.py
```

## Getting Your Oanda Credentials

1. **Login to Oanda Demo Account**
   - Go to https://trade.oanda.com/
   - Login with your demo account

2. **Generate API Key**
   - Navigate to "Manage API Access"
   - Click "Generate" for a new API key
   - Copy the key (you won't see it again!)

3. **Find Account ID**
   - Look in the account dropdown
   - Format: XXX-XXX-XXXXXXXX-XXX

## Configuration Options

| Setting | Default | Description |
|---------|---------|-------------|
| `DAILY_PROFIT_TARGET` | 100 | Target profit in EUR |
| `RISK_PER_TRADE` | 0.02 | Risk 2% of account per trade |
| `MAX_DAILY_TRADES` | 10 | Maximum trades per day |

## Troubleshooting

**"Invalid API Key"**
- Verify your API key is correct
- Ensure you're using the practice environment

**"Insufficient Funds"**
- Check your demo account balance
- Reduce position sizes in risk_manager.py

**"No Trading Opportunities"**
- Markets may be closed or low volatility
- Bot scans every 5 minutes automatically

## Safety Reminders

- This bot is designed for DEMO accounts only
- Never use real money without thorough testing
- Monitor the bot's performance regularly
- Start with small position sizes