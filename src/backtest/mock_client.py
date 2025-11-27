"""
Mock Binance client for backtesting
Simulates Binance API without making real calls
"""

from typing import Dict, Optional, List
from datetime import datetime
import logging

from .data_loader import HistoricalDataLoader

logger = logging.getLogger(__name__)


class MockBinanceClient:
    """
    Mock Binance client that simulates API responses using historical data
    Compatible with the real BinanceClient interface
    """
    
    def __init__(self, data_loader: HistoricalDataLoader, initial_balance: float = 10000.0):
        """
        Initialize mock client
        
        Args:
            data_loader: Historical data loader
            initial_balance: Starting USDT balance
        """
        self.data_loader = data_loader
        self.balance = initial_balance
        self.initial_balance = initial_balance
        self.positions: Dict[str, Dict] = {}  # symbol -> position info
        self.orders: List[Dict] = []
        self.order_id_counter = 1
        self.current_time: Optional[datetime] = None
        
        logger.info(f"Mock client initialized with {initial_balance} USDT")
    
    def set_current_time(self, timestamp: datetime):
        """Set the current simulation time"""
        self.current_time = timestamp
    
    def futures_ping(self):
        """Mock ping - always succeeds"""
        return {}
    
    def futures_account(self) -> Dict:
        """Mock account info"""
        return {
            'totalWalletBalance': str(self.balance),
            'availableBalance': str(self.balance),
            'totalUnrealizedProfit': '0'
        }
    
    def futures_exchange_info(self) -> Dict:
        """Mock exchange info"""
        symbols = self.data_loader.get_symbols()
        return {
            'symbols': [
                {
                    'symbol': symbol,
                    'status': 'TRADING',
                    'baseAsset': symbol[:-4],  # Remove 'USDT'
                    'quoteAsset': 'USDT',
                    'filters': []
                }
                for symbol in symbols
            ]
        }
    
    def futures_symbol_ticker(self, symbol: str) -> Dict:
        """Mock current price"""
        if self.current_time is None:
            raise ValueError("Current time not set. Call set_current_time() first")
        
        price = self.data_loader.get_price_at_time(symbol, self.current_time)
        if price is None:
            raise ValueError(f"No price data for {symbol} at {self.current_time}")
        
        return {'symbol': symbol, 'price': str(price)}
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current market price"""
        try:
            ticker = self.futures_symbol_ticker(symbol)
            return float(ticker['price'])
        except Exception as e:
            logger.error(f"Failed to get price: {e}")
            return None
    
    def get_account_balance(self) -> Optional[float]:
        """Get account balance"""
        return self.balance
    
    def set_leverage(self, symbol: str, leverage: int) -> bool:
        """Mock leverage setting"""
        logger.debug(f"Set leverage to {leverage}x for {symbol}")
        return True
    
    def set_margin_type(self, symbol: str, margin_type: str) -> bool:
        """Mock margin type setting"""
        logger.debug(f"Set margin type to {margin_type} for {symbol}")
        return True
    
    def futures_create_order(self, **params) -> Dict:
        """
        Mock order creation
        Simulates order execution at current market price
        """
        symbol = params['symbol']
        side = params['side']
        order_type = params['type']
        quantity = float(params['quantity'])
        
        # Get current price
        price = self.get_current_price(symbol)
        if price is None:
            raise ValueError(f"Cannot get price for {symbol}")
        
        # Calculate order value
        order_value = quantity * price
        
        # Check if we have enough balance
        if side == 'BUY' and order_value > self.balance:
            raise ValueError(f"Insufficient balance. Need {order_value}, have {self.balance}")
        
        # Execute order
        order_id = self.order_id_counter
        self.order_id_counter += 1
        
        order = {
            'orderId': order_id,
            'symbol': symbol,
            'side': side,
            'type': order_type,
            'quantity': str(quantity),
            'price': str(price),
            'avgPrice': str(price),
            'executedQty': str(quantity),
            'status': 'FILLED',
            'time': int(self.current_time.timestamp() * 1000) if self.current_time else 0
        }
        
        # Update balance and positions
        if side == 'BUY':
            self.balance -= order_value
            if symbol not in self.positions:
                self.positions[symbol] = {'quantity': 0, 'entry_price': 0}
            
            # Update position
            old_qty = self.positions[symbol]['quantity']
            old_price = self.positions[symbol]['entry_price']
            new_qty = old_qty + quantity
            new_price = ((old_qty * old_price) + (quantity * price)) / new_qty if new_qty > 0 else price
            
            self.positions[symbol] = {
                'quantity': new_qty,
                'entry_price': new_price
            }
        
        elif side == 'SELL':
            if symbol in self.positions and self.positions[symbol]['quantity'] >= quantity:
                # Close position
                entry_price = self.positions[symbol]['entry_price']
                pnl = (price - entry_price) * quantity
                self.balance += order_value + pnl
                
                self.positions[symbol]['quantity'] -= quantity
                if self.positions[symbol]['quantity'] == 0:
                    del self.positions[symbol]
            else:
                # Short position (not implemented in this simple version)
                self.balance += order_value
        
        self.orders.append(order)
        logger.info(f"Order executed: {side} {quantity} {symbol} @ {price}")
        
        return order
    
    def place_market_order(self, symbol: str, side: str, quantity: float) -> Optional[Dict]:
        """Place market order (compatible with real client)"""
        try:
            return self.futures_create_order(
                symbol=symbol,
                side=side,
                type='MARKET',
                quantity=quantity
            )
        except Exception as e:
            logger.error(f"Market order failed: {e}")
            return None
    
    def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict]:
        """Get open orders (always empty in this simple mock)"""
        return []
    
    def get_performance_stats(self) -> Dict:
        """Get backtesting performance statistics"""
        total_pnl = self.balance - self.initial_balance
        roi = (total_pnl / self.initial_balance) * 100
        
        return {
            'initial_balance': self.initial_balance,
            'final_balance': self.balance,
            'total_pnl': total_pnl,
            'roi_percent': roi,
            'total_trades': len(self.orders),
            'open_positions': len(self.positions)
        }
