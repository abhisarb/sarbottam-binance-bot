"""
DEX Client wrapper
Handles on-chain interactions, token swaps, and contract calls
"""

from web3 import Web3
from eth_account import Account
from typing import Dict, Optional, List
import time
import json

from .config import config
from .logger import logger, log_error

class DexClient:
    """Wrapper for EVM-compatible blockchain and DEX interactions"""
    
    def __init__(self):
        """Initialize Web3 and account from config"""
        dex_conf = config.get_dex_config()
        
        self.w3 = Web3(Web3.HTTPProvider(dex_conf['rpc_url']))
        self.account = Account.from_key(dex_conf['private_key']) if dex_conf['private_key'] else None
        self.router_address = dex_conf['router_address']
        self.executor_address = dex_conf['executor_address']
        
        if not self.w3.is_connected():
            logger.error(f"Failed to connect to RPC: {dex_conf['rpc_url']}")
        else:
            logger.info(f"Connected to blockchain: {self.w3.eth.chain_id}")
            if self.account:
                logger.info(f"Wallet address: {self.account.address}")
                balance = self.w3.eth.get_balance(self.account.address)
                logger.info(f"Native Balance: {self.w3.from_wei(balance, 'ether')} ETH/MATIC/BNB")

    def get_token_balance(self, token_address: str, account_address: Optional[str] = None) -> float:
        """Get ERC20 token balance"""
        if not account_address:
            account_address = self.account.address
            
        abi = [
            {"constant": True, "inputs": [{"name": "_owner", "type": "address"}], "name": "balanceOf", "outputs": [{"name": "balance", "type": "uint256"}], "type": "function"},
            {"constant": True, "inputs": [], "name": "decimals", "outputs": [{"name": "", "type": "uint8"}], "type": "function"}
        ]
        
        token_contract = self.w3.eth.contract(address=self.w3.to_checksum_address(token_address), abi=abi)
        balance = token_contract.functions.balanceOf(self.w3.to_checksum_address(account_address)).call()
        decimals = token_contract.functions.decimals().call()
        
        return balance / (10 ** decimals)

    def sign_and_send_transaction(self, tx: Dict) -> str:
        """Sign and send a transaction"""
        if not self.account:
            raise ValueError("No private key configured for signing")
            
        tx['nonce'] = self.w3.eth.get_transaction_count(self.account.address)
        tx['from'] = self.account.address
        
        # Estimate gas if not provided
        if 'gas' not in tx:
            tx['gas'] = self.w3.eth.estimate_gas(tx)
            
        signed_tx = self.w3.eth.account.sign_transaction(tx, private_key=self.account.key)
        tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
        
        logger.info(f"Transaction sent: {tx_hash.hex()}")
        return tx_hash.hex()

    def wait_for_transaction(self, tx_hash: str, timeout: int = 120) -> Dict:
        """Wait for transaction receipt"""
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout)
        if receipt['status'] == 1:
            logger.info(f"Transaction successful: {tx_hash}")
        else:
            logger.error(f"Transaction failed: {tx_hash}")
        return receipt

    def swap_tokens(self, token_in: str, token_out: str, amount_in: int, min_out: int):
        """Standard Uniswap V2 Swap"""
        # Logic for calling swapExactTokensForTokens on router
        # Requires router ABI and approval
        pass
