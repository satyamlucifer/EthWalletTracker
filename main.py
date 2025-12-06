#!/usr/bin/env python3
"""
Main entry point for Ethereum Wallet Transaction Tracker.

Usage:
    python main.py <wallet_address> [--output OUTPUT_PATH] [--start-block START] [--end-block END]
"""

import sys
import argparse
import logging
from eth_wallet_tracker.config import Config
from eth_wallet_tracker.tracker import WalletTracker

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

logger = logging.getLogger(__name__)


def validate_address(address: str) -> bool:
    """Basic Ethereum address validation."""
    if not address.startswith("0x"):
        return False
    if len(address) != 42:
        return False
    try:
        int(address[2:], 16)
        return True
    except ValueError:
        return False


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Track Ethereum wallet transactions and export to CSV",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py 0xa39b189482f984388a34460636fea9eb181ad1a6
  python main.py 0xa39b189482f984388a34460636fea9eb181ad1a6 --output my_transactions.csv
  python main.py 0xa39b189482f984388a34460636fea9eb181ad1a6 --start-block 15000000 --end-block 16000000
        """
    )
    
    parser.add_argument(
        "wallet_address",
        help="Ethereum wallet address to track"
    )
    
    parser.add_argument(
        "--output", "-o",
        help="Output CSV file path (default: auto-generated in output/ directory)"
    )
    
    parser.add_argument(
        "--start-block",
        type=int,
        default=0,
        help="Starting block number (default: 0)"
    )
    
    parser.add_argument(
        "--end-block",
        type=int,
        default=99999999,
        help="Ending block number (default: latest)"
    )
    
    args = parser.parse_args()
    
    # Validate configuration
    try:
        Config.validate()
    except ValueError as e:
        logger.error(str(e))
        logger.error("Please create a .env file with your ETHERSCAN_API_KEY")
        sys.exit(1)
    
    # Validate wallet address
    if not validate_address(args.wallet_address):
        logger.error(f"Invalid Ethereum address: {args.wallet_address}")
        logger.error("Address must start with '0x' and be 42 characters long")
        sys.exit(1)
    
    # Track wallet
    try:
        tracker = WalletTracker()
        csv_path = tracker.track_wallet(
            args.wallet_address,
            start_block=args.start_block,
            end_block=args.end_block,
            output_path=args.output
        )
        
        print(f"\n✅ Success! Transaction history exported to: {csv_path}")
        print(f"   Total transactions processed: Check the CSV file for details")
        
    except KeyboardInterrupt:
        logger.info("Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Failed to track wallet: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

