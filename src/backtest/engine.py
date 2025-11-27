"""
Backtesting engine
Runs trading strategies against historical data
"""

from typing import Callable, Dict, Optional
from datetime import datetime, timedelta
import logging

from .data_loader import HistoricalDataLoader
from .mock_client import MockBinanceClient

logger = logging.getLogger(__name__)


class BacktestEngine:
    """
    Engine for running backtests
    Simulates time progression and executes trading strategy
    """
    
    def __init__(
        self,
        data_loader: HistoricalDataLoader,
        initial_balance: float = 10000.0,
        time_step: timedelta = timedelta(hours=1)
    ):
        """
        Initialize backtest engine
        
        Args:
            data_loader: Historical data loader
            initial_balance: Starting balance in USDT
            time_step: Time increment for each simulation step
        """
        self.data_loader = data_loader
        self.mock_client = MockBinanceClient(data_loader, initial_balance)
        self.time_step = time_step
        self.current_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
    
    def run(
        self,
        strategy_func: Callable[[MockBinanceClient, datetime], None],
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict:
        """
        Run backtest with a trading strategy
        
        Args:
            strategy_func: Function that implements trading logic
                           Takes (client, current_time) as arguments
            start_time: Start time for backtest (defaults to data start)
            end_time: End time for backtest (defaults to data end)
            
        Returns:
            Performance statistics dictionary
        """
        # Get data time range
        data_start, data_end = self.data_loader.get_time_range()
        
        if start_time is None:
            start_time = data_start
        if end_time is None:
            end_time = data_end
        
        logger.info(f"Starting backtest from {start_time} to {end_time}")
        logger.info(f"Time step: {self.time_step}")
        
        self.current_time = start_time
        self.end_time = end_time
        
        step_count = 0
        
        # Main simulation loop
        while self.current_time <= self.end_time:
            # Update mock client time
            self.mock_client.set_current_time(self.current_time)
            
            # Execute strategy
            try:
                strategy_func(self.mock_client, self.current_time)
            except Exception as e:
                logger.error(f"Strategy error at {self.current_time}: {e}")
            
            # Advance time
            self.current_time += self.time_step
            step_count += 1
            
            # Log progress every 100 steps
            if step_count % 100 == 0:
                stats = self.mock_client.get_performance_stats()
                logger.info(
                    f"Step {step_count}: {self.current_time} | "
                    f"Balance: {stats['final_balance']:.2f} USDT | "
                    f"PnL: {stats['total_pnl']:.2f} ({stats['roi_percent']:.2f}%)"
                )
        
        # Get final statistics
        stats = self.mock_client.get_performance_stats()
        
        logger.info("=" * 60)
        logger.info("BACKTEST COMPLETE")
        logger.info("=" * 60)
        logger.info(f"Initial Balance: {stats['initial_balance']:.2f} USDT")
        logger.info(f"Final Balance: {stats['final_balance']:.2f} USDT")
        logger.info(f"Total PnL: {stats['total_pnl']:.2f} USDT")
        logger.info(f"ROI: {stats['roi_percent']:.2f}%")
        logger.info(f"Total Trades: {stats['total_trades']}")
        logger.info(f"Open Positions: {stats['open_positions']}")
        logger.info("=" * 60)
        
        return stats
