"""
Logging configuration for Binance Futures Bot
Provides structured logging to both file and console
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    COLORS_AVAILABLE = True
except ImportError:
    COLORS_AVAILABLE = False


class ColoredFormatter(logging.Formatter):
    """Custom formatter with color support for console output"""
    
    COLORS = {
        'DEBUG': Fore.CYAN if COLORS_AVAILABLE else '',
        'INFO': Fore.GREEN if COLORS_AVAILABLE else '',
        'WARNING': Fore.YELLOW if COLORS_AVAILABLE else '',
        'ERROR': Fore.RED if COLORS_AVAILABLE else '',
        'CRITICAL': Fore.RED + Style.BRIGHT if COLORS_AVAILABLE else '',
    }
    
    RESET = Style.RESET_ALL if COLORS_AVAILABLE else ''
    
    def format(self, record):
        """Format log record with colors"""
        log_color = self.COLORS.get(record.levelname, '')
        record.levelname = f"{log_color}{record.levelname}{self.RESET}"
        return super().format(record)


def setup_logger(name: str = 'binance_bot', log_file: str = 'bot.log') -> logging.Logger:
    """
    Set up logger with file and console handlers
    
    Args:
        name: Logger name
        log_file: Path to log file
        
    Returns:
        Configured logger instance
    """
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger
    
    # Create logs directory if it doesn't exist
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # File handler - detailed logs
    file_formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)
    
    # Console handler - simplified logs with colors
    console_formatter = ColoredFormatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%H:%M:%S'
    )
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_formatter)
    
    # Add handlers
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger


def log_order_request(logger: logging.Logger, order_type: str, params: dict):
    """
    Log order request details
    
    Args:
        logger: Logger instance
        order_type: Type of order (MARKET, LIMIT, etc.)
        params: Order parameters
    """
    logger.info(f"{'='*60}")
    logger.info(f"ORDER REQUEST: {order_type}")
    logger.info(f"{'='*60}")
    for key, value in params.items():
        logger.info(f"  {key}: {value}")
    logger.info(f"{'='*60}")


def log_order_response(logger: logging.Logger, response: dict):
    """
    Log order response details
    
    Args:
        logger: Logger instance
        response: Order response from API
    """
    logger.info(f"{'='*60}")
    logger.info(f"ORDER RESPONSE")
    logger.info(f"{'='*60}")
    
    # Key fields to display
    important_fields = [
        'orderId', 'symbol', 'status', 'type', 'side',
        'price', 'origQty', 'executedQty', 'avgPrice',
        'stopPrice', 'timeInForce'
    ]
    
    for field in important_fields:
        if field in response:
            logger.info(f"  {field}: {response[field]}")
    
    logger.info(f"{'='*60}")


def log_error(logger: logging.Logger, error: Exception, context: Optional[str] = None):
    """
    Log error with context
    
    Args:
        logger: Logger instance
        error: Exception object
        context: Additional context about the error
    """
    logger.error(f"{'='*60}")
    logger.error(f"ERROR OCCURRED")
    logger.error(f"{'='*60}")
    if context:
        logger.error(f"Context: {context}")
    logger.error(f"Error Type: {type(error).__name__}")
    logger.error(f"Error Message: {str(error)}")
    logger.error(f"{'='*60}")


# Create default logger instance
logger = setup_logger()
