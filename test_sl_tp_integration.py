"""Integration test for Stop-Loss and Take-Profit with order placement"""

import logging
from datetime import datetime
from src.models.order import Order, OrderSide, OrderType
from src.models.position import Position, PositionSide
from src.config.config_manager import RiskConfig
from src.risk.sl_tp_manager import StopLossTakeProfitManager

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_complete_sl_tp_workflow():
    """Test complete workflow: order creation -> position tracking -> SL/TP monitoring"""
    logger.info("=" * 60)
    logger.info("Testing Complete SL/TP Workflow")
    logger.info("=" * 60)
    
    # Initialize SL/TP manager with risk config
    risk_config = RiskConfig(
        stop_loss_pct=0.05,      # 5% stop-loss
        take_profit_pct=0.10     # 10% take-profit
    )
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Step 1: Create an order with SL/TP
    logger.info("\n--- Step 1: Create Order with SL/TP ---")
    
    entry_price = 50000.0
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        size=1.0,
        leverage=50,
        price=entry_price
    )
    
    # Add SL/TP to the order
    order = sl_tp_manager.add_sl_tp_to_order(order)
    
    logger.info(f"Order created:")
    logger.info(f"  Entry: {order.price}")
    logger.info(f"  Stop-Loss: {order.stop_loss}")
    logger.info(f"  Take-Profit: {order.take_profit}")
    
    assert order.stop_loss is not None, "Stop-loss should be set"
    assert order.take_profit is not None, "Take-profit should be set"
    
    # Validate order
    is_valid, error = order.validate()
    assert is_valid, f"Order should be valid: {error}"
    
    # Step 2: Simulate order fill and create position
    logger.info("\n--- Step 2: Simulate Order Fill ---")
    
    position = Position(
        id="pos-12345",
        symbol=order.symbol,
        side=PositionSide.LONG,
        size=order.size,
        entry_price=order.price,
        current_price=order.price,
        leverage=order.leverage,
        margin_used=order.price * order.size / order.leverage,
        stop_loss=order.stop_loss,
        take_profit=order.take_profit
    )
    
    logger.info(f"Position opened:")
    logger.info(f"  ID: {position.id}")
    logger.info(f"  Side: {position.side.value}")
    logger.info(f"  Size: {position.size}")
    logger.info(f"  Entry: {position.entry_price}")
    logger.info(f"  Stop-Loss: {position.stop_loss}")
    logger.info(f"  Take-Profit: {position.take_profit}")
    logger.info(f"  Margin Used: {position.margin_used}")
    
    # Step 3: Monitor position with price updates
    logger.info("\n--- Step 3: Monitor Position ---")
    
    # Scenario A: Price moves favorably (but not to TP)
    logger.info("\nScenario A: Price moves up to 51,000 (favorable)")
    current_price = 51000.0
    position.update_current_price(current_price)
    
    should_close, reason = sl_tp_manager.check_position_triggers(position, current_price)
    logger.info(f"  Current Price: {current_price}")
    logger.info(f"  Unrealized PnL: {position.unrealized_pnl}")
    logger.info(f"  Should Close: {should_close} (reason: {reason})")
    
    assert not should_close, "Should not close position yet"
    assert position.unrealized_pnl > 0, "Should have profit"
    
    # Scenario B: Price hits stop-loss
    logger.info("\nScenario B: Price drops to 47,000 (stop-loss triggered)")
    current_price = 47000.0
    position.update_current_price(current_price)
    
    should_close, reason = sl_tp_manager.check_position_triggers(position, current_price)
    logger.info(f"  Current Price: {current_price}")
    logger.info(f"  Unrealized PnL: {position.unrealized_pnl}")
    logger.info(f"  Should Close: {should_close} (reason: {reason})")
    
    assert should_close, "Should close position"
    assert reason == 'stop_loss', "Reason should be stop_loss"
    assert position.unrealized_pnl < 0, "Should have loss"
    
    # Create close order
    close_order = sl_tp_manager.create_close_order(position, reason=reason)
    logger.info(f"\nClose order created:")
    logger.info(f"  Side: {close_order.side.value}")
    logger.info(f"  Type: {close_order.order_type.value}")
    logger.info(f"  Size: {close_order.size}")
    logger.info(f"  Reduce Only: {close_order.reduce_only}")
    
    assert close_order.side == OrderSide.SELL, "Should be sell order to close long"
    assert close_order.reduce_only, "Should be reduce-only"
    
    logger.info("\n✓ Complete workflow test passed!")
    print()


def test_take_profit_scenario():
    """Test scenario where take-profit is triggered"""
    logger.info("=" * 60)
    logger.info("Testing Take-Profit Scenario")
    logger.info("=" * 60)
    
    risk_config = RiskConfig(stop_loss_pct=0.05, take_profit_pct=0.10)
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Create position
    position = Position(
        id="pos-tp-test",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=2.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=50,
        margin_used=2000.0,
        stop_loss=47500.0,
        take_profit=55000.0
    )
    
    logger.info(f"Initial position:")
    logger.info(f"  Entry: {position.entry_price}")
    logger.info(f"  Stop-Loss: {position.stop_loss}")
    logger.info(f"  Take-Profit: {position.take_profit}")
    
    # Price moves to take-profit
    logger.info("\nPrice moves to take-profit level (55,000)")
    current_price = 55000.0
    position.update_current_price(current_price)
    
    should_close, reason = sl_tp_manager.check_position_triggers(position, current_price)
    
    logger.info(f"  Current Price: {current_price}")
    logger.info(f"  Unrealized PnL: {position.unrealized_pnl}")
    logger.info(f"  PnL %: {position.calculate_pnl_percentage():.2f}%")
    logger.info(f"  Should Close: {should_close} (reason: {reason})")
    
    assert should_close, "Should close position at take-profit"
    assert reason == 'take_profit', "Reason should be take_profit"
    assert position.unrealized_pnl > 0, "Should have profit"
    
    # Expected profit: (55000 - 50000) * 2 = 10,000
    expected_pnl = 10000.0
    assert abs(position.unrealized_pnl - expected_pnl) < 0.01, f"PnL should be {expected_pnl}"
    
    # Create close order
    close_order = sl_tp_manager.create_close_order(position, reason=reason)
    
    logger.info(f"\nClose order for take-profit:")
    logger.info(f"  Side: {close_order.side.value}")
    logger.info(f"  Size: {close_order.size}")
    logger.info(f"  Client Order ID: {close_order.client_order_id}")
    
    assert 'take_profit' in close_order.client_order_id, "Order ID should indicate take-profit"
    
    logger.info("\n✓ Take-profit scenario test passed!")
    print()


def test_short_position_sl_tp():
    """Test SL/TP for short positions"""
    logger.info("=" * 60)
    logger.info("Testing Short Position SL/TP")
    logger.info("=" * 60)
    
    risk_config = RiskConfig(stop_loss_pct=0.05, take_profit_pct=0.10)
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Create short order
    entry_price = 50000.0
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.SELL,
        order_type=OrderType.LIMIT,
        size=1.0,
        leverage=50,
        price=entry_price
    )
    
    # Add SL/TP
    order = sl_tp_manager.add_sl_tp_to_order(order)
    
    logger.info(f"Short order with SL/TP:")
    logger.info(f"  Entry: {order.price}")
    logger.info(f"  Stop-Loss: {order.stop_loss} (should be above entry)")
    logger.info(f"  Take-Profit: {order.take_profit} (should be below entry)")
    
    assert order.stop_loss > entry_price, "Short SL should be above entry"
    assert order.take_profit < entry_price, "Short TP should be below entry"
    
    # Create short position
    position = Position(
        id="pos-short-1",
        symbol=order.symbol,
        side=PositionSide.SHORT,
        size=order.size,
        entry_price=order.price,
        current_price=order.price,
        leverage=order.leverage,
        margin_used=1000.0,
        stop_loss=order.stop_loss,
        take_profit=order.take_profit
    )
    
    # Test stop-loss trigger (price goes up)
    logger.info("\nTest stop-loss: price rises to 53,000")
    current_price = 53000.0
    position.update_current_price(current_price)
    
    should_close, reason = sl_tp_manager.check_position_triggers(position, current_price)
    
    logger.info(f"  Current Price: {current_price}")
    logger.info(f"  Unrealized PnL: {position.unrealized_pnl}")
    logger.info(f"  Should Close: {should_close} (reason: {reason})")
    
    assert should_close, "Should trigger stop-loss"
    assert reason == 'stop_loss', "Reason should be stop_loss"
    assert position.unrealized_pnl < 0, "Should have loss"
    
    # Reset position and test take-profit (price goes down)
    position.current_price = entry_price
    position.unrealized_pnl = 0
    
    logger.info("\nTest take-profit: price drops to 44,000")
    current_price = 44000.0
    position.update_current_price(current_price)
    
    should_close, reason = sl_tp_manager.check_position_triggers(position, current_price)
    
    logger.info(f"  Current Price: {current_price}")
    logger.info(f"  Unrealized PnL: {position.unrealized_pnl}")
    logger.info(f"  Should Close: {should_close} (reason: {reason})")
    
    assert should_close, "Should trigger take-profit"
    assert reason == 'take_profit', "Reason should be take_profit"
    assert position.unrealized_pnl > 0, "Should have profit"
    
    logger.info("\n✓ Short position SL/TP test passed!")
    print()


def test_multiple_positions_monitoring():
    """Test monitoring multiple positions simultaneously"""
    logger.info("=" * 60)
    logger.info("Testing Multiple Positions Monitoring")
    logger.info("=" * 60)
    
    risk_config = RiskConfig(stop_loss_pct=0.05, take_profit_pct=0.10)
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Create multiple positions
    positions = [
        Position(
            id="pos-1",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=1.0,
            entry_price=50000.0,
            current_price=50000.0,
            leverage=50,
            margin_used=1000.0,
            stop_loss=47500.0,
            take_profit=55000.0
        ),
        Position(
            id="pos-2",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=2.0,
            entry_price=51000.0,
            current_price=51000.0,
            leverage=50,
            margin_used=2040.0,
            stop_loss=48450.0,
            take_profit=56100.0
        ),
        Position(
            id="pos-3",
            symbol="PI_XBTUSD",
            side=PositionSide.SHORT,
            size=1.5,
            entry_price=52000.0,
            current_price=52000.0,
            leverage=50,
            margin_used=1560.0,
            stop_loss=54600.0,
            take_profit=46800.0
        )
    ]
    
    logger.info(f"Monitoring {len(positions)} positions")
    
    # Simulate market price update
    market_price = 48000.0
    logger.info(f"\nMarket price update: {market_price}")
    
    positions_to_close = []
    
    for position in positions:
        position.update_current_price(market_price)
        should_close, reason = sl_tp_manager.check_position_triggers(position, market_price)
        
        logger.info(f"\n  Position {position.id}:")
        logger.info(f"    Side: {position.side.value}")
        logger.info(f"    Entry: {position.entry_price}")
        logger.info(f"    SL: {position.stop_loss}, TP: {position.take_profit}")
        logger.info(f"    Current PnL: {position.unrealized_pnl:.2f}")
        logger.info(f"    Should Close: {should_close} ({reason})")
        
        if should_close:
            positions_to_close.append((position, reason))
    
    logger.info(f"\n{len(positions_to_close)} position(s) need to be closed")
    
    # Verify results
    # pos-1: entry 50000, SL 47500, current 48000 -> should NOT trigger (48000 > 47500)
    # pos-2: entry 51000, SL 48450, current 48000 -> should trigger SL (48000 < 48450)
    # pos-3: entry 52000 (short), TP 46800, current 48000 -> should not trigger (48000 > 46800)
    
    assert len(positions_to_close) == 1, "Should close 1 position (pos-2)"
    
    # Create close orders
    for position, reason in positions_to_close:
        close_order = sl_tp_manager.create_close_order(position, reason=reason)
        logger.info(f"\nCreated close order for {position.id}: {close_order.side.value} {close_order.size} contracts")
    
    logger.info("\n✓ Multiple positions monitoring test passed!")
    print()


def main():
    """Run all integration tests"""
    logger.info("Starting Stop-Loss and Take-Profit Integration Tests")
    logger.info("=" * 60)
    print()
    
    try:
        test_complete_sl_tp_workflow()
        test_take_profit_scenario()
        test_short_position_sl_tp()
        test_multiple_positions_monitoring()
        
        logger.info("=" * 60)
        logger.info("✓ ALL INTEGRATION TESTS PASSED!")
        logger.info("=" * 60)
        logger.info("\nSummary:")
        logger.info("- Stop-loss and take-profit calculations work correctly")
        logger.info("- Orders can be created with SL/TP levels")
        logger.info("- Position monitoring detects SL/TP triggers")
        logger.info("- Close orders are created appropriately")
        logger.info("- Both long and short positions are handled correctly")
        logger.info("- Multiple positions can be monitored simultaneously")
        
    except AssertionError as e:
        logger.error(f"✗ Test failed: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"✗ Unexpected error: {str(e)}")
        raise


if __name__ == "__main__":
    main()
