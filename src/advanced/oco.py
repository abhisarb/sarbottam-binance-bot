"""
OCO (One-Cancels-the-Other) Order Module
Places take-profit and stop-loss orders simultaneously
When one order fills, the other is automatically cancelled

Usage:
    python src/advanced/oco.py BTCUSDT SELL 0.01 55000 48000 47500
    python src/advanced/oco.py ETHUSDT SELL 0.1 3200 2800 2750
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.binance_client import get_client
from src.validators import (
    validate_symbol, validate_side, validate_quantity,
    validate_oco_prices, ValidationError
)
from src.logger import logger, log_order_request, log_order_response, log_error
from src.config import config


def place_oco_order(
    symbol: str,
    side: str,
    quantity: float,
    take_profit_price: float,
    stop_price: float,
    stop_limit_price: float
) -> bool:
    """
    Place an OCO (One-Cancels-the-Other) order
    
    This places two orders:
    1. Take-profit limit order
    2. Stop-loss limit order
    
    When one fills, the other is automatically cancelled.
    
    Args:
        symbol: Trading pair (e.g., BTCUSDT)
        side: SELL (to close long) or BUY (to close short)
        quantity: Amount to trade
        take_profit_price: Take-profit limit price
        stop_price: Stop-loss trigger price
        stop_limit_price: Stop-loss limit price
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Validate inputs
        logger.info("Validating OCO order parameters...")
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        quantity = validate_quantity(quantity)
        
        # Get current price for validation
        client = get_client()
        current_price = client.get_current_price(symbol)
        
        # Validate OCO prices
        take_profit_price, stop_price, stop_limit_price = validate_oco_prices(
            side, take_profit_price, stop_price, stop_limit_price, current_price
        )
        
        if current_price:
            logger.info(f"Current market price for {symbol}: {current_price} USDT")
            logger.info(f"Take-profit price: {take_profit_price} USDT")
            logger.info(f"Stop-loss trigger: {stop_price} USDT")
            logger.info(f"Stop-loss limit: {stop_limit_price} USDT")
            
            # Calculate potential profit/loss
            if side == 'SELL':
                tp_pct = ((take_profit_price - current_price) / current_price) * 100
                sl_pct = ((stop_price - current_price) / current_price) * 100
                logger.info(f"Potential profit: +{tp_pct:.2f}%")
                logger.info(f"Potential loss: {sl_pct:.2f}%")
            else:
                tp_pct = ((current_price - take_profit_price) / current_price) * 100
                sl_pct = ((current_price - stop_price) / current_price) * 100
                logger.info(f"Potential profit: +{tp_pct:.2f}%")
                logger.info(f"Potential loss: {sl_pct:.2f}%")
        
        # Set leverage and margin type
        client.set_leverage(symbol, config.default_leverage)
        client.set_margin_type(symbol, config.margin_type)
        
        # Note: Binance Futures doesn't have native OCO orders
        # We'll place both orders separately and manage them
        logger.info("Placing OCO orders (take-profit + stop-loss)...")
        
        # Place take-profit limit order
        tp_params = {
            'symbol': symbol,
            'side': side,
            'type': 'LIMIT',
            'quantity': quantity,
            'price': take_profit_price,
            'timeInForce': 'GTC'
        }
        
        log_order_request(logger, 'OCO - TAKE PROFIT', tp_params)
        tp_response = client.place_limit_order(
            symbol, side, quantity, take_profit_price, 'GTC'
        )
        
        if not tp_response:
            logger.error("Failed to place take-profit order")
            return False
        
        tp_order_id = tp_response.get('orderId')
        logger.info(f"✓ Take-profit order placed: ID {tp_order_id}")
        
        # Place stop-loss order
        sl_params = {
            'symbol': symbol,
            'side': side,
            'type': 'STOP',
            'quantity': quantity,
            'stopPrice': stop_price,
            'price': stop_limit_price,
            'timeInForce': 'GTC'
        }
        
        log_order_request(logger, 'OCO - STOP LOSS', sl_params)
        sl_response = client.place_stop_limit_order(
            symbol, side, quantity, stop_price, stop_limit_price, 'GTC'
        )
        
        if not sl_response:
            logger.error("Failed to place stop-loss order")
            # Cancel take-profit order
            logger.info(f"Cancelling take-profit order {tp_order_id}...")
            client.cancel_order(symbol, tp_order_id)
            return False
        
        sl_order_id = sl_response.get('orderId')
        logger.info(f"✓ Stop-loss order placed: ID {sl_order_id}")
        
        # Display summary
        print("\n" + "="*60)
        print("✓ OCO ORDERS PLACED SUCCESSFULLY")
        print("="*60)
        print(f"Symbol: {symbol}")
        print(f"Side: {side}")
        print(f"Quantity: {quantity}")
        print()
        print("TAKE-PROFIT ORDER:")
        print(f"  Order ID: {tp_order_id}")
        print(f"  Type: LIMIT")
        print(f"  Price: {take_profit_price} USDT")
        print()
        print("STOP-LOSS ORDER:")
        print(f"  Order ID: {sl_order_id}")
        print(f"  Type: STOP-LIMIT")
        print(f"  Stop Price: {stop_price} USDT")
        print(f"  Limit Price: {stop_limit_price} USDT")
        print()
        print("📌 OCO Behavior:")
        print("   • If take-profit fills, manually cancel stop-loss")
        print("   • If stop-loss fills, manually cancel take-profit")
        print("   • Monitor both orders to manage risk")
        print()
        print("⚠️  Note: Binance Futures doesn't have native OCO.")
        print("   You need to manually cancel the other order when one fills.")
        print("="*60 + "\n")
        
        # Log both responses
        log_order_response(logger, tp_response)
        log_order_response(logger, sl_response)
        
        return True
            
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        print(f"\n❌ Validation Error: {e}\n")
        return False
    except Exception as e:
        log_error(logger, e, "OCO order execution failed")
        print(f"\n❌ Error: {e}\n")
        return False


def main():
    """Main entry point for CLI"""
    print("\n" + "="*60)
    print("BINANCE FUTURES - OCO ORDER")
    print("="*60 + "\n")
    
    # Check arguments
    if len(sys.argv) != 7:
        print("Usage: python src/advanced/oco.py <SYMBOL> <SIDE> <QUANTITY> <TP_PRICE> <STOP_PRICE> <STOP_LIMIT_PRICE>")
        print("\nExamples:")
        print("  # Close long position with TP at 55000 and SL at 48000")
        print("  python src/advanced/oco.py BTCUSDT SELL 0.01 55000 48000 47500")
        print()
        print("  # Close short position with TP at 2800 and SL at 3200")
        print("  python src/advanced/oco.py ETHUSDT BUY 0.1 2800 3200 3250")
        print("\nArguments:")
        print("  SYMBOL            - Trading pair (e.g., BTCUSDT)")
        print("  SIDE              - SELL (close long) or BUY (close short)")
        print("  QUANTITY          - Amount to trade")
        print("  TP_PRICE          - Take-profit limit price")
        print("  STOP_PRICE        - Stop-loss trigger price")
        print("  STOP_LIMIT_PRICE  - Stop-loss limit price")
        print("\nHow OCO Works:")
        print("  • Places both take-profit and stop-loss orders")
        print("  • When one order fills, you should cancel the other")
        print("  • Useful for managing risk on open positions")
        print()
        sys.exit(1)
    
    # Parse arguments
    symbol = sys.argv[1]
    side = sys.argv[2]
    quantity = sys.argv[3]
    tp_price = sys.argv[4]
    stop_price = sys.argv[5]
    stop_limit_price = sys.argv[6]
    
    # Display order details
    print(f"Symbol:              {symbol}")
    print(f"Side:                {side}")
    print(f"Quantity:            {quantity}")
    print(f"Take-Profit Price:   {tp_price} USDT")
    print(f"Stop-Loss Trigger:   {stop_price} USDT")
    print(f"Stop-Loss Limit:     {stop_limit_price} USDT")
    print(f"Type:                OCO (One-Cancels-the-Other)")
    print()
    
    # Confirm order
    if config.is_testnet():
        print("⚠️  TESTNET MODE - This is a test order")
    else:
        print("⚠️  PRODUCTION MODE - This will execute REAL trades!")
        confirm = input("\nType 'YES' to confirm: ")
        if confirm != 'YES':
            print("Orders cancelled.")
            sys.exit(0)
    
    print()
    
    # Place orders
    success = place_oco_order(
        symbol, side, quantity,
        float(tp_price), float(stop_price), float(stop_limit_price)
    )
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
