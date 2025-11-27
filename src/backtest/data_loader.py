"""
Historical data loader for backtesting
Loads and processes CSV data from historical trades
"""

import pandas as pd
from typing import Optional, Dict, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class HistoricalDataLoader:
    """Loads and manages historical trading data from CSV"""
    
    def __init__(self, csv_path: str):
        """
        Initialize data loader
        
        Args:
            csv_path: Path to historical data CSV file
        """
        self.csv_path = csv_path
        self.data: Optional[pd.DataFrame] = None
        self._load_data()
    
    def _load_data(self):
        """Load CSV data into DataFrame"""
        try:
            self.data = pd.read_csv(self.csv_path)
            logger.info(f"Loaded {len(self.data)} rows from {self.csv_path}")
            
            # Convert timestamp to datetime - handle the actual format in the CSV
            if 'Timestamp IST' in self.data.columns:
                # Format: DD-MM-YYYY HH:MM
                self.data['Timestamp'] = pd.to_datetime(
                    self.data['Timestamp IST'], 
                    format='%d-%m-%Y %H:%M',
                    errors='coerce'
                )
            elif 'Timestamp' in self.data.columns:
                # Try to parse as unix timestamp first
                try:
                    self.data['Timestamp'] = pd.to_datetime(self.data['Timestamp'], unit='s')
                except:
                    # If that fails, try as datetime string
                    self.data['Timestamp'] = pd.to_datetime(self.data['Timestamp'], errors='coerce')
            
            # Drop rows with invalid timestamps
            self.data = self.data.dropna(subset=['Timestamp'])
            
            # Sort by timestamp
            self.data = self.data.sort_values('Timestamp').reset_index(drop=True)
            
            logger.info(f"Data range: {self.data['Timestamp'].min()} to {self.data['Timestamp'].max()}")
            
        except Exception as e:
            logger.error(f"Failed to load data: {e}")
            raise
    
    def get_price_at_time(self, symbol: str, timestamp: datetime) -> Optional[float]:
        """
        Get price for a symbol at a specific time
        
        Args:
            symbol: Trading symbol (e.g., 'BTCUSDT')
            timestamp: Time to get price for
            
        Returns:
            Price at that time, or None if not available
        """
        if self.data is None:
            return None
        
        # Filter by symbol and time
        mask = (self.data['Coin'] == symbol) & (self.data['Timestamp'] <= timestamp)
        filtered = self.data[mask]
        
        if filtered.empty:
            return None
        
        # Get the most recent price before or at the timestamp
        latest = filtered.iloc[-1]
        return float(latest['Execution Price'])
    
    def get_ohlcv(self, symbol: str, start_time: datetime, end_time: datetime, 
                   interval: str = '1h') -> pd.DataFrame:
        """
        Get OHLCV (Open, High, Low, Close, Volume) data
        
        Args:
            symbol: Trading symbol
            start_time: Start of time range
            end_time: End of time range
            interval: Time interval (e.g., '1h', '1d')
            
        Returns:
            DataFrame with OHLCV data
        """
        if self.data is None:
            return pd.DataFrame()
        
        # Filter data
        mask = (
            (self.data['Coin'] == symbol) &
            (self.data['Timestamp'] >= start_time) &
            (self.data['Timestamp'] <= end_time)
        )
        filtered = self.data[mask].copy()
        
        if filtered.empty:
            return pd.DataFrame()
        
        # Resample to create OHLCV
        filtered.set_index('Timestamp', inplace=True)
        
        ohlcv = pd.DataFrame({
            'open': filtered['Execution Price'].resample(interval).first(),
            'high': filtered['Execution Price'].resample(interval).max(),
            'low': filtered['Execution Price'].resample(interval).min(),
            'close': filtered['Execution Price'].resample(interval).last(),
            'volume': filtered['Size Tokens'].resample(interval).sum()
        })
        
        return ohlcv.dropna()
    
    def get_symbols(self) -> List[str]:
        """Get list of unique symbols in the data"""
        if self.data is None:
            return []
        return self.data['Coin'].unique().tolist()
    
    def get_time_range(self) -> tuple:
        """Get the time range of the data"""
        if self.data is None or self.data.empty:
            return None, None
        return self.data['Timestamp'].min(), self.data['Timestamp'].max()
