"""
Simple backtesting example
Demonstrates how to backtest a basic trading strategy
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.backtest import HistoricalDataLoader, BacktestEngine
from src.logger import logger


def simple_strategy(client, current_time):
    """
    Simple example strategy: Buy and hold
    
    Args:
        client: Mock Binance client
        current_time: Current simulation time
    """
    # Get available symbols from the data
    symbols = client.data_loader.get_symbols()
    if not symbols:
        return
    
    # Use the first available symbol
    symbol = symbols[0]
    
    # Check if we have any positions
    if not client.positions:
        # Try to buy with 50% of balance
        balance = client.get_account_balance()
        if balance and balance > 100:
            price = client.get_current_price(symbol)
            if price:
                quantity = (balance * 0.5) / price
                quantity = round(quantity, 3)  # Round to 3 decimals
                
                logger.info(f"Buying {quantity} {symbol} at {price}")
                client.place_market_order(symbol, 'BUY', quantity)


def main():
    """Run backtest"""
    # Path to your historical data
    csv_path = Path(__file__).parent.parent / 'historic-data' / 'historical_data.csv'
    
    if not csv_path.exists():
        logger.error(f"Data file not found: {csv_path}")
        return
    
    # Load data
    logger.info("Loading historical data...")
    data_loader = HistoricalDataLoader(str(csv_path))
    
    # Get available symbols
    symbols = data_loader.get_symbols()
    logger.info(f"Available symbols: {symbols}")
    
    # Create backtest engine
    engine = BacktestEngine(
        data_loader=data_loader,
        initial_balance=10000.0,  # Start with 10,000 USDT
        time_step=timedelta(hours=1)  # Simulate hour by hour
    )
    
    # Run backtest
    # You can specify custom time range or use the full data range
    stats = engine.run(
        strategy_func=simple_strategy,
        # start_time=datetime(2024, 9, 1),  # Optional: specify start
        # end_time=datetime(2024, 10, 1)     # Optional: specify end
    )
    
    # Print results
    print("\n" + "=" * 60)
    print("BACKTEST RESULTS")
    print("=" * 60)
    print(f"Initial Balance: ${stats['initial_balance']:,.2f}")
    print(f"Final Balance:   ${stats['final_balance']:,.2f}")
    print(f"Total PnL:       ${stats['total_pnl']:,.2f}")
    print(f"ROI:             {stats['roi_percent']:.2f}%")
    print(f"Total Trades:    {stats['total_trades']}")
    print("=" * 60)


if __name__ == '__main__':
    main()
