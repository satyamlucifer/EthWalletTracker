"""
CSV export functionality for transaction data.
"""

import os
import logging
from typing import List, Dict, Any
from datetime import datetime
import pandas as pd
from eth_wallet_tracker.config import Config

logger = logging.getLogger(__name__)


class CSVExporter:
    """Handles CSV export of transaction data."""
    
    # CSV column order
    COLUMNS = [
        "Transaction Hash",
        "Date & Time",
        "From Address",
        "To Address",
        "Transaction Type",
        "Asset Contract Address",
        "Asset Symbol / Name",
        "Token ID",
        "Value / Amount",
        "Gas Fee (ETH)"
    ]
    
    @staticmethod
    def ensure_output_dir() -> str:
        """Ensure output directory exists."""
        output_dir = Config.DEFAULT_OUTPUT_DIR
        os.makedirs(output_dir, exist_ok=True)
        return output_dir
    
    def export_to_csv(
        self, 
        transactions: List[Dict[str, Any]], 
        wallet_address: str,
        output_path: str = None
    ) -> str:
        """
        Export transactions to CSV file.
        
        Args:
            transactions: List of processed transaction dictionaries
            wallet_address: Wallet address (used for filename)
            output_path: Optional custom output path
            
        Returns:
            Path to the created CSV file
        """
        if not transactions:
            logger.warning("No transactions to export")
            return ""
        
        # Prepare data for DataFrame
        rows = []
        for tx in transactions:
            row = {
                "Transaction Hash": tx.get("transaction_hash", ""),
                "Date & Time": tx.get("date_time", ""),
                "From Address": tx.get("from_address", ""),
                "To Address": tx.get("to_address", ""),
                "Transaction Type": tx.get("transaction_type", ""),
                "Asset Contract Address": tx.get("asset_contract_address", ""),
                "Asset Symbol / Name": self._format_asset_name(tx),
                "Token ID": tx.get("token_id", ""),
                "Value / Amount": tx.get("value_amount", ""),
                "Gas Fee (ETH)": tx.get("gas_fee_eth", "")
            }
            rows.append(row)
        
        # Create DataFrame
        df = pd.DataFrame(rows)
        
        # Sort by date/time
        df["Date & Time"] = pd.to_datetime(df["Date & Time"], errors="coerce")
        df = df.sort_values("Date & Time")
        df["Date & Time"] = df["Date & Time"].dt.strftime("%Y-%m-%d %H:%M:%S")
        
        # Reorder columns
        df = df[self.COLUMNS]
        
        # Generate output filename
        if not output_path:
            output_dir = self.ensure_output_dir()
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            address_short = wallet_address[:10] + "..." + wallet_address[-6:]
            filename = f"transactions_{address_short}_{timestamp}.csv"
            output_path = os.path.join(output_dir, filename)
        
        # Export to CSV
        df.to_csv(output_path, index=False, encoding=Config.CSV_ENCODING)
        
        logger.info(f"Exported {len(transactions)} transactions to {output_path}")
        return output_path
    
    @staticmethod
    def _format_asset_name(tx: Dict[str, Any]) -> str:
        """Format asset symbol/name for CSV."""
        symbol = tx.get("asset_symbol", "").strip()
        name = tx.get("asset_name", "").strip()
        
        if symbol and name:
            return f"{symbol} ({name})"
        elif symbol:
            return symbol
        elif name:
            return name
        else:
            return ""

