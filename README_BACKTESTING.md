# Backtesting Guide

This guide explains how to test your trading strategies using historical data without making real API calls to Binance.

## Overview

The backtesting system consists of three main components:

1. **HistoricalDataLoader** - Loads and processes your CSV data
2. **MockBinanceClient** - Simulates Binance API responses
3. **BacktestEngine** - Runs your strategy through historical time

## Quick Start

### 1. Prepare Your Data

Make sure your historical data CSV is accessible. The system expects columns like:
- `Coin` - Symbol (e.g., BTCUSDT, ETHUSDT)
- `Execution Price` - Trade price
- `Size Tokens` - Trade size
- `Timestamp` or `Timestamp IST` - Time of trade

### 2. Run the Example

```bash
python examples/simple_backtest.py
```

### 3. Create Your Own Strategy

```python
from src.backtest import HistoricalDataLoader, BacktestEngine
from datetime import timedelta

def my_strategy(client, current_time):
    """
    Your trading strategy logic
    
    Args:
        client: MockBinanceClient instance
        current_time: Current simulation time
    """
    # Example: Get current price
    price = client.get_current_price('BTCUSDT')
    
    # Example: Check balance
    balance = client.get_account_balance()
    
    # Example: Place order
    if some_condition:
        client.place_market_order('BTCUSDT', 'BUY', 0.01)

# Load data
data_loader = HistoricalDataLoader('path/to/historical_data.csv')

# Create engine
engine = BacktestEngine(
    data_loader=data_loader,
    initial_balance=10000.0,
    time_step=timedelta(hours=1)
)

# Run backtest
stats = engine.run(strategy_func=my_strategy)

print(f"ROI: {stats['roi_percent']:.2f}%")
```

## Using Your Existing Trading Code

To backtest your existing trading logic:

### Option 1: Dependency Injection

Modify your code to accept a client parameter instead of creating one:

```python
# Before:
from src.binance_client import get_client

def my_trading_function():
    client = get_client()  # Gets real client
    # ... trading logic

# After:
def my_trading_function(client=None):
    if client is None:
        from src.binance_client import get_client
        client = get_client()  # Real client for production
    # ... trading logic (works with both real and mock client)
```

### Option 2: Strategy Wrapper

Wrap your existing code in a strategy function:

```python
def backtest_wrapper(client, current_time):
    # Import your existing trading module
    from src import market_orders
    
    # Temporarily replace the global client
    import src.binance_client as bc
    original_client = bc._client_instance
    bc._client_instance = client
    
    try:
        # Run your trading logic
        market_orders.place_market_order('BTCUSDT', 'BUY', 0.01)
    finally:
        # Restore original client
        bc._client_instance = original_client
```

## MockBinanceClient API

The mock client implements the same interface as the real `BinanceClient`:

### Available Methods

```python
# Price data
client.get_current_price(symbol)
client.futures_symbol_ticker(symbol)

# Account info
client.get_account_balance()
client.futures_account()

# Trading
client.place_market_order(symbol, side, quantity)
client.futures_create_order(**params)

# Configuration
client.set_leverage(symbol, leverage)
client.set_margin_type(symbol, margin_type)

# Backtesting specific
client.set_current_time(timestamp)  # Set simulation time
client.get_performance_stats()      # Get backtest results
```

## Advanced Features

### Custom Time Range

```python
from datetime import datetime

stats = engine.run(
    strategy_func=my_strategy,
    start_time=datetime(2024, 9, 1),
    end_time=datetime(2024, 10, 1)
)
```

### Different Time Steps

```python
from datetime import timedelta

# Minute-by-minute
engine = BacktestEngine(data_loader, time_step=timedelta(minutes=1))

# Daily
engine = BacktestEngine(data_loader, time_step=timedelta(days=1))
```

### Access OHLCV Data

```python
# In your strategy function
ohlcv = client.data_loader.get_ohlcv(
    symbol='BTCUSDT',
    start_time=current_time - timedelta(days=7),
    end_time=current_time,
    interval='1h'
)

# ohlcv contains: open, high, low, close, volume
```

## Performance Metrics

After running a backtest, you get:

```python
{
    'initial_balance': 10000.0,
    'final_balance': 12500.0,
    'total_pnl': 2500.0,
    'roi_percent': 25.0,
    'total_trades': 150,
    'open_positions': 2
}
```

## Tips for Effective Backtesting

1. **Start Simple** - Test with a basic strategy first
2. **Validate Data** - Check that your CSV data loads correctly
3. **Watch for Overfitting** - Don't optimize too much on historical data
4. **Consider Fees** - The mock client doesn't include trading fees by default
5. **Test Multiple Periods** - Run backtests on different time ranges
6. **Compare Strategies** - Test multiple approaches to find what works best

## Limitations

- No slippage simulation (orders execute at exact price)
- No order book depth consideration
- Simplified position tracking
- No funding rate simulation for futures
- No network latency simulation

## Next Steps

1. Implement your trading strategy
2. Run backtests on historical data
3. Analyze results and refine strategy
4. Test on different time periods
5. When confident, test on Binance testnet
6. Finally, deploy to production with small amounts

## Need Help?

- Check the example in `examples/simple_backtest.py`
- Review the mock client code in `src/backtest/mock_client.py`
- Look at your existing trading code in `src/market_orders.py` for reference
