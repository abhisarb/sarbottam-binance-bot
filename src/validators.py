"""
Input validation utilities for trading parameters
Validates symbols, quantities, prices, and other trading inputs
"""

import re
from typing import Optional, Tuple
from decimal import Decimal, InvalidOperation


class ValidationError(Exception):
    """Custom exception for validation errors"""
    pass


def validate_symbol(symbol: str) -> str:
    """
    Validate trading symbol format
    
    Args:
        symbol: Trading pair symbol (e.g., BTCUSDT)
        
    Returns:
        Uppercase symbol
        
    Raises:
        ValidationError: If symbol format is invalid
    """
    if not symbol:
        raise ValidationError("Symbol cannot be empty")
    
    # Convert to uppercase
    symbol = symbol.upper()
    
    # Check format (alphanumeric, typically ends with USDT for futures)
    if not re.match(r'^[A-Z0-9]+$', symbol):
        raise ValidationError(f"Invalid symbol format: {symbol}. Use alphanumeric characters only.")
    
    # Most USDT-M futures symbols end with USDT
    if not symbol.endswith('USDT'):
        raise ValidationError(
            f"Invalid futures symbol: {symbol}. "
            f"USDT-M Futures symbols should end with 'USDT' (e.g., BTCUSDT, ETHUSDT)"
        )
    
    return symbol


def validate_side(side: str) -> str:
    """
    Validate order side (BUY/SELL)
    
    Args:
        side: Order side
        
    Returns:
        Uppercase side
        
    Raises:
        ValidationError: If side is invalid
    """
    if not side:
        raise ValidationError("Order side cannot be empty")
    
    side = side.upper()
    
    if side not in ['BUY', 'SELL']:
        raise ValidationError(f"Invalid order side: {side}. Must be 'BUY' or 'SELL'")
    
    return side


def validate_quantity(quantity: str | float, min_qty: float = 0.0) -> float:
    """
    Validate order quantity
    
    Args:
        quantity: Order quantity
        min_qty: Minimum allowed quantity
        
    Returns:
        Validated quantity as float
        
    Raises:
        ValidationError: If quantity is invalid
    """
    try:
        qty = float(quantity)
    except (ValueError, TypeError):
        raise ValidationError(f"Invalid quantity: {quantity}. Must be a number")
    
    if qty <= 0:
        raise ValidationError(f"Quantity must be positive. Got: {qty}")
    
    if min_qty > 0 and qty < min_qty:
        raise ValidationError(f"Quantity {qty} is below minimum: {min_qty}")
    
    return qty


def validate_price(price: str | float, allow_zero: bool = False) -> float:
    """
    Validate price
    
    Args:
        price: Price value
        allow_zero: Whether to allow zero price (for market orders)
        
    Returns:
        Validated price as float
        
    Raises:
        ValidationError: If price is invalid
    """
    try:
        price_val = float(price)
    except (ValueError, TypeError):
        raise ValidationError(f"Invalid price: {price}. Must be a number")
    
    if not allow_zero and price_val <= 0:
        raise ValidationError(f"Price must be positive. Got: {price_val}")
    
    if allow_zero and price_val < 0:
        raise ValidationError(f"Price cannot be negative. Got: {price_val}")
    
    return price_val


def validate_stop_limit_prices(stop_price: float, limit_price: float, side: str) -> Tuple[float, float]:
    """
    Validate stop and limit prices for stop-limit orders
    
    Args:
        stop_price: Stop trigger price
        limit_price: Limit order price
        side: Order side (BUY/SELL)
        
    Returns:
        Tuple of (stop_price, limit_price)
        
    Raises:
        ValidationError: If prices are invalid
    """
    if stop_price <= 0:
        raise ValidationError(f"Stop price must be positive. Got: {stop_price}")
    
    if limit_price <= 0:
        raise ValidationError(f"Limit price must be positive. Got: {limit_price}")
    
    # For SELL stop-limit: stop_price should be below limit_price (selling when price drops)
    # For BUY stop-limit: stop_price should be above limit_price (buying when price rises)
    if side == 'SELL' and stop_price > limit_price:
        raise ValidationError(
            f"For SELL stop-limit, stop price ({stop_price}) should be <= limit price ({limit_price})"
        )
    elif side == 'BUY' and stop_price < limit_price:
        raise ValidationError(
            f"For BUY stop-limit, stop price ({stop_price}) should be >= limit price ({limit_price})"
        )
    
    return stop_price, limit_price


def validate_oco_prices(
    side: str,
    take_profit_price: float,
    stop_price: float,
    stop_limit_price: float,
    current_price: Optional[float] = None
) -> Tuple[float, float, float]:
    """
    Validate OCO order prices
    
    Args:
        side: Order side (BUY/SELL)
        take_profit_price: Take profit limit price
        stop_price: Stop loss trigger price
        stop_limit_price: Stop loss limit price
        current_price: Current market price (optional, for additional validation)
        
    Returns:
        Tuple of (take_profit_price, stop_price, stop_limit_price)
        
    Raises:
        ValidationError: If prices are invalid
    """
    if take_profit_price <= 0:
        raise ValidationError(f"Take profit price must be positive. Got: {take_profit_price}")
    
    if stop_price <= 0:
        raise ValidationError(f"Stop price must be positive. Got: {stop_price}")
    
    if stop_limit_price <= 0:
        raise ValidationError(f"Stop limit price must be positive. Got: {stop_limit_price}")
    
    # For SELL OCO (closing long): take_profit > current > stop
    # For BUY OCO (closing short): take_profit < current < stop
    if side == 'SELL':
        if take_profit_price <= stop_price:
            raise ValidationError(
                f"For SELL OCO, take profit ({take_profit_price}) must be > stop price ({stop_price})"
            )
        if stop_limit_price > stop_price:
            raise ValidationError(
                f"For SELL OCO, stop limit ({stop_limit_price}) should be <= stop price ({stop_price})"
            )
    else:  # BUY
        if take_profit_price >= stop_price:
            raise ValidationError(
                f"For BUY OCO, take profit ({take_profit_price}) must be < stop price ({stop_price})"
            )
        if stop_limit_price < stop_price:
            raise ValidationError(
                f"For BUY OCO, stop limit ({stop_limit_price}) should be >= stop price ({stop_price})"
            )
    
    return take_profit_price, stop_price, stop_limit_price


def validate_grid_params(
    lower_price: float,
    upper_price: float,
    grid_levels: int,
    quantity_per_grid: float
) -> Tuple[float, float, int, float]:
    """
    Validate grid trading parameters
    
    Args:
        lower_price: Lower bound of grid
        upper_price: Upper bound of grid
        grid_levels: Number of grid levels
        quantity_per_grid: Quantity per grid level
        
    Returns:
        Tuple of validated parameters
        
    Raises:
        ValidationError: If parameters are invalid
    """
    if lower_price <= 0:
        raise ValidationError(f"Lower price must be positive. Got: {lower_price}")
    
    if upper_price <= 0:
        raise ValidationError(f"Upper price must be positive. Got: {upper_price}")
    
    if lower_price >= upper_price:
        raise ValidationError(
            f"Lower price ({lower_price}) must be < upper price ({upper_price})"
        )
    
    if grid_levels < 2:
        raise ValidationError(f"Grid levels must be >= 2. Got: {grid_levels}")
    
    if grid_levels > 100:
        raise ValidationError(f"Grid levels too high: {grid_levels}. Maximum is 100")
    
    if quantity_per_grid <= 0:
        raise ValidationError(f"Quantity per grid must be positive. Got: {quantity_per_grid}")
    
    return lower_price, upper_price, grid_levels, quantity_per_grid


def validate_twap_params(
    total_quantity: float,
    duration_minutes: int,
    num_orders: int
) -> Tuple[float, int, int]:
    """
    Validate TWAP parameters
    
    Args:
        total_quantity: Total quantity to trade
        duration_minutes: Duration in minutes
        num_orders: Number of orders to split into
        
    Returns:
        Tuple of validated parameters
        
    Raises:
        ValidationError: If parameters are invalid
    """
    if total_quantity <= 0:
        raise ValidationError(f"Total quantity must be positive. Got: {total_quantity}")
    
    if duration_minutes <= 0:
        raise ValidationError(f"Duration must be positive. Got: {duration_minutes}")
    
    if duration_minutes > 1440:  # 24 hours
        raise ValidationError(f"Duration too long: {duration_minutes} minutes. Maximum is 1440 (24 hours)")
    
    if num_orders < 2:
        raise ValidationError(f"Number of orders must be >= 2. Got: {num_orders}")
    
    if num_orders > 100:
        raise ValidationError(f"Too many orders: {num_orders}. Maximum is 100")
    
    # Check if duration allows for num_orders
    interval_seconds = (duration_minutes * 60) / num_orders
    if interval_seconds < 1:
        raise ValidationError(
            f"Interval too short ({interval_seconds:.2f}s). "
            f"Reduce num_orders or increase duration"
        )
    
    return total_quantity, duration_minutes, num_orders
