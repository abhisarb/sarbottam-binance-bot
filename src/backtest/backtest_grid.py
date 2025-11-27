"""
Grid Trading Strategy Backtest
Run grid trading strategy against historical data
"""

import sys
import argparse
from datetime import datetime
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.engine import BacktestEngine
from src.logger import setup_logger

# Configure root logger to capture logs from all modules
logger = setup_logger('')


def grid_strategy(client, current_time, symbol, lower_price, upper_price, grid_levels, qty_per_level):
    """
    Simple grid trading strategy for backtesting
    Places buy orders at lower levels and sell orders at upper levels
    """
    # Get current price using the correct method
    try:
        ticker = client.futures_symbol_ticker(symbol=symbol)
        current_price = float(ticker['price'])
    except Exception as e:
        # No price data available at this time
        return
    
    # Calculate grid step
    price_step = (upper_price - lower_price) / (grid_levels - 1)
    
    # Simple strategy: buy when price is near lower bound, sell when near upper bound
    # Check if we should place orders at grid levels
    for i in range(grid_levels):
        grid_price = lower_price + (i * price_step)
        
        # If current price crosses a grid level, execute a trade
        # Buy at lower grid levels
        if i < grid_levels / 2 and abs(current_price - grid_price) < price_step / 2:
            try:
                client.place_market_order(
                    symbol=symbol,
                    side="BUY",
                    quantity=qty_per_level
                )
            except Exception:
                # Insufficient balance or other error
                pass
        
        # Sell at upper grid levels
        elif i >= grid_levels / 2 and abs(current_price - grid_price) < price_step / 2:
            try:
                client.place_market_order(
                    symbol=symbol,
                    side="SELL",
                    quantity=qty_per_level
                )
            except Exception:
                # No position to sell or other error
                pass


def main():
    parser = argparse.ArgumentParser(description='Backtest Grid Trading Strategy')
    parser.add_argument('symbol', help='Trading symbol (e.g., BTCUSDT)')
    parser.add_argument('lower_price', type=float, help='Lower grid price')
    parser.add_argument('upper_price', type=float, help='Upper grid price')
    parser.add_argument('grid_levels', type=int, help='Number of grid levels')
    parser.add_argument('qty_per_level', type=float, help='Quantity per grid level')
    parser.add_argument('--start-date', required=True, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', required=True, help='End date (YYYY-MM-DD)')
    parser.add_argument('--initial-balance', type=float, default=10000.0, help='Initial balance in USDT')
    parser.add_argument('--interval', default='1h', help='Time interval (1h=hourly, 1d=daily)')
    
    args = parser.parse_args()
    
    # Convert interval to timedelta
    from datetime import timedelta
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
    print("GRID TRADING STRATEGY - BACKTEST")
    print("=" * 60)
    print(f"Symbol:           {args.symbol}")
    print(f"Lower Price:      {args.lower_price} USDT")
    print(f"Upper Price:      {args.upper_price} USDT")
    print(f"Grid Levels:      {args.grid_levels}")
    print(f"Qty per Level:    {args.qty_per_level}")
    print(f"Start Date:       {args.start_date}")
    print(f"End Date:         {args.end_date}")
    print(f"Initial Balance:  {args.initial_balance} USDT")
    print("=" * 60)
    print()
    
    # Check for CSV file
    csv_path = "historic-data/historical_data.csv"
    if not Path(csv_path).exists():
        print(f"❌ ERROR: Historical data file not found: {csv_path}")
        print()
        print("Please ensure you have historical data in CSV format.")
        print("The CSV should have columns: Timestamp, Coin, Execution Price, Size Tokens")
        print()
        print("You can download historical data from Binance or use your own trading history.")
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
    
    print(f"Running backtest with {interval_name} intervals...")
    print()
    
    # Create strategy function with parameters
    def strategy_func(client, current_time):
        grid_strategy(
            client,
            current_time,
            args.symbol,
            args.lower_price,
            args.upper_price,
            args.grid_levels,
            args.qty_per_level
        )
    
    # Run backtest
    logger.info("Starting backtest...")
    stats = engine.run(
        strategy_func=strategy_func,
        start_time=start_time,
        end_time=end_time
    )
    
    return stats


if __name__ == "__main__":
    main()
