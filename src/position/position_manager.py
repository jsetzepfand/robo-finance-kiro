"""Position Manager for tracking and managing open positions"""

from typing import Dict, List, Optional
from datetime import datetime
import logging

from src.models.position import Position, PositionSide


logger = logging.getLogger(__name__)


class PositionManager:
    """
    Manages position tracking, PnL calculations, and exposure monitoring
    
    This class maintains a registry of all open positions and provides
    methods to track position lifecycle, calculate unrealized PnL, and
    monitor total exposure for risk management.
    """
    
    def __init__(self):
        """Initialize the position manager with empty position registry"""
        self._positions: Dict[str, Position] = {}
        logger.info("PositionManager initialized")
    
    def add_position(
        self,
        position_id: str,
        symbol: str,
        side: str,
        size: float,
        entry_price: float,
        leverage: int,
        margin_used: float,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None
    ) -> Position:
        """
        Add a new position to tracking
        
        Args:
            position_id: Unique identifier for the position
            symbol: Contract symbol (e.g., 'PI_XBTUSD')
            side: Position side ('long' or 'short')
            size: Position size in contracts
            entry_price: Entry price for the position
            leverage: Leverage multiplier used
            margin_used: Margin allocated to this position
            stop_loss: Optional stop-loss price
            take_profit: Optional take-profit price
            
        Returns:
            The created Position object
            
        Raises:
            ValueError: If position_id already exists
        """
        if position_id in self._positions:
            raise ValueError(f"Position {position_id} already exists")
        
        # Create new position
        position = Position(
            id=position_id,
            symbol=symbol,
            side=PositionSide(side.lower()),
            size=size,
            entry_price=entry_price,
            current_price=entry_price,  # Initialize with entry price
            leverage=leverage,
            margin_used=margin_used,
            unrealized_pnl=0.0,  # No PnL at entry
            stop_loss=stop_loss,
            take_profit=take_profit,
            timestamp=datetime.now()
        )
        
        self._positions[position_id] = position
        
        logger.info(
            f"Added position {position_id}: {side.upper()} {size} {symbol} "
            f"@ {entry_price} with {leverage}x leverage"
        )
        
        return position
    
    def remove_position(self, position_id: str) -> Optional[Position]:
        """
        Remove a position from tracking (when closed)
        
        Args:
            position_id: ID of the position to remove
            
        Returns:
            The removed Position object, or None if not found
        """
        position = self._positions.pop(position_id, None)
        
        if position:
            logger.info(
                f"Removed position {position_id}: "
                f"Final PnL: {position.unrealized_pnl:.2f} USD "
                f"({position.calculate_pnl_percentage():.2f}%)"
            )
        else:
            logger.warning(f"Attempted to remove non-existent position {position_id}")
        
        return position
    
    def update_position(
        self,
        position_id: str,
        current_price: float
    ) -> Optional[Position]:
        """
        Update position with current mark price and recalculate PnL
        
        Args:
            position_id: ID of the position to update
            current_price: Current mark price from exchange
            
        Returns:
            The updated Position object, or None if not found
        """
        position = self._positions.get(position_id)
        
        if not position:
            logger.warning(f"Attempted to update non-existent position {position_id}")
            return None
        
        # Update price and PnL
        position.update_current_price(current_price)
        
        logger.debug(
            f"Updated position {position_id}: "
            f"Price: {current_price:.2f}, "
            f"PnL: {position.unrealized_pnl:.2f} USD "
            f"({position.calculate_pnl_percentage():.2f}%)"
        )
        
        return position
    
    def get_position(self, position_id: str) -> Optional[Position]:
        """
        Get a specific position by ID
        
        Args:
            position_id: ID of the position to retrieve
            
        Returns:
            Position object or None if not found
        """
        return self._positions.get(position_id)
    
    def get_all_positions(self) -> List[Position]:
        """
        Get all open positions
        
        Returns:
            List of all Position objects
        """
        return list(self._positions.values())
    
    def get_positions_by_symbol(self, symbol: str) -> List[Position]:
        """
        Get all positions for a specific symbol
        
        Args:
            symbol: Contract symbol to filter by
            
        Returns:
            List of Position objects for the symbol
        """
        return [p for p in self._positions.values() if p.symbol == symbol]
    
    def calculate_unrealized_pnl(
        self,
        position_id: str,
        mark_price: float
    ) -> Optional[float]:
        """
        Calculate unrealized PnL for a specific position
        
        Args:
            position_id: ID of the position
            mark_price: Current mark price
            
        Returns:
            Unrealized PnL in USD, or None if position not found
        """
        position = self._positions.get(position_id)
        
        if not position:
            logger.warning(
                f"Cannot calculate PnL for non-existent position {position_id}"
            )
            return None
        
        return position.calculate_pnl(mark_price)
    
    def calculate_total_unrealized_pnl(self) -> float:
        """
        Calculate total unrealized PnL across all positions
        
        Returns:
            Total unrealized PnL in USD
        """
        total_pnl = sum(p.unrealized_pnl for p in self._positions.values())
        return total_pnl
    
    def calculate_total_exposure(self) -> float:
        """
        Calculate total notional exposure across all positions
        
        This is the sum of (position_size * current_price) for all positions,
        which represents the total market exposure.
        
        Returns:
            Total exposure in USD
        """
        total_exposure = sum(
            p.get_notional_value() for p in self._positions.values()
        )
        return total_exposure
    
    def calculate_total_margin_used(self) -> float:
        """
        Calculate total margin used across all positions
        
        Returns:
            Total margin used in USD
        """
        total_margin = sum(p.margin_used for p in self._positions.values())
        return total_margin
    
    def get_position_count(self) -> int:
        """
        Get the number of open positions
        
        Returns:
            Number of open positions
        """
        return len(self._positions)
    
    def has_position(self, position_id: str) -> bool:
        """
        Check if a position exists
        
        Args:
            position_id: ID of the position to check
            
        Returns:
            True if position exists, False otherwise
        """
        return position_id in self._positions
    
    def update_all_positions(self, mark_prices: Dict[str, float]) -> None:
        """
        Update all positions with current mark prices
        
        Args:
            mark_prices: Dictionary mapping symbol to mark price
        """
        for position in self._positions.values():
            if position.symbol in mark_prices:
                position.update_current_price(mark_prices[position.symbol])
    
    def get_positions_summary(self) -> dict:
        """
        Get a summary of all positions
        
        Returns:
            Dictionary with position statistics
        """
        positions = self.get_all_positions()
        
        if not positions:
            return {
                'total_positions': 0,
                'total_exposure': 0.0,
                'total_margin_used': 0.0,
                'total_unrealized_pnl': 0.0,
                'positions': []
            }
        
        return {
            'total_positions': len(positions),
            'total_exposure': self.calculate_total_exposure(),
            'total_margin_used': self.calculate_total_margin_used(),
            'total_unrealized_pnl': self.calculate_total_unrealized_pnl(),
            'positions': [p.to_dict() for p in positions]
        }
    
    def clear_all_positions(self) -> int:
        """
        Clear all positions (for emergency shutdown or testing)
        
        Returns:
            Number of positions cleared
        """
        count = len(self._positions)
        self._positions.clear()
        logger.warning(f"Cleared all {count} positions from tracking")
        return count
    
    def close_position(
        self,
        position_id: str,
        close_price: float,
        reason: str = 'manual'
    ) -> Optional[Dict]:
        """
        Close a position and calculate realized PnL
        
        This method:
        1. Retrieves the position
        2. Calculates realized PnL based on close price
        3. Removes position from tracking
        4. Returns closure summary with PnL details
        
        Args:
            position_id: ID of the position to close
            close_price: Price at which position was closed
            reason: Reason for closure ('manual', 'stop_loss', 'take_profit', 'margin_call')
            
        Returns:
            Dictionary with closure details including realized PnL, or None if position not found
        """
        position = self._positions.get(position_id)
        
        if not position:
            logger.warning(f"Cannot close non-existent position {position_id}")
            return None
        
        # Calculate realized PnL
        realized_pnl = position.calculate_pnl(close_price)
        pnl_percentage = (realized_pnl / position.margin_used) * 100 if position.margin_used > 0 else 0.0
        
        # Calculate holding duration
        holding_duration = datetime.now() - position.timestamp
        
        # Create closure summary
        closure_summary = {
            'position_id': position_id,
            'symbol': position.symbol,
            'side': position.side.value,
            'size': position.size,
            'entry_price': position.entry_price,
            'close_price': close_price,
            'leverage': position.leverage,
            'margin_used': position.margin_used,
            'realized_pnl': realized_pnl,
            'pnl_percentage': pnl_percentage,
            'roe': pnl_percentage,  # Return on Equity
            'holding_duration': str(holding_duration),
            'reason': reason,
            'timestamp': datetime.now().isoformat()
        }
        
        # Log closure details
        logger.info(
            f"Closed position {position_id} ({reason}): "
            f"{position.side.value.upper()} {position.size} {position.symbol} "
            f"@ {close_price:.2f} (entry: {position.entry_price:.2f})"
        )
        logger.info(
            f"  Realized PnL: {realized_pnl:+.2f} USD ({pnl_percentage:+.2f}%) "
            f"| Leverage: {position.leverage}x | Duration: {holding_duration}"
        )
        
        # Remove position from tracking
        self.remove_position(position_id)
        
        return closure_summary
    
    def close_all_positions(
        self,
        mark_prices: Dict[str, float],
        reason: str = 'emergency'
    ) -> List[Dict]:
        """
        Close all open positions and calculate realized PnL for each
        
        Args:
            mark_prices: Dictionary mapping symbol to current mark price
            reason: Reason for closure (e.g., 'emergency', 'shutdown')
            
        Returns:
            List of closure summaries for all positions
        """
        logger.warning(f"Closing all positions (reason: {reason})")
        
        closures = []
        position_ids = list(self._positions.keys())
        
        for position_id in position_ids:
            position = self._positions.get(position_id)
            if position:
                # Get close price from mark prices or use current price
                close_price = mark_prices.get(position.symbol, position.current_price)
                
                # Close position
                closure = self.close_position(position_id, close_price, reason)
                if closure:
                    closures.append(closure)
        
        # Log summary
        total_pnl = sum(c['realized_pnl'] for c in closures)
        logger.info(
            f"Closed {len(closures)} positions: "
            f"Total realized PnL: {total_pnl:+.2f} USD"
        )
        
        return closures
    
    def reduce_position(
        self,
        position_id: str,
        reduction_size: float,
        close_price: float,
        reason: str = 'margin_call'
    ) -> Optional[Dict]:
        """
        Reduce a position size (partial closure) and calculate partial realized PnL
        
        Args:
            position_id: ID of the position to reduce
            reduction_size: Size to reduce (in contracts)
            close_price: Price at which reduction occurred
            reason: Reason for reduction (e.g., 'margin_call', 'risk_management')
            
        Returns:
            Dictionary with reduction details including partial realized PnL, or None if position not found
        """
        position = self._positions.get(position_id)
        
        if not position:
            logger.warning(f"Cannot reduce non-existent position {position_id}")
            return None
        
        if reduction_size >= position.size:
            # Full closure
            logger.info(f"Reduction size ({reduction_size}) >= position size ({position.size}), closing entire position")
            return self.close_position(position_id, close_price, reason)
        
        # Calculate partial PnL
        partial_pnl = position.calculate_pnl(close_price) * (reduction_size / position.size)
        
        # Calculate partial margin release
        partial_margin = position.margin_used * (reduction_size / position.size)
        
        # Update position
        old_size = position.size
        position.size -= reduction_size
        position.margin_used -= partial_margin
        
        # Recalculate unrealized PnL for remaining position
        position.update_current_price(close_price)
        
        # Create reduction summary
        reduction_summary = {
            'position_id': position_id,
            'symbol': position.symbol,
            'side': position.side.value,
            'reduced_size': reduction_size,
            'remaining_size': position.size,
            'original_size': old_size,
            'close_price': close_price,
            'entry_price': position.entry_price,
            'leverage': position.leverage,
            'margin_released': partial_margin,
            'remaining_margin': position.margin_used,
            'partial_realized_pnl': partial_pnl,
            'pnl_percentage': (partial_pnl / partial_margin) * 100 if partial_margin > 0 else 0.0,
            'reason': reason,
            'timestamp': datetime.now().isoformat()
        }
        
        logger.info(
            f"Reduced position {position_id} ({reason}): "
            f"closed {reduction_size}/{old_size} contracts @ {close_price:.2f}"
        )
        logger.info(
            f"  Partial realized PnL: {partial_pnl:+.2f} USD | "
            f"Margin released: {partial_margin:.2f} USD | "
            f"Remaining: {position.size} contracts"
        )
        
        return reduction_summary
