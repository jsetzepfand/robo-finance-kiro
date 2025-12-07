#!/usr/bin/env python3
"""
Kraken Derivatives Trading Bot with Maximum Leverage

This bot orchestrates automated trading of Bitcoin derivatives on Kraken Futures
with maximum available leverage, including:
- Real-time market data monitoring
- Automated signal generation and order execution
- Risk management and position sizing
- Stop-loss and take-profit management
- Margin monitoring and automatic position reduction
- Emergency shutdown procedures
"""

import sys
import signal
import time
import logging
import threading
from typing import Optional, Dict
from datetime import datetime

from src.config.config_manager import ConfigManager, Config
from src.api.kraken_futures_client import KrakenFuturesClient, MarketData
from src.position.position_manager import PositionManager
from src.risk.risk_manager import RiskManager, AccountState, MarginStatus
from src.risk.sl_tp_manager import StopLossTakeProfitManager
from src.strategy.trading_strategy import TradingStrategy


class TradingBot:
    """
    Main trading bot orchestrator
    
    This class coordinates all components of the trading system:
    - Configuration management
    - API client for exchange communication
    - Position tracking and management
    - Risk management and validation
    - Stop-loss/take-profit management
    - Trading strategy execution
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize Trading Bot
        
        Args:
            config_path: Path to .env configuration file
        """
        self.config: Optional[Config] = None
        self.api_client: Optional[KrakenFuturesClient] = None
        self.position_manager: Optional[PositionManager] = None
        self.risk_manager: Optional[RiskManager] = None
        self.sl_tp_manager: Optional[StopLossTakeProfitManager] = None
        self.strategy: Optional[TradingStrategy] = None
        
        # Bot state
        self.running = False
        self.shutdown_requested = False
        self.bitcoin_contract: Optional[Dict] = None
        self.max_leverage: int = 1
        
        # Monitoring threads
        self.market_data_thread: Optional[threading.Thread] = None
        self.position_monitor_thread: Optional[threading.Thread] = None
        
        # Initialize logger first
        self.logger = logging.getLogger(__name__)
        
        # Load configuration
        self.logger.info("=" * 80)
        self.logger.info("Kraken Derivatives Trading Bot - Initializing")
        self.logger.info("=" * 80)
        
        try:
            config_manager = ConfigManager(config_path)
            self.config = config_manager.load_config()
            
            # Setup logging based on config
            self._setup_logging()
            
            self.logger.info("✓ Configuration loaded successfully")
            
        except Exception as e:
            self.logger.error(f"✗ Failed to load configuration: {str(e)}")
            raise
        
        # Initialize components in order
        self._initialize_components()
    
    def _setup_logging(self):
        """
        Configure logging system with file and console handlers
        
        Requirements: 11.1, 11.2, 11.5
        """
        # Get root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG)
        
        # Clear existing handlers
        root_logger.handlers.clear()
        
        # Console handler (INFO level)
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, self.config.log_level.upper()))
        console_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
        
        # File handler (DEBUG level) with rotation
        from logging.handlers import RotatingFileHandler
        file_handler = RotatingFileHandler(
            self.config.log_file,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5
        )
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)
        
        self.logger.info(f"✓ Logging configured: console={self.config.log_level}, file=DEBUG")
        self.logger.info(f"  Log file: {self.config.log_file}")
    
    def _initialize_components(self):
        """
        Initialize all trading bot components in correct order
        
        Order: config → API client → position manager → risk manager → SL/TP manager → strategy
        """
        self.logger.info("Initializing trading bot components...")
        
        try:
            # 1. Initialize API client
            self.logger.info("1/5 Initializing API client...")
            self.api_client = KrakenFuturesClient(
                api_key=self.config.api_key,
                api_secret=self.config.api_secret,
                base_url=self.config.api_base_url
            )
            self.logger.info("✓ API client initialized")
            
            # 2. Initialize Position Manager
            self.logger.info("2/5 Initializing Position Manager...")
            self.position_manager = PositionManager()
            self.logger.info("✓ Position Manager initialized")
            
            # 3. Initialize Risk Manager
            self.logger.info("3/5 Initializing Risk Manager...")
            self.risk_manager = RiskManager(self.config.risk)
            self.logger.info("✓ Risk Manager initialized")
            
            # 4. Initialize Stop-Loss/Take-Profit Manager
            self.logger.info("4/5 Initializing SL/TP Manager...")
            self.sl_tp_manager = StopLossTakeProfitManager(self.config.risk)
            self.logger.info("✓ SL/TP Manager initialized")
            
            # 5. Trading Strategy will be initialized after we get max leverage
            self.logger.info("5/5 Trading Strategy will be initialized after startup validation")
            
            self.logger.info("✓ All components initialized successfully")
            
        except Exception as e:
            self.logger.error(f"✗ Component initialization failed: {str(e)}")
            raise
    
    def startup(self) -> bool:
        """
        Perform startup validation sequence
        
        Validation sequence:
        1. Authenticate with Kraken Futures API
        2. Verify API key permissions (no withdrawal access)
        3. Validate Bitcoin contract is available and tradeable
        4. Get maximum leverage for Bitcoin contract
        5. Initialize trading strategy with max leverage
        
        Requirements: 1.1, 1.2, 1.3, 1.4, 2.1, 2.2
        
        Returns:
            True if startup successful, False otherwise
        """
        self.logger.info("=" * 80)
        self.logger.info("Starting up trading bot - Running validation sequence")
        self.logger.info("=" * 80)
        
        try:
            # Step 1: Authenticate
            self.logger.info("Step 1/5: Authenticating with Kraken Futures API...")
            if not self.api_client.authenticate():
                self.logger.error("✗ Authentication failed")
                return False
            self.logger.info("✓ Authentication successful")
            
            # Step 2: Verify permissions
            self.logger.info("Step 2/5: Verifying API key permissions...")
            permissions = self.api_client.check_api_permissions()
            
            if permissions.get('withdrawal', False):
                self.logger.warning("⚠️  WARNING: API key has withdrawal permissions!")
                self.logger.warning("⚠️  For security, it's recommended to use trading-only API keys")
            else:
                self.logger.info("✓ API key permissions verified (no withdrawal access)")
            
            # Step 3: Validate Bitcoin contract
            self.logger.info("Step 3/5: Validating Bitcoin derivative contract...")
            self.bitcoin_contract = self.api_client.validate_bitcoin_contract()
            
            if not self.bitcoin_contract:
                self.logger.error("✗ Bitcoin contract validation failed")
                return False
            
            self.logger.info(f"✓ Bitcoin contract validated: {self.bitcoin_contract['symbol']}")
            
            # Step 4: Get maximum leverage
            self.logger.info("Step 4/5: Querying maximum leverage...")
            self.max_leverage = self.bitcoin_contract['max_leverage']
            
            if self.max_leverage <= 0:
                self.logger.error(f"✗ Invalid maximum leverage: {self.max_leverage}")
                return False
            
            self.logger.info(f"✓ Maximum leverage: {self.max_leverage}x")
            
            # Step 5: Initialize trading strategy
            self.logger.info("Step 5/5: Initializing trading strategy...")
            self.strategy = TradingStrategy(
                api_client=self.api_client,
                risk_manager=self.risk_manager,
                sl_tp_manager=self.sl_tp_manager,
                symbol=self.bitcoin_contract['symbol'],
                max_leverage=self.max_leverage
            )
            self.logger.info("✓ Trading strategy initialized")
            
            self.logger.info("=" * 80)
            self.logger.info("✓ Startup validation complete - Bot ready to trade")
            self.logger.info("=" * 80)
            
            return True
            
        except Exception as e:
            self.logger.error(f"✗ Startup validation failed: {str(e)}", exc_info=True)
            return False
    
    def _get_account_state(self) -> AccountState:
        """
        Get current account state for risk calculations
        
        Returns:
            AccountState object with current account metrics
        """
        try:
            # Get account info from API
            account_info = self.api_client.get_account_info()
            
            # Calculate unrealized PnL from positions
            unrealized_pnl = self.position_manager.calculate_total_unrealized_pnl()
            
            # Calculate used margin
            used_margin = self.position_manager.calculate_total_margin_used()
            
            # Create account state
            account_state = AccountState(
                balance=account_info['balance'],
                equity=account_info['equity'],
                available_margin=account_info['available_margin'],
                used_margin=used_margin,
                unrealized_pnl=unrealized_pnl
            )
            
            return account_state
            
        except Exception as e:
            self.logger.error(f"Error getting account state: {str(e)}")
            # Return a default state to prevent crashes
            return AccountState(
                balance=0.0,
                equity=0.0,
                available_margin=0.0,
                used_margin=0.0,
                unrealized_pnl=0.0
            )
    
    def _market_data_loop(self):
        """
        Main loop for processing market data and generating signals
        
        This loop:
        1. Receives market data updates via WebSocket
        2. Updates position prices
        3. Generates trading signals
        4. Executes signals with risk management
        
        Requirements: 4.1, 4.2, 4.3, 4.4, 5.1, 5.2
        """
        self.logger.info("Market data processing loop started")
        
        # Subscribe to market data
        try:
            self.api_client.subscribe_market_data(
                symbol=self.bitcoin_contract['symbol'],
                feeds=['ticker', 'book', 'trade']
            )
        except Exception as e:
            self.logger.error(f"Failed to subscribe to market data: {str(e)}")
            self.shutdown_requested = True
            return
        
        signal_check_interval = 5  # Check for signals every 5 seconds
        last_signal_check = time.time()
        
        while self.running and not self.shutdown_requested:
            try:
                # Get latest market data
                market_data = self.api_client.get_market_data(self.bitcoin_contract['symbol'])
                
                if market_data and market_data.mark_price:
                    # Update strategy with market data
                    self.strategy.on_market_data(market_data)
                    
                    # Update all positions with current mark price
                    mark_prices = {self.bitcoin_contract['symbol']: market_data.mark_price}
                    self.position_manager.update_all_positions(mark_prices)
                    
                    # Check if it's time to generate a signal
                    current_time = time.time()
                    if current_time - last_signal_check >= signal_check_interval:
                        last_signal_check = current_time
                        
                        # Generate signal
                        signal = self.strategy.generate_signal()
                        
                        if signal:
                            self.logger.info(f"Signal generated: {signal.direction.value} "
                                           f"(confidence: {signal.confidence:.2f})")
                            
                            # Get account state
                            account_state = self._get_account_state()
                            
                            # Get existing positions
                            existing_positions = self.position_manager.get_all_positions()
                            
                            # Execute signal
                            order = self.strategy.execute_signal(
                                signal,
                                account_state,
                                existing_positions
                            )
                            
                            if order:
                                self.logger.info(f"✓ Signal executed successfully")
                            else:
                                self.logger.warning(f"✗ Signal execution failed or rejected")
                
                # Check market data health
                if not self.api_client.check_market_data_health(self.bitcoin_contract['symbol']):
                    self.logger.warning("Market data feed may be stale or interrupted")
                
                # Sleep briefly to avoid busy-waiting
                time.sleep(0.1)
                
            except Exception as e:
                self.logger.error(f"Error in market data loop: {str(e)}", exc_info=True)
                time.sleep(1)  # Back off on error
        
        self.logger.info("Market data processing loop stopped")
    
    def _position_monitor_loop(self):
        """
        Monitor positions for stop-loss/take-profit triggers and margin levels
        
        This loop:
        1. Checks all positions for SL/TP triggers
        2. Automatically closes positions when triggers hit
        3. Monitors margin levels
        4. Automatically reduces positions when margin is critical
        5. Calculates and logs realized PnL on closures
        
        Requirements: 7.1, 7.2, 7.3, 7.4, 9.1, 9.2, 9.3, 10.3, 10.4
        """
        self.logger.info("Position monitoring loop started")
        
        monitor_interval = 1  # Check positions every second
        
        while self.running and not self.shutdown_requested:
            try:
                # Get all open positions
                positions = self.position_manager.get_all_positions()
                
                if not positions:
                    time.sleep(monitor_interval)
                    continue
                
                # Get current market prices
                market_data = self.api_client.get_market_data(self.bitcoin_contract['symbol'])
                
                if not market_data or not market_data.mark_price:
                    time.sleep(monitor_interval)
                    continue
                
                current_prices = {self.bitcoin_contract['symbol']: market_data.mark_price}
                
                # Check for stop-loss/take-profit triggers
                closures = self.sl_tp_manager.monitor_and_close_positions(
                    positions,
                    current_prices,
                    self.api_client
                )
                
                # Process closures and calculate realized PnL
                for closure in closures:
                    if closure['success']:
                        position_id = closure['position_id']
                        reason = closure['reason']
                        
                        # Close position in position manager
                        close_price = current_prices.get(closure['symbol'], 0)
                        closure_summary = self.position_manager.close_position(
                            position_id,
                            close_price,
                            reason
                        )
                        
                        if closure_summary:
                            # Log realized PnL
                            self.logger.info(
                                f"Position closed ({reason}): "
                                f"Realized PnL: {closure_summary['realized_pnl']:+.2f} USD "
                                f"({closure_summary['pnl_percentage']:+.2f}%)"
                            )
                
                # Check margin levels
                account_state = self._get_account_state()
                margin_status, margin_level = self.risk_manager.check_margin_level(
                    positions,
                    account_state.equity
                )
                
                # Log margin status if not healthy
                if margin_status != MarginStatus.HEALTHY:
                    self.logger.warning(
                        f"Margin status: {margin_status.value} "
                        f"(level: {margin_level:.2%})"
                    )
                
                # Automatic position reduction if margin is critical
                if self.risk_manager.should_reduce_position(margin_status, margin_level):
                    self.logger.warning("Critical margin level - initiating automatic position reduction")
                    
                    reductions = self.risk_manager.get_positions_to_reduce(
                        positions,
                        account_state.equity
                    )
                    
                    for position, reduction_size in reductions:
                        try:
                            # Close portion of position
                            result = self.api_client.close_position(
                                symbol=position.symbol,
                                size=reduction_size,
                                reason='margin_call'
                            )
                            
                            if result.success:
                                # Update position manager
                                close_price = current_prices.get(position.symbol, position.current_price)
                                reduction_summary = self.position_manager.reduce_position(
                                    position.id,
                                    reduction_size,
                                    close_price,
                                    reason='margin_call'
                                )
                                
                                if reduction_summary:
                                    self.logger.info(
                                        f"Position reduced (margin call): "
                                        f"Partial realized PnL: {reduction_summary['partial_realized_pnl']:+.2f} USD"
                                    )
                            else:
                                self.logger.error(f"Failed to reduce position {position.id}: {result.error_message}")
                                
                        except Exception as e:
                            self.logger.error(f"Error reducing position {position.id}: {str(e)}")
                
                time.sleep(monitor_interval)
                
            except Exception as e:
                self.logger.error(f"Error in position monitor loop: {str(e)}", exc_info=True)
                time.sleep(1)  # Back off on error
        
        self.logger.info("Position monitoring loop stopped")
    
    def run(self):
        """
        Main run loop - starts all monitoring threads
        
        Requirements: 10.1, 10.2
        """
        if not self.startup():
            self.logger.error("Startup validation failed - cannot start trading")
            return False
        
        self.logger.info("=" * 80)
        self.logger.info("Starting trading bot main loop")
        self.logger.info("=" * 80)
        
        self.running = True
        
        # Start market data processing thread
        self.market_data_thread = threading.Thread(
            target=self._market_data_loop,
            name="MarketDataLoop",
            daemon=True
        )
        self.market_data_thread.start()
        self.logger.info("✓ Market data thread started")
        
        # Start position monitoring thread
        self.position_monitor_thread = threading.Thread(
            target=self._position_monitor_loop,
            name="PositionMonitorLoop",
            daemon=True
        )
        self.position_monitor_thread.start()
        self.logger.info("✓ Position monitor thread started")
        
        self.logger.info("=" * 80)
        self.logger.info("✓ Trading bot is now running")
        self.logger.info("  Press Ctrl+C to stop")
        self.logger.info("=" * 80)
        
        # Main thread waits for shutdown signal
        try:
            while self.running and not self.shutdown_requested:
                time.sleep(1)
                
                # Periodic status logging
                if int(time.time()) % 60 == 0:  # Every minute
                    positions = self.position_manager.get_all_positions()
                    account_state = self._get_account_state()
                    
                    self.logger.info(
                        f"Status: {len(positions)} positions, "
                        f"Equity: ${account_state.equity:.2f}, "
                        f"Available margin: ${account_state.available_margin:.2f}, "
                        f"Unrealized PnL: {account_state.unrealized_pnl:+.2f}"
                    )
                    
        except KeyboardInterrupt:
            self.logger.info("Keyboard interrupt received")
            self.shutdown()
        
        return True
    
    def shutdown(self):
        """
        Graceful shutdown handler
        
        This method:
        1. Stops accepting new signals
        2. Stops monitoring loops
        3. Disconnects from API
        4. Logs final state
        
        Requirements: 10.5, 13.5
        """
        if self.shutdown_requested:
            return
        
        self.logger.info("=" * 80)
        self.logger.info("Initiating graceful shutdown...")
        self.logger.info("=" * 80)
        
        self.shutdown_requested = True
        self.running = False
        
        # Wait for threads to stop
        if self.market_data_thread and self.market_data_thread.is_alive():
            self.logger.info("Stopping market data thread...")
            self.market_data_thread.join(timeout=5)
        
        if self.position_monitor_thread and self.position_monitor_thread.is_alive():
            self.logger.info("Stopping position monitor thread...")
            self.position_monitor_thread.join(timeout=5)
        
        # Disconnect WebSocket
        if self.api_client:
            self.logger.info("Disconnecting from API...")
            self.api_client.disconnect_websocket()
        
        # Log final state
        if self.position_manager:
            positions = self.position_manager.get_all_positions()
            if positions:
                self.logger.warning(f"⚠️  {len(positions)} positions remain open")
                for pos in positions:
                    self.logger.info(
                        f"  - {pos.side.value.upper()} {pos.size} {pos.symbol} @ {pos.entry_price} "
                        f"(PnL: {pos.unrealized_pnl:+.2f})"
                    )
            else:
                self.logger.info("✓ No open positions")
        
        self.logger.info("=" * 80)
        self.logger.info("✓ Graceful shutdown complete")
        self.logger.info("=" * 80)
    
    def emergency_shutdown(self):
        """
        Emergency shutdown procedure - closes all positions immediately
        
        This method:
        1. Stops all operations immediately
        2. Closes all open positions at market price
        3. Saves state
        4. Disconnects from API
        5. Terminates
        
        Requirements: 10.5, 13.5
        """
        self.logger.critical("=" * 80)
        self.logger.critical("EMERGENCY SHUTDOWN INITIATED")
        self.logger.critical("=" * 80)
        
        self.shutdown_requested = True
        self.running = False
        
        try:
            # Get current market prices
            market_data = self.api_client.get_market_data(self.bitcoin_contract['symbol'])
            mark_prices = {}
            if market_data and market_data.mark_price:
                mark_prices[self.bitcoin_contract['symbol']] = market_data.mark_price
            
            # Close all positions
            self.logger.critical("Closing all positions...")
            positions = self.position_manager.get_all_positions()
            
            if positions:
                # Close via API
                close_results = self.api_client.close_all_positions(reason='emergency')
                
                # Update position manager
                closures = self.position_manager.close_all_positions(
                    mark_prices,
                    reason='emergency'
                )
                
                # Log results
                total_pnl = sum(c['realized_pnl'] for c in closures)
                self.logger.critical(
                    f"Closed {len(closures)} positions: "
                    f"Total realized PnL: {total_pnl:+.2f} USD"
                )
            else:
                self.logger.info("No positions to close")
            
            # Disconnect
            if self.api_client:
                self.api_client.disconnect_websocket()
            
            self.logger.critical("=" * 80)
            self.logger.critical("EMERGENCY SHUTDOWN COMPLETE")
            self.logger.critical("=" * 80)
            
        except Exception as e:
            self.logger.critical(f"Error during emergency shutdown: {str(e)}", exc_info=True)


def signal_handler(signum, frame):
    """
    Handle termination signals (SIGINT, SIGTERM)
    
    Args:
        signum: Signal number
        frame: Current stack frame
    """
    logger = logging.getLogger(__name__)
    logger.info(f"Received signal {signum}")
    
    # Access the global bot instance
    if 'bot' in globals():
        bot = globals()['bot']
        bot.shutdown()
    
    sys.exit(0)


def main():
    """
    Main entry point for the trading bot
    
    This function:
    1. Sets up signal handlers for graceful shutdown
    2. Creates and initializes the trading bot
    3. Starts the main run loop
    4. Handles errors and ensures cleanup
    """
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create bot instance (make it global for signal handler)
    global bot
    bot = None
    
    try:
        # Initialize bot
        bot = TradingBot()
        
        # Run bot
        bot.run()
        
    except KeyboardInterrupt:
        print("\nKeyboard interrupt received")
        if bot:
            bot.shutdown()
    
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.critical(f"Fatal error: {str(e)}", exc_info=True)
        
        if bot:
            bot.emergency_shutdown()
        
        sys.exit(1)
    
    finally:
        if bot and bot.running:
            bot.shutdown()


if __name__ == "__main__":
    main()
