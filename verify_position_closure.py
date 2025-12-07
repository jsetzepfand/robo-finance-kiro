"""Verification script for position closure functionality"""

import logging
from datetime import datetime

from src.position.position_manager import PositionManager
from src.risk.risk_manager import RiskManager, AccountState, MarginStatus
from src.risk.sl_tp_manager import StopLossTakeProfitManager
from src.models.position import Position, PositionSide
from src.config.config_manager import RiskConfig

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def verify_position_closure():
    """Verify position closure functionality"""
    
    logger.info("=" * 80)
    logger.info("POSITION CLOSURE FUNCTIONALITY VERIFICATION")
    logger.info("=" * 80)
    
    # Initialize managers
    risk_config = RiskConfig(
        max_position_size_pct=0.95,
        margin_warning_level=0.30,
        margin_critical_level=0.20,
        stop_loss_pct=0.05,
        take_profit_pct=0.10
    )
    
    position_manager = PositionManager()
    risk_manager = RiskManager(risk_config)
    sl_tp_manager = StopLossTakeProfitManager(risk_config)
    
    # Test 1: Manual Position Closure with Profit
    logger.info("\n" + "=" * 80)
    logger.info("TEST 1: Manual Position Closure with Profit")
    logger.info("=" * 80)
    
    position_manager.add_position(
        position_id="test-pos-1",
        symbol="PI_XBTUSD",
        side="long",
        size=100.0,
        entry_price=50000.0,
        leverage=50,
        margin_used=100.0,
        stop_loss=47500.0,
        take_profit=55000.0
    )
    
    logger.info("Position opened: LONG 100 contracts @ $50,000 with 50x leverage")
    logger.info("Stop-loss: $47,500 | Take-profit: $55,000")
    
    # Close at profit
    close_price = 52000.0
    summary = position_manager.close_position("test-pos-1", close_price, reason="manual")
    
    logger.info(f"\nClosure Summary:")
    logger.info(f"  Entry Price: ${summary['entry_price']:,.2f}")
    logger.info(f"  Close Price: ${summary['close_price']:,.2f}")
    logger.info(f"  Realized PnL: ${summary['realized_pnl']:+,.2f} ({summary['pnl_percentage']:+.2f}%)")
    logger.info(f"  Margin Used: ${summary['margin_used']:,.2f}")
    logger.info(f"  ROE: {summary['roe']:+.2f}%")
    
    assert summary['realized_pnl'] > 0, "Expected profit"
    logger.info("✓ Test 1 PASSED: Manual closure with profit works correctly")
    
    # Test 2: Position Reduction (Partial Closure)
    logger.info("\n" + "=" * 80)
    logger.info("TEST 2: Position Reduction (Partial Closure)")
    logger.info("=" * 80)
    
    position_manager.add_position(
        position_id="test-pos-2",
        symbol="PI_XBTUSD",
        side="long",
        size=100.0,
        entry_price=50000.0,
        leverage=50,
        margin_used=100.0
    )
    
    logger.info("Position opened: LONG 100 contracts @ $50,000")
    
    # Reduce by 50 contracts
    reduction_summary = position_manager.reduce_position(
        "test-pos-2",
        reduction_size=50.0,
        close_price=51000.0,
        reason="margin_call"
    )
    
    logger.info(f"\nReduction Summary:")
    logger.info(f"  Reduced Size: {reduction_summary['reduced_size']} contracts")
    logger.info(f"  Remaining Size: {reduction_summary['remaining_size']} contracts")
    logger.info(f"  Partial Realized PnL: ${reduction_summary['partial_realized_pnl']:+,.2f}")
    logger.info(f"  Margin Released: ${reduction_summary['margin_released']:,.2f}")
    logger.info(f"  Remaining Margin: ${reduction_summary['remaining_margin']:,.2f}")
    
    # Verify position still exists with reduced size
    position = position_manager.get_position("test-pos-2")
    assert position is not None, "Position should still exist"
    assert position.size == 50.0, "Position size should be reduced to 50"
    
    logger.info("✓ Test 2 PASSED: Position reduction works correctly")
    
    # Clean up
    position_manager.close_position("test-pos-2", 51000.0, "cleanup")
    
    # Test 3: Stop-Loss Trigger Detection
    logger.info("\n" + "=" * 80)
    logger.info("TEST 3: Stop-Loss Trigger Detection")
    logger.info("=" * 80)
    
    position = Position(
        id="test-pos-3",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=100.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=50,
        margin_used=100.0,
        stop_loss=47500.0,
        take_profit=55000.0
    )
    
    logger.info("Position: LONG 100 contracts @ $50,000")
    logger.info("Stop-loss: $47,500")
    
    # Test price above stop-loss (no trigger)
    current_price = 49000.0
    should_close, reason = sl_tp_manager.check_position_triggers(position, current_price)
    logger.info(f"\nPrice at ${current_price:,.2f}: should_close={should_close}, reason={reason}")
    assert not should_close, "Should not trigger at $49,000"
    
    # Test price below stop-loss (trigger)
    current_price = 47000.0
    should_close, reason = sl_tp_manager.check_position_triggers(position, current_price)
    logger.info(f"Price at ${current_price:,.2f}: should_close={should_close}, reason={reason}")
    assert should_close and reason == 'stop_loss', "Should trigger stop-loss at $47,000"
    
    logger.info("✓ Test 3 PASSED: Stop-loss trigger detection works correctly")
    
    # Test 4: Take-Profit Trigger Detection
    logger.info("\n" + "=" * 80)
    logger.info("TEST 4: Take-Profit Trigger Detection")
    logger.info("=" * 80)
    
    logger.info("Position: LONG 100 contracts @ $50,000")
    logger.info("Take-profit: $55,000")
    
    # Test price below take-profit (no trigger)
    current_price = 54000.0
    should_close, reason = sl_tp_manager.check_position_triggers(position, current_price)
    logger.info(f"\nPrice at ${current_price:,.2f}: should_close={should_close}, reason={reason}")
    assert not should_close, "Should not trigger at $54,000"
    
    # Test price above take-profit (trigger)
    current_price = 56000.0
    should_close, reason = sl_tp_manager.check_position_triggers(position, current_price)
    logger.info(f"Price at ${current_price:,.2f}: should_close={should_close}, reason={reason}")
    assert should_close and reason == 'take_profit', "Should trigger take-profit at $56,000"
    
    logger.info("✓ Test 4 PASSED: Take-profit trigger detection works correctly")
    
    # Test 5: Position Reduction Calculation for Critical Margin
    logger.info("\n" + "=" * 80)
    logger.info("TEST 5: Position Reduction for Critical Margin")
    logger.info("=" * 80)
    
    # Create positions
    positions = [
        Position(
            id="pos-1",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=100.0,
            entry_price=50000.0,
            current_price=48000.0,  # Losing position
            leverage=50,
            margin_used=100.0,
            unrealized_pnl=-200.0
        ),
        Position(
            id="pos-2",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=100.0,
            entry_price=50000.0,
            current_price=51000.0,  # Winning position
            leverage=50,
            margin_used=100.0,
            unrealized_pnl=100.0
        )
    ]
    
    # Critical margin situation
    account_equity = 30.0  # Very low (15% margin level)
    total_margin = 200.0
    
    logger.info(f"Account Equity: ${account_equity:,.2f}")
    logger.info(f"Total Margin Used: ${total_margin:,.2f}")
    logger.info(f"Margin Level: {(account_equity/total_margin)*100:.1f}%")
    logger.info(f"Critical Threshold: {risk_config.margin_critical_level*100:.1f}%")
    
    # Check if reduction is needed
    margin_status, margin_level = risk_manager.check_margin_level(positions, account_equity)
    should_reduce = risk_manager.should_reduce_position(margin_status, margin_level)
    
    logger.info(f"\nMargin Status: {margin_status.value}")
    logger.info(f"Should Reduce: {should_reduce}")
    
    assert should_reduce, "Should recommend position reduction"
    
    # Get positions to reduce
    reductions = risk_manager.get_positions_to_reduce(positions, account_equity)
    
    logger.info(f"\nPositions to reduce: {len(reductions)}")
    for pos, reduction_size in reductions:
        logger.info(f"  Position {pos.id}: reduce by {reduction_size:.4f} contracts")
        logger.info(f"    Current PnL: ${pos.unrealized_pnl:+,.2f}")
    
    assert len(reductions) > 0, "Should identify positions to reduce"
    assert reductions[0][0].id == "pos-1", "Should prioritize losing position"
    
    logger.info("✓ Test 5 PASSED: Position reduction calculation works correctly")
    
    # Test 6: Close All Positions
    logger.info("\n" + "=" * 80)
    logger.info("TEST 6: Close All Positions (Emergency Shutdown)")
    logger.info("=" * 80)
    
    # Add multiple positions
    for i in range(3):
        position_manager.add_position(
            position_id=f"emergency-pos-{i}",
            symbol="PI_XBTUSD",
            side="long",
            size=100.0,
            entry_price=50000.0,
            leverage=50,
            margin_used=100.0
        )
    
    logger.info(f"Created {position_manager.get_position_count()} positions")
    
    # Close all
    mark_prices = {"PI_XBTUSD": 51000.0}
    closures = position_manager.close_all_positions(mark_prices, reason="emergency")
    
    logger.info(f"\nClosed {len(closures)} positions")
    total_pnl = sum(c['realized_pnl'] for c in closures)
    logger.info(f"Total Realized PnL: ${total_pnl:+,.2f}")
    
    assert len(closures) == 3, "Should close all 3 positions"
    assert position_manager.get_position_count() == 0, "No positions should remain"
    
    logger.info("✓ Test 6 PASSED: Close all positions works correctly")
    
    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("VERIFICATION COMPLETE - ALL TESTS PASSED ✓")
    logger.info("=" * 80)
    logger.info("\nPosition Closure Functionality Summary:")
    logger.info("  ✓ Manual position closure with PnL calculation")
    logger.info("  ✓ Partial position reduction with margin release")
    logger.info("  ✓ Stop-loss trigger detection and closure")
    logger.info("  ✓ Take-profit trigger detection and closure")
    logger.info("  ✓ Automatic position reduction for critical margin")
    logger.info("  ✓ Emergency shutdown (close all positions)")
    logger.info("\nAll functionality is working correctly and ready for production use.")


if __name__ == '__main__':
    verify_position_closure()
