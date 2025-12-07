"""Tests for Trading Strategy Framework"""

import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch

from src.strategy.trading_strategy import (
    Signal,
    SignalDirection,
    TradingStrategy
)
from src.models.order import Order, OrderSide, OrderType, OrderResult, OrderStatus
from src.models.position import Position, PositionSide
from src.risk.risk_manager import RiskManager, AccountState
from src.risk.sl_tp_manager import StopLossTakeProfitManager
from src.config.config_manager import RiskConfig
from src.api.kraken_futures_client import MarketData


class TestSignal:
    """Test Signal dataclass"""
    
    def test_signal_creation(self):
        """Test creating a signal"""
        signal = Signal(
            direction=SignalDirection.LONG,
            symbol="PI_XBTUSD",
            confidence=0.8,
            timestamp=datetime.now(),
            reason="Test signal"
        )
        
        assert signal.direction == SignalDirection.LONG
        assert signal.symbol == "PI_XBTUSD"
        assert signal.confidence == 0.8
        assert signal.reason == "Test signal"
    
    def test_signal_confidence_clamping(self):
        """Test that confidence is clamped between 0 and 1"""
        signal = Signal(
            direction=SignalDirection.LONG,
            symbol="PI_XBTUSD",
            confidence=1.5,  # Above 1.0
            timestamp=datetime.now()
        )
        
        assert signal.confidence == 1.0
        
        signal2 = Signal(
            direction=SignalDirection.SHORT,
            symbol="PI_XBTUSD",
            confidence=-0.5,  # Below 0.0
            timestamp=datetime.now()
        )
        
        assert signal2.confidence == 0.0
    
    def test_signal_direction_from_string(self):
        """Test creating signal with string direction"""
        signal = Signal(
            direction="long",
            symbol="PI_XBTUSD",
            confidence=0.5,
            timestamp=datetime.now()
        )
        
        assert signal.direction == SignalDirection.LONG


class TestTradingStrategy:
    """Test TradingStrategy class"""
    
    @pytest.fixture
    def mock_api_client(self):
        """Create mock API client"""
        return Mock()
    
    @pytest.fixture
    def risk_config(self):
        """Create risk configuration"""
        return RiskConfig(
            max_position_size_pct=0.95,
            margin_warning_level=0.30,
            margin_critical_level=0.20,
            stop_loss_pct=0.05,
            take_profit_pct=0.10
        )
    
    @pytest.fixture
    def risk_manager(self, risk_config):
        """Create risk manager"""
        return RiskManager(risk_config)
    
    @pytest.fixture
    def sl_tp_manager(self, risk_config):
        """Create SL/TP manager"""
        return StopLossTakeProfitManager(risk_config)
    
    @pytest.fixture
    def strategy(self, mock_api_client, risk_manager, sl_tp_manager):
        """Create trading strategy instance"""
        return TradingStrategy(
            api_client=mock_api_client,
            risk_manager=risk_manager,
            sl_tp_manager=sl_tp_manager,
            symbol="PI_XBTUSD",
            max_leverage=50
        )
    
    def test_strategy_initialization(self, strategy):
        """Test strategy initialization"""
        assert strategy.symbol == "PI_XBTUSD"
        assert strategy.max_leverage == 50
        assert strategy.latest_market_data is None
        assert len(strategy.price_history) == 0
        assert strategy.last_signal is None
    
    def test_on_market_data(self, strategy):
        """Test processing market data updates"""
        market_data = MarketData(
            symbol="PI_XBTUSD",
            timestamp=datetime.now(),
            bid=50000.0,
            ask=50010.0,
            last_price=50005.0,
            mark_price=50005.0
        )
        
        strategy.on_market_data(market_data)
        
        assert strategy.latest_market_data == market_data
        assert len(strategy.price_history) == 1
        assert strategy.price_history[0]['price'] == 50005.0
    
    def test_price_history_limit(self, strategy):
        """Test that price history is limited to max length"""
        # Add more than max_history_length prices
        for i in range(150):
            market_data = MarketData(
                symbol="PI_XBTUSD",
                timestamp=datetime.now(),
                last_price=50000.0 + i
            )
            strategy.on_market_data(market_data)
        
        assert len(strategy.price_history) == strategy.max_history_length
    
    def test_generate_signal_insufficient_data(self, strategy):
        """Test signal generation with insufficient data"""
        signal = strategy.generate_signal()
        assert signal is None
    
    def test_generate_signal_long(self, strategy):
        """Test generating a LONG signal with upward momentum"""
        # Add price history with upward trend
        base_price = 50000.0
        for i in range(25):
            market_data = MarketData(
                symbol="PI_XBTUSD",
                timestamp=datetime.now(),
                last_price=base_price + (i * 50)  # Increasing prices
            )
            strategy.on_market_data(market_data)
        
        signal = strategy.generate_signal()
        
        assert signal is not None
        assert signal.direction == SignalDirection.LONG
        assert signal.symbol == "PI_XBTUSD"
        assert 0.0 <= signal.confidence <= 1.0
        assert signal.reason is not None
    
    def test_generate_signal_short(self, strategy):
        """Test generating a SHORT signal with downward momentum"""
        # Add price history with downward trend
        base_price = 50000.0
        for i in range(25):
            market_data = MarketData(
                symbol="PI_XBTUSD",
                timestamp=datetime.now(),
                last_price=base_price - (i * 50)  # Decreasing prices
            )
            strategy.on_market_data(market_data)
        
        signal = strategy.generate_signal()
        
        assert signal is not None
        assert signal.direction == SignalDirection.SHORT
        assert signal.symbol == "PI_XBTUSD"
        assert 0.0 <= signal.confidence <= 1.0
    
    def test_signal_cooldown(self, strategy):
        """Test that signal cooldown prevents rapid signal generation"""
        # Generate first signal
        base_price = 50000.0
        for i in range(25):
            market_data = MarketData(
                symbol="PI_XBTUSD",
                timestamp=datetime.now(),
                last_price=base_price + (i * 50)
            )
            strategy.on_market_data(market_data)
        
        signal1 = strategy.generate_signal()
        assert signal1 is not None
        
        # Try to generate another signal immediately
        signal2 = strategy.generate_signal()
        assert signal2 is None  # Should be blocked by cooldown
    
    def test_execute_signal_hold(self, strategy):
        """Test executing a HOLD signal (should do nothing)"""
        signal = Signal(
            direction=SignalDirection.HOLD,
            symbol="PI_XBTUSD",
            confidence=0.5,
            timestamp=datetime.now()
        )
        
        account_state = AccountState(
            balance=10000.0,
            equity=10000.0,
            available_margin=10000.0,
            used_margin=0.0
        )
        
        result = strategy.execute_signal(signal, account_state, [])
        assert result is None
    
    def test_execute_signal_long(self, strategy, mock_api_client):
        """Test executing a LONG signal"""
        # Set up market data
        market_data = MarketData(
            symbol="PI_XBTUSD",
            timestamp=datetime.now(),
            last_price=50000.0
        )
        strategy.on_market_data(market_data)
        
        # Create signal
        signal = Signal(
            direction=SignalDirection.LONG,
            symbol="PI_XBTUSD",
            confidence=0.8,
            timestamp=datetime.now()
        )
        
        # Set up account state
        account_state = AccountState(
            balance=10000.0,
            equity=10000.0,
            available_margin=10000.0,
            used_margin=0.0
        )
        
        # Mock successful order placement
        mock_api_client.place_order.return_value = OrderResult(
            success=True,
            order_id="test-order-123",
            status=OrderStatus.PLACED
        )
        
        # Execute signal
        order = strategy.execute_signal(signal, account_state, [])
        
        assert order is not None
        assert order.side == OrderSide.BUY
        assert order.symbol == "PI_XBTUSD"
        assert order.leverage == 50
        assert order.stop_loss is not None
        assert order.take_profit is not None
        assert mock_api_client.place_order.called
    
    def test_execute_signal_short(self, strategy, mock_api_client):
        """Test executing a SHORT signal"""
        # Set up market data
        market_data = MarketData(
            symbol="PI_XBTUSD",
            timestamp=datetime.now(),
            last_price=50000.0
        )
        strategy.on_market_data(market_data)
        
        # Create signal
        signal = Signal(
            direction=SignalDirection.SHORT,
            symbol="PI_XBTUSD",
            confidence=0.7,
            timestamp=datetime.now()
        )
        
        # Set up account state
        account_state = AccountState(
            balance=10000.0,
            equity=10000.0,
            available_margin=10000.0,
            used_margin=0.0
        )
        
        # Mock successful order placement
        mock_api_client.place_order.return_value = OrderResult(
            success=True,
            order_id="test-order-456",
            status=OrderStatus.PLACED
        )
        
        # Execute signal
        order = strategy.execute_signal(signal, account_state, [])
        
        assert order is not None
        assert order.side == OrderSide.SELL
        assert order.symbol == "PI_XBTUSD"
        assert order.leverage == 50
    
    def test_execute_signal_no_market_data(self, strategy):
        """Test executing signal without market data"""
        signal = Signal(
            direction=SignalDirection.LONG,
            symbol="PI_XBTUSD",
            confidence=0.8,
            timestamp=datetime.now()
        )
        
        account_state = AccountState(
            balance=10000.0,
            equity=10000.0,
            available_margin=10000.0,
            used_margin=0.0
        )
        
        result = strategy.execute_signal(signal, account_state, [])
        assert result is None
    
    def test_should_close_position_time_based(self, strategy):
        """Test time-based position closure"""
        # Create old position (more than 24 hours old)
        old_timestamp = datetime(2024, 1, 1, 0, 0, 0)
        position = Position(
            id="pos-123",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=1.0,
            entry_price=50000.0,
            current_price=50500.0,
            leverage=50,
            margin_used=1000.0,
            timestamp=old_timestamp
        )
        
        should_close, reason = strategy.should_close_position(position, 50500.0)
        
        assert should_close is True
        assert "hours" in reason.lower()
    
    def test_should_close_position_trend_reversal_long(self, strategy):
        """Test closing long position on trend reversal"""
        # Add price history with downward trend (more aggressive to trigger reversal)
        base_price = 50000.0
        for i in range(15):
            market_data = MarketData(
                symbol="PI_XBTUSD",
                timestamp=datetime.now(),
                last_price=base_price - (i * 200)  # More aggressive decrease
            )
            strategy.on_market_data(market_data)
        
        # Current price is significantly lower than recent average
        current_price = base_price - (14 * 200)  # 47200
        
        position = Position(
            id="pos-123",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=1.0,
            entry_price=50000.0,
            current_price=current_price,
            leverage=50,
            margin_used=1000.0,
            timestamp=datetime.now()
        )
        
        should_close, reason = strategy.should_close_position(position, current_price)
        
        assert should_close is True
        assert "reversal" in reason.lower()
    
    def test_should_close_position_excessive_loss(self, strategy):
        """Test closing position on excessive loss"""
        position = Position(
            id="pos-123",
            symbol="PI_XBTUSD",
            side=PositionSide.LONG,
            size=1.0,
            entry_price=50000.0,
            current_price=45000.0,  # -10% loss
            leverage=50,
            margin_used=1000.0,
            timestamp=datetime.now()
        )
        
        # Update unrealized PnL
        position.unrealized_pnl = position.calculate_pnl(45000.0)
        
        should_close, reason = strategy.should_close_position(position, 45000.0)
        
        assert should_close is True
        assert "loss" in reason.lower()
    
    def test_reset_state(self, strategy):
        """Test resetting strategy state"""
        # Add some data
        market_data = MarketData(
            symbol="PI_XBTUSD",
            timestamp=datetime.now(),
            last_price=50000.0
        )
        strategy.on_market_data(market_data)
        
        signal = Signal(
            direction=SignalDirection.LONG,
            symbol="PI_XBTUSD",
            confidence=0.8,
            timestamp=datetime.now()
        )
        strategy.last_signal = signal
        
        # Reset
        strategy.reset_state()
        
        assert len(strategy.price_history) == 0
        assert strategy.last_signal is None
    
    def test_get_strategy_info(self, strategy):
        """Test getting strategy information"""
        info = strategy.get_strategy_info()
        
        assert info['symbol'] == "PI_XBTUSD"
        assert info['max_leverage'] == 50
        assert info['price_history_length'] == 0
        assert info['last_signal'] is None
        assert info['latest_price'] is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
