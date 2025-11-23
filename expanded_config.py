import os
from dotenv import load_dotenv

load_dotenv()

class ExpandedConfig:
    # Oanda API settings
    OANDA_API_KEY = os.getenv('OANDA_API_KEY')
    OANDA_ACCOUNT_ID = os.getenv('OANDA_ACCOUNT_ID')
    OANDA_ENVIRONMENT = os.getenv('OANDA_ENVIRONMENT', 'practice')
    
    # API URLs
    OANDA_API_URL = {
        'practice': 'https://api-fxpractice.oanda.com',
        'live': 'https://api-fxtrade.oanda.com'
    }
    
    # Trading settings
    DAILY_PROFIT_TARGET = float(os.getenv('DAILY_PROFIT_TARGET', 100))
    BASE_CURRENCY = os.getenv('BASE_CURRENCY', 'EUR')
    RISK_PER_TRADE = float(os.getenv('RISK_PER_TRADE', 0.02))
    MAX_DAILY_TRADES = int(os.getenv('MAX_DAILY_TRADES', 10))
    
    # EXPANDED TRADING UNIVERSE
    CURRENCY_PAIRS = [
        # Major Forex Pairs (high liquidity)
        'EUR_USD', 'GBP_USD', 'USD_JPY', 'AUD_USD',
        'USD_CAD', 'USD_CHF', 'NZD_USD',
        
        # Cross Pairs (good volatility)
        'EUR_GBP', 'EUR_JPY', 'GBP_JPY', 'AUD_JPY',
        
        # Precious Metals (safe havens)
        'XAU_USD',  # Gold
        'XAG_USD',  # Silver
        
        # Major Stock Indices (equity exposure)
        'SPX500_USD',  # S&P 500
        'NAS100_USD', # NASDAQ
        'UK100_GBP',  # FTSE 100
        
        # Commodities (diversification)
        'BCO_USD',    # Brent Crude Oil
        'WTICO_USD',  # WTI Crude Oil
    ]
    
    # Alternative focused configurations
    FOREX_ONLY = [
        'EUR_USD', 'GBP_USD', 'USD_JPY', 'AUD_USD',
        'USD_CAD', 'USD_CHF', 'NZD_USD', 'EUR_GBP'
    ]
    
    METALS_FOCUS = [
        'XAU_USD', 'XAG_USD', 'XPD_USD', 'XPT_USD',
        'EUR_USD', 'USD_JPY'  # Add some forex for diversification
    ]
    
    INDICES_FOCUS = [
        'SPX500_USD', 'NAS100_USD', 'UK100_GBP', 'DE30_EUR',
        'FR40_EUR', 'JP225_USD', 'AUS200_AUD'
    ]
    
    COMMODITIES_FOCUS = [
        'BCO_USD', 'WTICO_USD', 'NATGAS_USD',
        'CORN_USD', 'WHEAT_USD', 'SUGAR_USD'
    ]
    
    @property
    def api_url(self):
        return self.OANDA_API_URL[self.OANDA_ENVIRONMENT]