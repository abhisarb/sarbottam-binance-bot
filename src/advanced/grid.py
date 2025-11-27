"""
Grid Trading Strategy Module
Automated buy-low/sell-high within a price range
Places multiple limit orders at different price levels

Usage:
    python src/advanced/grid.py BTCUSDT 48000 52000 10 0.01
    python src/advanced/grid.py ETHUSDT 2800 3200 8 0.05
"""

import sys
import time
from pathlib import Path
from typing import List, Dict

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.binance_client import get_client
from src.validators import (
    validate_symbol, validate_grid_params, ValidationError
)
from src.logger import logger, log_error
from src.config import config


def calculate_grid_levels(
    lower_price: float,
    upper_price: float,
    num_levels: int
) -> List[float]:
    """
    Calculate grid price levels
    
    Args:
        lower_price: Lower bound
        upper_price: Upper bound
        num_levels: Number of grid levels
        
    Returns:
        List of price levels
    """
    price_range = upper_price - lower_price
    step = price_range / (num_levels - 1)
    
    levels = []
    for i in range(num_levels):
        price = lower_price + (i * step)
        levels.append(round(price, 2))
    
    return levels


def setup_grid_strategy(
    symbol: str,
    lower_price: float,
    upper_price: float,
    grid_levels: int,
    quantity_per_grid: float
) -> bool:
    """
    Set up grid trading strategy
    
    Places buy orders below current price and sell orders above current price
    
    Args:
        symbol: Trading pair (e.g., BTCUSDT)
        lower_price: Lower bound of grid
        upper_price: Upper bound of grid
        grid_levels: Number of grid levels
        quantity_per_grid: Quantity per grid level
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Validate inputs
        logger.info("Validating grid parameters...")
        symbol = validate_symbol(symbol)
        lower_price, upper_price, grid_levels, quantity_per_grid = validate_grid_params(
            lower_price, upper_price, grid_levels, quantity_per_grid
        )
        
        # Get client
        client = get_client()
        
        # Get current price
        current_price = client.get_current_price(symbol)
        if not current_price:
            logger.error("Failed to get current price")
            return False
        
        logger.info(f"Current price: {current_price} USDT")
        
        # Check if current price is within grid range
        if current_price < lower_price or current_price > upper_price:
            logger.warning(
                f"Current price ({current_price}) is outside grid range "
                f"({lower_price} - {upper_price})"
            )
            print(f"\n⚠️  Warning: Current price ({current_price}) is outside grid range!")
            print(f"   Grid range: {lower_price} - {upper_price}")
            print("   Consider adjusting grid bounds.\n")
        
        # Calculate grid levels
        price_levels = calculate_grid_levels(lower_price, upper_price, grid_levels)
        
        logger.info(f"Grid levels: {price_levels}")
        
        # Set leverage and margin type
        client.set_leverage(symbol, config.default_leverage)
        client.set_margin_type(symbol, config.margin_type)
        
        # Separate levels into buy and sell based on current price
        buy_levels = [p for p in price_levels if p < current_price]
        sell_levels = [p for p in price_levels if p > current_price]
        
        logger.info(f"Buy levels (below current): {len(buy_levels)}")
        logger.info(f"Sell levels (above current): {len(sell_levels)}")
        
        # Display grid setup
        print("\n" + "="*60)
        print("GRID TRADING STRATEGY SETUP")
        print("="*60)
        print(f"Symbol: {symbol}")
        print(f"Current Price: {current_price} USDT")
        print(f"Grid Range: {lower_price} - {upper_price} USDT")
        print(f"Grid Levels: {grid_levels}")
        print(f"Quantity per Level: {quantity_per_grid}")
        print(f"Buy Orders: {len(buy_levels)}")
        print(f"Sell Orders: {len(sell_levels)}")
        print("="*60 + "\n")
        
        # Track placed orders
        buy_orders = []
        sell_orders = []
        
        # Place buy orders (below current price)
        if buy_levels:
            print(f"Placing {len(buy_levels)} BUY orders...\n")
            for price in buy_levels:
                logger.info(f"Placing BUY order at {price}")
                response = client.place_limit_order(
                    symbol, 'BUY', quantity_per_grid, price, 'GTC'
                )
                
                if response:
                    order_id = response.get('orderId')
                    buy_orders.append({'order_id': order_id, 'price': price})
                    print(f"  ✓ BUY @ {price} USDT | Order ID: {order_id}")
                    logger.info(f"BUY order placed: ID {order_id} @ {price}")
                else:
                    print(f"  ❌ Failed to place BUY order @ {price}")
                    logger.error(f"Failed to place BUY order @ {price}")
                
                # Small delay to avoid rate limiting
                time.sleep(0.2)
        
        print()
        
        # Place sell orders (above current price)
        if sell_levels:
            print(f"Placing {len(sell_levels)} SELL orders...\n")
            for price in sell_levels:
                logger.info(f"Placing SELL order at {price}")
                response = client.place_limit_order(
                    symbol, 'SELL', quantity_per_grid, price, 'GTC'
                )
                
                if response:
                    order_id = response.get('orderId')
                    sell_orders.append({'order_id': order_id, 'price': price})
                    print(f"  ✓ SELL @ {price} USDT | Order ID: {order_id}")
                    logger.info(f"SELL order placed: ID {order_id} @ {price}")
                else:
                    print(f"  ❌ Failed to place SELL order @ {price}")
                    logger.error(f"Failed to place SELL order @ {price}")
                
                # Small delay to avoid rate limiting
                time.sleep(0.2)
        
        # Display summary
        total_orders = len(buy_orders) + len(sell_orders)
        
        print("\n" + "="*60)
        print("GRID SETUP COMPLETE")
        print("="*60)
        print(f"Total Orders Placed: {total_orders}/{grid_levels}")
        print(f"  BUY Orders: {len(buy_orders)}")
        print(f"  SELL Orders: {len(sell_orders)}")
        print()
        print("📌 Grid Strategy Behavior:")
        print("   • BUY orders execute when price drops to grid levels")
        print("   • SELL orders execute when price rises to grid levels")
        print("   • Profit from price oscillations within the range")
        print()
        print("⚠️  Manual Management Required:")
        print("   • Monitor filled orders")
        print("   • Replace filled orders to maintain grid")
        print("   • Adjust grid if price moves outside range")
        print()
        
        # Show order IDs for reference
        if buy_orders:
            print("BUY Order IDs:")
            for order in buy_orders:
                print(f"  {order['order_id']} @ {order['price']} USDT")
            print()
        
        if sell_orders:
            print("SELL Order IDs:")
            for order in sell_orders:
                print(f"  {order['order_id']} @ {order['price']} USDT")
            print()
        
        print("="*60 + "\n")
        
        logger.info(f"Grid setup completed: {total_orders} orders placed")
        
        return total_orders > 0
            
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        print(f"\n❌ Validation Error: {e}\n")
        return False
    except Exception as e:
        log_error(logger, e, "Grid strategy setup failed")
        print(f"\n❌ Error: {e}\n")
        return False


def main():
    """Main entry point for CLI"""
    print("\n" + "="*60)
    print("BINANCE FUTURES - GRID TRADING STRATEGY")
    print("="*60 + "\n")
    
    # Check arguments
    if len(sys.argv) != 6:
        print("Usage: python src/advanced/grid.py <SYMBOL> <LOWER_PRICE> <UPPER_PRICE> <GRID_LEVELS> <QTY_PER_GRID>")
        print("\nExamples:")
        print("  # BTC grid between 48000-52000 with 10 levels")
        print("  python src/advanced/grid.py BTCUSDT 48000 52000 10 0.01")
        print()
        print("  # ETH grid between 2800-3200 with 8 levels")
        print("  python src/advanced/grid.py ETHUSDT 2800 3200 8 0.05")
        print("\nArguments:")
        print("  SYMBOL        - Trading pair (e.g., BTCUSDT)")
        print("  LOWER_PRICE   - Lower bound of grid in USDT")
        print("  UPPER_PRICE   - Upper bound of grid in USDT")
        print("  GRID_LEVELS   - Number of grid levels (2-100)")
        print("  QTY_PER_GRID  - Quantity per grid level")
        print("\nHow Grid Trading Works:")
        print("  • Places BUY orders below current price")
        print("  • Places SELL orders above current price")
        print("  • Profits from price oscillations within range")
        print("  • Best for ranging/sideways markets")
        print()
        sys.exit(1)
    
    # Parse arguments
    symbol = sys.argv[1]
    lower_price = sys.argv[2]
    upper_price = sys.argv[3]
    grid_levels = sys.argv[4]
    qty_per_grid = sys.argv[5]
    
    # Display strategy details
    try:
        lower_float = float(lower_price)
        upper_float = float(upper_price)
        levels_int = int(grid_levels)
        qty_float = float(qty_per_grid)
        
        price_range = upper_float - lower_float
        step = price_range / (levels_int - 1)
        
        print(f"Symbol:           {symbol}")
        print(f"Lower Price:      {lower_price} USDT")
        print(f"Upper Price:      {upper_price} USDT")
        print(f"Grid Levels:      {grid_levels}")
        print(f"Qty per Level:    {qty_per_grid}")
        print(f"Price Step:       {step:.2f} USDT")
        print(f"Type:             GRID TRADING")
        print()
    except ValueError:
        print("❌ Invalid numeric arguments")
        sys.exit(1)
    
    # Confirm strategy
    if config.is_testnet():
        print("⚠️  TESTNET MODE - This is a test strategy")
    else:
        print("⚠️  PRODUCTION MODE - This will execute REAL trades!")
        confirm = input("\nType 'YES' to confirm: ")
        if confirm != 'YES':
            print("Strategy cancelled.")
            sys.exit(0)
    
    print()
    
    # Set up grid
    success = setup_grid_strategy(
        symbol, lower_float, upper_float, levels_int, qty_float
    )
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
