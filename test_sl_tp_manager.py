"""Test script for Stop-Loss and Take-Profit functionality"""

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


def test_stop_loss_calculation():
    """Test stop-loss price calculation"""
    logger.info("=" * 60)
    logger.info("Testing Stop-Loss Calculation")
    logger.info("=" * 60)
    
    risk_config = RiskConfig(stop_loss_pct=0.05)  # 5% stop-loss
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Test long position stop-loss (should be below entry)
    entry_price = 50000.0
    sl_long = sl_tp_manager.calculate_stop_loss_price(entry_price, PositionSide.LONG)
    expected_sl_long = 50000.0 * 0.95  # 5% below
    logger.info(f"Long position SL: entry={entry_price}, sl={sl_long}, expected={expected_sl_long}")
    assert abs(sl_long - expected_sl_long) < 0.01, f"Long SL mismatch: {sl_long} != {expected_sl_long}"
    assert sl_long < entry_price, "Long SL should be below entry price"
    
    # Test short position stop-loss (should be above entry)
    sl_short = sl_tp_manager.calculate_stop_loss_price(entry_price, PositionSide.SHORT)
    expected_sl_short = 50000.0 * 1.05  # 5% above
    logger.info(f"Short position SL: entry={entry_price}, sl={sl_short}, expected={expected_sl_short}")
    assert abs(sl_short - expected_sl_short) < 0.01, f"Short SL mismatch: {sl_short} != {expected_sl_short}"
    assert sl_short > entry_price, "Short SL should be above entry price"
    
    # Test custom stop-loss percentage
    custom_sl = sl_tp_manager.calculate_stop_loss_price(entry_price, PositionSide.LONG, stop_loss_pct=0.10)
    expected_custom = 50000.0 * 0.90  # 10% below
    logger.info(f"Custom 10% SL: entry={entry_price}, sl={custom_sl}, expected={expected_custom}")
    assert abs(custom_sl - expected_custom) < 0.01, f"Custom SL mismatch: {custom_sl} != {expected_custom}"
    
    logger.info("✓ Stop-loss calculation tests passed!")
    print()


def test_take_profit_calculation():
    """Test take-profit price calculation"""
    logger.info("=" * 60)
    logger.info("Testing Take-Profit Calculation")
    logger.info("=" * 60)
    
    risk_config = RiskConfig(take_profit_pct=0.10)  # 10% take-profit
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Test long position take-profit (should be above entry)
    entry_price = 50000.0
    tp_long = sl_tp_manager.calculate_take_profit_price(entry_price, PositionSide.LONG)
    expected_tp_long = 50000.0 * 1.10  # 10% above
    logger.info(f"Long position TP: entry={entry_price}, tp={tp_long}, expected={expected_tp_long}")
    assert abs(tp_long - expected_tp_long) < 0.01, f"Long TP mismatch: {tp_long} != {expected_tp_long}"
    assert tp_long > entry_price, "Long TP should be above entry price"
    
    # Test short position take-profit (should be below entry)
    tp_short = sl_tp_manager.calculate_take_profit_price(entry_price, PositionSide.SHORT)
    expected_tp_short = 50000.0 * 0.90  # 10% below
    logger.info(f"Short position TP: entry={entry_price}, tp={tp_short}, expected={expected_tp_short}")
    assert abs(tp_short - expected_tp_short) < 0.01, f"Short TP mismatch: {tp_short} != {expected_tp_short}"
    assert tp_short < entry_price, "Short TP should be below entry price"
    
    # Test custom take-profit percentage
    custom_tp = sl_tp_manager.calculate_take_profit_price(entry_price, PositionSide.LONG, take_profit_pct=0.20)
    expected_custom = 50000.0 * 1.20  # 20% above
    logger.info(f"Custom 20% TP: entry={entry_price}, tp={custom_tp}, expected={expected_custom}")
    assert abs(custom_tp - expected_custom) < 0.01, f"Custom TP mismatch: {custom_tp} != {expected_custom}"
    
    logger.info("✓ Take-profit calculation tests passed!")
    print()


def test_add_sl_tp_to_order():
    """Test adding SL/TP to orders"""
    logger.info("=" * 60)
    logger.info("Testing Add SL/TP to Order")
    logger.info("=" * 60)
    
    risk_config = RiskConfig(stop_loss_pct=0.05, take_profit_pct=0.10)
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Test limit order with explicit price
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        size=1,
        leverage=50,
        price=50000.0
    )
    
    order_with_sl_tp = sl_tp_manager.add_sl_tp_to_order(order)
    
    logger.info(f"Order with SL/TP: entry={order.price}, sl={order_with_sl_tp.stop_loss}, tp={order_with_sl_tp.take_profit}")
    
    assert order_with_sl_tp.stop_loss is not None, "Stop-loss should be set"
    assert order_with_sl_tp.take_profit is not None, "Take-profit should be set"
    assert order_with_sl_tp.stop_loss < order.price, "SL should be below entry for buy order"
    assert order_with_sl_tp.take_profit > order.price, "TP should be above entry for buy order"
    
    # Verify exact values
    expected_sl = 50000.0 * 0.95
    expected_tp = 50000.0 * 1.10
    assert abs(order_with_sl_tp.stop_loss - expected_sl) < 0.01, "SL value mismatch"
    assert abs(order_with_sl_tp.take_profit - expected_tp) < 0.01, "TP value mismatch"
    
    # Test sell order
    sell_order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.SELL,
        order_type=OrderType.LIMIT,
        size=1,
        leverage=50,
        price=50000.0
    )
    
    sell_order_with_sl_tp = sl_tp_manager.add_sl_tp_to_order(sell_order)
    
    logger.info(f"Sell order with SL/TP: entry={sell_order.price}, sl={sell_order_with_sl_tp.stop_loss}, tp={sell_order_with_sl_tp.take_profit}")
    
    assert sell_order_with_sl_tp.stop_loss > sell_order.price, "SL should be above entry for sell order"
    assert sell_order_with_sl_tp.take_profit < sell_order.price, "TP should be below entry for sell order"
    
    logger.info("✓ Add SL/TP to order tests passed!")
    print()


def test_stop_loss_trigger():
    """Test stop-loss trigger detection"""
    logger.info("=" * 60)
    logger.info("Testing Stop-Loss Trigger Detection")
    logger.info("=" * 60)
    
    risk_config = RiskConfig(stop_loss_pct=0.05)
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Create long position with stop-loss
    long_position = Position(
        id="test-long-1",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=1.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=50,
        margin_used=1000.0,
        stop_loss=47500.0  # 5% below entry
    )
    
    # Test: price above stop-loss (should not trigger)
    should_trigger = sl_tp_manager.should_trigger_stop_loss(long_position, 48000.0)
    logger.info(f"Long position, price above SL: triggered={should_trigger}")
    assert not should_trigger, "Should not trigger when price is above SL"
    
    # Test: price at stop-loss (should trigger)
    should_trigger = sl_tp_manager.should_trigger_stop_loss(long_position, 47500.0)
    logger.info(f"Long position, price at SL: triggered={should_trigger}")
    assert should_trigger, "Should trigger when price reaches SL"
    
    # Test: price below stop-loss (should trigger)
    should_trigger = sl_tp_manager.should_trigger_stop_loss(long_position, 47000.0)
    logger.info(f"Long position, price below SL: triggered={should_trigger}")
    assert should_trigger, "Should trigger when price is below SL"
    
    # Create short position with stop-loss
    short_position = Position(
        id="test-short-1",
        symbol="PI_XBTUSD",
        side=PositionSide.SHORT,
        size=1.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=50,
        margin_used=1000.0,
        stop_loss=52500.0  # 5% above entry
    )
    
    # Test: price below stop-loss (should not trigger)
    should_trigger = sl_tp_manager.should_trigger_stop_loss(short_position, 52000.0)
    logger.info(f"Short position, price below SL: triggered={should_trigger}")
    assert not should_trigger, "Should not trigger when price is below SL"
    
    # Test: price at stop-loss (should trigger)
    should_trigger = sl_tp_manager.should_trigger_stop_loss(short_position, 52500.0)
    logger.info(f"Short position, price at SL: triggered={should_trigger}")
    assert should_trigger, "Should trigger when price reaches SL"
    
    # Test: price above stop-loss (should trigger)
    should_trigger = sl_tp_manager.should_trigger_stop_loss(short_position, 53000.0)
    logger.info(f"Short position, price above SL: triggered={should_trigger}")
    assert should_trigger, "Should trigger when price is above SL"
    
    logger.info("✓ Stop-loss trigger tests passed!")
    print()


def test_take_profit_trigger():
    """Test take-profit trigger detection"""
    logger.info("=" * 60)
    logger.info("Testing Take-Profit Trigger Detection")
    logger.info("=" * 60)
    
    risk_config = RiskConfig(take_profit_pct=0.10)
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Create long position with take-profit
    long_position = Position(
        id="test-long-1",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=1.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=50,
        margin_used=1000.0,
        take_profit=55000.0  # 10% above entry
    )
    
    # Test: price below take-profit (should not trigger)
    should_trigger = sl_tp_manager.should_trigger_take_profit(long_position, 54000.0)
    logger.info(f"Long position, price below TP: triggered={should_trigger}")
    assert not should_trigger, "Should not trigger when price is below TP"
    
    # Test: price at take-profit (should trigger)
    should_trigger = sl_tp_manager.should_trigger_take_profit(long_position, 55000.0)
    logger.info(f"Long position, price at TP: triggered={should_trigger}")
    assert should_trigger, "Should trigger when price reaches TP"
    
    # Test: price above take-profit (should trigger)
    should_trigger = sl_tp_manager.should_trigger_take_profit(long_position, 56000.0)
    logger.info(f"Long position, price above TP: triggered={should_trigger}")
    assert should_trigger, "Should trigger when price is above TP"
    
    # Create short position with take-profit
    short_position = Position(
        id="test-short-1",
        symbol="PI_XBTUSD",
        side=PositionSide.SHORT,
        size=1.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=50,
        margin_used=1000.0,
        take_profit=45000.0  # 10% below entry
    )
    
    # Test: price above take-profit (should not trigger)
    should_trigger = sl_tp_manager.should_trigger_take_profit(short_position, 46000.0)
    logger.info(f"Short position, price above TP: triggered={should_trigger}")
    assert not should_trigger, "Should not trigger when price is above TP"
    
    # Test: price at take-profit (should trigger)
    should_trigger = sl_tp_manager.should_trigger_take_profit(short_position, 45000.0)
    logger.info(f"Short position, price at TP: triggered={should_trigger}")
    assert should_trigger, "Should trigger when price reaches TP"
    
    # Test: price below take-profit (should trigger)
    should_trigger = sl_tp_manager.should_trigger_take_profit(short_position, 44000.0)
    logger.info(f"Short position, price below TP: triggered={should_trigger}")
    assert should_trigger, "Should trigger when price is below TP"
    
    logger.info("✓ Take-profit trigger tests passed!")
    print()


def test_check_position_triggers():
    """Test combined SL/TP trigger checking"""
    logger.info("=" * 60)
    logger.info("Testing Combined Position Trigger Checking")
    logger.info("=" * 60)
    
    risk_config = RiskConfig(stop_loss_pct=0.05, take_profit_pct=0.10)
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Create position with both SL and TP
    position = Position(
        id="test-1",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=1.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=50,
        margin_used=1000.0,
        stop_loss=47500.0,  # 5% below
        take_profit=55000.0  # 10% above
    )
    
    # Test: price in normal range (no trigger)
    should_close, reason = sl_tp_manager.check_position_triggers(position, 50000.0)
    logger.info(f"Price in normal range: should_close={should_close}, reason={reason}")
    assert not should_close, "Should not close in normal range"
    assert reason is None, "Reason should be None"
    
    # Test: stop-loss triggered
    should_close, reason = sl_tp_manager.check_position_triggers(position, 47000.0)
    logger.info(f"Stop-loss triggered: should_close={should_close}, reason={reason}")
    assert should_close, "Should close when SL triggered"
    assert reason == 'stop_loss', "Reason should be stop_loss"
    
    # Test: take-profit triggered
    should_close, reason = sl_tp_manager.check_position_triggers(position, 56000.0)
    logger.info(f"Take-profit triggered: should_close={should_close}, reason={reason}")
    assert should_close, "Should close when TP triggered"
    assert reason == 'take_profit', "Reason should be take_profit"
    
    logger.info("✓ Combined trigger checking tests passed!")
    print()


def test_create_close_order():
    """Test creating orders to close positions"""
    logger.info("=" * 60)
    logger.info("Testing Create Close Order")
    logger.info("=" * 60)
    
    risk_config = RiskConfig()
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Test closing long position
    long_position = Position(
        id="test-long-1",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=2.0,
        entry_price=50000.0,
        current_price=51000.0,
        leverage=50,
        margin_used=2000.0
    )
    
    close_order = sl_tp_manager.create_close_order(long_position, reason='stop_loss')
    
    logger.info(f"Close order for long position: side={close_order.side.value}, size={close_order.size}, reduce_only={close_order.reduce_only}")
    
    assert close_order.side == OrderSide.SELL, "Should create SELL order to close long position"
    assert close_order.size == long_position.size, "Size should match position size"
    assert close_order.order_type == OrderType.MARKET, "Should be market order for immediate closure"
    assert close_order.reduce_only, "Should be reduce-only order"
    assert close_order.symbol == long_position.symbol, "Symbol should match"
    assert close_order.leverage == long_position.leverage, "Leverage should match"
    
    # Test closing short position
    short_position = Position(
        id="test-short-1",
        symbol="PI_XBTUSD",
        side=PositionSide.SHORT,
        size=1.5,
        entry_price=50000.0,
        current_price=49000.0,
        leverage=50,
        margin_used=1500.0
    )
    
    close_order = sl_tp_manager.create_close_order(short_position, reason='take_profit')
    
    logger.info(f"Close order for short position: side={close_order.side.value}, size={close_order.size}, reduce_only={close_order.reduce_only}")
    
    assert close_order.side == OrderSide.BUY, "Should create BUY order to close short position"
    assert close_order.size == short_position.size, "Size should match position size"
    assert close_order.order_type == OrderType.MARKET, "Should be market order for immediate closure"
    assert close_order.reduce_only, "Should be reduce-only order"
    
    logger.info("✓ Create close order tests passed!")
    print()


def test_create_stop_loss_order():
    """Test creating stop-loss orders"""
    logger.info("=" * 60)
    logger.info("Testing Create Stop-Loss Order")
    logger.info("=" * 60)
    
    risk_config = RiskConfig(stop_loss_pct=0.05)
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Create long position
    long_position = Position(
        id="test-long-1",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=1.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=50,
        margin_used=1000.0
    )
    
    sl_order = sl_tp_manager.create_stop_loss_order(long_position)
    
    logger.info(f"Stop-loss order: side={sl_order.side.value}, type={sl_order.order_type.value}, price={sl_order.price}")
    
    assert sl_order.side == OrderSide.SELL, "Should create SELL order for long position"
    assert sl_order.order_type == OrderType.STOP, "Should be STOP order"
    assert sl_order.reduce_only, "Should be reduce-only"
    assert sl_order.price < long_position.entry_price, "Stop price should be below entry for long"
    
    expected_sl = 50000.0 * 0.95
    assert abs(sl_order.price - expected_sl) < 0.01, "Stop price should match calculated SL"
    
    logger.info("✓ Create stop-loss order tests passed!")
    print()


def test_create_take_profit_order():
    """Test creating take-profit orders"""
    logger.info("=" * 60)
    logger.info("Testing Create Take-Profit Order")
    logger.info("=" * 60)
    
    risk_config = RiskConfig(take_profit_pct=0.10)
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Create long position
    long_position = Position(
        id="test-long-1",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=1.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=50,
        margin_used=1000.0
    )
    
    tp_order = sl_tp_manager.create_take_profit_order(long_position)
    
    logger.info(f"Take-profit order: side={tp_order.side.value}, type={tp_order.order_type.value}, price={tp_order.price}")
    
    assert tp_order.side == OrderSide.SELL, "Should create SELL order for long position"
    assert tp_order.order_type == OrderType.LIMIT, "Should be LIMIT order"
    assert tp_order.reduce_only, "Should be reduce-only"
    assert tp_order.price > long_position.entry_price, "TP price should be above entry for long"
    
    expected_tp = 50000.0 * 1.10
    assert abs(tp_order.price - expected_tp) < 0.01, "TP price should match calculated TP"
    
    logger.info("✓ Create take-profit order tests passed!")
    print()


def main():
    """Run all tests"""
    logger.info("Starting Stop-Loss and Take-Profit Tests")
    logger.info("=" * 60)
    print()
    
    try:
        # Run all tests
        test_stop_loss_calculation()
        test_take_profit_calculation()
        test_add_sl_tp_to_order()
        test_stop_loss_trigger()
        test_take_profit_trigger()
        test_check_position_triggers()
        test_create_close_order()
        test_create_stop_loss_order()
        test_create_take_profit_order()
        
        logger.info("=" * 60)
        logger.info("✓ ALL TESTS PASSED!")
        logger.info("=" * 60)
        
    except AssertionError as e:
        logger.error(f"✗ Test failed: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"✗ Unexpected error: {str(e)}")
        raise


if __name__ == "__main__":
    main()
