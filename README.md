# Oanda Robo Trader

Automated forex trading bot for Oanda demo accounts targeting €100 daily profit using momentum-based strategies.

## Features

- **Automated Trading**: Runs continuously, scanning for opportunities every 5 minutes
- **Risk Management**: Built-in daily profit targets, trade limits, and position sizing
- **Technical Analysis**: Uses moving averages and RSI for signal generation
- **Multi-Currency**: Trades EUR/USD, GBP/USD, USD/JPY, EUR/GBP
- **Demo Safe**: Designed for Oanda practice accounts

## Quick Start

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure API Access**
   ```bash
   cp .env.example .env
   # Edit .env with your Oanda credentials
   ```

3. **Run the Bot**
   ```bash
   python main.py
   ```

## Configuration

Edit `.env` file with your Oanda demo account details:

```env
OANDA_API_KEY=your_demo_api_key
OANDA_ACCOUNT_ID=your_demo_account_id
OANDA_ENVIRONMENT=practice
DAILY_PROFIT_TARGET=100
```

## Trading Strategy

The bot uses a momentum strategy combining:
- **Moving Average Crossover**: 10-period vs 20-period MA
- **RSI Filter**: Avoids overbought/oversold conditions
- **Risk Management**: 2% risk per trade, max 10 trades/day

## Safety Features

- **Demo Only**: Configured for practice accounts by default
- **Daily Limits**: Stops at €100 profit or 10 trades
- **Loss Protection**: Pauses after losing streaks
- **Position Sizing**: Automatic risk-based sizing

## Monitoring

- Real-time logging to console and `trading_bot.log`
- Daily trade tracking in `daily_trades.json`
- Account balance and position monitoring

## Disclaimer

This is for educational purposes on demo accounts. Never risk money you can't afford to lose.
