"""
Unit tests for validators module
Tests all validation functions with valid and invalid inputs
"""

import pytest
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.validators import (
    validate_symbol,
    validate_side,
    validate_quantity,
    validate_price,
    validate_stop_limit_prices,
    validate_oco_prices,
    validate_grid_params,
    validate_twap_params,
    ValidationError
)


class TestValidateSymbol:
    """Test symbol validation"""
    
    def test_valid_symbols(self):
        """Test valid symbol formats"""
        assert validate_symbol('BTCUSDT') == 'BTCUSDT'
        assert validate_symbol('ETHUSDT') == 'ETHUSDT'
        assert validate_symbol('btcusdt') == 'BTCUSDT'  # lowercase converted
        assert validate_symbol('BnBUSDT') == 'BNBUSDT'
    
    def test_invalid_symbols(self):
        """Test invalid symbol formats"""
        with pytest.raises(ValidationError, match="cannot be empty"):
            validate_symbol('')
        
        with pytest.raises(ValidationError, match="Invalid symbol format"):
            validate_symbol('BTC-USDT')
        
        with pytest.raises(ValidationError, match="should end with 'USDT'"):
            validate_symbol('BTCUSD')
        
        with pytest.raises(ValidationError, match="should end with 'USDT'"):
            validate_symbol('ETHBTC')


class TestValidateSide:
    """Test order side validation"""
    
    def test_valid_sides(self):
        """Test valid order sides"""
        assert validate_side('BUY') == 'BUY'
        assert validate_side('SELL') == 'SELL'
        assert validate_side('buy') == 'BUY'
        assert validate_side('sell') == 'SELL'
    
    def test_invalid_sides(self):
        """Test invalid order sides"""
        with pytest.raises(ValidationError, match="cannot be empty"):
            validate_side('')
        
        with pytest.raises(ValidationError, match="Invalid order side"):
            validate_side('LONG')
        
        with pytest.raises(ValidationError, match="Invalid order side"):
            validate_side('SHORT')


class TestValidateQuantity:
    """Test quantity validation"""
    
    def test_valid_quantities(self):
        """Test valid quantities"""
        assert validate_quantity(0.01) == 0.01
        assert validate_quantity('0.1') == 0.1
        assert validate_quantity(1.5) == 1.5
        assert validate_quantity('100') == 100.0
    
    def test_invalid_quantities(self):
        """Test invalid quantities"""
        with pytest.raises(ValidationError, match="must be positive"):
            validate_quantity(0)
        
        with pytest.raises(ValidationError, match="must be positive"):
            validate_quantity(-0.01)
        
        with pytest.raises(ValidationError, match="Invalid quantity"):
            validate_quantity('abc')
    
    def test_minimum_quantity(self):
        """Test minimum quantity validation"""
        assert validate_quantity(0.1, min_qty=0.01) == 0.1
        
        with pytest.raises(ValidationError, match="below minimum"):
            validate_quantity(0.001, min_qty=0.01)


class TestValidatePrice:
    """Test price validation"""
    
    def test_valid_prices(self):
        """Test valid prices"""
        assert validate_price(50000) == 50000.0
        assert validate_price('3000.5') == 3000.5
        assert validate_price(0.01) == 0.01
    
    def test_invalid_prices(self):
        """Test invalid prices"""
        with pytest.raises(ValidationError, match="must be positive"):
            validate_price(0)
        
        with pytest.raises(ValidationError, match="must be positive"):
            validate_price(-100)
        
        with pytest.raises(ValidationError, match="Invalid price"):
            validate_price('invalid')
    
    def test_allow_zero(self):
        """Test allowing zero price"""
        assert validate_price(0, allow_zero=True) == 0.0
        
        with pytest.raises(ValidationError, match="cannot be negative"):
            validate_price(-1, allow_zero=True)


class TestValidateStopLimitPrices:
    """Test stop-limit price validation"""
    
    def test_valid_sell_stop_limit(self):
        """Test valid SELL stop-limit prices"""
        # For SELL: stop <= limit
        stop, limit = validate_stop_limit_prices(48000, 48500, 'SELL')
        assert stop == 48000
        assert limit == 48500
        
        # Equal prices allowed
        stop, limit = validate_stop_limit_prices(50000, 50000, 'SELL')
        assert stop == 50000
        assert limit == 50000
    
    def test_valid_buy_stop_limit(self):
        """Test valid BUY stop-limit prices"""
        # For BUY: stop >= limit
        stop, limit = validate_stop_limit_prices(52000, 51500, 'BUY')
        assert stop == 52000
        assert limit == 51500
    
    def test_invalid_stop_limit_prices(self):
        """Test invalid stop-limit price combinations"""
        # SELL: stop > limit (invalid)
        with pytest.raises(ValidationError, match="should be <="):
            validate_stop_limit_prices(50000, 49000, 'SELL')
        
        # BUY: stop < limit (invalid)
        with pytest.raises(ValidationError, match="should be >="):
            validate_stop_limit_prices(49000, 50000, 'BUY')


class TestValidateOCOPrices:
    """Test OCO price validation"""
    
    def test_valid_sell_oco(self):
        """Test valid SELL OCO prices"""
        # SELL: tp > stop, stop_limit <= stop
        tp, stop, stop_limit = validate_oco_prices(
            'SELL', 55000, 48000, 47500, 50000
        )
        assert tp == 55000
        assert stop == 48000
        assert stop_limit == 47500
    
    def test_valid_buy_oco(self):
        """Test valid BUY OCO prices"""
        # BUY: tp < stop, stop_limit >= stop
        tp, stop, stop_limit = validate_oco_prices(
            'BUY', 2800, 3200, 3250, 3000
        )
        assert tp == 2800
        assert stop == 3200
        assert stop_limit == 3250
    
    def test_invalid_oco_prices(self):
        """Test invalid OCO price combinations"""
        # SELL: tp <= stop (invalid)
        with pytest.raises(ValidationError, match="must be >"):
            validate_oco_prices('SELL', 48000, 50000, 49500)
        
        # BUY: tp >= stop (invalid)
        with pytest.raises(ValidationError, match="must be <"):
            validate_oco_prices('BUY', 3200, 3000, 3050)


class TestValidateGridParams:
    """Test grid parameter validation"""
    
    def test_valid_grid_params(self):
        """Test valid grid parameters"""
        lower, upper, levels, qty = validate_grid_params(
            48000, 52000, 10, 0.01
        )
        assert lower == 48000
        assert upper == 52000
        assert levels == 10
        assert qty == 0.01
    
    def test_invalid_grid_params(self):
        """Test invalid grid parameters"""
        # Lower >= upper
        with pytest.raises(ValidationError, match="must be <"):
            validate_grid_params(52000, 48000, 10, 0.01)
        
        # Too few levels
        with pytest.raises(ValidationError, match="must be >= 2"):
            validate_grid_params(48000, 52000, 1, 0.01)
        
        # Too many levels
        with pytest.raises(ValidationError, match="Maximum is 100"):
            validate_grid_params(48000, 52000, 101, 0.01)
        
        # Invalid quantity
        with pytest.raises(ValidationError, match="must be positive"):
            validate_grid_params(48000, 52000, 10, 0)


class TestValidateTWAPParams:
    """Test TWAP parameter validation"""
    
    def test_valid_twap_params(self):
        """Test valid TWAP parameters"""
        qty, duration, num = validate_twap_params(1.0, 60, 10)
        assert qty == 1.0
        assert duration == 60
        assert num == 10
    
    def test_invalid_twap_params(self):
        """Test invalid TWAP parameters"""
        # Invalid quantity
        with pytest.raises(ValidationError, match="must be positive"):
            validate_twap_params(0, 60, 10)
        
        # Invalid duration
        with pytest.raises(ValidationError, match="must be positive"):
            validate_twap_params(1.0, 0, 10)
        
        # Duration too long
        with pytest.raises(ValidationError, match="Maximum is 1440"):
            validate_twap_params(1.0, 2000, 10)
        
        # Too few orders
        with pytest.raises(ValidationError, match="must be >= 2"):
            validate_twap_params(1.0, 60, 1)
        
        # Too many orders
        with pytest.raises(ValidationError, match="Maximum is 100"):
            validate_twap_params(1.0, 60, 101)
        
        # Interval too short
        with pytest.raises(ValidationError, match="Interval too short"):
            validate_twap_params(1.0, 1, 100)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
