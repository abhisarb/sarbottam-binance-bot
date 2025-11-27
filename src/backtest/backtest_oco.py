"""
OCO (One Cancels the Other) Order Strategy Backtest
Simulates an OCO Order which combines:
1. A Limit Order (usually for Take Profit)
2. A Stop-Limit Order (usually for Stop Loss)

If one executes, the other is cancelled.
"""

import sys
import argparse
from datetime import datetime, timedelta
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.engine import BacktestEngine
from src.logger import setup_logger

# Configure root logger
logger = setup_logger('')


def oco_strategy(client, current_time, symbol, side, quantity, limit_price, stop_price, stop_limit_price, state):
    """
    OCO Strategy Logic
    """
    # Check if already finished (filled or cancelled)
    if state.get('status') in ['FILLED_LIMIT', 'FILLED_STOP', 'CANCELLED']:
        return

    try:
        # Get current price
        ticker = client.futures_symbol_ticker(symbol=symbol)
        current_price = float(ticker['price'])
        
        # ---------------------------------------------------------
        # PART A: Check Limit Order (Take Profit)
        # ---------------------------------------------------------
        limit_filled = False
        if side == "SELL":
            # Limit Sell (Take Profit): Fills if price >= limit_price
            if current_price >= limit_price:
                limit_filled = True
        elif side == "BUY":
            # Limit Buy (Dip Buy): Fills if price <= limit_price
            if current_price <= limit_price:
                limit_filled = True
                
        if limit_filled:
            client.futures_create_order(
                symbol=symbol,
                side=side,
                type='LIMIT',
                quantity=quantity,
                price=limit_price,
                timeInForce='GTC'
            )
            state['status'] = 'FILLED_LIMIT'
            logger.info(f"✅ OCO Limit Order FILLED at {current_price} (Target: {limit_price})")
            logger.info(f"❌ Stop-Limit Order CANCELLED")
            return

        # ---------------------------------------------------------
        # PART B: Check Stop-Limit Order (Stop Loss)
        # ---------------------------------------------------------
        # 1. Check Trigger
        if not state.get('stop_triggered', False):
            triggered = False
            if side == "SELL":
                # Stop Sell (Stop Loss): Trigger if price <= stop_price
                if current_price <= stop_price:
                    triggered = True
                    logger.info(f"🔔 OCO Stop Triggered! Price {current_price} <= Stop {stop_price}")
            elif side == "BUY":
                # Stop Buy (Breakout): Trigger if price >= stop_price
                if current_price >= stop_price:
                    triggered = True
                    logger.info(f"🔔 OCO Stop Triggered! Price {current_price} >= Stop {stop_price}")
            
            if triggered:
                state['stop_triggered'] = True
                logger.info(f"➡️  Placing OCO Stop-Limit Order at {stop_limit_price}")

        # 2. Check Fill (if triggered)
        if state.get('stop_triggered', False):
            stop_filled = False
            if side == "SELL":
                # Limit Sell: Fills if price >= stop_limit_price (Wait, for Stop Loss usually we want to sell at limit or better)
                # Actually for Stop-Limit Sell, once triggered, it's a Limit Sell at stop_limit_price.
                # It fills if market price >= stop_limit_price? No, that's for regular limit sell.
                # For a Stop Loss Sell, we want to sell, so we place a limit order.
                # If market price is 40,000 and limit is 39,900, it fills immediately.
                # If market price crashes to 39,000, it won't fill until price comes back up to 39,900.
                
                # Simplified Backtest Logic:
                # If current_price >= stop_limit_price, we can sell.
                if current_price >= stop_limit_price:
                     stop_filled = True
                     
            elif side == "BUY":
                # Stop Buy Limit: Triggered at high price.
                # We want to buy at stop_limit_price or lower.
                if current_price <= stop_limit_price:
                    stop_filled = True
            
            if stop_filled:
                client.futures_create_order(
                    symbol=symbol,
                    side=side,
                    type='LIMIT',
                    quantity=quantity,
                    price=stop_limit_price,
                    timeInForce='GTC'
                )
                state['status'] = 'FILLED_STOP'
                logger.info(f"✅ OCO Stop-Limit Order FILLED at {current_price} (Limit: {stop_limit_price})")
                logger.info(f"❌ Limit Order CANCELLED")
                return

    except Exception as e:
        pass


def main():
    parser = argparse.ArgumentParser(description='Backtest OCO Order Strategy')
    parser.add_argument('symbol', help='Trading symbol (e.g., BTC)')
    parser.add_argument('side', choices=['BUY', 'SELL'], help='Order side')
    parser.add_argument('quantity', type=float, help='Quantity')
    parser.add_argument('limit_price', type=float, help='Limit Price (Take Profit)')
    parser.add_argument('stop_price', type=float, help='Stop Price (Stop Loss Trigger)')
    parser.add_argument('stop_limit_price', type=float, help='Stop Limit Price (Stop Loss Execution)')
    parser.add_argument('--start-date', required=True, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', required=True, help='End date (YYYY-MM-DD)')
    parser.add_argument('--initial-balance', type=float, default=10000.0, help='Initial balance')
    parser.add_argument('--interval', default='1h', help='Check interval (1h or 1d)')
    
    args = parser.parse_args()
    
    # Time step
    if args.interval == '1d':
        time_step = timedelta(days=1)
        interval_name = "daily"
    else:
        time_step = timedelta(hours=1)
        interval_name = "hourly"
    
    # Parse dates
    start_time = datetime.strptime(args.start_date, '%Y-%m-%d')
    end_time = datetime.strptime(args.end_date, '%Y-%m-%d')
    
    print("=" * 60)
    print("OCO ORDER STRATEGY - BACKTEST")
    print("=" * 60)
    print(f"Symbol:           {args.symbol}")
    print(f"Side:             {args.side}")
    print(f"Quantity:         {args.quantity}")
    print(f"Limit Price:      {args.limit_price} USDT (Take Profit)")
    print(f"Stop Price:       {args.stop_price} USDT (Stop Trigger)")
    print(f"Stop Limit Price: {args.stop_limit_price} USDT (Stop Execution)")
    print(f"Start Date:       {args.start_date}")
    print(f"End Date:         {args.end_date}")
    print("=" * 60)
    print()
    
    # Check for CSV file
    csv_path = "historic-data/historical_data.csv"
    if not Path(csv_path).exists():
        print(f"❌ ERROR: Historical data file not found: {csv_path}")
        return
    
    # Initialize data loader
    logger.info(f"Loading historical data from {csv_path}...")
    data_loader = HistoricalDataLoader(csv_path=csv_path)
    
    # Initialize backtest engine
    engine = BacktestEngine(
        data_loader=data_loader,
        initial_balance=args.initial_balance,
        time_step=time_step
    )
    
    print(f"Running backtest...")
    print()
    
    # State to track order status
    strategy_state = {'status': 'OPEN', 'stop_triggered': False}
    
    # Create strategy function
    def strategy_func(client, current_time):
        oco_strategy(
            client,
            current_time,
            args.symbol,
            args.side,
            args.quantity,
            args.limit_price,
            args.stop_price,
            args.stop_limit_price,
            strategy_state
        )
    
    # Run backtest
    stats = engine.run(
        strategy_func=strategy_func,
        start_time=start_time,
        end_time=end_time
    )
    
    print("\n" + "="*60)
    status = strategy_state['status']
    if status == 'FILLED_LIMIT':
        print("✅ Result: LIMIT Order Filled (Take Profit)")
    elif status == 'FILLED_STOP':
        print("✅ Result: STOP-LIMIT Order Filled (Stop Loss)")
    else:
        print("❌ Result: No Orders Filled")
    print("="*60)
    
    return stats


if __name__ == "__main__":
    main()
