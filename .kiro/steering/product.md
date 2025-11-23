# Product Overview

This is a Python-based automated forex trading system that integrates with the Oanda API. The system implements a momentum-based trading strategy using technical indicators like moving averages and RSI to generate buy/sell signals for major currency pairs.

## Key Features
- Automated trading with Oanda broker integration
- Momentum strategy using moving averages and RSI indicators
- Risk management with configurable position sizing
- Support for multiple currency pairs (EUR_USD, GBP_USD, USD_JPY, EUR_GBP)
- Practice and live trading environment support

## Trading Logic
The system uses a crossover strategy between short-term (10-period) and long-term (20-period) moving averages, combined with RSI filtering to avoid overbought/oversold conditions. Position sizes are calculated based on account balance and risk tolerance.