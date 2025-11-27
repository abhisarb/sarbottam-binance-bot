"""
TWAP (Time-Weighted Average Price) Strategy Module
Splits large orders into smaller chunks executed over time
Reduces market impact and achieves better average price

Usage:
    python src/advanced/twap.py BTCUSDT BUY 1.0 60 10
    python src/advanced/twap.py ETHUSDT SELL 5.0 30 6
"""

import sys
import time
from pathlib import Path
from datetime import datetime, timedelta

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.binance_client import get_client
from src.validators import (
    validate_symbol, validate_side, validate_twap_params, ValidationError
)
from src.logger import logger, log_error
from src.config import config


def execute_twap_strategy(
    symbol: str,
    side: str,
    total_quantity: float,
    duration_minutes: int,
    num_orders: int
) -> bool:
    """
    Execute TWAP (Time-Weighted Average Price) strategy
    
    Args:
        symbol: Trading pair (e.g., BTCUSDT)
        side: BUY or SELL
        total_quantity: Total amount to trade
        duration_minutes: Duration to spread orders over (in minutes)
        num_orders: Number of orders to split into
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Validate inputs
        logger.info("Validating TWAP parameters...")
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        total_quantity, duration_minutes, num_orders = validate_twap_params(
            total_quantity, duration_minutes, num_orders
        )
        
        # Calculate order parameters
        quantity_per_order = total_quantity / num_orders
        interval_seconds = (duration_minutes * 60) / num_orders
        
        logger.info(f"TWAP Strategy Configuration:")
        logger.info(f"  Total Quantity: {total_quantity}")
        logger.info(f"  Orders: {num_orders}")
        logger.info(f"  Quantity per order: {quantity_per_order:.8f}")
        logger.info(f"  Interval: {interval_seconds:.2f} seconds")
        logger.info(f"  Duration: {duration_minutes} minutes")
        
        # Get client
        client = get_client()
        
        # Get current price
        current_price = client.get_current_price(symbol)
        if current_price:
            estimated_cost = total_quantity * current_price
            logger.info(f"Current price: {current_price} USDT")
            logger.info(f"Estimated total value: {estimated_cost:.2f} USDT")
        
        # Set leverage and margin type
        client.set_leverage(symbol, config.default_leverage)
        client.set_margin_type(symbol, config.margin_type)
        
        # Track execution
        executed_orders = []
        total_executed_qty = 0
        total_cost = 0
        start_time = datetime.now()
        
        print("\n" + "="*60)
        print("TWAP STRATEGY EXECUTION")
        print("="*60)
        print(f"Symbol: {symbol}")
        print(f"Side: {side}")
        print(f"Total Quantity: {total_quantity}")
        print(f"Orders: {num_orders}")
        print(f"Interval: {interval_seconds:.2f}s")
        print(f"Start Time: {start_time.strftime('%H:%M:%S')}")
        print("="*60 + "\n")
        
        # Execute orders
        for i in range(num_orders):
            order_num = i + 1
            
            # Calculate expected time
            expected_time = start_time + timedelta(seconds=i * interval_seconds)
            
            logger.info(f"Executing order {order_num}/{num_orders}...")
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Order {order_num}/{num_orders}")
            
            # Place market order
            response = client.place_market_order(symbol, side, quantity_per_order)
            
            if response:
                order_id = response.get('orderId')
                executed_qty = float(response.get('executedQty', quantity_per_order))
                avg_price = float(response.get('avgPrice', 0))
                
                total_executed_qty += executed_qty
                if avg_price > 0:
                    total_cost += executed_qty * avg_price
                
                executed_orders.append({
                    'order_id': order_id,
                    'quantity': executed_qty,
                    'price': avg_price,
                    'time': datetime.now()
                })
                
                print(f"  ✓ Order ID: {order_id}")
                print(f"  ✓ Quantity: {executed_qty}")
                print(f"  ✓ Price: {avg_price} USDT")
                print(f"  ✓ Progress: {total_executed_qty:.8f} / {total_quantity}")
                
                logger.info(
                    f"Order {order_num} executed: {executed_qty} @ {avg_price} USDT"
                )
            else:
                logger.error(f"Order {order_num} failed")
                print(f"  ❌ Order {order_num} failed")
                
                # Ask user if they want to continue
                if order_num < num_orders:
                    print("\nContinue with remaining orders? (y/n): ", end='')
                    if input().lower() != 'y':
                        logger.info("TWAP execution cancelled by user")
                        break
            
            # Wait for next interval (except for last order)
            if i < num_orders - 1:
                print(f"  ⏳ Waiting {interval_seconds:.2f}s until next order...\n")
                time.sleep(interval_seconds)
        
        # Calculate statistics
        end_time = datetime.now()
        actual_duration = (end_time - start_time).total_seconds() / 60
        
        if total_executed_qty > 0 and total_cost > 0:
            average_price = total_cost / total_executed_qty
        else:
            average_price = 0
        
        # Display summary
        print("\n" + "="*60)
        print("TWAP EXECUTION SUMMARY")
        print("="*60)
        print(f"Total Orders Placed: {len(executed_orders)}/{num_orders}")
        print(f"Total Quantity Executed: {total_executed_qty:.8f} / {total_quantity}")
        print(f"Average Fill Price: {average_price:.2f} USDT")
        print(f"Total Value: {total_cost:.2f} USDT")
        print(f"Actual Duration: {actual_duration:.2f} minutes")
        print(f"Completion: {(total_executed_qty/total_quantity)*100:.1f}%")
        print()
        
        # Show individual orders
        if executed_orders:
            print("Individual Orders:")
            for idx, order in enumerate(executed_orders, 1):
                print(f"  {idx}. ID: {order['order_id']} | "
                      f"Qty: {order['quantity']:.8f} | "
                      f"Price: {order['price']:.2f} USDT | "
                      f"Time: {order['time'].strftime('%H:%M:%S')}")
        
        print("="*60 + "\n")
        
        logger.info(f"TWAP execution completed: {len(executed_orders)} orders, "
                   f"{total_executed_qty} total quantity, "
                   f"avg price {average_price:.2f}")
        
        return len(executed_orders) > 0
            
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        print(f"\n❌ Validation Error: {e}\n")
        return False
    except KeyboardInterrupt:
        logger.warning("TWAP execution interrupted by user")
        print("\n\n⚠️  TWAP execution interrupted by user\n")
        return False
    except Exception as e:
        log_error(logger, e, "TWAP execution failed")
        print(f"\n❌ Error: {e}\n")
        return False


def main():
    """Main entry point for CLI"""
    print("\n" + "="*60)
    print("BINANCE FUTURES - TWAP STRATEGY")
    print("="*60 + "\n")
    
    # Check arguments
    if len(sys.argv) != 6:
        print("Usage: python src/advanced/twap.py <SYMBOL> <SIDE> <TOTAL_QTY> <DURATION_MIN> <NUM_ORDERS>")
        print("\nExamples:")
        print("  # Buy 1.0 BTC over 60 minutes in 10 orders")
        print("  python src/advanced/twap.py BTCUSDT BUY 1.0 60 10")
        print()
        print("  # Sell 5.0 ETH over 30 minutes in 6 orders")
        print("  python src/advanced/twap.py ETHUSDT SELL 5.0 30 6")
        print("\nArguments:")
        print("  SYMBOL       - Trading pair (e.g., BTCUSDT)")
        print("  SIDE         - BUY or SELL")
        print("  TOTAL_QTY    - Total quantity to trade")
        print("  DURATION_MIN - Duration in minutes (max 1440 = 24 hours)")
        print("  NUM_ORDERS   - Number of orders to split into (2-100)")
        print("\nBenefits:")
        print("  • Reduces market impact of large orders")
        print("  • Achieves better average execution price")
        print("  • Spreads execution risk over time")
        print()
        sys.exit(1)
    
    # Parse arguments
    symbol = sys.argv[1]
    side = sys.argv[2]
    total_qty = sys.argv[3]
    duration = sys.argv[4]
    num_orders = sys.argv[5]
    
    # Display strategy details
    try:
        total_qty_float = float(total_qty)
        duration_int = int(duration)
        num_orders_int = int(num_orders)
        
        qty_per_order = total_qty_float / num_orders_int
        interval = (duration_int * 60) / num_orders_int
        
        print(f"Symbol:            {symbol}")
        print(f"Side:              {side}")
        print(f"Total Quantity:    {total_qty}")
        print(f"Duration:          {duration} minutes")
        print(f"Number of Orders:  {num_orders}")
        print(f"Qty per Order:     {qty_per_order:.8f}")
        print(f"Interval:          {interval:.2f} seconds")
        print(f"Type:              TWAP (Time-Weighted Average Price)")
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
    
    # Execute strategy
    success = execute_twap_strategy(
        symbol, side, total_qty_float, duration_int, num_orders_int
    )
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
