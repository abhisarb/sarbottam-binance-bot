"""
Configuration management for Binance Futures Bot
Loads and validates environment variables and trading parameters
"""

import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Configuration class for managing bot settings"""
    
    def __init__(self):
        """Initialize configuration from environment variables"""
        # API Credentials
        self.api_key: str = os.getenv('BINANCE_API_KEY', '')
        self.api_secret: str = os.getenv('BINANCE_API_SECRET', '')
        
        # Trading Settings
        self.use_testnet: bool = os.getenv('USE_TESTNET', 'true').lower() == 'true'
        self.default_leverage: int = int(os.getenv('DEFAULT_LEVERAGE', '10'))
        self.margin_type: str = os.getenv('MARGIN_TYPE', 'ISOLATED').upper()
        
        # DEX Settings
        self.rpc_url: str = os.getenv('RPC_URL', '')
        self.private_key: str = os.getenv('PRIVATE_KEY', '')
        self.dex_router_address: str = os.getenv('DEX_ROUTER_ADDRESS', '')
        self.executor_contract_address: str = os.getenv('EXECUTOR_CONTRACT_ADDRESS', '')
        
        # API Endpoints
        if self.use_testnet:
            self.base_url = 'https://testnet.binancefuture.com'
        else:
            self.base_url = 'https://fapi.binance.com'
        
        # Validate configuration
        # self.validate()  # Defer validation to client initialization
    
    def validate(self):
        """Validate configuration parameters"""
        # Binance validation (optional if using only DEX)
        if not self.api_key or self.api_key == 'your_api_key_here':
            logger.warning("BINANCE_API_KEY not set. Binance features will be disabled.")
        
        if not self.api_secret or self.api_secret == 'your_api_secret_here':
            logger.warning("BINANCE_API_SECRET not set. Binance features will be disabled.")

        # DEX Validation
        if not self.rpc_url:
            logger.warning("RPC_URL not set. On-chain features will be disabled.")
            
        if self.default_leverage < 1 or self.default_leverage > 125:
            raise ValueError(f"Invalid leverage: {self.default_leverage}. Must be between 1 and 125.")
        
        if self.margin_type not in ['ISOLATED', 'CROSSED']:
            raise ValueError(f"Invalid margin type: {self.margin_type}. Must be ISOLATED or CROSSED.")
    
    def get_dex_config(self) -> Dict:
        """Get DEX related configuration"""
        return {
            'rpc_url': self.rpc_url,
            'private_key': self.private_key,
            'router_address': self.dex_router_address,
            'executor_address': self.executor_contract_address
        }
    
    def get_api_credentials(self) -> tuple[str, str]:
        """Get API credentials as tuple"""
        return self.api_key, self.api_secret
    
    def is_testnet(self) -> bool:
        """Check if using testnet"""
        return self.use_testnet
    
    def __repr__(self) -> str:
        """String representation (hide sensitive data)"""
        return (
            f"Config(testnet={self.use_testnet}, "
            f"leverage={self.default_leverage}, "
            f"margin_type={self.margin_type})"
        )


# Global configuration instance
config = Config()
