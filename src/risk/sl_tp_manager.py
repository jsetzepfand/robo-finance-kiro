"""Stop-Loss and Take-Profit Management"""

import logging
from typing import Optional, Tuple
from src.models.order import Order, OrderSide, OrderType
from src.models.position import Position, PositionSide
from src.config.config_manager import RiskConfig

logger = logging.getLogger(__name__)


class StopLossTakeProfitManager:
    """
    Manages stop-loss and take-profit calculations and order placement
    
    This class handles:
    - Calculating stop-loss prices based on configured percentage
    - Calculating take-profit prices based on configured percentage
    - Creating stop-loss and take-profit orders
    - Monitoring positions for stop-loss/take-profit triggers
    """
    
    def __init__(self, risk_config: RiskConfig):
        """
        Initialize StopLossTakeProfitManager
        
        Args:
            risk_config: Risk configuration with SL/TP percentages
        """
        self.risk_config = risk_config
        logger.info(f"Initialized SL/TP Manager: SL={risk_config.stop_loss_pct*100}%, TP={risk_config.take_profit_pct*100}%")
    
    def calculate_stop_loss_price(
        self,
        entry_price: float,
        side: PositionSide,
        stop_loss_pct: Optional[float] = None
    ) -> float:
        """
        Calculate stop-loss price based on entry price and position side
        
        For long positions: stop-loss is below entry price
        For short positions: stop-loss is above entry price
        
        Args:
            entry_price: Position entry price
            side: Position side (LONG or SHORT)
            stop_loss_pct: Stop-loss percentage (defaults to config value)
            
        Returns:
            Stop-loss price
        """
        if stop_loss_pct is None:
            stop_loss_pct = self.risk_config.stop_loss_pct
        
        if side == PositionSide.LONG:
            # Long: stop-loss below entry (price drops by stop_loss_pct)
            stop_loss = entry_price * (1 - stop_loss_pct)
        else:
            # Short: stop-loss above entry (price rises by stop_loss_pct)
            stop_loss = entry_price * (1 + stop_loss_pct)
        
        logger.debug(f"Calculated stop-loss for {side.value} position: "
                    f"entry={entry_price}, sl={stop_loss} ({stop_loss_pct*100}%)")
        
        return stop_loss
    
    def calculate_take_profit_price(
        self,
        entry_price: float,
        side: PositionSide,
        take_profit_pct: Optional[float] = None
    ) -> float:
        """
        Calculate take-profit price based on entry price and position side
        
        For long positions: take-profit is above entry price
        For short positions: take-profit is below entry price
        
        Args:
            entry_price: Position entry price
            side: Position side (LONG or SHORT)
            take_profit_pct: Take-profit percentage (defaults to config value)
            
        Returns:
            Take-profit price
        """
        if take_profit_pct is None:
            take_profit_pct = self.risk_config.take_profit_pct
        
        if side == PositionSide.LONG:
            # Long: take-profit above entry (price rises by take_profit_pct)
            take_profit = entry_price * (1 + take_profit_pct)
        else:
            # Short: take-profit below entry (price drops by take_profit_pct)
            take_profit = entry_price * (1 - take_profit_pct)
        
        logger.debug(f"Calculated take-profit for {side.value} position: "
                    f"entry={entry_price}, tp={take_profit} ({take_profit_pct*100}%)")
        
        return take_profit
    
    def add_sl_tp_to_order(
        self,
        order: Order,
        entry_price: Optional[float] = None
    ) -> Order:
        """
        Add stop-loss and take-profit prices to an order
        
        This method calculates and sets the stop_loss and take_profit fields
        on the order based on the configured percentages.
        
        Args:
            order: Order object to add SL/TP to
            entry_price: Expected entry price (uses order.price if not provided)
            
        Returns:
            Order with stop_loss and take_profit set
        """
        # Determine entry price
        if entry_price is None:
            entry_price = order.price if order.price else None
        
        if entry_price is None:
            logger.warning("Cannot calculate SL/TP without entry price (market order)")
            return order
        
        # Convert OrderSide to PositionSide
        position_side = PositionSide.LONG if order.side == OrderSide.BUY else PositionSide.SHORT
        
        # Calculate stop-loss
        order.stop_loss = self.calculate_stop_loss_price(entry_price, position_side)
        
        # Calculate take-profit
        order.take_profit = self.calculate_take_profit_price(entry_price, position_side)
        
        logger.info(f"Added SL/TP to order: entry={entry_price}, sl={order.stop_loss}, tp={order.take_profit}")
        
        return order
    
    def create_stop_loss_order(
        self,
        position: Position,
        stop_loss_price: Optional[float] = None
    ) -> Order:
        """
        Create a stop-loss order for an existing position
        
        The stop-loss order will close the position when triggered.
        
        Args:
            position: Position to create stop-loss for
            stop_loss_price: Stop-loss price (calculates if not provided)
            
        Returns:
            Stop-loss order
        """
        # Calculate stop-loss price if not provided
        if stop_loss_price is None:
            stop_loss_price = self.calculate_stop_loss_price(
                position.entry_price,
                position.side
            )
        
        # Create opposite side order to close position
        order_side = OrderSide.SELL if position.side == PositionSide.LONG else OrderSide.BUY
        
        # Create stop order
        order = Order(
            symbol=position.symbol,
            side=order_side,
            order_type=OrderType.STOP,
            size=position.size,
            leverage=position.leverage,
            price=stop_loss_price,
            reduce_only=True  # Only close existing position
        )
        
        logger.info(f"Created stop-loss order for position {position.id}: "
                   f"trigger={stop_loss_price}, size={position.size}")
        
        return order
    
    def create_take_profit_order(
        self,
        position: Position,
        take_profit_price: Optional[float] = None
    ) -> Order:
        """
        Create a take-profit order for an existing position
        
        The take-profit order will close the position when triggered.
        
        Args:
            position: Position to create take-profit for
            take_profit_price: Take-profit price (calculates if not provided)
            
        Returns:
            Take-profit order
        """
        # Calculate take-profit price if not provided
        if take_profit_price is None:
            take_profit_price = self.calculate_take_profit_price(
                position.entry_price,
                position.side
            )
        
        # Create opposite side order to close position
        order_side = OrderSide.SELL if position.side == PositionSide.LONG else OrderSide.BUY
        
        # Create limit order at take-profit price
        order = Order(
            symbol=position.symbol,
            side=order_side,
            order_type=OrderType.LIMIT,
            size=position.size,
            leverage=position.leverage,
            price=take_profit_price,
            reduce_only=True  # Only close existing position
        )
        
        logger.info(f"Created take-profit order for position {position.id}: "
                   f"price={take_profit_price}, size={position.size}")
        
        return order
    
    def should_trigger_stop_loss(
        self,
        position: Position,
        current_price: float
    ) -> bool:
        """
        Check if stop-loss should be triggered for a position
        
        Args:
            position: Position to check
            current_price: Current market price
            
        Returns:
            True if stop-loss should trigger, False otherwise
        """
        if position.stop_loss is None:
            return False
        
        # For long positions: trigger if price drops below stop-loss
        # For short positions: trigger if price rises above stop-loss
        if position.side == PositionSide.LONG:
            triggered = current_price <= position.stop_loss
        else:
            triggered = current_price >= position.stop_loss
        
        if triggered:
            logger.warning(f"Stop-loss triggered for position {position.id}: "
                         f"current={current_price}, sl={position.stop_loss}")
        
        return triggered
    
    def should_trigger_take_profit(
        self,
        position: Position,
        current_price: float
    ) -> bool:
        """
        Check if take-profit should be triggered for a position
        
        Args:
            position: Position to check
            current_price: Current market price
            
        Returns:
            True if take-profit should trigger, False otherwise
        """
        if position.take_profit is None:
            return False
        
        # For long positions: trigger if price rises above take-profit
        # For short positions: trigger if price drops below take-profit
        if position.side == PositionSide.LONG:
            triggered = current_price >= position.take_profit
        else:
            triggered = current_price <= position.take_profit
        
        if triggered:
            logger.info(f"Take-profit triggered for position {position.id}: "
                       f"current={current_price}, tp={position.take_profit}")
        
        return triggered
    
    def check_position_triggers(
        self,
        position: Position,
        current_price: float
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if position should be closed due to SL/TP trigger
        
        Args:
            position: Position to check
            current_price: Current market price
            
        Returns:
            Tuple of (should_close, reason)
            - should_close: True if position should be closed
            - reason: 'stop_loss', 'take_profit', or None
        """
        # Check stop-loss first (risk management priority)
        if self.should_trigger_stop_loss(position, current_price):
            return True, 'stop_loss'
        
        # Check take-profit
        if self.should_trigger_take_profit(position, current_price):
            return True, 'take_profit'
        
        return False, None
    
    def create_close_order(
        self,
        position: Position,
        reason: str = 'manual'
    ) -> Order:
        """
        Create an order to close a position
        
        Args:
            position: Position to close
            reason: Reason for closure ('stop_loss', 'take_profit', 'manual', etc.)
            
        Returns:
            Market order to close the position
        """
        # Create opposite side order to close position
        order_side = OrderSide.SELL if position.side == PositionSide.LONG else OrderSide.BUY
        
        # Create market order for immediate closure
        order = Order(
            symbol=position.symbol,
            side=order_side,
            order_type=OrderType.MARKET,
            size=position.size,
            leverage=position.leverage,
            reduce_only=True,
            client_order_id=f"close-{position.id}-{reason}"
        )
        
        logger.info(f"Created close order for position {position.id}: "
                   f"reason={reason}, size={position.size}")
        
        return order
    
    def monitor_and_close_positions(
        self,
        positions: list,
        current_prices: dict,
        api_client
    ) -> list:
        """
        Monitor positions for SL/TP triggers and close them automatically
        
        This method checks all positions for stop-loss and take-profit triggers,
        and automatically closes positions when triggers are hit.
        
        Args:
            positions: List of Position objects to monitor
            current_prices: Dictionary mapping symbol to current price
            api_client: API client instance for placing close orders
            
        Returns:
            List of closure results (dicts with position_id, reason, success)
        """
        closures = []
        
        for position in positions:
            # Get current price for this position's symbol
            current_price = current_prices.get(position.symbol)
            
            if current_price is None:
                logger.warning(f"No current price available for {position.symbol}, skipping trigger check")
                continue
            
            # Check for triggers
            should_close, reason = self.check_position_triggers(position, current_price)
            
            if should_close:
                logger.info(f"Trigger detected for position {position.id}: {reason}")
                
                # Create close order
                close_order = self.create_close_order(position, reason)
                
                # Place close order via API client
                try:
                    result = api_client.place_order(close_order)
                    
                    closures.append({
                        'position_id': position.id,
                        'symbol': position.symbol,
                        'reason': reason,
                        'success': result.success,
                        'order_id': result.order_id,
                        'error': result.error_message if not result.success else None
                    })
                    
                    if result.success:
                        logger.info(f"✓ Successfully closed position {position.id} due to {reason}")
                    else:
                        logger.error(f"✗ Failed to close position {position.id}: {result.error_message}")
                        
                except Exception as e:
                    logger.error(f"Error closing position {position.id}: {str(e)}")
                    closures.append({
                        'position_id': position.id,
                        'symbol': position.symbol,
                        'reason': reason,
                        'success': False,
                        'error': str(e)
                    })
        
        return closures
