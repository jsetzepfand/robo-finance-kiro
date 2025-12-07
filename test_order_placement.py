"""Test script for order placement functionality"""

import logging
from src.models.order import Order, OrderSide, OrderType, OrderStatus
from src.api.kraken_futures_client import KrakenFuturesClient
from src.config.config_manager import ConfigManager

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_order_validation():
    """Test order validation logic"""
    logger.info("=" * 60)
    logger.info("Testing Order Validation")
    logger.info("=" * 60)
    
    # Test valid market order
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        size=1,
        leverage=50
    )
    is_valid, error = order.validate()
    logger.info(f"Valid market order: {is_valid} (error: {error})")
    assert is_valid, "Valid market order should pass validation"
    
    # Test valid limit order
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        size=1,
        leverage=50,
        price=50000.0
    )
    is_valid, error = order.validate()
    logger.info(f"Valid limit order: {is_valid} (error: {error})")
    assert is_valid, "Valid limit order should pass validation"
    
    # Test invalid order - negative size
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        size=-1,
        leverage=50
    )
    is_valid, error = order.validate()
    logger.info(f"Invalid order (negative size): {is_valid} (error: {error})")
    assert not is_valid, "Negative size should fail validation"
    
    # Test invalid order - limit without price
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        size=1,
        leverage=50
    )
    is_valid, error = order.validate()
    logger.info(f"Invalid limit order (no price): {is_valid} (error: {error})")
    assert not is_valid, "Limit order without price should fail validation"
    
    # Test invalid order - excessive leverage
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        size=1,
        leverage=150
    )
    is_valid, error = order.validate()
    logger.info(f"Invalid order (excessive leverage): {is_valid} (error: {error})")
    assert not is_valid, "Excessive leverage should fail validation"
    
    # Test order with stop-loss and take-profit
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        size=1,
        leverage=50,
        price=50000.0,
        stop_loss=49000.0,
        take_profit=52000.0
    )
    is_valid, error = order.validate()
    logger.info(f"Order with SL/TP: {is_valid} (error: {error})")
    assert is_valid, "Order with valid SL/TP should pass validation"
    
    logger.info("✓ All validation tests passed!")
    print()


def test_order_api_conversion():
    """Test order to API parameter conversion"""
    logger.info("=" * 60)
    logger.info("Testing Order API Conversion")
    logger.info("=" * 60)
    
    # Test market order conversion
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        size=1,
        leverage=50
    )
    params = order.to_api_params()
    logger.info(f"Market order params: {params}")
    assert params['symbol'] == 'PI_XBTUSD'
    assert params['side'] == 'buy'
    assert params['orderType'] == 'mkt'
    assert params['size'] == 1
    assert params['leverage'] == 50
    
    # Test limit order conversion
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.SELL,
        order_type=OrderType.LIMIT,
        size=2,
        leverage=25,
        price=51000.0,
        client_order_id="test-order-123"
    )
    params = order.to_api_params()
    logger.info(f"Limit order params: {params}")
    assert params['symbol'] == 'PI_XBTUSD'
    assert params['side'] == 'sell'
    assert params['orderType'] == 'lmt'
    assert params['size'] == 2
    assert params['leverage'] == 25
    assert params['limitPrice'] == 51000.0
    assert params['cliOrdId'] == 'test-order-123'
    
    # Test reduce-only order
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.SELL,
        order_type=OrderType.MARKET,
        size=1,
        leverage=50,
        reduce_only=True
    )
    params = order.to_api_params()
    logger.info(f"Reduce-only order params: {params}")
    assert params['reduceOnly'] == 'true'
    
    logger.info("✓ All API conversion tests passed!")
    print()


def test_order_result_parsing():
    """Test OrderResult parsing from API responses"""
    logger.info("=" * 60)
    logger.info("Testing OrderResult Parsing")
    logger.info("=" * 60)
    
    from src.models.order import OrderResult
    
    # Test successful order response
    success_response = {
        'result': 'success',
        'sendStatus': {
            'order_id': '12345-67890-abcdef',
            'status': 'placed',
            'receivedTime': '2024-01-01T12:00:00Z',
            'cliOrdId': 'test-123'
        }
    }
    result = OrderResult.from_api_response(success_response, success=True)
    logger.info(f"Successful order result: success={result.success}, order_id={result.order_id}, status={result.status}")
    assert result.success
    assert result.order_id == '12345-67890-abcdef'
    assert result.status == OrderStatus.PLACED
    
    # Test filled order response
    filled_response = {
        'result': 'success',
        'sendStatus': {
            'order_id': '12345-67890-filled',
            'status': 'filled',
            'filledSize': 1.0,
            'avgFillPrice': 50000.0,
            'receivedTime': '2024-01-01T12:00:00Z'
        }
    }
    result = OrderResult.from_api_response(filled_response, success=True)
    logger.info(f"Filled order result: success={result.success}, filled_size={result.filled_size}, avg_price={result.average_price}")
    assert result.success
    assert result.status == OrderStatus.FILLED
    assert result.filled_size == 1.0
    assert result.average_price == 50000.0
    
    # Test error response
    error_response = {
        'result': 'error',
        'error': 'Insufficient margin'
    }
    result = OrderResult.from_api_response(error_response, success=False)
    logger.info(f"Error order result: success={result.success}, error={result.error_message}")
    assert not result.success
    assert 'Insufficient margin' in result.error_message
    
    logger.info("✓ All OrderResult parsing tests passed!")
    print()


def main():
    """Run all tests"""
    logger.info("Starting Order Placement Tests")
    logger.info("=" * 60)
    print()
    
    try:
        # Run unit tests
        test_order_validation()
        test_order_api_conversion()
        test_order_result_parsing()
        
        logger.info("=" * 60)
        logger.info("✓ ALL TESTS PASSED!")
        logger.info("=" * 60)
        
        # Note: We don't test actual API calls here to avoid placing real orders
        logger.info("\nNote: Actual API order placement not tested (requires live API credentials)")
        logger.info("To test with real API:")
        logger.info("1. Ensure .env file has valid Kraken Futures API credentials")
        logger.info("2. Use testnet/demo environment for safety")
        logger.info("3. Start with very small position sizes")
        
    except AssertionError as e:
        logger.error(f"✗ Test failed: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"✗ Unexpected error: {str(e)}")
        raise


if __name__ == "__main__":
    main()
