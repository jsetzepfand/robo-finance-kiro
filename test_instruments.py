"""Test script for instrument and leverage discovery functionality"""

import logging
import sys
from src.api.kraken_futures_client import KrakenFuturesClient, APIError
from src.config.config_manager import ConfigManager

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_instrument_discovery():
    """Test instrument and leverage discovery methods"""
    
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
        
        # Test 1: Get all instruments
        logger.info("\n" + "="*60)
        logger.info("TEST 1: Get all instruments")
        logger.info("="*60)
        instruments = client.get_instruments()
        logger.info(f"✓ Successfully retrieved {len(instruments)} instruments")
        
        # Show first few instruments
        logger.info("\nSample instruments:")
        for i, inst in enumerate(instruments[:5]):
            logger.info(f"  {i+1}. {inst.get('symbol')} - "
                       f"Type: {inst.get('type')}, "
                       f"Tradeable: {inst.get('tradeable')}, "
                       f"Max Leverage: {inst.get('maxLeverage')}")
        
        # Test 2: Get Bitcoin contract
        logger.info("\n" + "="*60)
        logger.info("TEST 2: Identify Bitcoin contract")
        logger.info("="*60)
        bitcoin_contract = client.get_bitcoin_contract()
        if bitcoin_contract:
            logger.info(f"✓ Bitcoin contract found: {bitcoin_contract.get('symbol')}")
            logger.info(f"  - Type: {bitcoin_contract.get('type')}")
            logger.info(f"  - Tradeable: {bitcoin_contract.get('tradeable')}")
            logger.info(f"  - Max Leverage: {bitcoin_contract.get('maxLeverage')}")
        else:
            logger.error("✗ Bitcoin contract not found")
            return False
        
        # Test 3: Get max leverage for Bitcoin contract
        logger.info("\n" + "="*60)
        logger.info("TEST 3: Query maximum leverage")
        logger.info("="*60)
        symbol = bitcoin_contract.get('symbol')
        max_leverage = client.get_max_leverage(symbol)
        logger.info(f"✓ Maximum leverage for {symbol}: {max_leverage}x")
        
        # Test 4: Validate Bitcoin contract
        logger.info("\n" + "="*60)
        logger.info("TEST 4: Validate Bitcoin contract")
        logger.info("="*60)
        validated_contract = client.validate_bitcoin_contract()
        logger.info(f"✓ Bitcoin contract validated successfully")
        logger.info(f"  - Symbol: {validated_contract['symbol']}")
        logger.info(f"  - Type: {validated_contract['type']}")
        logger.info(f"  - Tradeable: {validated_contract['tradeable']}")
        logger.info(f"  - Max Leverage: {validated_contract['max_leverage']}x")
        logger.info(f"  - Contract Size: {validated_contract['contract_size']}")
        logger.info(f"  - Tick Size: {validated_contract['tick_size']}")
        
        # Test 5: Test error handling for invalid symbol
        logger.info("\n" + "="*60)
        logger.info("TEST 5: Error handling for invalid symbol")
        logger.info("="*60)
        try:
            client.get_max_leverage("INVALID_SYMBOL")
            logger.error("✗ Should have raised APIError for invalid symbol")
            return False
        except APIError as e:
            logger.info(f"✓ Correctly raised APIError: {e.message}")
        
        logger.info("\n" + "="*60)
        logger.info("ALL TESTS PASSED ✓")
        logger.info("="*60)
        return True
        
    except APIError as e:
        logger.error(f"API Error: {e.message}")
        if e.response:
            logger.error(f"Response: {e.response}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        return False


if __name__ == "__main__":
    success = test_instrument_discovery()
    sys.exit(0 if success else 1)
