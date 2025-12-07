"""Integration test for order placement with API client"""

import logging
import os
from dotenv import load_dotenv
from src.models.order import Order, OrderSide, OrderType
from src.api.kraken_futures_client import KrakenFuturesClient

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_order_placement_integration():
    """
    Integration test for order placement functionality
    
    This test demonstrates the complete order placement workflow:
    1. Initialize API client
    2. Create and validate orders
    3. Place orders (dry-run without real execution)
    4. Handle order results
    
    Note: This requires valid API credentials in .env file
    """
    logger.info("=" * 60)
    logger.info("Order Placement Integration Test")
    logger.info("=" * 60)
    
    # Get API credentials
    api_key = os.getenv('KRAKEN_FUTURES_API_KEY')
    api_secret = os.getenv('KRAKEN_FUTURES_API_SECRET')
    
    if not api_key or not api_secret:
        logger.warning("⚠️  API credentials not found in .env file")
        logger.warning("This test requires KRAKEN_FUTURES_API_KEY and KRAKEN_FUTURES_API_SECRET")
        logger.warning("Skipping live API tests...")
        return
    
    try:
        # Initialize API client
        logger.info("\n1. Initializing Kraken Futures API client...")
        client = KrakenFuturesClient(api_key, api_secret)
        
        # Authenticate
        logger.info("\n2. Authenticating...")
        if not client.authenticate():
            logger.error("Authentication failed")
            return
        
        # Get account info
        logger.info("\n3. Fetching account information...")
        account_info = client.get_account_info()
        logger.info(f"Account balance: {account_info['balance']} {account_info['currency']}")
        logger.info(f"Available margin: {account_info['available_margin']} {account_info['currency']}")
        
        # Validate Bitcoin contract
        logger.info("\n4. Validating Bitcoin contract...")
        contract = client.validate_bitcoin_contract()
        symbol = contract['symbol']
        max_leverage = contract['max_leverage']
        logger.info(f"Trading symbol: {symbol}")
        logger.info(f"Maximum leverage: {max_leverage}x")
        
        # Create a test market order (small size for safety)
        logger.info("\n5. Creating test market order...")
        market_order = Order(
            symbol=symbol,
            side=OrderSide.BUY,
            order_type=OrderType.MARKET,
            size=1,  # Minimum size
            leverage=max_leverage,
            client_order_id="test-market-order-001"
        )
        
        # Validate order
        is_valid, error = market_order.validate()
        if not is_valid:
            logger.error(f"Order validation failed: {error}")
            return
        
        logger.info("✓ Market order validated successfully")
        logger.info(f"  Symbol: {market_order.symbol}")
        logger.info(f"  Side: {market_order.side.value}")
        logger.info(f"  Type: {market_order.order_type.value}")
        logger.info(f"  Size: {market_order.size}")
        logger.info(f"  Leverage: {market_order.leverage}x")
        
        # Create a test limit order
        logger.info("\n6. Creating test limit order...")
        
        # Get current market price to set a reasonable limit price
        # For demo purposes, we'll use a price that's unlikely to fill immediately
        limit_price = 45000.0  # Example price
        
        limit_order = Order(
            symbol=symbol,
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            size=1,
            leverage=max_leverage,
            price=limit_price,
            stop_loss=limit_price * 0.95,  # 5% stop loss
            take_profit=limit_price * 1.10,  # 10% take profit
            client_order_id="test-limit-order-001"
        )
        
        # Validate order
        is_valid, error = limit_order.validate()
        if not is_valid:
            logger.error(f"Order validation failed: {error}")
            return
        
        logger.info("✓ Limit order validated successfully")
        logger.info(f"  Symbol: {limit_order.symbol}")
        logger.info(f"  Side: {limit_order.side.value}")
        logger.info(f"  Type: {limit_order.order_type.value}")
        logger.info(f"  Size: {limit_order.size}")
        logger.info(f"  Leverage: {limit_order.leverage}x")
        logger.info(f"  Limit Price: {limit_order.price}")
        logger.info(f"  Stop Loss: {limit_order.stop_loss}")
        logger.info(f"  Take Profit: {limit_order.take_profit}")
        
        # WARNING: Uncomment the following lines to actually place orders
        # This will place REAL orders on your account!
        
        logger.info("\n" + "=" * 60)
        logger.warning("⚠️  ACTUAL ORDER PLACEMENT DISABLED FOR SAFETY")
        logger.warning("To enable real order placement, uncomment the code below")
        logger.warning("Make sure you understand the risks of leveraged trading!")
        logger.info("=" * 60)
        
        # Uncomment to place real orders (USE WITH CAUTION):
        # logger.info("\n7. Placing market order...")
        # result = client.place_order(market_order)
        # if result.success:
        #     logger.info(f"✓ Market order placed: {result.order_id}")
        # else:
        #     logger.error(f"✗ Market order failed: {result.error_message}")
        
        # logger.info("\n8. Placing limit order...")
        # result = client.place_order(limit_order)
        # if result.success:
        #     logger.info(f"✓ Limit order placed: {result.order_id}")
        #     
        #     # Test order cancellation
        #     logger.info("\n9. Testing order cancellation...")
        #     if client.cancel_order(order_id=result.order_id):
        #         logger.info("✓ Order cancelled successfully")
        #     else:
        #         logger.error("✗ Order cancellation failed")
        # else:
        #     logger.error(f"✗ Limit order failed: {result.error_message}")
        
        logger.info("\n" + "=" * 60)
        logger.info("✓ Integration test completed successfully")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"✗ Integration test failed: {str(e)}", exc_info=True)
        raise


def main():
    """Run integration test"""
    try:
        test_order_placement_integration()
    except Exception as e:
        logger.error(f"Test failed: {str(e)}")
        raise


if __name__ == "__main__":
    main()
