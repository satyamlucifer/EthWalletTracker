"""
Etherscan API client for fetching Ethereum transaction data.
"""

import time
import logging
from typing import List, Dict, Optional, Any
import requests
from eth_wallet_tracker.config import Config

logger = logging.getLogger(__name__)


class EtherscanClient:
    """Client for interacting with Etherscan API."""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Etherscan client.
        
        Args:
            api_key: Etherscan API key. If None, uses Config.ETHERSCAN_API_KEY
        """
        self.api_key = api_key or Config.ETHERSCAN_API_KEY
        self.base_url = Config.ETHERSCAN_BASE_URL
        self.chain_id = Config.ETHERSCAN_CHAIN_ID
        self.last_request_time = 0
        self.min_request_interval = 1.0 / Config.API_CALLS_PER_SECOND
        
    def _rate_limit(self) -> None:
        """Enforce rate limiting."""
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time
        
        if time_since_last_request < self.min_request_interval:
            sleep_time = self.min_request_interval - time_since_last_request
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def _make_request(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Make API request with error handling and rate limiting.
        
        Args:
            params: Request parameters
            
        Returns:
            API response as dictionary
            
        Raises:
            requests.RequestException: If API request fails
            ValueError: If API returns an error
        """
        self._rate_limit()
        
        # V2 API requires chainid parameter
        params["apikey"] = self.api_key
        params["chainid"] = self.chain_id
        
        try:
            response = requests.get(
                self.base_url,
                params=params,
                timeout=Config.REQUEST_TIMEOUT
            )
            response.raise_for_status()
            data = response.json()
            
            # Log full response for debugging if there's an error
            if data.get("status") == "0":
                error_msg = data.get("message", "Unknown API error")
                result = data.get("result", "")
                result_str = str(result).lower() if result else ""
                
                # "No transactions found" is not an error, it's a valid response
                if error_msg == "No transactions found":
                    return data
                
                # Log detailed error information
                logger.error(f"Etherscan API error response: {data}")
                logger.error(f"API Key present: {bool(self.api_key)}")
                logger.error(f"API Key length: {len(self.api_key) if self.api_key else 0}")
                
                # Check result field for deprecated/V1/V2 messages
                # Note: "deprecated V1" error is misleading - it actually means API key is not activated
                if "deprecated" in result_str or "v1" in result_str or "v2" in result_str or "migration" in result_str:
                    raise ValueError(
                        f"\n{'='*70}\n"
                        f"❌ ETHERSCAN API KEY NOT ACTIVATED\n"
                        f"{'='*70}\n\n"
                        f"The error message '{result}' is misleading.\n"
                        f"It actually means your API key is NOT ACTIVATED.\n\n"
                        f"🔧 HOW TO FIX:\n"
                        f"{'-'*70}\n"
                        f"1. Go to: https://etherscan.io/myapikey\n"
                        f"2. Log in to your Etherscan account\n"
                        f"3. Find your API key: {self.api_key[:15] if self.api_key else 'N/A'}...\n"
                        f"4. Check the status - it should say 'Active'\n"
                        f"5. If it says 'Not Activated' or similar:\n"
                        f"   • Click on the API key to activate it\n"
                        f"   • Wait 5-10 minutes for activation\n"
                        f"   • Or create a NEW API key\n"
                        f"6. Copy the ACTIVE API key\n"
                        f"7. Update your .env file:\n"
                        f"   ETHERSCAN_API_KEY=your_new_active_key\n\n"
                        f"💡 TIP: New API keys can take 5-10 minutes to activate.\n"
                        f"   Make sure you're logged into the same Etherscan account\n"
                        f"   that created the API key.\n"
                        f"{'='*70}\n"
                    )
                elif "Invalid API Key" in error_msg or "api key" in error_msg.lower() or "invalid" in result_str:
                    raise ValueError(
                        f"Etherscan API error: {error_msg}\n"
                        f"Result: {result}\n\n"
                        "Please check your ETHERSCAN_API_KEY in the .env file.\n"
                        "Visit https://etherscan.io/myapikey to verify your API key."
                    )
                elif "rate limit" in error_msg.lower() or "Max rate limit" in error_msg or "rate limit" in result_str:
                    raise ValueError(
                        f"Etherscan API error: {error_msg}. "
                        "Please wait a moment and try again."
                    )
                else:
                    raise ValueError(f"Etherscan API error: {error_msg}. Result: {result}")
            
            return data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            raise
    
    def get_normal_transactions(
        self, 
        address: str, 
        start_block: int = 0, 
        end_block: int = 99999999
    ) -> List[Dict[str, Any]]:
        """
        Fetch normal (external) transactions for an address.
        
        Args:
            address: Ethereum wallet address
            start_block: Starting block number
            end_block: Ending block number
            
        Returns:
            List of transaction dictionaries
        """
        logger.info(f"Fetching normal transactions for {address}")
        
        params = {
            "module": "account",
            "action": "txlist",
            "address": address,
            "startblock": start_block,
            "endblock": end_block,
            "sort": "asc"
        }
        
        data = self._make_request(params)
        transactions = data.get("result", [])
        
        if isinstance(transactions, list):
            logger.info(f"Retrieved {len(transactions)} normal transactions")
            return transactions
        else:
            logger.warning("Unexpected response format for normal transactions")
            return []
    
    def get_internal_transactions(
        self, 
        address: str, 
        start_block: int = 0, 
        end_block: int = 99999999
    ) -> List[Dict[str, Any]]:
        """
        Fetch internal transactions for an address.
        
        Args:
            address: Ethereum wallet address
            start_block: Starting block number
            end_block: Ending block number
            
        Returns:
            List of internal transaction dictionaries
        """
        logger.info(f"Fetching internal transactions for {address}")
        
        params = {
            "module": "account",
            "action": "txlistinternal",
            "address": address,
            "startblock": start_block,
            "endblock": end_block,
            "sort": "asc"
        }
        
        data = self._make_request(params)
        transactions = data.get("result", [])
        
        if isinstance(transactions, list):
            logger.info(f"Retrieved {len(transactions)} internal transactions")
            return transactions
        else:
            logger.warning("Unexpected response format for internal transactions")
            return []
    
    def get_token_transfers(
        self, 
        address: str, 
        start_block: int = 0, 
        end_block: int = 99999999
    ) -> List[Dict[str, Any]]:
        """
        Fetch ERC-20 token transfers for an address.
        
        Args:
            address: Ethereum wallet address
            start_block: Starting block number
            end_block: Ending block number
            
        Returns:
            List of token transfer dictionaries
        """
        logger.info(f"Fetching ERC-20 token transfers for {address}")
        
        params = {
            "module": "account",
            "action": "tokentx",
            "address": address,
            "startblock": start_block,
            "endblock": end_block,
            "sort": "asc"
        }
        
        data = self._make_request(params)
        transactions = data.get("result", [])
        
        if isinstance(transactions, list):
            logger.info(f"Retrieved {len(transactions)} ERC-20 token transfers")
            return transactions
        else:
            logger.warning("Unexpected response format for token transfers")
            return []
    
    def get_nft_transfers(
        self, 
        address: str, 
        start_block: int = 0, 
        end_block: int = 99999999
    ) -> List[Dict[str, Any]]:
        """
        Fetch ERC-721 NFT transfers for an address.
        
        Args:
            address: Ethereum wallet address
            start_block: Starting block number
            end_block: Ending block number
            
        Returns:
            List of NFT transfer dictionaries
        """
        logger.info(f"Fetching ERC-721 NFT transfers for {address}")
        
        params = {
            "module": "account",
            "action": "tokennfttx",
            "address": address,
            "startblock": start_block,
            "endblock": end_block,
            "sort": "asc"
        }
        
        data = self._make_request(params)
        transactions = data.get("result", [])
        
        if isinstance(transactions, list):
            logger.info(f"Retrieved {len(transactions)} ERC-721 NFT transfers")
            return transactions
        else:
            logger.warning("Unexpected response format for NFT transfers")
            return []
    
    def get_erc1155_transfers(
        self, 
        address: str, 
        start_block: int = 0, 
        end_block: int = 99999999
    ) -> List[Dict[str, Any]]:
        """
        Fetch ERC-1155 transfers for an address.
        
        Args:
            address: Ethereum wallet address
            start_block: Starting block number
            end_block: Ending block number
            
        Returns:
            List of ERC-1155 transfer dictionaries
        """
        logger.info(f"Fetching ERC-1155 transfers for {address}")
        
        params = {
            "module": "account",
            "action": "token1155tx",
            "address": address,
            "startblock": start_block,
            "endblock": end_block,
            "sort": "asc"
        }
        
        data = self._make_request(params)
        transactions = data.get("result", [])
        
        if isinstance(transactions, list):
            logger.info(f"Retrieved {len(transactions)} ERC-1155 transfers")
            return transactions
        else:
            logger.warning("Unexpected response format for ERC-1155 transfers")
            return []

