"""Tests for position closure functionality"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime

from src.api.kraken_futures_client import KrakenFuturesClient
from src.position.position_manager import PositionManager
from src.risk.risk_manager import RiskManager, MarginStatus, AccountState
from src.risk.sl_tp_manager import StopLossTakeProfitManager
from src.models.position import Position, PositionSide
from src.models.order import Order, OrderResult, OrderStatus, OrderSide, OrderType
from src.config.config_manager import RiskConfig


@pytest.fixture
def api_client():
    """Create a mock API client"""
    client = Mock(spec=KrakenFuturesClient)
    return client


@pytest.fixture
def position_manager():
    """Create a position manager instance"""
    return PositionManager()


@pytest.fixture
def risk_config():
    """Create a risk configuration"""
    return RiskConfig(
        max_position_size_pct=0.95,
        margin_warning_level=0.30,
        margin_critical_level=0.20,
        stop_loss_pct=0.05,
        take_profit_pct=0.10
    )


@pytest.fixture
def risk_manager(risk_config):
    """Create a risk manager instance"""
    return RiskManager(risk_config)


@pytest.fixture
def sl_tp_manager(risk_config):
    """Create a stop-loss/take-profit manager instance"""
    return StopLossTakeProfitManager(risk_config)


@pytest.fixture
def sample_position():
    """Create a sample position"""
    return Position(
        id="test-pos-1",
        symbol="PI_XBTUSD",
        side=PositionSide.LONG,
        size=100.0,
        entry_price=50000.0,
        current_price=51000.0,
        leverage=50,
        margin_used=100.0,
        unrealized_pnl=100.0,
        stop_loss=47500.0,
        take_profit=55000.0
    )


class TestAPIClientPositionClosure:
    """Test API client position closure methods"""
    
    def test_close_position_success(self, api_client):
        """Test successful position closure"""
        # Mock get_open_positions
        api_client.get_open_positions.return_value = [
            {
                'symbol': 'PI_XBTUSD',
                'size': 100.0,
                'side': 'long',
                'leverage': 50
            }
        ]
        
        # Mock place_order
        api_client.place_order.return_value = OrderResult(
            success=True,
            order_id='order-123',
            status=OrderStatus.FILLED,
            average_price=51000.0
        )
        
        # Create real client instance for testing
        client = KrakenFuturesClient('test_key', 'test_secret')
        client.get_open_positions = api_client.get_open_positions
        client.place_order = api_client.place_order
        
        # Close position
        result = client.close_position('PI_XBTUSD', reason='manual')
        
        # Verify
        assert result.success
        assert result.order_id == 'order-123'
        api_client.place_order.assert_called_once()
        
        # Verify order was reduce_only
        call_args = api_client.place_order.call_args[0][0]
        assert call_args.reduce_only is True
        assert call_args.side == OrderSide.SELL  # Opposite of long
    
    def test_close_position_no_position_found(self, api_client):
        """Test closing position when no position exists"""
        # Mock get_open_positions with empty list
        api_client.get_open_positions.return_value = []
        
        # Create real client instance
        client = KrakenFuturesClient('test_key', 'test_secret')
        client.get_open_positions = api_client.get_open_positions
        
        # Close position
        result = client.close_position('PI_XBTUSD')
        
        # Verify
        assert not result.success
        assert 'No open position found' in result.error_message
    
    def test_close_position_partial(self, api_client):
        """Test partial position closure"""
        # Mock get_open_positions
        api_client.get_open_positions.return_value = [
            {
                'symbol': 'PI_XBTUSD',
                'size': 100.0,
                'side': 'short',
                'leverage': 50
            }
        ]
        
        # Mock place_order
        api_client.place_order.return_value = OrderResult(
            success=True,
            order_id='order-456'
        )
        
        # Create real client instance
        client = KrakenFuturesClient('test_key', 'test_secret')
        client.get_open_positions = api_client.get_open_positions
        client.place_order = api_client.place_order
        
        # Close 50 contracts
        result = client.close_position('PI_XBTUSD', size=50.0, reason='risk_management')
        
        # Verify
        assert result.success
        call_args = api_client.place_order.call_args[0][0]
        assert call_args.size == 50.0
        assert call_args.side == OrderSide.BUY  # Opposite of short
    
    def test_close_all_positions(self, api_client):
        """Test closing all positions"""
        # Mock get_open_positions
        api_client.get_open_positions.return_value = [
            {'symbol': 'PI_XBTUSD', 'size': 100.0, 'side': 'long', 'leverage': 50},
            {'symbol': 'PI_ETHUSD', 'size': 200.0, 'side': 'short', 'leverage': 25}
        ]
        
        # Mock place_order
        api_client.place_order.return_value = OrderResult(success=True)
        
        # Create real client instance
        client = KrakenFuturesClient('test_key', 'test_secret')
        client.get_open_positions = api_client.get_open_positions
        client.place_order = api_client.place_order
        
        # Close all positions
        results = client.close_all_positions(reason='emergency')
        
        # Verify
        assert len(results) == 2
        assert 'PI_XBTUSD' in results
        assert 'PI_ETHUSD' in results
        assert results['PI_XBTUSD'].success
        assert results['PI_ETHUSD'].success


class TestPositionManagerClosure:
    """Test position manager closure methods"""
    
    def test_close_position_with_profit(self, position_manager, sample_position):
        """Test closing a profitable position"""
        # Add position
        position_manager.add_position(
            position_id=sample_position.id,
            symbol=sample_position.symbol,
            side=sample_position.side.value,
            size=sample_position.size,
            entry_price=sample_position.entry_price,
            leverage=sample_position.leverage,
            margin_used=sample_position.margin_used,
            stop_loss=sample_position.stop_loss,
            take_profit=sample_position.take_profit
        )
        
        # Close position at profit
        close_price = 52000.0
        summary = position_manager.close_position(
            sample_position.id,
            close_price,
            reason='take_profit'
        )
        
        # Verify
        assert summary is not None
        assert summary['position_id'] == sample_position.id
        assert summary['close_price'] == close_price
        assert summary['realized_pnl'] > 0  # Profitable
        assert summary['reason'] == 'take_profit'
        
        # Position should be removed
        assert not position_manager.has_position(sample_position.id)
    
    def test_close_position_with_loss(self, position_manager, sample_position):
        """Test closing a losing position"""
        # Add position
        position_manager.add_position(
            position_id=sample_position.id,
            symbol=sample_position.symbol,
            side=sample_position.side.value,
            size=sample_position.size,
            entry_price=sample_position.entry_price,
            leverage=sample_position.leverage,
            margin_used=sample_position.margin_used
        )
        
        # Close position at loss
        close_price = 48000.0
        summary = position_manager.close_position(
            sample_position.id,
            close_price,
            reason='stop_loss'
        )
        
        # Verify
        assert summary is not None
        assert summary['realized_pnl'] < 0  # Loss
        assert summary['reason'] == 'stop_loss'
    
    def test_reduce_position(self, position_manager, sample_position):
        """Test partial position reduction"""
        # Add position
        position_manager.add_position(
            position_id=sample_position.id,
            symbol=sample_position.symbol,
            side=sample_position.side.value,
            size=sample_position.size,
            entry_price=sample_position.entry_price,
            leverage=sample_position.leverage,
            margin_used=sample_position.margin_used
        )
        
        # Reduce by 50 contracts
        reduction_size = 50.0
        close_price = 51000.0
        summary = position_manager.reduce_position(
            sample_position.id,
            reduction_size,
            close_price,
            reason='margin_call'
        )
        
        # Verify
        assert summary is not None
        assert summary['reduced_size'] == reduction_size
        assert summary['remaining_size'] == sample_position.size - reduction_size
        assert summary['partial_realized_pnl'] > 0
        
        # Position should still exist with reduced size
        position = position_manager.get_position(sample_position.id)
        assert position is not None
        assert position.size == sample_position.size - reduction_size
    
    def test_close_all_positions(self, position_manager):
        """Test closing all positions"""
        # Add multiple positions
        for i in range(3):
            position_manager.add_position(
                position_id=f"pos-{i}",
                symbol="PI_XBTUSD",
                side="long",
                size=100.0,
                entry_price=50000.0,
                leverage=50,
                margin_used=100.0
            )
        
        # Close all
        mark_prices = {"PI_XBTUSD": 51000.0}
        closures = position_manager.close_all_positions(mark_prices, reason='emergency')
        
        # Verify
        assert len(closures) == 3
        assert position_manager.get_position_count() == 0


class TestStopLossTakeProfitTriggers:
    """Test stop-loss and take-profit trigger detection"""
    
    def test_stop_loss_trigger_long(self, sl_tp_manager, sample_position):
        """Test stop-loss trigger for long position"""
        # Price drops below stop-loss
        current_price = 47000.0
        
        triggered = sl_tp_manager.should_trigger_stop_loss(sample_position, current_price)
        
        assert triggered is True
    
    def test_stop_loss_not_triggered_long(self, sl_tp_manager, sample_position):
        """Test stop-loss not triggered for long position"""
        # Price above stop-loss
        current_price = 49000.0
        
        triggered = sl_tp_manager.should_trigger_stop_loss(sample_position, current_price)
        
        assert triggered is False
    
    def test_take_profit_trigger_long(self, sl_tp_manager, sample_position):
        """Test take-profit trigger for long position"""
        # Price rises above take-profit
        current_price = 56000.0
        
        triggered = sl_tp_manager.should_trigger_take_profit(sample_position, current_price)
        
        assert triggered is True
    
    def test_check_position_triggers_stop_loss(self, sl_tp_manager, sample_position):
        """Test checking position triggers returns stop-loss"""
        current_price = 47000.0
        
        should_close, reason = sl_tp_manager.check_position_triggers(sample_position, current_price)
        
        assert should_close is True
        assert reason == 'stop_loss'
    
    def test_check_position_triggers_take_profit(self, sl_tp_manager, sample_position):
        """Test checking position triggers returns take-profit"""
        current_price = 56000.0
        
        should_close, reason = sl_tp_manager.check_position_triggers(sample_position, current_price)
        
        assert should_close is True
        assert reason == 'take_profit'
    
    def test_check_position_triggers_none(self, sl_tp_manager, sample_position):
        """Test checking position triggers returns none"""
        current_price = 51000.0
        
        should_close, reason = sl_tp_manager.check_position_triggers(sample_position, current_price)
        
        assert should_close is False
        assert reason is None


class TestRiskManagerPositionReduction:
    """Test risk manager position reduction functionality"""
    
    def test_should_reduce_position_critical(self, risk_manager):
        """Test should reduce when margin is critical"""
        should_reduce = risk_manager.should_reduce_position(
            MarginStatus.CRITICAL,
            0.15  # Below critical threshold
        )
        
        assert should_reduce is True
    
    def test_should_reduce_position_healthy(self, risk_manager):
        """Test should not reduce when margin is healthy"""
        should_reduce = risk_manager.should_reduce_position(
            MarginStatus.HEALTHY,
            0.50
        )
        
        assert should_reduce is False
    
    def test_calculate_position_reduction_size(self, risk_manager, sample_position):
        """Test calculating position reduction size"""
        # Critical margin situation
        current_equity = 150.0
        total_used_margin = 500.0  # Margin level = 0.30 (30%)
        target_margin_level = 0.40  # Want to get to 40%
        
        reduction_size = risk_manager.calculate_position_reduction_size(
            sample_position,
            target_margin_level,
            current_equity,
            total_used_margin
        )
        
        # Should calculate some reduction
        assert reduction_size > 0
        assert reduction_size <= sample_position.size
    
    def test_get_positions_to_reduce(self, risk_manager):
        """Test identifying positions to reduce"""
        # Create positions with different PnL
        positions = [
            Position(
                id="pos-1",
                symbol="PI_XBTUSD",
                side=PositionSide.LONG,
                size=100.0,
                entry_price=50000.0,
                current_price=48000.0,  # Losing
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
                current_price=51000.0,  # Winning
                leverage=50,
                margin_used=100.0,
                unrealized_pnl=100.0
            )
        ]
        
        # Critical margin situation - equity below critical threshold
        # Total margin used = 200, critical level = 20%, so equity needs to be < 40
        account_equity = 30.0  # Very low equity (15% margin level)
        
        reductions = risk_manager.get_positions_to_reduce(positions, account_equity)
        
        # Should identify positions to reduce
        assert len(reductions) > 0
        
        # Should prioritize losing position
        first_reduction = reductions[0]
        assert first_reduction[0].id == "pos-1"  # Losing position first


class TestIntegratedPositionClosure:
    """Test integrated position closure workflow"""
    
    def test_manual_position_closure_workflow(self, api_client, position_manager):
        """Test complete manual position closure workflow"""
        # Setup: Add position to manager
        position_manager.add_position(
            position_id="test-pos",
            symbol="PI_XBTUSD",
            side="long",
            size=100.0,
            entry_price=50000.0,
            leverage=50,
            margin_used=100.0
        )
        
        # Mock API client
        api_client.get_open_positions.return_value = [
            {'symbol': 'PI_XBTUSD', 'size': 100.0, 'side': 'long', 'leverage': 50}
        ]
        api_client.place_order.return_value = OrderResult(
            success=True,
            order_id='order-123',
            average_price=51000.0
        )
        
        # Create real client
        client = KrakenFuturesClient('test_key', 'test_secret')
        client.get_open_positions = api_client.get_open_positions
        client.place_order = api_client.place_order
        
        # Close position via API
        result = client.close_position('PI_XBTUSD', reason='manual')
        assert result.success
        
        # Update position manager
        close_price = result.average_price
        summary = position_manager.close_position('test-pos', close_price, reason='manual')
        
        # Verify
        assert summary is not None
        assert summary['realized_pnl'] > 0  # Profitable
        assert not position_manager.has_position('test-pos')
    
    def test_automatic_stop_loss_closure(self, api_client, position_manager, sl_tp_manager):
        """Test automatic stop-loss triggered closure"""
        # Setup: Add position
        position = position_manager.add_position(
            position_id="test-pos",
            symbol="PI_XBTUSD",
            side="long",
            size=100.0,
            entry_price=50000.0,
            leverage=50,
            margin_used=100.0,
            stop_loss=47500.0
        )
        
        # Mock API
        api_client.place_order.return_value = OrderResult(
            success=True,
            average_price=47500.0
        )
        
        # Check triggers
        current_price = 47000.0  # Below stop-loss
        should_close, reason = sl_tp_manager.check_position_triggers(position, current_price)
        
        assert should_close is True
        assert reason == 'stop_loss'
        
        # Create and place close order
        close_order = sl_tp_manager.create_close_order(position, reason)
        result = api_client.place_order(close_order)
        
        assert result.success
        
        # Update position manager
        summary = position_manager.close_position('test-pos', result.average_price, reason)
        
        assert summary is not None
        assert summary['reason'] == 'stop_loss'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
