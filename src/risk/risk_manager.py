"""Risk management for derivatives trading with leverage"""

import logging
from typing import List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from src.config.config_manager import RiskConfig
from src.models.position import Position, PositionSide
from src.models.order import Order, OrderSide

logger = logging.getLogger(__name__)


class MarginStatus(Enum):
    """Margin level status enumeration"""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    LIQUIDATION_RISK = "liquidation_risk"


@dataclass
class AccountState:
    """
    Account state for risk calculations
    
    Attributes:
        balance: Total account balance
        equity: Account equity (balance + unrealized PnL)
        available_margin: Margin available for new positions
        used_margin: Margin currently used by open positions
        unrealized_pnl: Total unrealized profit/loss
        margin_level: Equity / used_margin ratio
    """
    balance: float
    equity: float
    available_margin: float
    used_margin: float
    unrealized_pnl: float = 0.0
    margin_level: float = 0.0
    
    def __post_init__(self):
        """Calculate margin level after initialization"""
        if self.used_margin > 0:
            self.margin_level = self.equity / self.used_margin
        else:
            self.margin_level = float('inf')  # No positions, infinite margin level


class RiskManager:
    """
    Risk management system for leveraged derivatives trading
    
    Enforces position sizing limits, monitors margin levels, and validates orders
    to prevent over-leveraging and liquidation.
    """
    
    def __init__(self, config: RiskConfig):
        """
        Initialize RiskManager
        
        Args:
            config: Risk configuration parameters
        """
        self.config = config
        logger.info(f"RiskManager initialized with config: {config}")
    
    def calculate_position_size(
        self,
        account_balance: float,
        available_margin: float,
        leverage: int,
        entry_price: float,
        side: str
    ) -> float:
        """
        Calculate maximum safe position size based on available margin and leverage
        
        Requirements: 6.1, 6.2
        
        Position size calculation:
        - Maximum margin to use = available_margin * max_position_size_pct
        - Position size = (margin_to_use * leverage) / entry_price
        
        Args:
            account_balance: Total account balance
            available_margin: Available margin for new positions
            leverage: Leverage multiplier (e.g., 50 for 50x)
            entry_price: Expected entry price
            side: Position side ('long' or 'short')
            
        Returns:
            Maximum position size in contracts
        """
        if available_margin <= 0:
            logger.warning("No available margin for new positions")
            return 0.0
        
        if entry_price <= 0:
            logger.error(f"Invalid entry price: {entry_price}")
            return 0.0
        
        if leverage <= 0:
            logger.error(f"Invalid leverage: {leverage}")
            return 0.0
        
        # Calculate maximum margin to use for this position
        max_margin_to_use = available_margin * self.config.max_position_size_pct
        
        # Also limit to a percentage of total account balance for additional safety
        max_margin_from_balance = account_balance * self.config.max_position_size_pct
        margin_to_use = min(max_margin_to_use, max_margin_from_balance)
        
        # Calculate position size
        # Notional value = margin * leverage
        # Position size = notional value / entry_price
        notional_value = margin_to_use * leverage
        position_size = notional_value / entry_price
        
        logger.info(
            f"Calculated position size: {position_size:.4f} contracts "
            f"(margin: ${margin_to_use:.2f}, leverage: {leverage}x, "
            f"entry: ${entry_price:.2f})"
        )
        
        return position_size

    def check_margin_level(
        self,
        positions: List[Position],
        account_equity: float
    ) -> Tuple[MarginStatus, float]:
        """
        Monitor margin level and determine account health status
        
        Requirements: 9.1, 9.2
        
        Margin level = account_equity / total_used_margin
        - Above warning threshold: HEALTHY
        - Below warning threshold: WARNING
        - Below critical threshold: CRITICAL
        - Near liquidation: LIQUIDATION_RISK
        
        Args:
            positions: List of open positions
            account_equity: Current account equity (balance + unrealized PnL)
            
        Returns:
            Tuple of (MarginStatus, margin_level)
        """
        if not positions:
            logger.debug("No open positions, margin level is healthy")
            return MarginStatus.HEALTHY, float('inf')
        
        # Calculate total used margin
        total_used_margin = sum(pos.margin_used for pos in positions)
        
        if total_used_margin <= 0:
            logger.warning("Total used margin is zero or negative")
            return MarginStatus.HEALTHY, float('inf')
        
        # Calculate margin level (equity / used margin)
        margin_level = account_equity / total_used_margin
        
        # Determine status based on thresholds
        if margin_level <= 0.10:  # 10% or less - imminent liquidation
            status = MarginStatus.LIQUIDATION_RISK
            logger.critical(
                f"LIQUIDATION RISK: Margin level at {margin_level:.2%} "
                f"(equity: ${account_equity:.2f}, used: ${total_used_margin:.2f})"
            )
        elif margin_level <= self.config.margin_critical_level:
            status = MarginStatus.CRITICAL
            logger.error(
                f"CRITICAL: Margin level at {margin_level:.2%} "
                f"(equity: ${account_equity:.2f}, used: ${total_used_margin:.2f})"
            )
        elif margin_level <= self.config.margin_warning_level:
            status = MarginStatus.WARNING
            logger.warning(
                f"WARNING: Margin level at {margin_level:.2%} "
                f"(equity: ${account_equity:.2f}, used: ${total_used_margin:.2f})"
            )
        else:
            status = MarginStatus.HEALTHY
            logger.debug(
                f"Margin level healthy at {margin_level:.2%} "
                f"(equity: ${account_equity:.2f}, used: ${total_used_margin:.2f})"
            )
        
        return status, margin_level
    
    def calculate_liquidation_price(self, position: Position) -> float:
        """
        Calculate estimated liquidation price for a position
        
        Requirements: 9.4
        
        Liquidation occurs when position loss equals the margin used.
        
        For long positions:
            liquidation_price = entry_price - (margin_used / size)
        
        For short positions:
            liquidation_price = entry_price + (margin_used / size)
        
        This is a simplified calculation. Actual liquidation price may vary
        based on exchange fees, funding rates, and other factors.
        
        Args:
            position: Position to calculate liquidation price for
            
        Returns:
            Estimated liquidation price
        """
        if position.size <= 0:
            logger.error(f"Invalid position size: {position.size}")
            return 0.0
        
        if position.margin_used <= 0:
            logger.error(f"Invalid margin used: {position.margin_used}")
            return 0.0
        
        # Calculate price move that would wipe out the margin
        price_move_to_liquidation = position.margin_used / position.size
        
        if position.side == PositionSide.LONG:
            # Long position: liquidated when price drops
            liquidation_price = position.entry_price - price_move_to_liquidation
        else:
            # Short position: liquidated when price rises
            liquidation_price = position.entry_price + price_move_to_liquidation
        
        # Liquidation price should never be negative
        liquidation_price = max(0.0, liquidation_price)
        
        logger.debug(
            f"Liquidation price for {position.side.value} position: "
            f"${liquidation_price:.2f} (entry: ${position.entry_price:.2f}, "
            f"margin: ${position.margin_used:.2f}, size: {position.size})"
        )
        
        return liquidation_price
    
    def should_reduce_position(
        self,
        margin_status: MarginStatus,
        margin_level: float
    ) -> bool:
        """
        Determine if positions should be reduced based on margin level
        
        Requirements: 9.3
        
        Positions should be reduced when:
        - Margin level is CRITICAL or worse
        - Margin level is below the critical threshold
        
        Args:
            margin_status: Current margin status
            margin_level: Current margin level ratio
            
        Returns:
            True if positions should be reduced, False otherwise
        """
        should_reduce = (
            margin_status in [MarginStatus.CRITICAL, MarginStatus.LIQUIDATION_RISK]
            or margin_level <= self.config.margin_critical_level
        )
        
        if should_reduce:
            logger.warning(
                f"Position reduction recommended: status={margin_status.value}, "
                f"margin_level={margin_level:.2%}, "
                f"threshold={self.config.margin_critical_level:.2%}"
            )
        
        return should_reduce

    def validate_order(
        self,
        order: Order,
        account_state: AccountState,
        existing_positions: List[Position]
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate order against risk parameters and margin requirements
        
        Requirements: 6.3, 6.4, 6.5, 9.5
        
        Validation checks:
        1. Order parameters are valid
        2. Sufficient margin available
        3. Position size within limits
        4. Total exposure within risk threshold
        5. Margin level would remain healthy after order
        
        Args:
            order: Order to validate
            account_state: Current account state
            existing_positions: List of existing open positions
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # First validate order parameters
        is_valid, error_msg = order.validate()
        if not is_valid:
            logger.warning(f"Order validation failed: {error_msg}")
            return False, error_msg
        
        # Check if we're in a margin warning state
        margin_status, margin_level = self.check_margin_level(
            existing_positions,
            account_state.equity
        )
        
        # Prevent new positions if margin is below warning level
        if margin_status in [MarginStatus.WARNING, MarginStatus.CRITICAL, MarginStatus.LIQUIDATION_RISK]:
            if not order.reduce_only:
                error_msg = (
                    f"Cannot open new positions: margin level at {margin_level:.2%} "
                    f"(status: {margin_status.value})"
                )
                logger.warning(error_msg)
                return False, error_msg
        
        # For new positions (not reduce_only), check margin requirements
        if not order.reduce_only:
            # Calculate required margin for this order
            # Notional value = size * price (use current price if market order)
            if order.price:
                notional_value = order.size * order.price
            else:
                # For market orders, we need an estimate
                # Use the current price from the most recent position or a conservative estimate
                if existing_positions:
                    estimated_price = existing_positions[0].current_price
                else:
                    # If no positions, we can't validate without a price
                    logger.warning("Cannot validate market order without price estimate")
                    return True, None  # Allow it but log warning
                notional_value = order.size * estimated_price
            
            # Required margin = notional_value / leverage
            required_margin = notional_value / order.leverage
            
            # Check if sufficient margin available
            if required_margin > account_state.available_margin:
                error_msg = (
                    f"Insufficient margin: required ${required_margin:.2f}, "
                    f"available ${account_state.available_margin:.2f}"
                )
                logger.warning(error_msg)
                return False, error_msg
            
            # Check if order size exceeds maximum allowed
            max_allowed_size = self.calculate_position_size(
                account_state.balance,
                account_state.available_margin,
                order.leverage,
                order.price or estimated_price if existing_positions else 50000,  # fallback price
                order.side.value
            )
            
            if order.size > max_allowed_size * 1.01:  # Allow 1% tolerance
                error_msg = (
                    f"Order size {order.size} exceeds maximum allowed {max_allowed_size:.4f}"
                )
                logger.warning(error_msg)
                return False, error_msg
            
            # Calculate total exposure after this order
            current_exposure = sum(
                pos.size * pos.current_price for pos in existing_positions
            )
            new_exposure = current_exposure + notional_value
            
            # Check if total exposure would exceed account balance * leverage
            max_exposure = account_state.balance * order.leverage
            if new_exposure > max_exposure:
                error_msg = (
                    f"Total exposure ${new_exposure:.2f} would exceed maximum "
                    f"${max_exposure:.2f} (balance * leverage)"
                )
                logger.warning(error_msg)
                return False, error_msg
            
            # Simulate margin level after order
            simulated_used_margin = account_state.used_margin + required_margin
            simulated_margin_level = account_state.equity / simulated_used_margin
            
            # Ensure margin level would remain above critical threshold
            if simulated_margin_level < self.config.margin_critical_level:
                error_msg = (
                    f"Order would reduce margin level to {simulated_margin_level:.2%}, "
                    f"below critical threshold {self.config.margin_critical_level:.2%}"
                )
                logger.warning(error_msg)
                return False, error_msg
        
        logger.info(f"Order validation passed for {order.side.value} {order.size} {order.symbol}")
        return True, None
    
    def calculate_total_exposure(self, positions: List[Position]) -> float:
        """
        Calculate total notional exposure across all positions
        
        Args:
            positions: List of open positions
            
        Returns:
            Total exposure in USD
        """
        total_exposure = sum(
            pos.size * pos.current_price for pos in positions
        )
        
        logger.debug(f"Total exposure: ${total_exposure:.2f} across {len(positions)} positions")
        
        return total_exposure
    
    def calculate_stop_loss_price(
        self,
        entry_price: float,
        side: PositionSide,
        stop_loss_pct: Optional[float] = None
    ) -> float:
        """
        Calculate stop-loss price based on entry price and configured percentage
        
        Args:
            entry_price: Position entry price
            side: Position side (long or short)
            stop_loss_pct: Stop-loss percentage (uses config default if None)
            
        Returns:
            Stop-loss price
        """
        if stop_loss_pct is None:
            stop_loss_pct = self.config.stop_loss_pct
        
        if side == PositionSide.LONG:
            # Long: stop-loss below entry
            stop_loss = entry_price * (1 - stop_loss_pct)
        else:
            # Short: stop-loss above entry
            stop_loss = entry_price * (1 + stop_loss_pct)
        
        logger.debug(
            f"Stop-loss for {side.value} at ${entry_price:.2f}: "
            f"${stop_loss:.2f} ({stop_loss_pct:.1%})"
        )
        
        return stop_loss
    
    def calculate_take_profit_price(
        self,
        entry_price: float,
        side: PositionSide,
        take_profit_pct: Optional[float] = None
    ) -> float:
        """
        Calculate take-profit price based on entry price and configured percentage
        
        Args:
            entry_price: Position entry price
            side: Position side (long or short)
            take_profit_pct: Take-profit percentage (uses config default if None)
            
        Returns:
            Take-profit price
        """
        if take_profit_pct is None:
            take_profit_pct = self.config.take_profit_pct
        
        if side == PositionSide.LONG:
            # Long: take-profit above entry
            take_profit = entry_price * (1 + take_profit_pct)
        else:
            # Short: take-profit below entry
            take_profit = entry_price * (1 - take_profit_pct)
        
        logger.debug(
            f"Take-profit for {side.value} at ${entry_price:.2f}: "
            f"${take_profit:.2f} ({take_profit_pct:.1%})"
        )
        
        return take_profit
    
    def calculate_position_reduction_size(
        self,
        position: Position,
        target_margin_level: float,
        current_equity: float,
        total_used_margin: float
    ) -> float:
        """
        Calculate how much of a position should be reduced to reach target margin level
        
        Requirements: 9.3
        
        This method calculates the reduction size needed to bring the margin level
        back to a safe threshold when margin is critical.
        
        Args:
            position: Position to potentially reduce
            target_margin_level: Target margin level to achieve (e.g., 0.30 for 30%)
            current_equity: Current account equity
            total_used_margin: Total margin currently used
            
        Returns:
            Size to reduce (in contracts), or 0 if no reduction needed
        """
        if total_used_margin <= 0:
            logger.debug("No margin used, no reduction needed")
            return 0.0
        
        # Calculate current margin level
        current_margin_level = current_equity / total_used_margin
        
        if current_margin_level >= target_margin_level:
            logger.debug(f"Margin level {current_margin_level:.2%} already above target {target_margin_level:.2%}")
            return 0.0
        
        # Calculate target used margin to achieve target margin level
        # target_margin_level = equity / target_used_margin
        # target_used_margin = equity / target_margin_level
        target_used_margin = current_equity / target_margin_level
        
        # Calculate margin to release
        margin_to_release = total_used_margin - target_used_margin
        
        if margin_to_release <= 0:
            logger.debug("No margin needs to be released")
            return 0.0
        
        # Calculate what portion of this position should be reduced
        # Assume we reduce positions proportionally
        position_margin_pct = position.margin_used / total_used_margin
        position_margin_to_release = margin_to_release * position_margin_pct
        
        # Calculate size reduction
        # margin_per_contract = position.margin_used / position.size
        # reduction_size = position_margin_to_release / margin_per_contract
        if position.size > 0:
            margin_per_contract = position.margin_used / position.size
            reduction_size = position_margin_to_release / margin_per_contract
            
            # Don't reduce more than the position size
            reduction_size = min(reduction_size, position.size)
            
            # Round to reasonable precision
            reduction_size = round(reduction_size, 4)
            
            logger.info(
                f"Calculated reduction for position {position.id}: "
                f"{reduction_size:.4f} contracts "
                f"(releasing ${position_margin_to_release:.2f} margin)"
            )
            
            return reduction_size
        
        return 0.0
    
    def get_positions_to_reduce(
        self,
        positions: List[Position],
        account_equity: float,
        target_margin_level: Optional[float] = None
    ) -> List[Tuple[Position, float]]:
        """
        Determine which positions should be reduced and by how much
        
        Requirements: 9.3
        
        When margin is critical, this method identifies positions to reduce
        and calculates the reduction size for each.
        
        Strategy:
        - Prioritize reducing positions with the worst unrealized PnL
        - Reduce positions proportionally to bring margin level to target
        
        Args:
            positions: List of open positions
            account_equity: Current account equity
            target_margin_level: Target margin level (defaults to warning threshold)
            
        Returns:
            List of tuples (Position, reduction_size)
        """
        if not positions:
            logger.debug("No positions to reduce")
            return []
        
        if target_margin_level is None:
            target_margin_level = self.config.margin_warning_level
        
        # Calculate total used margin
        total_used_margin = sum(pos.margin_used for pos in positions)
        
        # Check if reduction is needed
        margin_status, margin_level = self.check_margin_level(positions, account_equity)
        
        if not self.should_reduce_position(margin_status, margin_level):
            logger.debug("No position reduction needed")
            return []
        
        # Sort positions by unrealized PnL (worst first)
        sorted_positions = sorted(positions, key=lambda p: p.unrealized_pnl)
        
        reductions = []
        
        # Calculate reduction for each position
        for position in sorted_positions:
            reduction_size = self.calculate_position_reduction_size(
                position,
                target_margin_level,
                account_equity,
                total_used_margin
            )
            
            if reduction_size > 0:
                reductions.append((position, reduction_size))
        
        if reductions:
            total_reduction = sum(r[1] for r in reductions)
            logger.warning(
                f"Identified {len(reductions)} positions for reduction "
                f"(total reduction: {total_reduction:.4f} contracts)"
            )
        
        return reductions
    
    def execute_position_reductions(
        self,
        positions: List[Position],
        account_equity: float,
        api_client,
        position_manager
    ) -> List[dict]:
        """
        Execute automatic position reductions when margin is critical
        
        Requirements: 9.3, 10.2
        
        This method:
        1. Identifies positions that need reduction
        2. Places orders to reduce those positions
        3. Updates position tracking
        4. Returns results
        
        Args:
            positions: List of open positions
            account_equity: Current account equity
            api_client: API client for placing orders
            position_manager: Position manager for tracking updates
            
        Returns:
            List of reduction results
        """
        # Get positions to reduce
        reductions = self.get_positions_to_reduce(positions, account_equity)
        
        if not reductions:
            return []
        
        logger.warning(f"Executing {len(reductions)} position reductions due to critical margin")
        
        results = []
        
        for position, reduction_size in reductions:
            try:
                # Close the position (or reduce it) via API
                result = api_client.close_position(
                    symbol=position.symbol,
                    size=reduction_size,
                    reason='margin_call'
                )
                
                if result.success:
                    # Get close price from result
                    close_price = result.average_price if result.average_price else position.current_price
                    
                    # Update position manager
                    reduction_summary = position_manager.reduce_position(
                        position.id,
                        reduction_size,
                        close_price,
                        reason='margin_call'
                    )
                    
                    results.append({
                        'position_id': position.id,
                        'symbol': position.symbol,
                        'reduction_size': reduction_size,
                        'success': True,
                        'summary': reduction_summary
                    })
                    
                    logger.info(f"✓ Successfully reduced position {position.id} by {reduction_size} contracts")
                else:
                    logger.error(f"✗ Failed to reduce position {position.id}: {result.error_message}")
                    results.append({
                        'position_id': position.id,
                        'symbol': position.symbol,
                        'reduction_size': reduction_size,
                        'success': False,
                        'error': result.error_message
                    })
                    
            except Exception as e:
                logger.error(f"Error reducing position {position.id}: {str(e)}")
                results.append({
                    'position_id': position.id,
                    'symbol': position.symbol,
                    'reduction_size': reduction_size,
                    'success': False,
                    'error': str(e)
                })
        
        return results
