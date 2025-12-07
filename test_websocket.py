"""Test script for WebSocket market data subscription"""

import logging
import time
import sys
from src.config.config_manager import ConfigManager
from src.api.kraken_futures_client import KrakenFuturesClient

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def market_data_callback(data):
    """Callback function to process market data updates"""
    feed = data.get('feed', 'unknown')
    symbol = data.get('product_id', 'unknown')
    
    if feed == 'ticker':
        bid = data.get('bid')
        ask = data.get('ask')
        last_val = data.get('last')
        logger.info("[TICKER] %s: bid=%s, ask=%s, last=%s", symbol, bid, ask, last_val)
    elif feed == 'book':
        bids_count = len(data.get('bids', []))
        asks_count = len(data.get('asks', []))
        logger.info("[BOOK] %s: %d bids, %d asks", symbol, bids_count, asks_count)
    elif feed == 'trade':
        trades_count = len(data.get('trades', []))
        logger.info("[TRADE] %s: %d trades", symbol, trades_count)


def main():
    """Test WebSocket market data subscription"""
    try:
        # Load configuration
        logger.info("Loading configuration...")
        config_manager = ConfigManager()
        config = config_manager.load_config()
        
        # Initialize API client
        logger.info("Initializing Kraken Futures client...")
        client = KrakenFuturesClient(
            api_key=config.api_key,
            api_secret=config.api_secret,
            base_url=config.api_base_url
        )
        
        # Authenticate
        logger.info("Authenticating...")
        client.authenticate()
        
        # Get Bitcoin contract
        logger.info("Getting Bitcoin contract...")
        bitcoin_contract = client.get_bitcoin_contract()
        symbol = bitcoin_contract['symbol']
        logger.info(f"Trading symbol: {symbol}")
        
        # Subscribe to market data
        logger.info(f"Subscribing to market data for {symbol}...")
        client.subscribe_market_data(
            symbol=symbol,
            feeds=['ticker', 'book', 'trade'],
            callback=market_data_callback
        )
        
        logger.info("WebSocket subscription active. Monitoring market data...")
        logger.info("Press Ctrl+C to stop")
        
        # Monitor market data for 30 seconds
        start_time = time.time()
        check_interval = 5
        
        while time.time() - start_time < 30:
            time.sleep(check_interval)
            
            # Check market data health
            is_healthy = client.check_market_data_health(symbol, max_age_seconds=5)
            
            if is_healthy:
                # Get latest market data
                market_data = client.get_market_data(symbol)
                if market_data:
                    logger.info(f"Market Data Summary for {symbol}:")
                    logger.info(f"  Bid: {market_data.bid}")
                    logger.info(f"  Ask: {market_data.ask}")
                    logger.info(f"  Last: {market_data.last_price}")
                    logger.info(f"  Mark Price: {market_data.mark_price}")
                    logger.info(f"  Volume 24h: {market_data.volume_24h}")
                    logger.info(f"  Last Update: {market_data.timestamp}")
            else:
                logger.warning(f"Market data feed is not healthy for {symbol}")
        
        logger.info("Test completed successfully!")
        
        # Disconnect
        logger.info("Disconnecting WebSocket...")
        client.disconnect_websocket()
        
        return 0
        
    except KeyboardInterrupt:
        logger.info("\nTest interrupted by user")
        if 'client' in locals():
            client.disconnect_websocket()
        return 0
        
    except Exception as e:
        logger.error(f"Test failed: {str(e)}", exc_info=True)
        if 'client' in locals():
            client.disconnect_websocket()
        return 1


if __name__ == "__main__":
    sys.exit(main())
