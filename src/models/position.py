"""Position data models for tracking open positions"""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime
from enum import Enum


class PositionSide(Enum):
    """Position side enumeration"""
    LONG = "long"
    SHORT = "short"


@dataclass
class Position:
    """
    Position data model for tracking open positions
    
    Attributes:
        id: Unique position identifier
        symbol: Contract symbol (e.g., 'PI_XBTUSD')
        side: Position side ('long' or 'short')
        size: Position size in contracts
        entry_price: Average entry price
        current_price: Current mark price
        leverage: Leverage multiplier used for this position
        margin_used: Margin allocated to this position
        unrealized_pnl: Current unrealized profit/loss
        liquidation_price: Estimated liquidation price
        stop_loss: Stop-loss price (optional)
        take_profit: Take-profit price (optional)
        timestamp: Position open timestamp
    """
    id: str
    symbol: str
    side: PositionSide
    size: float
    entry_price: float
    current_price: float
    leverage: int
    margin_used: float
    unrealized_pnl: float = 0.0
    liquidation_price: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        """Initialize computed fields after creation"""
        if self.timestamp is None:
            self.timestamp = datetime.now()
        
        # Convert side to enum if string was passed
        if isinstance(self.side, str):
            self.side = PositionSide(self.side.lower())
    
    def update_current_price(self, mark_price: float) -> None:
        """
        Update current price and recalculate unrealized PnL
        
        Args:
            mark_price: Current mark price from exchange
        """
        self.current_price = mark_price
        self.unrealized_pnl = self.calculate_pnl(mark_price)
    
    def calculate_pnl(self, mark_price: float) -> float:
        """
        Calculate unrealized PnL based on mark price
        
        For long positions: PnL = (mark_price - entry_price) * size
        For short positions: PnL = (entry_price - mark_price) * size
        
        Args:
            mark_price: Current mark price
            
        Returns:
            Unrealized PnL in USD
        """
        if self.side == PositionSide.LONG:
            # Long: profit when price goes up
            pnl = (mark_price - self.entry_price) * self.size
        else:
            # Short: profit when price goes down
            pnl = (self.entry_price - mark_price) * self.size
        
        return pnl
    
    def calculate_pnl_percentage(self) -> float:
        """
        Calculate unrealized PnL as percentage of margin used
        
        Returns:
            PnL percentage (e.g., 0.15 for 15% profit)
        """
        if self.margin_used == 0:
            return 0.0
        
        return (self.unrealized_pnl / self.margin_used) * 100
    
    def calculate_roe(self) -> float:
        """
        Calculate Return on Equity (ROE) percentage
        
        ROE = (unrealized_pnl / margin_used) * 100
        
        Returns:
            ROE percentage
        """
        return self.calculate_pnl_percentage()
    
    def get_notional_value(self) -> float:
        """
        Calculate notional value of the position
        
        Returns:
            Notional value in USD
        """
        return self.size * self.current_price
    
    def to_dict(self) -> dict:
        """
        Convert position to dictionary for logging/serialization
        
        Returns:
            Dictionary representation of position
        """
        return {
            'id': self.id,
            'symbol': self.symbol,
            'side': self.side.value,
            'size': self.size,
            'entry_price': self.entry_price,
            'current_price': self.current_price,
            'leverage': self.leverage,
            'margin_used': self.margin_used,
            'unrealized_pnl': self.unrealized_pnl,
            'pnl_percentage': self.calculate_pnl_percentage(),
            'liquidation_price': self.liquidation_price,
            'stop_loss': self.stop_loss,
            'take_profit': self.take_profit,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'notional_value': self.get_notional_value()
        }
