"""
Stop-Market Order Module
Triggers a market order when a stop price is reached

NOTE: Updated for Binance API migration (Dec 2, 2025)
- Uses STOP_MARKET instead of deprecated STOP order type
- Executes at market price when triggered (not limit price)
- Compatible with new Algo Service

Usage:
    python src/advanced/stop_limit.py BTCUSDT SELL 0.01 49000 48500
    python src/advanced/stop_limit.py ETHUSDT BUY 0.1 2900 2910
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.binance_client import get_client
from src.validators import (
    validate_symbol, validate_side, validate_quantity,
    validate_stop_limit_prices, ValidationError
)
from src.logger import logger, log_order_request, log_order_response, log_error
from src.config import config


def place_stop_limit_order(
    symbol: str,
    side: str,
    quantity: float,
    stop_price: float,
    limit_price: float,
    time_in_force: str = 'GTC'
) -> bool:
    """
    Place a stop-limit order
    
    Args:
        symbol: Trading pair (e.g., BTCUSDT)
        side: BUY or SELL
        quantity: Amount to trade
        stop_price: Price that triggers the limit order
        limit_price: Limit price for the order once triggered
        time_in_force: GTC, IOC, or FOK
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Validate inputs
        logger.info("Validating order parameters...")
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        quantity = validate_quantity(quantity)
        stop_price, limit_price = validate_stop_limit_prices(stop_price, limit_price, side)
        
        # Get client
        client = get_client()
        
        # Get current price for reference
        current_price = client.get_current_price(symbol)
        if current_price:
            logger.info(f"Current market price for {symbol}: {current_price} USDT")
            logger.info(f"Stop price: {stop_price} USDT")
            logger.info(f"Limit price: {limit_price} USDT")
            
            # Provide context
            if side == 'SELL':
                if stop_price < current_price:
                    logger.info(
                        f"Stop-loss SELL: Will trigger when price drops to {stop_price}, "
                        f"then sell at {limit_price} or better"
                    )
                else:
                    logger.info(
                        f"Stop-limit SELL: Will trigger when price rises to {stop_price}, "
                        f"then sell at {limit_price} or better"
                    )
            else:  # BUY
                if stop_price > current_price:
                    logger.info(
                        f"Stop-limit BUY: Will trigger when price rises to {stop_price}, "
                        f"then buy at {limit_price} or better"
                    )
                else:
                    logger.info(
                        f"Stop-limit BUY: Will trigger when price drops to {stop_price}, "
                        f"then buy at {limit_price} or better"
                    )
        
        # Set leverage and margin type
        client.set_leverage(symbol, config.default_leverage)
        client.set_margin_type(symbol, config.margin_type)
        
        # Prepare order parameters
        order_params = {
            'symbol': symbol,
            'side': side,
            'type': 'STOP',
            'quantity': quantity,
            'stopPrice': stop_price,
            'price': limit_price,
            'timeInForce': time_in_force
        }
        
        # Log order request
        log_order_request(logger, 'STOP-LIMIT', order_params)
        
        # Place order
        logger.info("Placing stop-limit order...")
        response = client.place_stop_limit_order(
            symbol, side, quantity, stop_price, limit_price, time_in_force
        )
        
        if response:
            # Log successful response
            log_order_response(logger, response)
            
            # Display summary
            order_id = response.get('orderId')
            status = response.get('status')
            
            print("\n" + "="*60)
            print("✓ STOP ORDER PLACED SUCCESSFULLY")
            print("="*60)
            print(f"Order ID: {order_id}")
            print(f"Symbol: {symbol}")
            print(f"Side: {side}")
            print(f"Quantity: {quantity}")
            print(f"Stop Price: {stop_price} USDT (trigger)")
            print(f"Type: STOP_MARKET")
            print(f"Status: {status}")
            
            print("\n📌 Order Behavior:")
            print(f"   1. Waits until market price reaches {stop_price} USDT")
            print(f"   2. Then executes a MARKET order immediately")
            print(f"   3. Fills at the best available market price")
            
            print("\n⚠️  Important Notes:")
            print(f"   • This is a STOP_MARKET order (not STOP_LIMIT)")
            print(f"   • Execution price may differ from {limit_price} USDT")
            print(f"   • Guaranteed to fill once triggered (no price limit)")
            print(f"   • Updated for Dec 2, 2025 API migration compatibility")
            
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
        log_error(logger, e, "Stop-limit order execution failed")
        print(f"\n❌ Error: {e}\n")
        return False


def main():
    """Main entry point for CLI"""
    print("\n" + "="*60)
    print("BINANCE FUTURES - STOP-LIMIT ORDER")
    print("="*60 + "\n")
    
    # Check arguments
    if len(sys.argv) < 6:
        print("Usage: python src/advanced/stop_limit.py <SYMBOL> <SIDE> <QUANTITY> <STOP_PRICE> <LIMIT_PRICE>")
        print("\n⚠️  NOTE: This places a STOP_MARKET order (not STOP_LIMIT)")
        print("   Updated for Binance API migration (Dec 2, 2025)")
        print("   Executes at market price when stop is triggered")
        print("\nExamples:")
        print("  # Stop-loss SELL: Sell at market when price drops to 49000")
        print("  python src/advanced/stop_limit.py BTCUSDT SELL 0.01 49000 48500")
        print()
        print("  # Stop BUY: Buy at market when price rises to 2900")
        print("  python src/advanced/stop_limit.py ETHUSDT BUY 0.1 2900 2910")
        print("\nArguments:")
        print("  SYMBOL        - Trading pair (e.g., BTCUSDT, ETHUSDT)")
        print("  SIDE          - BUY or SELL")
        print("  QUANTITY      - Amount to trade")
        print("  STOP_PRICE    - Price that triggers the order")
        print("  LIMIT_PRICE   - Reference price (not enforced, for info only)")
        print("\nUse Cases:")
        print("  • Stop-loss: Protect profits or limit losses")
        print("  • Breakout trading: Enter position when price breaks a level")
        print("  • Guaranteed execution once triggered (fills at market price)")
        print()
        sys.exit(1)
    
    # Parse arguments
    symbol = sys.argv[1]
    side = sys.argv[2]
    quantity = sys.argv[3]
    stop_price = sys.argv[4]
    limit_price = sys.argv[5]  # Reference only
    
    # Display order details
    print(f"Symbol:        {symbol}")
    print(f"Side:          {side}")
    print(f"Quantity:      {quantity}")
    print(f"Stop Price:    {stop_price} USDT")
    print(f"Reference:     {limit_price} USDT (not enforced)")
    print(f"Type:          STOP_MARKET")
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
    success = place_stop_limit_order(
        symbol, side, quantity, float(stop_price), float(limit_price)
    )
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
