"""Tests for the main trading bot orchestration"""

import pytest
import os
import logging
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

# Set up test environment variables before importing
os.environ['KRAKEN_API_KEY'] = 'test_api_key'
os.environ['KRAKEN_PRIVATE_KEY'] = 'dGVzdF9wcml2YXRlX2tleQ=='  # base64 encoded 'test_private_key'

from trading_bot import TradingBot
from src.models.position import Position, PositionSide
from src.risk.risk_manager import MarginStatus, AccountState


class TestTradingBotInitialization:
    """Test trading bot initialization and component setup"""
    
    def test_bot_initialization(self):
        """Test that bot can be initialized with valid configuration"""
        with patch('trading_bot.ConfigManager') as mock_config_manager:
            # Mock configuration
            mock_config = Mock()
            mock_config.api_key = 'test_key'
            mock_config.api_secret = 'test_secret'
            mock_config.api_base_url = 'https://futures.kraken.com'
            mock_config.symbol = 'PI_XBTUSD'
            mock_config.use_max_leverage = True
            mock_config.risk = Mock()
            mock_config.risk.max_position_size_pct = 0.95
            mock_config.risk.margin_warning_level = 0.30
            mock_config.risk.margin_critical_level = 0.20
            mock_config.risk.stop_loss_pct = 0.05
            mock_config.risk.take_profit_pct = 0.10
            mock_config.strategy_type = 'momentum'
            mock_config.strategy_params = {}
            mock_config.log_level = 'INFO'
            mock_config.log_file = 'test_trading_bot.log'
            
            mock_config_manager.return_value.load_config.return_value = mock_config
            
            # Create bot
            bot = TradingBot()
            
            # Verify components are initialized
            assert bot.config is not None
            assert bot.api_client is not None
            assert bot.position_manager is not None
            assert bot.risk_manager is not None
            assert bot.sl_tp_manager is not None
            assert bot.running is False
            assert bot.shutdown_requested is False
    
    def test_bot_startup_sequence(self):
        """Test the startup validation sequence"""
        with patch('trading_bot.ConfigManager') as mock_config_manager:
            # Mock configuration
            mock_config = Mock()
            mock_config.api_key = 'test_key'
            mock_config.api_secret = 'test_secret'
            mock_config.api_base_url = 'https://futures.kraken.com'
            mock_config.symbol = 'PI_XBTUSD'
            mock_config.use_max_leverage = True
            mock_config.risk = Mock()
            mock_config.risk.max_position_size_pct = 0.95
            mock_config.risk.margin_warning_level = 0.30
            mock_config.risk.margin_critical_level = 0.20
            mock_config.risk.stop_loss_pct = 0.05
            mock_config.risk.take_profit_pct = 0.10
            mock_config.strategy_type = 'momentum'
            mock_config.strategy_params = {}
            mock_config.log_level = 'INFO'
            mock_config.log_file = 'test_trading_bot.log'
            
            mock_config_manager.return_value.load_config.return_value = mock_config
            
            # Create bot
            bot = TradingBot()
            
            # Mock API client methods
            bot.api_client.authenticate = Mock(return_value=True)
            bot.api_client.check_api_permissions = Mock(return_value={'trading': True, 'withdrawal': False})
            bot.api_client.validate_bitcoin_contract = Mock(return_value={
                'symbol': 'PI_XBTUSD',
                'tradeable': True,
                'max_leverage': 50,
                'type': 'perpetual',
                'underlying': 'XBT'
            })
            
            # Run startup
            result = bot.startup()
            
            # Verify startup succeeded
            assert result is True
            assert bot.bitcoin_contract is not None
            assert bot.max_leverage == 50
            assert bot.strategy is not None
            
            # Verify all validation steps were called
            bot.api_client.authenticate.assert_called_once()
            bot.api_client.check_api_permissions.assert_called_once()
            bot.api_client.validate_bitcoin_contract.assert_called_once()
    
    def test_bot_startup_authentication_failure(self):
        """Test that startup fails gracefully when authentication fails"""
        with patch('trading_bot.ConfigManager') as mock_config_manager:
            # Mock configuration
            mock_config = Mock()
            mock_config.api_key = 'test_key'
            mock_config.api_secret = 'test_secret'
            mock_config.api_base_url = 'https://futures.kraken.com'
            mock_config.symbol = 'PI_XBTUSD'
            mock_config.use_max_leverage = True
            mock_config.risk = Mock()
            mock_config.log_level = 'INFO'
            mock_config.log_file = 'test_trading_bot.log'
            
            mock_config_manager.return_value.load_config.return_value = mock_config
            
            # Create bot
            bot = TradingBot()
            
            # Mock authentication failure
            bot.api_client.authenticate = Mock(return_value=False)
            
            # Run startup
            result = bot.startup()
            
            # Verify startup failed
            assert result is False
            assert bot.strategy is None


class TestTradingBotAccountState:
    """Test account state retrieval"""
    
    def test_get_account_state(self):
        """Test getting current account state"""
        with patch('trading_bot.ConfigManager') as mock_config_manager:
            # Mock configuration
            mock_config = Mock()
            mock_config.api_key = 'test_key'
            mock_config.api_secret = 'test_secret'
            mock_config.api_base_url = 'https://futures.kraken.com'
            mock_config.symbol = 'PI_XBTUSD'
            mock_config.use_max_leverage = True
            mock_config.risk = Mock()
            mock_config.log_level = 'INFO'
            mock_config.log_file = 'test_trading_bot.log'
            
            mock_config_manager.return_value.load_config.return_value = mock_config
            
            # Create bot
            bot = TradingBot()
            
            # Mock API client
            bot.api_client.get_account_info = Mock(return_value={
                'balance': 10000.0,
                'equity': 10500.0,
                'available_margin': 9000.0,
                'used_margin': 1000.0,
                'currency': 'USD'
            })
            
            # Add a test position
            bot.position_manager.add_position(
                position_id='test_pos_1',
                symbol='PI_XBTUSD',
                side='long',
                size=100,
                entry_price=50000.0,
                leverage=50,
                margin_used=1000.0
            )
            
            # Update position with current price
            bot.position_manager.update_position('test_pos_1', 50500.0)
            
            # Get account state
            account_state = bot._get_account_state()
            
            # Verify account state
            assert account_state.balance == 10000.0
            assert account_state.equity == 10500.0
            assert account_state.available_margin == 9000.0
            assert account_state.used_margin == 1000.0
            assert account_state.unrealized_pnl == 50000.0  # (50500 - 50000) * 100


class TestTradingBotShutdown:
    """Test shutdown procedures"""
    
    def test_graceful_shutdown(self):
        """Test graceful shutdown procedure"""
        with patch('trading_bot.ConfigManager') as mock_config_manager:
            # Mock configuration
            mock_config = Mock()
            mock_config.api_key = 'test_key'
            mock_config.api_secret = 'test_secret'
            mock_config.api_base_url = 'https://futures.kraken.com'
            mock_config.symbol = 'PI_XBTUSD'
            mock_config.use_max_leverage = True
            mock_config.risk = Mock()
            mock_config.log_level = 'INFO'
            mock_config.log_file = 'test_trading_bot.log'
            
            mock_config_manager.return_value.load_config.return_value = mock_config
            
            # Create bot
            bot = TradingBot()
            bot.running = True
            
            # Mock API client
            bot.api_client.disconnect_websocket = Mock()
            
            # Call shutdown
            bot.shutdown()
            
            # Verify shutdown state
            assert bot.shutdown_requested is True
            assert bot.running is False
            bot.api_client.disconnect_websocket.assert_called_once()
    
    def test_emergency_shutdown(self):
        """Test emergency shutdown procedure"""
        with patch('trading_bot.ConfigManager') as mock_config_manager:
            # Mock configuration
            mock_config = Mock()
            mock_config.api_key = 'test_key'
            mock_config.api_secret = 'test_secret'
            mock_config.api_base_url = 'https://futures.kraken.com'
            mock_config.symbol = 'PI_XBTUSD'
            mock_config.use_max_leverage = True
            mock_config.risk = Mock()
            mock_config.log_level = 'INFO'
            mock_config.log_file = 'test_trading_bot.log'
            
            mock_config_manager.return_value.load_config.return_value = mock_config
            
            # Create bot
            bot = TradingBot()
            bot.running = True
            bot.bitcoin_contract = {'symbol': 'PI_XBTUSD'}
            
            # Add a test position
            bot.position_manager.add_position(
                position_id='test_pos_1',
                symbol='PI_XBTUSD',
                side='long',
                size=100,
                entry_price=50000.0,
                leverage=50,
                margin_used=1000.0
            )
            
            # Mock API client
            bot.api_client.get_market_data = Mock(return_value=Mock(
                mark_price=50500.0
            ))
            bot.api_client.close_all_positions = Mock(return_value={})
            bot.api_client.disconnect_websocket = Mock()
            
            # Call emergency shutdown
            bot.emergency_shutdown()
            
            # Verify shutdown state
            assert bot.shutdown_requested is True
            assert bot.running is False
            
            # Verify all positions were closed
            assert bot.position_manager.get_position_count() == 0
            
            # Verify API methods were called
            bot.api_client.close_all_positions.assert_called_once()
            bot.api_client.disconnect_websocket.assert_called_once()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
