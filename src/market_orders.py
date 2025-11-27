"""
Market Order Module
Places immediate buy/sell orders at current market price

Usage:
    python src/market_orders.py BTCUSDT BUY 0.01
    python src/market_orders.py ETHUSDT SELL 0.1
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.binance_client import get_client
from src.validators import validate_symbol, validate_side, validate_quantity, ValidationError
from src.logger import logger, log_order_request, log_order_response, log_error
from src.config import config


def place_market_order(symbol: str, side: str, quantity: float) -> bool:
    """
    Place a market order
    
    Args:
        symbol: Trading pair (e.g., BTCUSDT)
        side: BUY or SELL
        quantity: Amount to trade
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Validate inputs
        logger.info("Validating order parameters...")
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        quantity = validate_quantity(quantity)
        
        # Get client
        client = get_client()
        
        # Get current price for reference
        current_price = client.get_current_price(symbol)
        if current_price:
            logger.info(f"Current market price for {symbol}: {current_price} USDT")
            estimated_cost = quantity * current_price
            logger.info(f"Estimated order value: {estimated_cost:.2f} USDT")
        
        # Set leverage and margin type
        client.set_leverage(symbol, config.default_leverage)
        client.set_margin_type(symbol, config.margin_type)
        
        # Prepare order parameters
        order_params = {
            'symbol': symbol,
            'side': side,
            'type': 'MARKET',
            'quantity': quantity
        }
        
        # Log order request
        log_order_request(logger, 'MARKET', order_params)
        
        # Place order
        logger.info("Placing market order...")
        response = client.place_market_order(symbol, side, quantity)
        
        if response:
            # Log successful response
            log_order_response(logger, response)
            
            # Display summary
            order_id = response.get('orderId')
            status = response.get('status')
            executed_qty = response.get('executedQty', quantity)
            avg_price = response.get('avgPrice', 'N/A')
            
            print("\n" + "="*60)
            print("✓ MARKET ORDER SUCCESSFUL")
            print("="*60)
            print(f"Order ID: {order_id}")
            print(f"Symbol: {symbol}")
            print(f"Side: {side}")
            print(f"Quantity: {executed_qty}")
            print(f"Average Fill Price: {avg_price}")
            print(f"Status: {status}")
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
        log_error(logger, e, "Market order execution failed")
        print(f"\n❌ Error: {e}\n")
        return False


def main():
    """Main entry point for CLI"""
    print("\n" + "="*60)
    print("BINANCE FUTURES - MARKET ORDER")
    print("="*60 + "\n")
    
    # Check arguments
    if len(sys.argv) != 4:
        print("Usage: python src/market_orders.py <SYMBOL> <SIDE> <QUANTITY>")
        print("\nExamples:")
        print("  python src/market_orders.py BTCUSDT BUY 0.01")
        print("  python src/market_orders.py ETHUSDT SELL 0.1")
        print("\nArguments:")
        print("  SYMBOL   - Trading pair (e.g., BTCUSDT, ETHUSDT)")
        print("  SIDE     - BUY or SELL")
        print("  QUANTITY - Amount to trade (e.g., 0.01)")
        print()
        sys.exit(1)
    
    # Parse arguments
    symbol = sys.argv[1]
    side = sys.argv[2]
    quantity = sys.argv[3]
    
    # Display order details
    print(f"Symbol:   {symbol}")
    print(f"Side:     {side}")
    print(f"Quantity: {quantity}")
    print(f"Type:     MARKET")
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
    success = place_market_order(symbol, side, quantity)
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
