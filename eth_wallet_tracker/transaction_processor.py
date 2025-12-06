"""
Transaction processing and categorization logic.
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from decimal import Decimal

logger = logging.getLogger(__name__)


class TransactionProcessor:
    """Processes and categorizes Ethereum transactions."""
    
    # Transaction type constants
    TX_TYPE_ETH_TRANSFER = "ETH Transfer"
    TX_TYPE_ERC20 = "ERC-20"
    TX_TYPE_ERC721 = "ERC-721"
    TX_TYPE_ERC1155 = "ERC-1155"
    TX_TYPE_CONTRACT_INTERACTION = "Contract Interaction"
    TX_TYPE_INTERNAL = "Internal Transfer"
    
    @staticmethod
    def wei_to_eth(wei_value: str) -> Decimal:
        """Convert Wei to ETH."""
        try:
            return Decimal(wei_value) / Decimal(10**18)
        except (ValueError, TypeError):
            return Decimal(0)
    
    @staticmethod
    def timestamp_to_datetime(timestamp: str) -> str:
        """Convert Unix timestamp to readable datetime string."""
        try:
            dt = datetime.fromtimestamp(int(timestamp))
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except (ValueError, TypeError, OSError):
            return timestamp
    
    @staticmethod
    def is_zero_address(address: str) -> bool:
        """Check if address is the zero address."""
        return address.lower() == "0x0000000000000000000000000000000000000000"
    
    def process_normal_transactions(
        self, 
        transactions: List[Dict[str, Any]], 
        wallet_address: str
    ) -> List[Dict[str, Any]]:
        """
        Process normal (external) transactions.
        
        Args:
            transactions: List of raw transaction data
            wallet_address: The wallet address being tracked
            
        Returns:
            List of processed transaction dictionaries
        """
        processed = []
        
        for tx in transactions:
            try:
                # Determine if this is a send or receive
                from_addr = tx.get("from", "").lower()
                to_addr = tx.get("to", "").lower()
                wallet_lower = wallet_address.lower()
                
                # Skip if neither from nor to matches (shouldn't happen, but safety check)
                if from_addr != wallet_lower and to_addr != wallet_lower:
                    continue
                
                # Check if it's a contract interaction (has input data and to is not empty)
                is_contract = (
                    tx.get("input", "") and 
                    tx.get("input", "") != "0x" and
                    to_addr and 
                    not self.is_zero_address(to_addr)
                )
                
                # Determine transaction type
                if is_contract:
                    tx_type = self.TX_TYPE_CONTRACT_INTERACTION
                else:
                    tx_type = self.TX_TYPE_ETH_TRANSFER
                
                value_eth = self.wei_to_eth(tx.get("value", "0"))
                
                # Calculate gas fee (gasUsed * gasPrice)
                try:
                    gas_used = int(tx.get("gasUsed", 0) or 0)
                    gas_price = int(tx.get("gasPrice", 0) or 0)
                    gas_fee_wei = str(gas_used * gas_price)
                except (ValueError, TypeError):
                    gas_fee_wei = "0"
                
                gas_fee_eth = self.wei_to_eth(gas_fee_wei)
                
                processed_tx = {
                    "transaction_hash": tx.get("hash", ""),
                    "date_time": self.timestamp_to_datetime(tx.get("timeStamp", "0")),
                    "from_address": tx.get("from", ""),
                    "to_address": tx.get("to", ""),
                    "transaction_type": tx_type,
                    "asset_contract_address": "",  # ETH doesn't have contract address
                    "asset_symbol": "ETH",
                    "asset_name": "Ethereum",
                    "token_id": "",
                    "value_amount": str(value_eth),
                    "gas_fee_eth": str(gas_fee_eth),
                    "block_number": tx.get("blockNumber", ""),
                }
                
                processed.append(processed_tx)
                
            except Exception as e:
                logger.error(f"Error processing normal transaction {tx.get('hash', 'unknown')}: {e}")
                continue
        
        return processed
    
    def process_internal_transactions(
        self, 
        transactions: List[Dict[str, Any]], 
        wallet_address: str
    ) -> List[Dict[str, Any]]:
        """
        Process internal transactions.
        
        Args:
            transactions: List of raw internal transaction data
            wallet_address: The wallet address being tracked
            
        Returns:
            List of processed transaction dictionaries
        """
        processed = []
        
        for tx in transactions:
            try:
                from_addr = tx.get("from", "").lower()
                to_addr = tx.get("to", "").lower()
                wallet_lower = wallet_address.lower()
                
                # Skip if neither from nor to matches
                if from_addr != wallet_lower and to_addr != wallet_lower:
                    continue
                
                value_eth = self.wei_to_eth(tx.get("value", "0"))
                
                # Internal transactions don't have gas fees in the same way
                processed_tx = {
                    "transaction_hash": tx.get("hash", ""),
                    "date_time": self.timestamp_to_datetime(tx.get("timeStamp", "0")),
                    "from_address": tx.get("from", ""),
                    "to_address": tx.get("to", ""),
                    "transaction_type": self.TX_TYPE_INTERNAL,
                    "asset_contract_address": "",
                    "asset_symbol": "ETH",
                    "asset_name": "Ethereum",
                    "token_id": "",
                    "value_amount": str(value_eth),
                    "gas_fee_eth": "0",  # Internal transfers don't have separate gas
                    "block_number": tx.get("blockNumber", ""),
                }
                
                processed.append(processed_tx)
                
            except Exception as e:
                logger.error(f"Error processing internal transaction {tx.get('hash', 'unknown')}: {e}")
                continue
        
        return processed
    
    def process_token_transfers(
        self, 
        transactions: List[Dict[str, Any]], 
        wallet_address: str
    ) -> List[Dict[str, Any]]:
        """
        Process ERC-20 token transfers.
        
        Args:
            transactions: List of raw token transfer data
            wallet_address: The wallet address being tracked
            
        Returns:
            List of processed transaction dictionaries
        """
        processed = []
        
        for tx in transactions:
            try:
                from_addr = tx.get("from", "").lower()
                to_addr = tx.get("to", "").lower()
                wallet_lower = wallet_address.lower()
                
                # Skip if neither from nor to matches
                if from_addr != wallet_lower and to_addr != wallet_lower:
                    continue
                
                # Calculate token amount (value / 10^decimals)
                try:
                    decimals = int(tx.get("tokenDecimal", "18"))
                    value = Decimal(tx.get("value", "0")) / Decimal(10**decimals)
                except (ValueError, TypeError):
                    value = Decimal(0)
                
                # Get gas fee from the parent transaction if available
                gas_fee_eth = "0"  # Token transfers share gas with parent tx
                
                processed_tx = {
                    "transaction_hash": tx.get("hash", ""),
                    "date_time": self.timestamp_to_datetime(tx.get("timeStamp", "0")),
                    "from_address": tx.get("from", ""),
                    "to_address": tx.get("to", ""),
                    "transaction_type": self.TX_TYPE_ERC20,
                    "asset_contract_address": tx.get("contractAddress", ""),
                    "asset_symbol": tx.get("tokenSymbol", ""),
                    "asset_name": tx.get("tokenName", ""),
                    "token_id": "",
                    "value_amount": str(value),
                    "gas_fee_eth": gas_fee_eth,
                    "block_number": tx.get("blockNumber", ""),
                }
                
                processed.append(processed_tx)
                
            except Exception as e:
                logger.error(f"Error processing token transfer {tx.get('hash', 'unknown')}: {e}")
                continue
        
        return processed
    
    def process_nft_transfers(
        self, 
        transactions: List[Dict[str, Any]], 
        wallet_address: str
    ) -> List[Dict[str, Any]]:
        """
        Process ERC-721 NFT transfers.
        
        Args:
            transactions: List of raw NFT transfer data
            wallet_address: The wallet address being tracked
            
        Returns:
            List of processed transaction dictionaries
        """
        processed = []
        
        for tx in transactions:
            try:
                from_addr = tx.get("from", "").lower()
                to_addr = tx.get("to", "").lower()
                wallet_lower = wallet_address.lower()
                
                # Skip if neither from nor to matches
                if from_addr != wallet_lower and to_addr != wallet_lower:
                    continue
                
                gas_fee_eth = "0"  # NFT transfers share gas with parent tx
                
                processed_tx = {
                    "transaction_hash": tx.get("hash", ""),
                    "date_time": self.timestamp_to_datetime(tx.get("timeStamp", "0")),
                    "from_address": tx.get("from", ""),
                    "to_address": tx.get("to", ""),
                    "transaction_type": self.TX_TYPE_ERC721,
                    "asset_contract_address": tx.get("contractAddress", ""),
                    "asset_symbol": tx.get("tokenSymbol", ""),
                    "asset_name": tx.get("tokenName", ""),
                    "token_id": tx.get("tokenID", ""),
                    "value_amount": "1",  # NFTs are typically 1 unit
                    "gas_fee_eth": gas_fee_eth,
                    "block_number": tx.get("blockNumber", ""),
                }
                
                processed.append(processed_tx)
                
            except Exception as e:
                logger.error(f"Error processing NFT transfer {tx.get('hash', 'unknown')}: {e}")
                continue
        
        return processed
    
    def process_erc1155_transfers(
        self, 
        transactions: List[Dict[str, Any]], 
        wallet_address: str
    ) -> List[Dict[str, Any]]:
        """
        Process ERC-1155 transfers.
        
        Args:
            transactions: List of raw ERC-1155 transfer data
            wallet_address: The wallet address being tracked
            
        Returns:
            List of processed transaction dictionaries
        """
        processed = []
        
        for tx in transactions:
            try:
                from_addr = tx.get("from", "").lower()
                to_addr = tx.get("to", "").lower()
                wallet_lower = wallet_address.lower()
                
                # Skip if neither from nor to matches
                if from_addr != wallet_lower and to_addr != wallet_lower:
                    continue
                
                gas_fee_eth = "0"  # ERC-1155 transfers share gas with parent tx
                
                processed_tx = {
                    "transaction_hash": tx.get("hash", ""),
                    "date_time": self.timestamp_to_datetime(tx.get("timeStamp", "0")),
                    "from_address": tx.get("from", ""),
                    "to_address": tx.get("to", ""),
                    "transaction_type": self.TX_TYPE_ERC1155,
                    "asset_contract_address": tx.get("contractAddress", ""),
                    "asset_symbol": "",  # ERC-1155 may not have symbol
                    "asset_name": tx.get("tokenName", ""),
                    "token_id": tx.get("tokenID", ""),
                    "value_amount": tx.get("tokenValue", "1"),
                    "gas_fee_eth": gas_fee_eth,
                    "block_number": tx.get("blockNumber", ""),
                }
                
                processed.append(processed_tx)
                
            except Exception as e:
                logger.error(f"Error processing ERC-1155 transfer {tx.get('hash', 'unknown')}: {e}")
                continue
        
        return processed

