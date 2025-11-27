"""
Stop-Limit Order Strategy Backtest
Simulates a Stop-Limit Order:
1. Waits for price to hit 'Stop Price' (Trigger)
2. Places a 'Limit Order' at 'Limit Price'
3. Waits for Limit Order to fill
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


def stop_limit_strategy(client, current_time, symbol, side, quantity, stop_price, limit_price, state):
    """
    Stop-Limit Strategy Logic
    """
    # Check if already filled
    if state.get('filled', False):
        return

    try:
        # Get current price
        ticker = client.futures_symbol_ticker(symbol=symbol)
        current_price = float(ticker['price'])
        
        # ---------------------------------------------------------
        # STEP 1: Check Stop Trigger
        # ---------------------------------------------------------
        if not state.get('triggered', False):
            triggered = False
            
            if side == "BUY":
                # Buy Stop: Trigger when price rises TO or ABOVE stop price (Breakout)
                if current_price >= stop_price:
                    triggered = True
                    logger.info(f"🔔 STOP TRIGGERED! Price {current_price} >= Stop {stop_price}")
                    
            elif side == "SELL":
                # Sell Stop: Trigger when price falls TO or BELOW stop price (Stop Loss)
                if current_price <= stop_price:
                    triggered = True
                    logger.info(f"🔔 STOP TRIGGERED! Price {current_price} <= Stop {stop_price}")
            
            if triggered:
                state['triggered'] = True
                logger.info(f"➡️  Placing LIMIT {side} Order at {limit_price}")
                # In real life, the order is now live on the book
                
        # ---------------------------------------------------------
        # STEP 2: Check Limit Fill (Only if triggered)
        # ---------------------------------------------------------
        if state.get('triggered', False):
            should_fill = False
            
            if side == "BUY":
                # Limit Buy: Fills if price drops TO or BELOW limit price
                if current_price <= limit_price:
                    should_fill = True
                    logger.info(f"📉 Price {current_price} hit Limit Buy {limit_price}")
                    
            elif side == "SELL":
                # Limit Sell: Fills if price rises TO or ABOVE limit price
                if current_price >= limit_price:
                    should_fill = True
                    logger.info(f"📈 Price {current_price} hit Limit Sell {limit_price}")
            
            if should_fill:
                client.futures_create_order(
                    symbol=symbol,
                    side=side,
                    type='LIMIT',
                    quantity=quantity,
                    price=limit_price,
                    timeInForce='GTC'
                )
                state['filled'] = True
                logger.info("✅ Stop-Limit Order FILLED")

    except Exception as e:
        pass


def main():
    parser = argparse.ArgumentParser(description='Backtest Stop-Limit Order Strategy')
    parser.add_argument('symbol', help='Trading symbol (e.g., BTC)')
    parser.add_argument('side', choices=['BUY', 'SELL'], help='Order side')
    parser.add_argument('quantity', type=float, help='Quantity')
    parser.add_argument('stop_price', type=float, help='Stop Trigger Price')
    parser.add_argument('limit_price', type=float, help='Limit Execution Price')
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
    print("STOP-LIMIT ORDER STRATEGY - BACKTEST")
    print("=" * 60)
    print(f"Symbol:           {args.symbol}")
    print(f"Side:             {args.side}")
    print(f"Quantity:         {args.quantity}")
    print(f"Stop Price:       {args.stop_price} USDT (Trigger)")
    print(f"Limit Price:      {args.limit_price} USDT (Execution)")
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
    strategy_state = {'triggered': False, 'filled': False}
    
    # Create strategy function
    def strategy_func(client, current_time):
        stop_limit_strategy(
            client,
            current_time,
            args.symbol,
            args.side,
            args.quantity,
            args.stop_price,
            args.limit_price,
            strategy_state
        )
    
    # Run backtest
    stats = engine.run(
        strategy_func=strategy_func,
        start_time=start_time,
        end_time=end_time
    )
    
    print("\n" + "="*60)
    if strategy_state['filled']:
        print("✅ Order Status: FILLED")
    elif strategy_state['triggered']:
        print("⚠️  Order Status: TRIGGERED but NOT FILLED")
    else:
        print("❌ Order Status: NOT TRIGGERED")
    print("="*60)
    
    return stats


if __name__ == "__main__":
    main()
