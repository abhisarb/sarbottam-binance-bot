"""
Market Order Strategy Backtest (DCA - Dollar Cost Averaging)
Buys a fixed amount of asset at regular intervals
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


def dca_strategy(client, current_time, symbol, amount_usdt, interval_hours):
    """
    Dollar Cost Averaging (DCA) Strategy
    Buys 'amount_usdt' worth of 'symbol' every 'interval_hours'
    """
    # Check if it's time to buy (e.g., every 24 hours)
    # We use the hour of the current time to decide
    # For daily DCA, we buy at 00:00
    
    if interval_hours == 24:
        should_buy = current_time.hour == 0 and current_time.minute == 0
    else:
        # Buy if total hours passed is divisible by interval
        # This is a simplification for the backtest
        should_buy = current_time.hour % interval_hours == 0 and current_time.minute == 0
        
    if should_buy:
        # Get current price to calculate quantity
        try:
            ticker = client.futures_symbol_ticker(symbol=symbol)
            price = float(ticker['price'])
            
            # Calculate quantity based on USDT amount
            quantity = amount_usdt / price
            
            # Round quantity (simplification)
            quantity = round(quantity, 4)
            
            if quantity > 0:
                client.place_market_order(
                    symbol=symbol,
                    side="BUY",
                    quantity=quantity
                )
        except Exception as e:
            # Insufficient balance or other error
            pass


def main():
    parser = argparse.ArgumentParser(description='Backtest Market Order (DCA) Strategy')
    parser.add_argument('symbol', help='Trading symbol (e.g., BTC)')
    parser.add_argument('amount', type=float, help='Amount in USDT to buy per trade')
    parser.add_argument('--interval-hours', type=int, default=24, help='Buy every N hours (default: 24)')
    parser.add_argument('--start-date', required=True, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', required=True, help='End date (YYYY-MM-DD)')
    parser.add_argument('--initial-balance', type=float, default=10000.0, help='Initial balance in USDT')
    
    args = parser.parse_args()
    
    # Time step for simulation (1 hour)
    time_step = timedelta(hours=1)
    
    # Parse dates
    start_time = datetime.strptime(args.start_date, '%Y-%m-%d')
    end_time = datetime.strptime(args.end_date, '%Y-%m-%d')
    
    print("=" * 60)
    print("MARKET ORDER (DCA) STRATEGY - BACKTEST")
    print("=" * 60)
    print(f"Symbol:           {args.symbol}")
    print(f"Amount per Trade: {args.amount} USDT")
    print(f"Interval:         Every {args.interval_hours} hours")
    print(f"Start Date:       {args.start_date}")
    print(f"End Date:         {args.end_date}")
    print(f"Initial Balance:  {args.initial_balance} USDT")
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
    
    print(f"Running backtest with hourly intervals...")
    print()
    
    # Create strategy function with parameters
    def strategy_func(client, current_time):
        dca_strategy(
            client,
            current_time,
            args.symbol,
            args.amount,
            args.interval_hours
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
