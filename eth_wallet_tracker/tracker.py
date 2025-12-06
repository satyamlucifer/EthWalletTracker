"""
Main tracker class that orchestrates the entire process.
"""

import logging
from typing import List, Dict, Any, Optional
from eth_wallet_tracker.api_client import EtherscanClient
from eth_wallet_tracker.transaction_processor import TransactionProcessor
from eth_wallet_tracker.csv_exporter import CSVExporter

logger = logging.getLogger(__name__)


class WalletTracker:
    """Main class for tracking Ethereum wallet transactions."""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize wallet tracker.
        
        Args:
            api_key: Optional Etherscan API key
        """
        self.api_client = EtherscanClient(api_key)
        self.processor = TransactionProcessor()
        self.exporter = CSVExporter()
    
    def track_wallet(
        self, 
        wallet_address: str,
        start_block: int = 0,
        end_block: int = 99999999,
        output_path: Optional[str] = None
    ) -> str:
        """
        Track all transactions for a wallet address and export to CSV.
        
        Args:
            wallet_address: Ethereum wallet address to track
            start_block: Starting block number (default: 0)
            end_block: Ending block number (default: latest)
            output_path: Optional custom output CSV path
            
        Returns:
            Path to the created CSV file
        """
        logger.info(f"Starting transaction tracking for wallet: {wallet_address}")
        
        all_transactions: List[Dict[str, Any]] = []
        
        try:
            # Fetch all transaction types
            logger.info("Fetching normal transactions...")
            normal_txs = self.api_client.get_normal_transactions(
                wallet_address, start_block, end_block
            )
            processed_normal = self.processor.process_normal_transactions(
                normal_txs, wallet_address
            )
            all_transactions.extend(processed_normal)
            
            logger.info("Fetching internal transactions...")
            internal_txs = self.api_client.get_internal_transactions(
                wallet_address, start_block, end_block
            )
            processed_internal = self.processor.process_internal_transactions(
                internal_txs, wallet_address
            )
            all_transactions.extend(processed_internal)
            
            logger.info("Fetching ERC-20 token transfers...")
            token_txs = self.api_client.get_token_transfers(
                wallet_address, start_block, end_block
            )
            processed_tokens = self.processor.process_token_transfers(
                token_txs, wallet_address
            )
            all_transactions.extend(processed_tokens)
            
            logger.info("Fetching ERC-721 NFT transfers...")
            nft_txs = self.api_client.get_nft_transfers(
                wallet_address, start_block, end_block
            )
            processed_nfts = self.processor.process_nft_transfers(
                nft_txs, wallet_address
            )
            all_transactions.extend(processed_nfts)
            
            logger.info("Fetching ERC-1155 transfers...")
            erc1155_txs = self.api_client.get_erc1155_transfers(
                wallet_address, start_block, end_block
            )
            processed_erc1155 = self.processor.process_erc1155_transfers(
                erc1155_txs, wallet_address
            )
            all_transactions.extend(processed_erc1155)
            
            logger.info(f"Total transactions collected: {len(all_transactions)}")
            
            # Export to CSV
            csv_path = self.exporter.export_to_csv(
                all_transactions, 
                wallet_address,
                output_path
            )
            
            logger.info(f"Transaction tracking completed. CSV saved to: {csv_path}")
            return csv_path
            
        except Exception as e:
            logger.error(f"Error tracking wallet {wallet_address}: {e}", exc_info=True)
            raise

