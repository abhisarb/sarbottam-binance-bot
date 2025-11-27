"""
TWAP (Time-Weighted Average Price) Strategy Backtest
Splits a large order into smaller chunks and executes them over time
to minimize market impact and get an average price.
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


def twap_strategy(client, current_time, symbol, side, slice_quantity, interval_minutes, start_time, duration_hours, state):
    """
    TWAP Strategy Logic
    """
    # Calculate end time of the TWAP execution
    execution_end_time = start_time + timedelta(hours=duration_hours)
    
    # Check if we are within the execution window
    if current_time < start_time or current_time > execution_end_time:
        return

    # Check if it's time to place a slice order
    # We use a simple logic: execute if (current_time - start_time) is a multiple of interval
    time_delta = current_time - start_time
    total_minutes = int(time_delta.total_seconds() / 60)
    
    # Avoid executing at the exact same minute multiple times if called frequently
    current_minute_key = current_time.strftime('%Y-%m-%d %H:%M')
    if current_minute_key in state['executed_times']:
        return

    if total_minutes % interval_minutes == 0:
        try:
            # Place Market Order for the slice
            client.futures_create_order(
                symbol=symbol,
                side=side,
                type='MARKET',
                quantity=slice_quantity
            )
            
            # Update state
            state['executed_times'].add(current_minute_key)
            state['filled_quantity'] += slice_quantity
            state['orders_count'] += 1
            
            logger.info(f"✅ TWAP Slice #{state['orders_count']} Executed: {slice_quantity} {symbol}")
            
        except Exception as e:
            logger.error(f"Failed to execute TWAP slice: {e}")


def main():
    parser = argparse.ArgumentParser(description='Backtest TWAP Strategy')
    parser.add_argument('symbol', help='Trading symbol (e.g., BTC)')
    parser.add_argument('side', choices=['BUY', 'SELL'], help='Order side')
    parser.add_argument('total_quantity', type=float, help='Total Quantity to trade')
    parser.add_argument('duration_hours', type=int, help='Total duration in hours')
    parser.add_argument('interval_minutes', type=int, help='Interval between trades in minutes')
    parser.add_argument('--start-date', required=True, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--initial-balance', type=float, default=10000.0, help='Initial balance')
    
    args = parser.parse_args()
    
    # Parse start date
    start_time = datetime.strptime(args.start_date, '%Y-%m-%d')
    
    # End date is start date + duration + buffer (to ensure last trade executes)
    end_time = start_time + timedelta(hours=args.duration_hours + 1)
    
    # Calculate slice quantity
    total_minutes = args.duration_hours * 60
    num_orders = total_minutes // args.interval_minutes
    # Add 1 because we execute at minute 0 too
    num_orders += 1 
    
    slice_quantity = args.total_quantity / num_orders
    slice_quantity = round(slice_quantity, 4) # Round to 4 decimals
    
    # Time step for simulation should match interval
    time_step = timedelta(minutes=args.interval_minutes)
    
    print("=" * 60)
    print("TWAP STRATEGY - BACKTEST")
    print("=" * 60)
    print(f"Symbol:           {args.symbol}")
    print(f"Side:             {args.side}")
    print(f"Total Quantity:   {args.total_quantity}")
    print(f"Duration:         {args.duration_hours} Hours")
    print(f"Interval:         Every {args.interval_minutes} Minutes")
    print(f"Number of Slices: {num_orders}")
    print(f"Slice Quantity:   {slice_quantity}")
    print(f"Start Time:       {start_time}")
    print(f"End Time:         {start_time + timedelta(hours=args.duration_hours)}")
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
    
    # State to track execution
    strategy_state = {
        'executed_times': set(),
        'filled_quantity': 0.0,
        'orders_count': 0
    }
    
    # Create strategy function
    def strategy_func(client, current_time):
        twap_strategy(
            client,
            current_time,
            args.symbol,
            args.side,
            slice_quantity,
            args.interval_minutes,
            start_time,
            args.duration_hours,
            strategy_state
        )
    
    # Run backtest
    stats = engine.run(
        strategy_func=strategy_func,
        start_time=start_time,
        end_time=end_time
    )
    
    print("\n" + "="*60)
    print(f"✅ TWAP Execution Complete")
    print(f"Total Orders: {strategy_state['orders_count']} / {num_orders}")
    print(f"Total Filled: {strategy_state['filled_quantity']:.4f} / {args.total_quantity}")
    
    # Calculate Average Price
    if strategy_state['orders_count'] > 0:
        # In a real engine we'd track this better, but here we can estimate
        # PnL = (Current Price - Avg Price) * Qty
        # But for TWAP backtest, the 'avgPrice' in orders list is best source
        # Let's manually calculate from engine.mock_client.orders
        total_value = 0
        total_qty = 0
        for order in engine.mock_client.orders:
            total_value += float(order['avgPrice']) * float(order['executedQty'])
            total_qty += float(order['executedQty'])
        
        if total_qty > 0:
            avg_price = total_value / total_qty
            print(f"Average Price: {avg_price:.2f} USDT")
            
    print("="*60)
    
    return stats


if __name__ == "__main__":
    main()
