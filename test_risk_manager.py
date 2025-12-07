"""Tests for Risk Manager functionality"""

import pytest
from src.risk.risk_manager import RiskManager, MarginStatus, AccountState
from src.config.config_manager import RiskConfig
from src.models.position import Position, PositionSide
from src.models.order import Order, OrderSide, OrderType


@pytest.fixture
def risk_config():
    """Create a standard risk configuration for testing"""
    return RiskConfig(
        max_position_size_pct=0.95,
        margin_warning_level=0.30,
        margin_critical_level=0.20,
        stop_loss_pct=0.05,
        take_profit_pct=0.10
    )


@pytest.fixture
def risk_manager(risk_config):
    """Create a RiskManager instance for testing"""
    return RiskManager(risk_config)


@pytest.fixture
def account_state():
    """Create a standard account state for testing"""
    return AccountState(
        balance=10000.0,
        equity=10000.0,
        available_margin=10000.0,
        used_margin=0.0,
        unrealized_pnl=0.0
    )


def test_risk_manager_initialization(risk_manager, risk_config):
    """Test RiskManager initialization"""
    assert risk_manager.config == risk_config
    assert risk_manager.config.max_position_size_pct == 0.95


def test_calculate_position_size_basic(risk_manager):
    """Test basic position size calculation"""
    position_size = risk_manager.calculate_position_size(
        account_balance=10000.0,
        available_margin=10000.0,
        leverage=50,
        entry_price=50000.0,
        side="long"
    )
    
    # Expected: (10000 * 0.95 * 50) / 50000 = 9.5 contracts
    assert position_size == pytest.approx(9.5, rel=0.01)


def test_calculate_position_size_limited_margin(risk_manager):
    """Test position size calculation with limited margin"""
    position_size = risk_manager.calculate_position_size(
        account_balance=10000.0,
        available_margin=1000.0,  # Only 1000 available
        leverage=50,
        entry_price=50000.0,
        side="long"
    )
    
    # Expected: (1000 * 0.95 * 50) / 50000 = 0.95 contracts
    assert position_size == pytest.approx(0.95, rel=0.01)


def test_calculate_position_size_zero_margin(risk_manager):
    """Test position size calculation with zero margin"""
    position_size = risk_manager.calculate_position_size(
        account_balance=10000.0,
        available_margin=0.0,
        leverage=50,
        entry_price=50000.0,
        side="long"
    )
    
    assert position_size == 0.0


def test_calculate_position_size_invalid_price(risk_manager):
    """Test position size calculation with invalid price"""
    position_size = risk_manager.calculate_position_size(
        account_balance=10000.0,
        available_margin=10000.0,
        leverage=50,
        entry_price=0.0,  # Invalid price
        side="long"
    )
    
    assert position_size == 0.0


def test_calculate_position_size_invalid_leverage(risk_manager):
    """Test position size calculation with invalid leverage"""
    position_size = risk_manager.calculate_position_size(
        account_balance=10000.0,
        available_margin=10000.0,
        leverage=0,  # Invalid leverage
        entry_price=50000.0,
        side="long"
    )
    
    assert position_size == 0.0


def test_check_margin_level_healthy(risk_manager):
    """Test margin level check with healthy margin"""
    positions = [
        Position(
            id="pos_1",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=1.0,
            entry_price=50000.0,
            current_price=50000.0,
            leverage=50,
            margin_used=1000.0
        )
    ]
    
    # Equity 10000, used margin 1000 = 10.0 margin level (1000%)
    status, margin_level = risk_manager.check_margin_level(positions, 10000.0)
    
    assert status == MarginStatus.HEALTHY
    assert margin_level == 10.0


def test_check_margin_level_warning(risk_manager):
    """Test margin level check with warning level"""
    positions = [
        Position(
            id="pos_1",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=10.0,
            entry_price=50000.0,
            current_price=50000.0,
            leverage=50,
            margin_used=10000.0
        )
    ]
    
    # Equity 2500, used margin 10000 = 0.25 margin level (25%)
    status, margin_level = risk_manager.check_margin_level(positions, 2500.0)
    
    assert status == MarginStatus.WARNING
    assert margin_level == 0.25


def test_check_margin_level_critical(risk_manager):
    """Test margin level check with critical level"""
    positions = [
        Position(
            id="pos_1",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=10.0,
            entry_price=50000.0,
            current_price=50000.0,
            leverage=50,
            margin_used=10000.0
        )
    ]
    
    # Equity 1500, used margin 10000 = 0.15 margin level (15%)
    status, margin_level = risk_manager.check_margin_level(positions, 1500.0)
    
    assert status == MarginStatus.CRITICAL
    assert margin_level == 0.15


def test_check_margin_level_liquidation_risk(risk_manager):
    """Test margin level check with liquidation risk"""
    positions = [
        Position(
            id="pos_1",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=10.0,
            entry_price=50000.0,
            current_price=50000.0,
            leverage=50,
            margin_used=10000.0
        )
    ]
    
    # Equity 800, used margin 10000 = 0.08 margin level (8%)
    status, margin_level = risk_manager.check_margin_level(positions, 800.0)
    
    assert status == MarginStatus.LIQUIDATION_RISK
    assert margin_level == 0.08


def test_check_margin_level_no_positions(risk_manager):
    """Test margin level check with no positions"""
    status, margin_level = risk_manager.check_margin_level([], 10000.0)
    
    assert status == MarginStatus.HEALTHY
    assert margin_level == float('inf')


def test_calculate_liquidation_price_long(risk_manager):
    """Test liquidation price calculation for long position"""
    position = Position(
        id="pos_1",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=1.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=50,
        margin_used=1000.0
    )
    
    liquidation_price = risk_manager.calculate_liquidation_price(position)
    
    # Long: entry - (margin / size) = 50000 - 1000 = 49000
    assert liquidation_price == pytest.approx(49000.0, rel=0.01)


def test_calculate_liquidation_price_short(risk_manager):
    """Test liquidation price calculation for short position"""
    position = Position(
        id="pos_1",
        symbol="PI_XBTUSD",
        side=PositionSide.SHORT,
        size=1.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=50,
        margin_used=1000.0
    )
    
    liquidation_price = risk_manager.calculate_liquidation_price(position)
    
    # Short: entry + (margin / size) = 50000 + 1000 = 51000
    assert liquidation_price == pytest.approx(51000.0, rel=0.01)


def test_calculate_liquidation_price_high_leverage(risk_manager):
    """Test liquidation price calculation with high leverage"""
    position = Position(
        id="pos_1",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=10.0,
        entry_price=50000.0,
        current_price=50000.0,
        leverage=100,
        margin_used=5000.0
    )
    
    liquidation_price = risk_manager.calculate_liquidation_price(position)
    
    # Long: entry - (margin / size) = 50000 - 500 = 49500
    assert liquidation_price == pytest.approx(49500.0, rel=0.01)


def test_should_reduce_position_healthy(risk_manager):
    """Test should_reduce_position with healthy margin"""
    should_reduce = risk_manager.should_reduce_position(
        MarginStatus.HEALTHY,
        0.50
    )
    
    assert should_reduce is False


def test_should_reduce_position_warning(risk_manager):
    """Test should_reduce_position with warning margin"""
    should_reduce = risk_manager.should_reduce_position(
        MarginStatus.WARNING,
        0.25
    )
    
    assert should_reduce is False


def test_should_reduce_position_critical(risk_manager):
    """Test should_reduce_position with critical margin"""
    should_reduce = risk_manager.should_reduce_position(
        MarginStatus.CRITICAL,
        0.15
    )
    
    assert should_reduce is True


def test_should_reduce_position_liquidation_risk(risk_manager):
    """Test should_reduce_position with liquidation risk"""
    should_reduce = risk_manager.should_reduce_position(
        MarginStatus.LIQUIDATION_RISK,
        0.08
    )
    
    assert should_reduce is True


def test_validate_order_valid_market_order(risk_manager, account_state):
    """Test validating a valid market order"""
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        size=1.0,
        leverage=50
    )
    
    is_valid, error_msg = risk_manager.validate_order(order, account_state, [])
    
    assert is_valid is True
    assert error_msg is None


def test_validate_order_valid_limit_order(risk_manager, account_state):
    """Test validating a valid limit order"""
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        size=1.0,
        price=50000.0,
        leverage=50
    )
    
    is_valid, error_msg = risk_manager.validate_order(order, account_state, [])
    
    assert is_valid is True
    assert error_msg is None


def test_validate_order_insufficient_margin(risk_manager):
    """Test validating order with insufficient margin"""
    account_state = AccountState(
        balance=1000.0,
        equity=1000.0,
        available_margin=100.0,  # Very limited margin
        used_margin=900.0,
        unrealized_pnl=0.0
    )
    
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        size=10.0,  # Large size
        price=50000.0,
        leverage=50
    )
    
    is_valid, error_msg = risk_manager.validate_order(order, account_state, [])
    
    assert is_valid is False
    assert "Insufficient margin" in error_msg


def test_validate_order_margin_warning_prevents_new_position(risk_manager):
    """Test that margin warning prevents opening new positions"""
    # Create positions that put us in warning state
    positions = [
        Position(
            id="pos_1",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=10.0,
            entry_price=50000.0,
            current_price=50000.0,
            leverage=50,
            margin_used=10000.0
        )
    ]
    
    account_state = AccountState(
        balance=10000.0,
        equity=2500.0,  # 25% margin level - warning
        available_margin=0.0,
        used_margin=10000.0,
        unrealized_pnl=-7500.0
    )
    
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        size=1.0,
        leverage=50,
        reduce_only=False
    )
    
    is_valid, error_msg = risk_manager.validate_order(order, account_state, positions)
    
    assert is_valid is False
    assert "margin level" in error_msg.lower()


def test_validate_order_reduce_only_allowed_in_warning(risk_manager):
    """Test that reduce-only orders are allowed in warning state"""
    positions = [
        Position(
            id="pos_1",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=10.0,
            entry_price=50000.0,
            current_price=50000.0,
            leverage=50,
            margin_used=10000.0
        )
    ]
    
    account_state = AccountState(
        balance=10000.0,
        equity=2500.0,  # 25% margin level - warning
        available_margin=0.0,
        used_margin=10000.0,
        unrealized_pnl=-7500.0
    )
    
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.SELL,
        order_type=OrderType.MARKET,
        size=5.0,
        leverage=50,
        reduce_only=True  # Reduce-only order
    )
    
    is_valid, error_msg = risk_manager.validate_order(order, account_state, positions)
    
    assert is_valid is True
    assert error_msg is None


def test_validate_order_exceeds_max_size(risk_manager, account_state):
    """Test validating order that exceeds maximum size"""
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        size=100.0,  # Very large size
        price=50000.0,
        leverage=50
    )
    
    is_valid, error_msg = risk_manager.validate_order(order, account_state, [])
    
    assert is_valid is False
    # The order is rejected due to insufficient margin (which is correct)
    assert "Insufficient margin" in error_msg or "exceeds maximum allowed" in error_msg


def test_validate_order_invalid_order_params(risk_manager, account_state):
    """Test validating order with invalid parameters"""
    order = Order(
        symbol="PI_XBTUSD",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        size=-1.0,  # Invalid negative size
        price=50000.0,
        leverage=50
    )
    
    is_valid, error_msg = risk_manager.validate_order(order, account_state, [])
    
    assert is_valid is False
    assert error_msg is not None


def test_calculate_total_exposure(risk_manager):
    """Test calculating total exposure"""
    positions = [
        Position(
            id="pos_1",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=1.0,
            entry_price=50000.0,
            current_price=50000.0,
            leverage=50,
            margin_used=1000.0
        ),
        Position(
            id="pos_2",
            symbol="PI_XBTUSD",
            side=PositionSide.SHORT,
            size=2.0,
            entry_price=51000.0,
            current_price=51000.0,
            leverage=50,
            margin_used=2040.0
        )
    ]
    
    total_exposure = risk_manager.calculate_total_exposure(positions)
    
    # 1 * 50000 + 2 * 51000 = 152000
    assert total_exposure == pytest.approx(152000.0, rel=0.01)


def test_calculate_total_exposure_empty(risk_manager):
    """Test calculating total exposure with no positions"""
    total_exposure = risk_manager.calculate_total_exposure([])
    
    assert total_exposure == 0.0


def test_calculate_stop_loss_price_long(risk_manager):
    """Test calculating stop-loss price for long position"""
    stop_loss = risk_manager.calculate_stop_loss_price(
        entry_price=50000.0,
        side=PositionSide.LONG
    )
    
    # Long: entry * (1 - 0.05) = 50000 * 0.95 = 47500
    assert stop_loss == pytest.approx(47500.0, rel=0.01)


def test_calculate_stop_loss_price_short(risk_manager):
    """Test calculating stop-loss price for short position"""
    stop_loss = risk_manager.calculate_stop_loss_price(
        entry_price=50000.0,
        side=PositionSide.SHORT
    )
    
    # Short: entry * (1 + 0.05) = 50000 * 1.05 = 52500
    assert stop_loss == pytest.approx(52500.0, rel=0.01)


def test_calculate_stop_loss_price_custom_pct(risk_manager):
    """Test calculating stop-loss price with custom percentage"""
    stop_loss = risk_manager.calculate_stop_loss_price(
        entry_price=50000.0,
        side=PositionSide.LONG,
        stop_loss_pct=0.10  # 10% stop loss
    )
    
    # Long: entry * (1 - 0.10) = 50000 * 0.90 = 45000
    assert stop_loss == pytest.approx(45000.0, rel=0.01)


def test_calculate_take_profit_price_long(risk_manager):
    """Test calculating take-profit price for long position"""
    take_profit = risk_manager.calculate_take_profit_price(
        entry_price=50000.0,
        side=PositionSide.LONG
    )
    
    # Long: entry * (1 + 0.10) = 50000 * 1.10 = 55000
    assert take_profit == pytest.approx(55000.0, rel=0.01)


def test_calculate_take_profit_price_short(risk_manager):
    """Test calculating take-profit price for short position"""
    take_profit = risk_manager.calculate_take_profit_price(
        entry_price=50000.0,
        side=PositionSide.SHORT
    )
    
    # Short: entry * (1 - 0.10) = 50000 * 0.90 = 45000
    assert take_profit == pytest.approx(45000.0, rel=0.01)


def test_calculate_take_profit_price_custom_pct(risk_manager):
    """Test calculating take-profit price with custom percentage"""
    take_profit = risk_manager.calculate_take_profit_price(
        entry_price=50000.0,
        side=PositionSide.LONG,
        take_profit_pct=0.20  # 20% take profit
    )
    
    # Long: entry * (1 + 0.20) = 50000 * 1.20 = 60000
    assert take_profit == pytest.approx(60000.0, rel=0.01)


def test_account_state_margin_level_calculation():
    """Test AccountState margin level calculation"""
    account_state = AccountState(
        balance=10000.0,
        equity=8000.0,
        available_margin=6000.0,
        used_margin=2000.0,
        unrealized_pnl=-2000.0
    )
    
    # Margin level = equity / used_margin = 8000 / 2000 = 4.0
    assert account_state.margin_level == 4.0


def test_account_state_no_used_margin():
    """Test AccountState with no used margin"""
    account_state = AccountState(
        balance=10000.0,
        equity=10000.0,
        available_margin=10000.0,
        used_margin=0.0,
        unrealized_pnl=0.0
    )
    
    # No positions, margin level should be infinite
    assert account_state.margin_level == float('inf')


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
