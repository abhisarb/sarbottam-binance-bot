# On-Chain DEX Trading Bot with TWAP Execution (EVM + Solidity)

A comprehensive trading bot for Binance USDT-M Futures and EVM Decentralized Exchanges (DEXs).

## Blockchain Integration

This project includes an on-chain execution layer implemented in Solidity.
The bot interacts with EVM-based testnets, executing swaps on Uniswap-style AMMs via a deployed smart contract (`TWAPExecutor`).
The system is tested using Foundry unit tests and Echidna-based invariant tests.

## 🚀 Features

### Core Orders (Mandatory)
- ✅ **Market Orders** - Immediate execution at current market price
- ✅ **Limit Orders** - Execute at specified price or better

### Advanced Orders (Bonus)
- ✅ **Stop-Limit Orders** - Trigger limit order when stop price is reached
- ✅ **OCO (One-Cancels-the-Other)** - Simultaneous take-profit and stop-loss
- ✅ **TWAP (Time-Weighted Average Price)** - Split large orders over time
- ✅ **Grid Trading** - Automated buy-low/sell-high within price range

### Additional Features
- 🔒 **Testnet Support** - Safe testing environment
- 📝 **Comprehensive Logging** - Structured logs with timestamps
- ✅ **Input Validation** - Validates all parameters before execution
- 🎨 **Colored Console Output** - Easy-to-read terminal interface
- ⚙️ **Configurable** - Environment-based configuration

## 📋 Prerequisites

- **Python 3.8+** installed on your system
- **Binance Account** (or Testnet account for testing)
- **API Credentials** from Binance

## 🛠️ Installation

### 1. Clone or Extract the Project

```bash
cd C:\abhijeet\myproject\binance-bot
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API Credentials

Copy the example environment file:

```bash
copy .env.example .env
```

Edit `.env` file with your API credentials:

```env
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
USE_TESTNET=true
DEFAULT_LEVERAGE=10
MARGIN_TYPE=ISOLATED
```

### 4. Get API Credentials

**For Testnet (Recommended for Testing):**
1. Visit [Binance Futures Testnet](https://testnet.binancefuture.com/)
2. Login with GitHub or Google
3. Generate API Key and Secret
4. Copy to `.env` file

**For Production:**
1. Login to [Binance](https://www.binance.com/)
2. Go to API Management
3. Create new API key
4. Enable Futures trading
5. Set IP restrictions (recommended)
6. Copy to `.env` file and set `USE_TESTNET=false`

## 📖 Usage

### Market Orders

Execute immediate buy/sell at current market price.

```bash
python src/market_orders.py BTCUSDT BUY 0.01
python src/market_orders.py ETHUSDT SELL 0.1
```

**Arguments:**
- `SYMBOL` - Trading pair (e.g., BTCUSDT, ETHUSDT)
- `SIDE` - BUY or SELL
- `QUANTITY` - Amount to trade

### Limit Orders

Place orders at specified limit price.

```bash
python src/limit_orders.py BTCUSDT BUY 0.01 50000
python src/limit_orders.py ETHUSDT SELL 0.1 3000 GTC
```

**Arguments:**
- `SYMBOL` - Trading pair
- `SIDE` - BUY or SELL
- `QUANTITY` - Amount to trade
- `PRICE` - Limit price in USDT
- `TIME_IN_FORCE` - (Optional) GTC, IOC, or FOK (default: GTC)

### Stop-Limit Orders

Trigger limit order when stop price is reached.

```bash
# Stop-loss: Sell if price drops to 49000, execute at 48500
python src/advanced/stop_limit.py BTCUSDT SELL 0.01 49000 48500

# Stop-limit buy: Buy if price rises to 2900, execute at 2910
python src/advanced/stop_limit.py ETHUSDT BUY 0.1 2900 2910
```

**Arguments:**
- `SYMBOL` - Trading pair
- `SIDE` - BUY or SELL
- `QUANTITY` - Amount to trade
- `STOP_PRICE` - Price that triggers the order
- `LIMIT_PRICE` - Limit price once triggered
- `TIME_IN_FORCE` - (Optional) GTC, IOC, or FOK

**Use Cases:**
- Stop-loss protection
- Breakout trading strategies

### OCO (One-Cancels-the-Other) Orders

Place take-profit and stop-loss simultaneously.

```bash
# Close long: TP at 55000, SL at 48000
python src/advanced/oco.py BTCUSDT SELL 0.01 55000 48000 47500

# Close short: TP at 2800, SL at 3200
python src/advanced/oco.py ETHUSDT BUY 0.1 2800 3200 3250
```

**Arguments:**
- `SYMBOL` - Trading pair
- `SIDE` - SELL (close long) or BUY (close short)
- `QUANTITY` - Amount to trade
- `TP_PRICE` - Take-profit limit price
- `STOP_PRICE` - Stop-loss trigger price
- `STOP_LIMIT_PRICE` - Stop-loss limit price

**Note:** Binance Futures doesn't have native OCO. You need to manually cancel the other order when one fills.

### TWAP (Time-Weighted Average Price)

Split large orders into smaller chunks over time.

```bash
# Buy 1.0 BTC over 60 minutes in 10 orders
python src/advanced/twap.py BTCUSDT BUY 1.0 60 10

# Sell 5.0 ETH over 30 minutes in 6 orders
python src/advanced/twap.py ETHUSDT SELL 5.0 30 6
```

**Arguments:**
- `SYMBOL` - Trading pair
- `SIDE` - BUY or SELL
- `TOTAL_QTY` - Total quantity to trade
- `DURATION_MIN` - Duration in minutes (max 1440)
- `NUM_ORDERS` - Number of orders to split into (2-100)

**Benefits:**
- Reduces market impact
- Better average execution price
- Spreads execution risk over time

### Grid Trading Strategy

Automated buy-low/sell-high within a price range.

```bash
# BTC grid between 48000-52000 with 10 levels
python src/advanced/grid.py BTCUSDT 48000 52000 10 0.01

# ETH grid between 2800-3200 with 8 levels
python src/advanced/grid.py ETHUSDT 2800 3200 8 0.05
```

**Arguments:**
- `SYMBOL` - Trading pair
- `LOWER_PRICE` - Lower bound of grid in USDT
- `UPPER_PRICE` - Upper bound of grid in USDT
- `GRID_LEVELS` - Number of grid levels (2-100)
- `QTY_PER_GRID` - Quantity per grid level

**How It Works:**
- Places BUY orders below current price
- Places SELL orders above current price
- Profits from price oscillations within range
- Best for ranging/sideways markets

## 📁 Project Structure

```
binance-bot/
├── src/
│   ├── __init__.py
│   ├── config.py              # Configuration management
│   ├── logger.py              # Logging setup
│   ├── binance_client.py      # Binance API wrapper
│   ├── validators.py          # Input validation utilities
│   ├── market_orders.py       # Market order implementation
│   ├── limit_orders.py        # Limit order implementation
│   └── advanced/
│       ├── __init__.py
│       ├── stop_limit.py      # Stop-Limit orders
│       ├── oco.py             # OCO orders
│       ├── twap.py            # TWAP strategy
│       └── grid.py            # Grid trading strategy
├── tests/
│   ├── __init__.py
│   └── test_validators.py     # Unit tests
├── .env.example               # Example environment variables
├── .env                       # Your API credentials (create this)
├── .gitignore                 # Git ignore file
├── requirements.txt           # Python dependencies
├── README.md                  # This file
└── bot.log                    # Log file (auto-generated)
```

## 📊 Logging

All operations are logged to `bot.log` with the following information:

- **Timestamps** - Precise timing of all events
- **Order Requests** - Complete order parameters
- **Order Responses** - API responses with order IDs
- **Errors** - Detailed error messages and stack traces
- **Validation** - Input validation results

**Example log entry:**

```
2025-11-26 10:30:15 | INFO     | binance_bot | place_market_order:45 | Placing market order...
2025-11-26 10:30:15 | INFO     | binance_bot | place_market_order:52 | ============================================================
2025-11-26 10:30:15 | INFO     | binance_bot | place_market_order:53 | ORDER REQUEST: MARKET
2025-11-26 10:30:15 | INFO     | binance_bot | place_market_order:54 | ============================================================
2025-11-26 10:30:15 | INFO     | binance_bot | place_market_order:56 |   symbol: BTCUSDT
2025-11-26 10:30:15 | INFO     | binance_bot | place_market_order:56 |   side: BUY
2025-11-26 10:30:15 | INFO     | binance_bot | place_market_order:56 |   quantity: 0.01
```

## 🧪 Testing

### Run Unit Tests

```bash
pytest tests/ -v
```

### Test on Testnet

1. Ensure `USE_TESTNET=true` in `.env`
2. Get testnet API credentials
3. Run any order command
4. Verify in [Binance Testnet UI](https://testnet.binancefuture.com/)

### Test Validation

Test with invalid inputs to verify validation:

```bash
# Invalid symbol
python src/market_orders.py INVALID BUY 0.01

# Negative quantity
python src/limit_orders.py BTCUSDT BUY -0.01 50000

# Invalid side
python src/market_orders.py BTCUSDT INVALID 0.01
```

## ⚠️ Safety Features

- **Testnet by Default** - Safe testing environment
- **Input Validation** - All parameters validated before API calls
- **Confirmation Prompts** - Production mode requires explicit confirmation
- **Error Handling** - Graceful error handling with detailed messages
- **Rate Limiting** - Built-in delays to avoid API rate limits

## 🔧 Troubleshooting

### API Connection Errors

**Error:** `Invalid API key`
- Verify API key and secret in `.env`
- Ensure no extra spaces or quotes
- Check if using testnet credentials with `USE_TESTNET=true`

**Error:** `Signature verification failed`
- Check system time is synchronized
- Verify API secret is correct

### Order Placement Errors

**Error:** `Insufficient balance`
- Check account balance
- Reduce order quantity
- On testnet, request test funds

**Error:** `Invalid symbol`
- Ensure symbol ends with USDT (e.g., BTCUSDT)
- Check symbol exists on Binance Futures

**Error:** `Quantity too small`
- Increase order quantity
- Check minimum order size for symbol

### Validation Errors

All validation errors include helpful messages explaining the issue and how to fix it.

## 📚 Resources

- [Binance Futures API Documentation](https://binance-docs.github.io/apidocs/futures/en/)
- [Binance Futures Testnet](https://testnet.binancefuture.com/)
- [python-binance Library](https://python-binance.readthedocs.io/)

## 🤝 Support

For issues or questions:
1. Check the troubleshooting section
2. Review `bot.log` for detailed error messages
3. Verify API credentials and configuration
4. Test on testnet first

## ⚖️ Disclaimer

**This bot is for educational purposes. Trading cryptocurrencies involves significant risk. Always:**
- Test thoroughly on testnet before using real funds
- Start with small amounts
- Never invest more than you can afford to lose
- Understand the risks of leveraged trading
- Monitor your positions actively

## 📄 License

This project is provided as-is for educational purposes.

---

**Happy Trading! 🚀**
