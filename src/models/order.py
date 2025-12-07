"""Order data models for trading operations"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum


class OrderSide(Enum):
    """Order side enumeration"""
    BUY = "buy"
    SELL = "sell"


class OrderType(Enum):
    """Order type enumeration"""
    MARKET = "mkt"  # Kraken Futures uses 'mkt' for market orders
    LIMIT = "lmt"   # Kraken Futures uses 'lmt' for limit orders
    STOP = "stp"    # Stop order
    TAKE_PROFIT = "take_profit"


class OrderStatus(Enum):
    """Order status enumeration"""
    PENDING = "pending"
    PLACED = "placed"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    FAILED = "failed"


@dataclass
class Order:
    """
    Order data model for placing trades
    
    Attributes:
        symbol: Contract symbol (e.g., 'PI_XBTUSD')
        side: Order side ('buy' or 'sell')
        order_type: Order type ('market' or 'limit')
        size: Order size in contracts
        leverage: Leverage multiplier (e.g., 50 for 50x)
        price: Limit price (required for limit orders, None for market orders)
        stop_loss: Stop-loss price (optional)
        take_profit: Take-profit price (optional)
        reduce_only: If True, order can only reduce position (not increase)
        client_order_id: Client-specified order ID for tracking
        post_only: If True, order will only be placed as maker (limit orders only)
        time_in_force: Time in force ('gtc', 'ioc', 'fok')
    """
    symbol: str
    side: OrderSide
    order_type: OrderType
    size: float
    leverage: int
    price: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    reduce_only: bool = False
    client_order_id: Optional[str] = None
    post_only: bool = False
    time_in_force: str = "gtc"  # Good-til-cancelled by default
    
    def __post_init__(self):
        """Validate order parameters after initialization"""
        # Convert enums to their values if strings were passed
        if isinstance(self.side, str):
            self.side = OrderSide(self.side.lower())
        if isinstance(self.order_type, str):
            # Handle common variations
            order_type_lower = self.order_type.lower()
            if order_type_lower in ['market', 'mkt']:
                self.order_type = OrderType.MARKET
            elif order_type_lower in ['limit', 'lmt']:
                self.order_type = OrderType.LIMIT
            elif order_type_lower in ['stop', 'stp']:
                self.order_type = OrderType.STOP
            else:
                self.order_type = OrderType(order_type_lower)
    
    def validate(self) -> tuple[bool, Optional[str]]:
        """
        Validate order parameters
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Validate size
        if self.size <= 0:
            return False, "Order size must be positive"
        
        # Validate leverage
        if self.leverage <= 0:
            return False, "Leverage must be positive"
        
        if self.leverage > 100:
            return False, "Leverage exceeds maximum allowed (100x)"
        
        # Validate price for limit orders
        if self.order_type == OrderType.LIMIT:
            if self.price is None or self.price <= 0:
                return False, "Limit orders require a positive price"
        
        # Validate stop-loss
        if self.stop_loss is not None:
            if self.stop_loss <= 0:
                return False, "Stop-loss price must be positive"
            
            # For buy orders, stop-loss should be below entry
            # For sell orders, stop-loss should be above entry
            if self.price is not None:
                if self.side == OrderSide.BUY and self.stop_loss >= self.price:
                    return False, "Stop-loss for buy order must be below entry price"
                elif self.side == OrderSide.SELL and self.stop_loss <= self.price:
                    return False, "Stop-loss for sell order must be above entry price"
        
        # Validate take-profit
        if self.take_profit is not None:
            if self.take_profit <= 0:
                return False, "Take-profit price must be positive"
            
            # For buy orders, take-profit should be above entry
            # For sell orders, take-profit should be below entry
            if self.price is not None:
                if self.side == OrderSide.BUY and self.take_profit <= self.price:
                    return False, "Take-profit for buy order must be above entry price"
                elif self.side == OrderSide.SELL and self.take_profit >= self.price:
                    return False, "Take-profit for sell order must be below entry price"
        
        # Validate time in force
        valid_tif = ['gtc', 'ioc', 'fok']
        if self.time_in_force.lower() not in valid_tif:
            return False, f"Invalid time_in_force. Must be one of: {valid_tif}"
        
        return True, None
    
    def to_api_params(self) -> Dict[str, Any]:
        """
        Convert order to Kraken Futures API parameters
        
        Returns:
            Dictionary of API parameters
        """
        params = {
            'symbol': self.symbol,
            'side': self.side.value,
            'orderType': self.order_type.value,
            'size': int(self.size),  # Kraken Futures expects integer contract size
        }
        
        # Add price for limit orders
        if self.order_type == OrderType.LIMIT and self.price is not None:
            params['limitPrice'] = self.price
        
        # Add leverage (Kraken Futures specific parameter)
        if self.leverage:
            params['leverage'] = self.leverage
        
        # Add optional parameters
        if self.reduce_only:
            params['reduceOnly'] = 'true'
        
        if self.client_order_id:
            params['cliOrdId'] = self.client_order_id
        
        if self.post_only and self.order_type == OrderType.LIMIT:
            params['postOnly'] = 'true'
        
        # Add time in force (not for market orders)
        if self.order_type != OrderType.MARKET:
            params['timeInForce'] = self.time_in_force.upper()
        
        return params


@dataclass
class OrderResult:
    """
    Result of an order placement or cancellation
    
    Attributes:
        success: Whether the operation was successful
        order_id: Exchange-assigned order ID
        client_order_id: Client-specified order ID
        status: Current order status
        filled_size: Amount filled (for partial fills)
        average_price: Average fill price
        timestamp: Order timestamp
        error_message: Error message if operation failed
        raw_response: Raw API response
    """
    success: bool
    order_id: Optional[str] = None
    client_order_id: Optional[str] = None
    status: OrderStatus = OrderStatus.PENDING
    filled_size: float = 0.0
    average_price: Optional[float] = None
    timestamp: Optional[datetime] = None
    error_message: Optional[str] = None
    raw_response: Optional[Dict] = None
    
    @classmethod
    def from_api_response(cls, response: Dict, success: bool = True) -> 'OrderResult':
        """
        Create OrderResult from Kraken Futures API response
        
        Args:
            response: API response dictionary
            success: Whether the operation was successful
            
        Returns:
            OrderResult instance
        """
        # Handle error responses
        if not success or response.get('result') == 'error':
            error_msg = response.get('error', 'Unknown error')
            return cls(
                success=False,
                error_message=error_msg,
                raw_response=response
            )
        
        # Parse successful response
        send_status = response.get('sendStatus', {})
        order_id = send_status.get('order_id')
        status_str = send_status.get('status', 'pending')
        
        # Map Kraken status to our OrderStatus
        status_mapping = {
            'placed': OrderStatus.PLACED,
            'filled': OrderStatus.FILLED,
            'partiallyFilled': OrderStatus.PARTIALLY_FILLED,
            'cancelled': OrderStatus.CANCELLED,
            'rejected': OrderStatus.REJECTED,
            'pending': OrderStatus.PENDING,
        }
        status = status_mapping.get(status_str, OrderStatus.PENDING)
        
        # Extract fill information if available
        filled_size = float(send_status.get('filledSize', 0))
        average_price = None
        if 'avgFillPrice' in send_status:
            average_price = float(send_status['avgFillPrice'])
        
        # Parse timestamp
        timestamp = None
        if 'receivedTime' in send_status:
            try:
                timestamp = datetime.fromisoformat(send_status['receivedTime'].replace('Z', '+00:00'))
            except:
                timestamp = datetime.now()
        
        return cls(
            success=True,
            order_id=order_id,
            client_order_id=send_status.get('cliOrdId'),
            status=status,
            filled_size=filled_size,
            average_price=average_price,
            timestamp=timestamp,
            raw_response=response
        )
