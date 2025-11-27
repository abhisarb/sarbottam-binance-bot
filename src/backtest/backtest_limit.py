"""
Limit Order Strategy Backtest
Simulates placing a Limit Order that only fills when price hits a target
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


def limit_order_strategy(client, current_time, symbol, side, quantity, target_price, state):
    """
    Limit Order Strategy
    Simulates a Limit Order:
    - BUY: Fills if current_price <= target_price
    - SELL: Fills if current_price >= target_price
    """
    # Check if already filled
    if state.get('filled', False):
        return

    try:
        # Get current price
        ticker = client.futures_symbol_ticker(symbol=symbol)
        current_price = float(ticker['price'])
        
        # Check if limit condition is met
        should_execute = False
        
        if side == "BUY":
            # For BUY, price must drop to or below target
            if current_price <= target_price:
                should_execute = True
                logger.info(f"📉 Price {current_price} hit Buy Limit {target_price}")
                
        elif side == "SELL":
            # For SELL, price must rise to or above target
            if current_price >= target_price:
                should_execute = True
                logger.info(f"📈 Price {current_price} hit Sell Limit {target_price}")
        
        if should_execute:
            # Execute the order
            # In a real scenario, this would be a LIMIT order sitting in the book
            # In backtest, we execute it now because the price condition is met
            client.futures_create_order(
                symbol=symbol,
                side=side,
                type='LIMIT',
                quantity=quantity,
                price=target_price,
                timeInForce='GTC'
            )
            
            state['filled'] = True
            
    except Exception as e:
        # Ignore errors (e.g. insufficient balance)
        pass


def main():
    parser = argparse.ArgumentParser(description='Backtest Limit Order Strategy')
    parser.add_argument('symbol', help='Trading symbol (e.g., BTC)')
    parser.add_argument('side', choices=['BUY', 'SELL'], help='Order side')
    parser.add_argument('quantity', type=float, help='Quantity to trade')
    parser.add_argument('target_price', type=float, help='Limit Price')
    parser.add_argument('--start-date', required=True, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', required=True, help='End date (YYYY-MM-DD)')
    parser.add_argument('--initial-balance', type=float, default=10000.0, help='Initial balance in USDT')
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
    print("LIMIT ORDER STRATEGY - BACKTEST")
    print("=" * 60)
    print(f"Symbol:           {args.symbol}")
    print(f"Side:             {args.side}")
    print(f"Quantity:         {args.quantity}")
    print(f"Limit Price:      {args.target_price} USDT")
    print(f"Check Interval:   {interval_name}")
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
    
    # State to track if order is filled
    strategy_state = {'filled': False}
    
    # Create strategy function
    def strategy_func(client, current_time):
        limit_order_strategy(
            client,
            current_time,
            args.symbol,
            args.side,
            args.quantity,
            args.target_price,
            strategy_state
        )
    
    # Run backtest
    logger.info("Starting backtest...")
    stats = engine.run(
        strategy_func=strategy_func,
        start_time=start_time,
        end_time=end_time
    )
    
    if strategy_state['filled']:
        print("\n✅ Limit Order was FILLED during the period!")
    else:
        print("\n⚠️  Limit Order was NOT FILLED (Price did not reach target)")
    
    return stats


if __name__ == "__main__":
    main()
