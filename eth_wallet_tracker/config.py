"""
Configuration management for the Ethereum wallet tracker.
"""

import os
from dotenv import load_dotenv
from typing import Optional

# Load environment variables
load_dotenv()


class Config:
    """Application configuration."""
    
    # API Configuration
    ETHERSCAN_API_KEY: Optional[str] = os.getenv("ETHERSCAN_API_KEY")
    # Etherscan V2 API endpoint (migrated from V1)
    # Documentation: https://docs.etherscan.io/v2-migration
    ETHERSCAN_BASE_URL: str = "https://api.etherscan.io/v2/api"
    # Chain ID: 1 for Ethereum Mainnet
    # See https://api.etherscan.io/v2/chainlist for supported chains
    ETHERSCAN_CHAIN_ID: str = "1"  # Ethereum Mainnet
    
    # Rate limiting (Etherscan free tier: 5 calls/sec)
    API_CALLS_PER_SECOND: int = 4  # Conservative limit
    REQUEST_TIMEOUT: int = 30
    
    # Pagination
    TRANSACTIONS_PER_PAGE: int = 10000  # Etherscan max
    
    # CSV Export
    DEFAULT_OUTPUT_DIR: str = "output"
    CSV_ENCODING: str = "utf-8"
    
    @classmethod
    def validate(cls) -> None:
        """Validate that required configuration is present."""
        if not cls.ETHERSCAN_API_KEY:
            raise ValueError(
                "ETHERSCAN_API_KEY not found in environment variables. "
                "Please set it in your .env file or export it."
            )

