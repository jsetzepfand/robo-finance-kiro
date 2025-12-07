"""Trading Strategy Framework for Derivatives Trading"""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, TYPE_CHECKING
from enum import Enum

from src.models.order import Order, OrderSide, OrderType
from src.models.position import Position, PositionSide
from src.risk.risk_manager import RiskManager, AccountState
from src.risk.sl_tp_manager import StopLossTakeProfitManager

if TYPE_CHECKING:
    from src.api.kraken_futures_client import KrakenFuturesClient, MarketData

logger = logging.getLogger(__name__)


class SignalDirection(Enum):
    """Trading signal direction"""
    LONG = "long"
    SHORT = "short"
    CLOSE = "close"
    HOLD = "hold"


@dataclass
class Signal:
    """
    Trading signal data model
    
    Attributes:
        direction: Signal direction (LONG, SHORT, CLOSE, HOLD)
        symbol: Contract symbol to trade
        confidence: Signal confidence level (0.0 to 1.0)
        timestamp: Signal generation timestamp
        reason: Optional reason for the signal
    """
    direction: SignalDirection
    symbol: str
    confidence: float
    timestamp: datetime
    reason: Optional[str] = None
    
    def __post_init__(self):
        """Validate signal parameters"""
        if isinstance(self.direction, str):
            self.direction = SignalDirection(self.direction.lower())
        
        # Ensure confidence is between 0 and 1
        self.confidence = max(0.0, min(1.0, self.confidence))


class TradingStrategy:
    """
    Base trading strategy class for generating and executing trading signals
    
    This class provides the framework for:
    - Processing market data updates
    - Generating trading signals based on market conditions
    - Executing signals with proper risk management
    - Managing position exits based on strategy logic
    """
    
    def __init__(
        self,
        api_client: 'KrakenFuturesClient',
        risk_manager: RiskManager,
        sl_tp_manager: StopLossTakeProfitManager,
        symbol: str,
        max_leverage: int
    ):
        """
        Initialize Trading Strategy
        
        Args:
            api_client: Kraken Futures API client for order execution
            risk_manager: Risk manager for position sizing and validation
            sl_tp_manager: Stop-loss/take-profit manager
            symbol: Trading symbol (e.g., 'PI_XBTUSD')
            max_leverage: Maximum leverage to use for positions
        """
        self.api_client = api_client
        self.risk_manager = risk_manager
        self.sl_tp_manager = sl_tp_manager
        self.symbol = symbol
        self.max_leverage = max_leverage
        
        # Market data storage
        self.latest_market_data: Optional['MarketData'] = None
        self.price_history = []
        self.max_history_length = 100
        
        # Strategy state
        self.last_signal: Optional[Signal] = None
        self.signal_cooldown_seconds = 60  # Minimum time between signals
        
        logger.info(
            f"Initialized TradingStrategy for {symbol} with {max_leverage}x leverage"
        )
    
    def on_market_data(self, market_data: 'MarketData') -> None:
        """
        Process incoming market data updates
        
        This callback is invoked when new market data is received.
        It updates internal state and can trigger signal generation.
        
        Requirements: 5.1, 5.2
        
        Args:
            market_data: Latest market data snapshot
        """
        self.latest_market_data = market_data
        
        # Store price in history for technical analysis
        if market_data.last_price is not None:
            self.price_history.append({
                'price': market_data.last_price,
                'timestamp': market_data.timestamp
            })
            
            # Limit history size
            if len(self.price_history) > self.max_history_length:
                self.price_history.pop(0)
        
        logger.debug(
            f"Market data update: {market_data.symbol} - "
            f"bid={market_data.bid}, ask={market_data.ask}, "
            f"last={market_data.last_price}, mark={market_data.mark_price}"
        )
    
    def generate_signal(self) -> Optional[Signal]:
        """
        Generate trading signal based on current market conditions
        
        This is a placeholder implementation with simple momentum logic.
        In production, this should be replaced with a proper trading strategy
        (e.g., technical indicators, machine learning models, etc.)
        
        Simple momentum strategy:
        - If price increased significantly over recent history: LONG signal
        - If price decreased significantly over recent history: SHORT signal
        - Otherwise: HOLD
        
        Requirements: 5.1, 5.2, 5.3
        
        Returns:
            Signal object if a trading opportunity is detected, None otherwise
        """
        # Check if we have enough data
        if not self.latest_market_data or not self.latest_market_data.last_price:
            logger.debug("Insufficient market data for signal generation")
            return None
        
        if len(self.price_history) < 10:
            logger.debug("Insufficient price history for signal generation")
            return None
        
        # Check signal cooldown
        if self.last_signal is not None:
            time_since_last_signal = (
                datetime.now() - self.last_signal.timestamp
            ).total_seconds()
            
            if time_since_last_signal < self.signal_cooldown_seconds:
                logger.debug(
                    f"Signal cooldown active: {time_since_last_signal:.0f}s / "
                    f"{self.signal_cooldown_seconds}s"
                )
                return None
        
        # Simple momentum calculation
        current_price = self.latest_market_data.last_price
        
        # Calculate price change over last N periods
        lookback_period = min(20, len(self.price_history))
        historical_prices = [p['price'] for p in self.price_history[-lookback_period:]]
        
        if not historical_prices:
            return None
        
        avg_historical_price = sum(historical_prices) / len(historical_prices)
        price_change_pct = (current_price - avg_historical_price) / avg_historical_price
        
        # Generate signal based on momentum
        signal_threshold = 0.005  # 0.5% price change threshold
        
        signal = None
        
        if price_change_pct > signal_threshold:
            # Upward momentum - LONG signal
            confidence = min(abs(price_change_pct) / 0.02, 1.0)  # Scale to 0-1
            signal = Signal(
                direction=SignalDirection.LONG,
                symbol=self.symbol,
                confidence=confidence,
                timestamp=datetime.now(),
                reason=f"Upward momentum: {price_change_pct*100:.2f}% price increase"
            )
            logger.info(
                f"Generated LONG signal: confidence={confidence:.2f}, "
                f"reason={signal.reason}"
            )
            
        elif price_change_pct < -signal_threshold:
            # Downward momentum - SHORT signal
            confidence = min(abs(price_change_pct) / 0.02, 1.0)
            signal = Signal(
                direction=SignalDirection.SHORT,
                symbol=self.symbol,
                confidence=confidence,
                timestamp=datetime.now(),
                reason=f"Downward momentum: {price_change_pct*100:.2f}% price decrease"
            )
            logger.info(
                f"Generated SHORT signal: confidence={confidence:.2f}, "
                f"reason={signal.reason}"
            )
        else:
            # No clear trend - HOLD
            logger.debug(
                f"No signal: price change {price_change_pct*100:.2f}% "
                f"below threshold {signal_threshold*100:.2f}%"
            )
        
        if signal:
            self.last_signal = signal
        
        return signal
    
    def execute_signal(
        self,
        signal: Signal,
        account_state: AccountState,
        existing_positions: list[Position]
    ) -> Optional[Order]:
        """
        Execute a trading signal by placing an order
        
        This method:
        1. Validates the signal
        2. Calculates position size using RiskManager
        3. Creates an order with appropriate parameters
        4. Adds stop-loss and take-profit using StopLossTakeProfitManager
        5. Validates the order
        6. Places the order via API client
        
        Requirements: 5.1, 5.2, 5.4
        
        Args:
            signal: Trading signal to execute
            account_state: Current account state
            existing_positions: List of existing open positions
            
        Returns:
            Order object if order was placed successfully, None otherwise
        """
        logger.info(f"Executing signal: {signal.direction.value} {signal.symbol}")
        
        # Validate signal
        if signal.direction == SignalDirection.HOLD:
            logger.debug("HOLD signal - no action taken")
            return None
        
        if signal.direction == SignalDirection.CLOSE:
            logger.info("CLOSE signal - handled separately by position management")
            return None
        
        # Get current price for order
        if not self.latest_market_data or not self.latest_market_data.last_price:
            logger.error("Cannot execute signal: no current price available")
            return None
        
        current_price = self.latest_market_data.last_price
        
        # Determine order side
        if signal.direction == SignalDirection.LONG:
            order_side = OrderSide.BUY
        elif signal.direction == SignalDirection.SHORT:
            order_side = OrderSide.SELL
        else:
            logger.error(f"Unknown signal direction: {signal.direction}")
            return None
        
        # Calculate position size using RiskManager
        position_size = self.risk_manager.calculate_position_size(
            account_balance=account_state.balance,
            available_margin=account_state.available_margin,
            leverage=self.max_leverage,
            entry_price=current_price,
            side=order_side.value
        )
        
        if position_size <= 0:
            logger.warning("Position size is zero or negative - cannot place order")
            return None
        
        # Scale position size by signal confidence
        position_size = position_size * signal.confidence
        
        # Round to reasonable precision (Kraken Futures uses integer contract sizes)
        position_size = max(1, int(position_size))
        
        logger.info(
            f"Calculated position size: {position_size} contracts "
            f"(confidence-adjusted from signal confidence {signal.confidence:.2f})"
        )
        
        # Create order
        order = Order(
            symbol=signal.symbol,
            side=order_side,
            order_type=OrderType.MARKET,  # Use market orders for immediate execution
            size=position_size,
            leverage=self.max_leverage,
            client_order_id=f"signal-{signal.direction.value}-{int(datetime.now().timestamp())}"
        )
        
        # Add stop-loss and take-profit
        order = self.sl_tp_manager.add_sl_tp_to_order(order, entry_price=current_price)
        
        logger.info(
            f"Created order: {order.side.value} {order.size} {order.symbol} @ market "
            f"with {order.leverage}x leverage, SL={order.stop_loss}, TP={order.take_profit}"
        )
        
        # Validate order with RiskManager
        is_valid, error_msg = self.risk_manager.validate_order(
            order,
            account_state,
            existing_positions
        )
        
        if not is_valid:
            logger.error(f"Order validation failed: {error_msg}")
            return None
        
        # Place order via API client
        try:
            result = self.api_client.place_order(order)
            
            if result.success:
                logger.info(
                    f"✓ Order placed successfully: order_id={result.order_id}, "
                    f"status={result.status.value}"
                )
                return order
            else:
                logger.error(
                    f"✗ Order placement failed: {result.error_message}"
                )
                return None
                
        except Exception as e:
            logger.error(f"Error placing order: {str(e)}")
            return None
    
    def should_close_position(
        self,
        position: Position,
        current_price: float
    ) -> tuple[bool, Optional[str]]:
        """
        Determine if a position should be closed based on strategy logic
        
        This method implements exit conditions beyond stop-loss and take-profit.
        Examples of additional exit conditions:
        - Trend reversal detected
        - Time-based exits
        - Volatility-based exits
        - Signal confidence drops
        
        Requirements: 5.3
        
        Args:
            position: Position to evaluate
            current_price: Current market price
            
        Returns:
            Tuple of (should_close, reason)
        """
        # Check if position has been open too long (time-based exit)
        max_position_duration_hours = 24
        position_age_hours = (
            datetime.now() - position.timestamp
        ).total_seconds() / 3600
        
        if position_age_hours > max_position_duration_hours:
            return True, f"Position held for {position_age_hours:.1f} hours (max: {max_position_duration_hours})"
        
        # Check for trend reversal using recent price action
        if len(self.price_history) >= 10:
            recent_prices = [p['price'] for p in self.price_history[-10:]]
            avg_recent_price = sum(recent_prices) / len(recent_prices)
            price_change_pct = (current_price - avg_recent_price) / avg_recent_price
            
            # For long positions: close if strong downward momentum
            if position.side == PositionSide.LONG and price_change_pct < -0.01:
                return True, f"Trend reversal detected: {price_change_pct*100:.2f}% downward momentum"
            
            # For short positions: close if strong upward momentum
            if position.side == PositionSide.SHORT and price_change_pct > 0.01:
                return True, f"Trend reversal detected: {price_change_pct*100:.2f}% upward momentum"
        
        # Check if unrealized PnL is significantly negative (beyond stop-loss)
        # This is a safety check in case stop-loss hasn't triggered
        pnl_pct = position.calculate_pnl_percentage()
        if pnl_pct < -10:  # -10% loss
            return True, f"Excessive loss: {pnl_pct:.1f}% (safety exit)"
        
        # No exit condition met
        return False, None
    
    def reset_state(self) -> None:
        """
        Reset strategy state
        
        This can be useful when restarting the strategy or after
        significant market events.
        """
        self.price_history.clear()
        self.last_signal = None
        logger.info("Strategy state reset")
    
    def get_strategy_info(self) -> dict:
        """
        Get current strategy information and state
        
        Returns:
            Dictionary with strategy information
        """
        return {
            'symbol': self.symbol,
            'max_leverage': self.max_leverage,
            'price_history_length': len(self.price_history),
            'last_signal': {
                'direction': self.last_signal.direction.value,
                'confidence': self.last_signal.confidence,
                'timestamp': self.last_signal.timestamp.isoformat(),
                'reason': self.last_signal.reason
            } if self.last_signal else None,
            'latest_price': self.latest_market_data.last_price if self.latest_market_data else None,
            'signal_cooldown_seconds': self.signal_cooldown_seconds
        }
