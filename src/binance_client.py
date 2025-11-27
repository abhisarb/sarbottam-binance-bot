"""
Binance API client wrapper
Handles authentication and provides helper methods for Binance Futures API
"""

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException
from typing import Dict, Optional, List
import time

from .config import config
from .logger import logger, log_error


class BinanceClient:
    """Wrapper for Binance Futures API client"""
    
    def __init__(self):
        """Initialize Binance client with credentials from config"""
        # Validate configuration before use
        config.validate()
        
        api_key, api_secret = config.get_api_credentials()
        
        # Initialize client
        self.client = Client(api_key, api_secret, testnet=config.is_testnet())
        
        # Set to futures mode
        self.client.FUTURES_URL = config.base_url
        
        logger.info(f"Binance client initialized (Testnet: {config.is_testnet()})")
        
        # Test connection
        self._test_connection()
    
    def _test_connection(self):
        """Test API connection and authentication"""
        try:
            # Test connectivity
            self.client.futures_ping()
            logger.info("✓ Connection to Binance Futures API successful")
            
            # Test authentication
            account = self.client.futures_account()
            balance = float(account.get('totalWalletBalance', 0))
            logger.info(f"✓ Authentication successful. Wallet Balance: {balance} USDT")
            
        except BinanceAPIException as e:
            log_error(logger, e, "Failed to connect to Binance API")
            raise
        except Exception as e:
            log_error(logger, e, "Unexpected error during connection test")
            raise
    
    def get_symbol_info(self, symbol: str) -> Optional[Dict]:
        """
        Get symbol information including filters
        
        Args:
            symbol: Trading pair symbol
            
        Returns:
            Symbol info dict or None if not found
        """
        try:
            exchange_info = self.client.futures_exchange_info()
            for s in exchange_info['symbols']:
                if s['symbol'] == symbol:
                    return s
            logger.warning(f"Symbol {symbol} not found")
            return None
        except Exception as e:
            log_error(logger, e, f"Failed to get symbol info for {symbol}")
            return None
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """
        Get current market price for symbol
        
        Args:
            symbol: Trading pair symbol
            
        Returns:
            Current price or None if failed
        """
        try:
            ticker = self.client.futures_symbol_ticker(symbol=symbol)
            price = float(ticker['price'])
            logger.debug(f"Current price for {symbol}: {price}")
            return price
        except Exception as e:
            log_error(logger, e, f"Failed to get current price for {symbol}")
            return None
    
    def get_account_balance(self) -> Optional[float]:
        """
        Get account USDT balance
        
        Returns:
            Available USDT balance or None if failed
        """
        try:
            account = self.client.futures_account()
            balance = float(account.get('availableBalance', 0))
            return balance
        except Exception as e:
            log_error(logger, e, "Failed to get account balance")
            return None
    
    def set_leverage(self, symbol: str, leverage: int) -> bool:
        """
        Set leverage for symbol
        
        Args:
            symbol: Trading pair symbol
            leverage: Leverage value (1-125)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            result = self.client.futures_change_leverage(
                symbol=symbol,
                leverage=leverage
            )
            logger.info(f"Leverage set to {leverage}x for {symbol}")
            return True
        except BinanceAPIException as e:
            # Leverage might already be set, log as warning
            logger.warning(f"Leverage setting: {e.message}")
            return False
        except Exception as e:
            log_error(logger, e, f"Failed to set leverage for {symbol}")
            return False
    
    def set_margin_type(self, symbol: str, margin_type: str) -> bool:
        """
        Set margin type for symbol
        
        Args:
            symbol: Trading pair symbol
            margin_type: ISOLATED or CROSSED
            
        Returns:
            True if successful, False otherwise
        """
        try:
            result = self.client.futures_change_margin_type(
                symbol=symbol,
                marginType=margin_type
            )
            logger.info(f"Margin type set to {margin_type} for {symbol}")
            return True
        except BinanceAPIException as e:
            # Margin type might already be set
            if 'No need to change margin type' in str(e):
                logger.debug(f"Margin type already set to {margin_type} for {symbol}")
                return True
            logger.warning(f"Margin type setting: {e.message}")
            return False
        except Exception as e:
            log_error(logger, e, f"Failed to set margin type for {symbol}")
            return False
    
    def place_market_order(self, symbol: str, side: str, quantity: float) -> Optional[Dict]:
        """
        Place a market order
        
        Args:
            symbol: Trading pair symbol
            side: BUY or SELL
            quantity: Order quantity
            
        Returns:
            Order response dict or None if failed
        """
        try:
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type='MARKET',
                quantity=quantity
            )
            logger.info(f"Market order placed: {side} {quantity} {symbol}")
            return order
        except BinanceOrderException as e:
            log_error(logger, e, f"Order failed: {e.message}")
            return None
        except BinanceAPIException as e:
            log_error(logger, e, f"API error: {e.message}")
            return None
        except Exception as e:
            log_error(logger, e, "Unexpected error placing market order")
            return None
    
    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        time_in_force: str = 'GTC'
    ) -> Optional[Dict]:
        """
        Place a limit order
        
        Args:
            symbol: Trading pair symbol
            side: BUY or SELL
            quantity: Order quantity
            price: Limit price
            time_in_force: Time in force (GTC, IOC, FOK)
            
        Returns:
            Order response dict or None if failed
        """
        try:
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type='LIMIT',
                quantity=quantity,
                price=price,
                timeInForce=time_in_force
            )
            logger.info(f"Limit order placed: {side} {quantity} {symbol} @ {price}")
            return order
        except BinanceOrderException as e:
            log_error(logger, e, f"Order failed: {e.message}")
            return None
        except BinanceAPIException as e:
            log_error(logger, e, f"API error: {e.message}")
            return None
        except Exception as e:
            log_error(logger, e, "Unexpected error placing limit order")
            return None
    
    def place_stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        stop_price: float,
        limit_price: float,
        time_in_force: str = 'GTC'
    ) -> Optional[Dict]:
        """
        Place a stop-limit order
        
        NOTE: As of Dec 2, 2025, conditional orders migrate to Algo Service.
        This implementation uses a two-step approach for compatibility:
        1. Places a STOP_MARKET order that triggers at stop_price
        2. The triggered order executes as close to limit_price as possible
        
        For true stop-limit behavior post-migration, consider using
        the new /fapi/v1/algoOrder endpoints when available.
        
        Args:
            symbol: Trading pair symbol
            side: BUY or SELL
            quantity: Order quantity
            stop_price: Stop trigger price
            limit_price: Limit order price (used as reference)
            time_in_force: Time in force
            
        Returns:
            Order response dict or None if failed
        """
        try:
            # Use STOP_MARKET with workingType for better compatibility
            # This will work both before and after the Dec 2, 2025 migration
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type='STOP_MARKET',
                quantity=quantity,
                stopPrice=stop_price,
                workingType='CONTRACT_PRICE'  # Trigger based on contract price
            )
            logger.info(
                f"Stop-market order placed: {side} {quantity} {symbol} "
                f"@ stop={stop_price} (will execute at market price when triggered)"
            )
            logger.warning(
                f"Note: This executes as STOP_MARKET (not STOP_LIMIT). "
                f"Limit price {limit_price} is for reference only."
            )
            return order
        except BinanceOrderException as e:
            log_error(logger, e, f"Order failed: {e.message}")
            return None
        except BinanceAPIException as e:
            log_error(logger, e, f"API error: {e.message}")
            return None
        except Exception as e:
            log_error(logger, e, "Unexpected error placing stop order")
            return None
    
    def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict]:
        """
        Get open orders
        
        Args:
            symbol: Optional symbol filter
            
        Returns:
            List of open orders
        """
        try:
            if symbol:
                orders = self.client.futures_get_open_orders(symbol=symbol)
            else:
                orders = self.client.futures_get_open_orders()
            return orders
        except Exception as e:
            log_error(logger, e, "Failed to get open orders")
            return []
    
    def cancel_order(self, symbol: str, order_id: int) -> bool:
        """
        Cancel an order
        
        Args:
            symbol: Trading pair symbol
            order_id: Order ID to cancel
            
        Returns:
            True if successful, False otherwise
        """
        try:
            result = self.client.futures_cancel_order(
                symbol=symbol,
                orderId=order_id
            )
            logger.info(f"Order {order_id} cancelled for {symbol}")
            return True
        except Exception as e:
            log_error(logger, e, f"Failed to cancel order {order_id}")
            return False
    
    def get_order_status(self, symbol: str, order_id: int) -> Optional[Dict]:
        """
        Get order status
        
        Args:
            symbol: Trading pair symbol
            order_id: Order ID
            
        Returns:
            Order info dict or None if failed
        """
        try:
            order = self.client.futures_get_order(
                symbol=symbol,
                orderId=order_id
            )
            return order
        except Exception as e:
            log_error(logger, e, f"Failed to get order status for {order_id}")
            return None


# Global client instance (initialized on first import)
_client_instance: Optional[BinanceClient] = None


def get_client() -> BinanceClient:
    """Get or create global Binance client instance"""
    global _client_instance
    if _client_instance is None:
        _client_instance = BinanceClient()
    return _client_instance
