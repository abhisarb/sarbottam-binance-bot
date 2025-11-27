"""
Limit Order Module
Places buy/sell orders at a specified limit price

Usage:
    python src/limit_orders.py BTCUSDT BUY 0.01 50000
    python src/limit_orders.py ETHUSDT SELL 0.1 3000
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.binance_client import get_client
from src.validators import (
    validate_symbol, validate_side, validate_quantity,
    validate_price, ValidationError
)
from src.logger import logger, log_order_request, log_order_response, log_error
from src.config import config


def place_limit_order(
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    time_in_force: str = 'GTC'
) -> bool:
    """
    Place a limit order
    
    Args:
        symbol: Trading pair (e.g., BTCUSDT)
        side: BUY or SELL
        quantity: Amount to trade
        price: Limit price
        time_in_force: GTC (Good Till Cancel), IOC (Immediate or Cancel), FOK (Fill or Kill)
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Validate inputs
        logger.info("Validating order parameters...")
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        quantity = validate_quantity(quantity)
        price = validate_price(price)
        
        # Get client
        client = get_client()
        
        # Get current price for comparison
        current_price = client.get_current_price(symbol)
        if current_price:
            logger.info(f"Current market price for {symbol}: {current_price} USDT")
            price_diff = ((price - current_price) / current_price) * 100
            logger.info(f"Limit price is {price_diff:+.2f}% from market price")
            
            # Warning for potentially problematic orders
            if side == 'BUY' and price > current_price:
                logger.warning(
                    f"BUY limit price ({price}) is above market price ({current_price}). "
                    f"Order may fill immediately like a market order."
                )
            elif side == 'SELL' and price < current_price:
                logger.warning(
                    f"SELL limit price ({price}) is below market price ({current_price}). "
                    f"Order may fill immediately like a market order."
                )
        
        # Set leverage and margin type
        client.set_leverage(symbol, config.default_leverage)
        client.set_margin_type(symbol, config.margin_type)
        
        # Prepare order parameters
        order_params = {
            'symbol': symbol,
            'side': side,
            'type': 'LIMIT',
            'quantity': quantity,
            'price': price,
            'timeInForce': time_in_force
        }
        
        # Log order request
        log_order_request(logger, 'LIMIT', order_params)
        
        # Place order
        logger.info("Placing limit order...")
        response = client.place_limit_order(symbol, side, quantity, price, time_in_force)
        
        if response:
            # Log successful response
            log_order_response(logger, response)
            
            # Display summary
            order_id = response.get('orderId')
            status = response.get('status')
            orig_qty = response.get('origQty', quantity)
            executed_qty = response.get('executedQty', 0)
            
            print("\n" + "="*60)
            print("✓ LIMIT ORDER PLACED SUCCESSFULLY")
            print("="*60)
            print(f"Order ID: {order_id}")
            print(f"Symbol: {symbol}")
            print(f"Side: {side}")
            print(f"Quantity: {orig_qty}")
            print(f"Limit Price: {price} USDT")
            print(f"Status: {status}")
            print(f"Executed: {executed_qty} / {orig_qty}")
            print(f"Time in Force: {time_in_force}")
            
            if status == 'NEW':
                print("\n📌 Order is open and waiting to be filled")
                print(f"   Will execute when market price reaches {price} USDT")
            elif status == 'FILLED':
                print("\n✓ Order filled immediately")
            
            print("="*60 + "\n")
            
            return True
        else:
            logger.error("Order placement failed - no response received")
            return False
            
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        print(f"\n❌ Validation Error: {e}\n")
        return False
    except Exception as e:
        log_error(logger, e, "Limit order execution failed")
        print(f"\n❌ Error: {e}\n")
        return False


def main():
    """Main entry point for CLI"""
    print("\n" + "="*60)
    print("BINANCE FUTURES - LIMIT ORDER")
    print("="*60 + "\n")
    
    # Check arguments
    if len(sys.argv) < 5:
        print("Usage: python src/limit_orders.py <SYMBOL> <SIDE> <QUANTITY> <PRICE> [TIME_IN_FORCE]")
        print("\nExamples:")
        print("  python src/limit_orders.py BTCUSDT BUY 0.01 50000")
        print("  python src/limit_orders.py ETHUSDT SELL 0.1 3000 GTC")
        print("\nArguments:")
        print("  SYMBOL        - Trading pair (e.g., BTCUSDT, ETHUSDT)")
        print("  SIDE          - BUY or SELL")
        print("  QUANTITY      - Amount to trade (e.g., 0.01)")
        print("  PRICE         - Limit price in USDT")
        print("  TIME_IN_FORCE - (Optional) GTC, IOC, or FOK (default: GTC)")
        print("\nTime in Force:")
        print("  GTC - Good Till Cancel (default, stays open until filled or cancelled)")
        print("  IOC - Immediate or Cancel (fill immediately or cancel)")
        print("  FOK - Fill or Kill (fill completely or cancel)")
        print()
        sys.exit(1)
    
    # Parse arguments
    symbol = sys.argv[1]
    side = sys.argv[2]
    quantity = sys.argv[3]
    price = sys.argv[4]
    time_in_force = sys.argv[5] if len(sys.argv) > 5 else 'GTC'
    
    # Validate time in force
    if time_in_force not in ['GTC', 'IOC', 'FOK']:
        print(f"❌ Invalid TIME_IN_FORCE: {time_in_force}. Must be GTC, IOC, or FOK")
        sys.exit(1)
    
    # Display order details
    print(f"Symbol:        {symbol}")
    print(f"Side:          {side}")
    print(f"Quantity:      {quantity}")
    print(f"Limit Price:   {price} USDT")
    print(f"Type:          LIMIT")
    print(f"Time in Force: {time_in_force}")
    print()
    
    # Confirm order
    if config.is_testnet():
        print("⚠️  TESTNET MODE - This is a test order")
    else:
        print("⚠️  PRODUCTION MODE - This will execute a REAL trade!")
        confirm = input("\nType 'YES' to confirm: ")
        if confirm != 'YES':
            print("Order cancelled.")
            sys.exit(0)
    
    print()
    
    # Place order
    success = place_limit_order(symbol, side, quantity, price, time_in_force)
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
