# Screenshot Capture Guide for Report

This guide explains how to capture all the screenshots needed for the `report.md` file.

## Prerequisites

1. Ensure `USE_TESTNET=true` in your `.env` file
2. Have testnet API credentials configured
3. Have some test USDT balance in your testnet account
4. Use a screenshot tool (Windows: Win+Shift+S, or Snipping Tool)

## Screenshot List

### 1. Market Order Execution
**File**: `screenshots/market_order_success.png`

**Steps**:
1. Open terminal in the binance-bot directory
2. Run: `python src/market_orders.py BTCUSDT BUY 0.001`
3. Wait for execution
4. Capture screenshot showing:
   - Command you ran
   - Order parameters displayed
   - Current price
   - Estimated cost
   - Success message with Order ID
   - Order status (FILLED)

**What to capture**: Full terminal window with all output

---

### 2. Limit Order Execution
**File**: `screenshots/limit_order_success.png`

**Steps**:
1. Run: `python src/limit_orders.py BTCUSDT BUY 0.001 40000 GTC`
2. Capture screenshot showing:
   - Command you ran
   - Order parameters (symbol, side, quantity, price, time-in-force)
   - Order placement confirmation
   - Order ID
   - Status

**What to capture**: Full terminal output

---

### 3. Stop-Limit Order
**File**: `screenshots/stop_limit_order.png`

**Steps**:
1. Run: `python src/advanced/stop_limit.py BTCUSDT SELL 0.001 48000 48500`
   - For SELL: stop price (48000) must be <= limit price (48500)
2. Capture screenshot showing:
   - Stop price (48000)
   - Limit price (48500)
   - Order placement confirmation
   - Order ID
   - Note about STOP_MARKET execution

**What to capture**: Full terminal output

---

### 4. OCO Order
**File**: `screenshots/oco_order.png`

**Steps**:
1. Run: `python src/advanced/oco.py BTCUSDT SELL 0.001 60000 45000 44500`
2. Capture screenshot showing:
   - Take-profit price (60000)
   - Stop-loss trigger price (45000)
   - Stop-loss limit price (44500)
   - Both order IDs (limit order and stop order)
   - Confirmation messages

**What to capture**: Full terminal output showing both orders

---

### 5. TWAP Execution
**File**: `screenshots/twap_execution.png`

**Steps**:
1. Run: `python src/advanced/twap.py BTCUSDT BUY 0.01 10 5`
   - This will buy 0.01 BTC over 10 minutes in 5 orders
2. Capture screenshot showing:
   - Total quantity and split details
   - Progress indicators (Order 1/5, 2/5, etc.)
   - Each order confirmation
   - Wait time between orders
   - Final summary

**What to capture**: Full terminal showing the progression

**Note**: This takes 10 minutes to complete. You can use smaller duration for testing.

---

### 6. Grid Trading Setup
**File**: `screenshots/grid_trading.png`

**Steps**:
1. Run: `python src/advanced/grid.py BTCUSDT 45000 55000 10 0.001`
2. Capture screenshot showing:
   - Grid parameters (lower: 45000, upper: 55000, levels: 10)
   - Grid level calculations
   - Buy orders placed (with prices)
   - Sell orders placed (with prices)
   - Grid summary
   - Total orders placed

**What to capture**: Full terminal output with all grid levels

---

### 7. Validation Error
**File**: `screenshots/validation_error.png`

**Steps**:
1. Run with invalid input: `python src/market_orders.py INVALID BUY 0.01`
2. Capture screenshot showing:
   - The invalid command
   - Red error message
   - Validation failure explanation
   - Helpful error message

**What to capture**: Terminal showing the error in red

**Alternative errors to capture**:
- Negative quantity: `python src/market_orders.py BTCUSDT BUY -0.01`
- Invalid side: `python src/market_orders.py BTCUSDT INVALID 0.01`

---

### 8. Testnet Dashboard
**File**: `screenshots/testnet_orders.png`

**Steps**:
1. Login to https://testnet.binancefuture.com/
2. Navigate to "Orders" → "Order History"
3. Capture screenshot showing:
   - Multiple successful orders
   - Different order types (Market, Limit, Stop)
   - Order IDs matching your bot logs
   - Timestamps
   - Status (Filled)

**What to capture**: Browser window showing order history table

---

### 9. Bot Log File
**File**: `screenshots/bot_log.png`

**Steps**:
1. Open `bot.log` in a text editor (VS Code, Notepad++, etc.)
2. Find a section showing a complete order flow
3. Capture screenshot showing:
   - Timestamps
   - Order request details
   - Order response details
   - Success confirmation
   - Structured format

**What to capture**: Text editor window showing ~20-30 lines of log

**Good section to capture**: Any market or limit order execution

---

### 10. Backtest Results
**File**: `screenshots/backtest_results.png`

**Steps**:
1. Run: `python examples/simple_backtest.py`
2. Wait for completion (may take a few minutes)
3. Capture screenshot showing:
   - "Loading historical data..." message
   - Available symbols
   - Backtest progress
   - Final results:
     - Initial Balance
     - Final Balance
     - Total PnL
     - ROI percentage
     - Total Trades

**What to capture**: Terminal showing the complete backtest output

---

## Tips for Good Screenshots

1. **Use full terminal window** - Don't crop too much
2. **Ensure text is readable** - Use appropriate terminal font size
3. **Include the command** - Show what you ran
4. **Capture complete output** - Don't cut off important information
5. **Use consistent terminal theme** - Preferably dark theme for readability
6. **Save as PNG** - Better quality than JPG for text

## Creating the Screenshots Directory

Before capturing, create the directory:

```bash
mkdir screenshots
```

Or on Windows:
```powershell
New-Item -ItemType Directory -Path screenshots
```

## After Capturing Screenshots

Once you have all screenshots:

1. Place them in the `screenshots/` folder
2. Update `report.md` to reference the actual images:
   - Replace `<!-- SCREENSHOT PLACEHOLDER X: ... -->` 
   - With: `![Description](screenshots/filename.png)`

Example:
```markdown
<!-- Before -->
<!-- SCREENSHOT PLACEHOLDER 1: Market Order Execution -->

<!-- After -->
![Market Order Execution](screenshots/market_order_success.png)
```

## Converting to PDF

Once `report.md` is complete with screenshots:

### Option 1: Using VS Code
1. Install "Markdown PDF" extension
2. Open `report.md`
3. Right-click → "Markdown PDF: Export (pdf)"

### Option 2: Using Pandoc
```bash
pandoc report.md -o report.pdf --pdf-engine=xelatex
```

### Option 3: Using Online Tools
1. Go to https://www.markdowntopdf.com/
2. Upload `report.md` and screenshots
3. Download generated PDF

### Option 4: Using Python
```bash
pip install markdown-pdf
md-to-pdf report.md
```

## Quick Test Commands

Run these in sequence to generate all screenshots quickly:

```bash
# 1. Market Order
python src/market_orders.py BTCUSDT BUY 0.001

# 2. Limit Order
python src/limit_orders.py BTCUSDT BUY 0.001 40000 GTC

# 3. Stop-Limit (SELL: stop price must be <= limit price)
python src/advanced/stop_limit.py BTCUSDT SELL 0.001 48000 48500

# 4. OCO
python src/advanced/oco.py BTCUSDT SELL 0.001 60000 45000 44500

# 5. TWAP (takes 5 minutes)
python src/advanced/twap.py BTCUSDT BUY 0.005 5 5

# 6. Grid
python src/advanced/grid.py BTCUSDT 45000 55000 10 0.001

# 7. Validation Error
python src/market_orders.py INVALID BUY 0.01

# 10. Backtest
python examples/simple_backtest.py
```

## Checklist

- [ ] Create `screenshots/` directory
- [ ] Screenshot 1: Market Order
- [ ] Screenshot 2: Limit Order
- [ ] Screenshot 3: Stop-Limit Order
- [ ] Screenshot 4: OCO Order
- [ ] Screenshot 5: TWAP Execution
- [ ] Screenshot 6: Grid Trading
- [ ] Screenshot 7: Validation Error
- [ ] Screenshot 8: Testnet Dashboard
- [ ] Screenshot 9: Bot Log
- [ ] Screenshot 10: Backtest Results
- [ ] Update report.md with actual image references
- [ ] Convert report.md to report.pdf
- [ ] Verify all images appear in PDF

---

**Estimated Time**: 30-45 minutes (including TWAP wait time)

**Note**: You can capture screenshots in any order. The TWAP screenshot takes the longest due to the time delays between orders.
