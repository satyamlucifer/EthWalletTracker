# Design Considerations for Scale & Complex Transactions

This document addresses the bonus questions from the assignment regarding scaling the system and handling complex transactions.

## Question 1: Designing for Larger Scale Systems

### Database Architecture

For a production system handling millions of transactions across thousands of wallets, I would structure the data storage as follows:

#### 1. **Database Choice: Time-Series Database + Relational Database**

**Primary Storage: TimescaleDB (PostgreSQL extension) or InfluxDB**
- **Rationale**: Transaction data is inherently time-series. Time-series databases excel at:
  - Efficient storage and querying of time-ordered data
  - Automatic data compression
  - Fast range queries (e.g., "all transactions in last 30 days")
  - Built-in retention policies

**Schema Design:**

```sql
-- Transactions table (TimescaleDB hypertable)
CREATE TABLE transactions (
    id BIGSERIAL PRIMARY KEY,
    transaction_hash VARCHAR(66) UNIQUE NOT NULL,
    block_number BIGINT NOT NULL,
    block_timestamp TIMESTAMPTZ NOT NULL,
    from_address VARCHAR(42) NOT NULL,
    to_address VARCHAR(42),
    wallet_address VARCHAR(42) NOT NULL, -- Indexed for fast wallet queries
    transaction_type VARCHAR(50) NOT NULL,
    value_wei NUMERIC(78, 0), -- Large numbers for Wei
    value_eth DECIMAL(36, 18), -- Normalized ETH value
    gas_used BIGINT,
    gas_price BIGINT,
    gas_fee_eth DECIMAL(36, 18),
    status VARCHAR(20), -- success, failed, pending
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create hypertable for time-series optimization
SELECT create_hypertable('transactions', 'block_timestamp');

-- Indexes for common queries
CREATE INDEX idx_transactions_wallet ON transactions(wallet_address, block_timestamp DESC);
CREATE INDEX idx_transactions_hash ON transactions(transaction_hash);
CREATE INDEX idx_transactions_type ON transactions(transaction_type);
CREATE INDEX idx_transactions_block ON transactions(block_number);
```

```sql
-- Token transfers table
CREATE TABLE token_transfers (
    id BIGSERIAL PRIMARY KEY,
    transaction_hash VARCHAR(66) NOT NULL,
    block_timestamp TIMESTAMPTZ NOT NULL,
    wallet_address VARCHAR(42) NOT NULL,
    contract_address VARCHAR(42) NOT NULL,
    token_symbol VARCHAR(50),
    token_name VARCHAR(200),
    token_decimals INTEGER,
    token_id VARCHAR(78), -- For NFTs
    value_raw NUMERIC(78, 0), -- Raw token value
    value_normalized DECIMAL(36, 18), -- Normalized value
    from_address VARCHAR(42),
    to_address VARCHAR(42),
    transfer_type VARCHAR(20), -- ERC20, ERC721, ERC1155
    FOREIGN KEY (transaction_hash) REFERENCES transactions(transaction_hash)
);

SELECT create_hypertable('token_transfers', 'block_timestamp');
CREATE INDEX idx_token_wallet ON token_transfers(wallet_address, block_timestamp DESC);
CREATE INDEX idx_token_contract ON token_transfers(contract_address);
```

#### 2. **Caching Layer: Redis**

- **Purpose**: Cache frequently accessed data
- **Cache Strategy**:
  - Wallet transaction summaries (last 7 days, 30 days)
  - Token metadata (symbol, name, decimals) - TTL: 24 hours
  - Recent transactions (last 100 transactions per wallet) - TTL: 5 minutes
  - API responses for rate-limited endpoints - TTL: 1 hour

#### 3. **Data Partitioning Strategy**

- **Time-based partitioning**: Partition by month or quarter
- **Wallet-based sharding**: For extremely large scale, shard by wallet address hash
- **Archive old data**: Move transactions older than 2 years to cold storage (S3, Glacier)

#### 4. **Data Retrieval Optimization**

```python
# Example optimized query patterns

# 1. Get recent transactions for a wallet (most common query)
SELECT * FROM transactions 
WHERE wallet_address = $1 
  AND block_timestamp >= NOW() - INTERVAL '30 days'
ORDER BY block_timestamp DESC 
LIMIT 100;

# 2. Get transactions by type
SELECT * FROM transactions 
WHERE wallet_address = $1 
  AND transaction_type = $2
ORDER BY block_timestamp DESC;

# 3. Aggregate wallet statistics
SELECT 
    transaction_type,
    COUNT(*) as count,
    SUM(value_eth) as total_value,
    SUM(gas_fee_eth) as total_gas
FROM transactions
WHERE wallet_address = $1
  AND block_timestamp >= $2
GROUP BY transaction_type;
```

#### 5. **ETL Pipeline Architecture**

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌─────────────┐
│  Etherscan  │────▶│  Message     │────▶│  Processing │────▶│  Database   │
│     API     │     │   Queue      │     │   Workers   │     │             │
└─────────────┘     └──────────────┘     └─────────────┘     └─────────────┘
                            │
                            ▼
                    ┌──────────────┐
                    │   Cache      │
                    │   (Redis)    │
                    └──────────────┘
```

**Components:**
- **Message Queue (RabbitMQ/Kafka)**: Decouple API fetching from processing
- **Worker Pool**: Parallel processing of transactions
- **Idempotency**: Ensure no duplicate transactions stored
- **Incremental Updates**: Track last processed block per wallet

#### 6. **API Design for Retrieval**

```python
# RESTful API endpoints
GET /api/v1/wallets/{address}/transactions
  - Query params: type, start_date, end_date, limit, offset
  - Response: Paginated transaction list

GET /api/v1/wallets/{address}/summary
  - Response: Aggregated statistics (total value, transaction count, etc.)

GET /api/v1/wallets/{address}/tokens
  - Response: List of unique tokens held/transferred
```

### Trade-offs Considered

1. **Storage vs. Query Speed**
   - **Choice**: Store normalized data (ETH values, timestamps) for fast queries
   - **Trade-off**: More storage space, but eliminates need for on-the-fly calculations

2. **Real-time vs. Batch Processing**
   - **Choice**: Hybrid approach - real-time for recent transactions, batch for historical
   - **Trade-off**: Slight delay for historical data, but better API rate limit management

3. **Normalization vs. Denormalization**
   - **Choice**: Partially denormalized (wallet_address in transactions table)
   - **Trade-off**: Some data duplication, but faster queries without joins

4. **Database vs. File Storage**
   - **Choice**: Database for queryable data, file storage (S3) for raw API responses
   - **Trade-off**: More complex architecture, but better for audit and reprocessing

---

## Question 2: Handling Complex Transactions

### Example: Uniswap Add Liquidity Transaction

The transaction [0x5151b1e1e3543f45a07b2b3056318b85d55b86c661967242c78a78f65e439601](https://etherscan.io/tx/0x5151b1e1e3543b45a07b2b3056318b85d55b86c661967242c78a78f65e439601) represents adding liquidity to a Uniswap pool, which involves multiple operations:

1. Transfer of Token A to the pool
2. Transfer of Token B to the pool
3. Receipt of LP (Liquidity Provider) tokens
4. Contract interaction with Uniswap router
5. Internal transactions within the Uniswap contract

### Challenges

#### 1. **Multi-Step Operations**
- A single transaction hash contains multiple logical operations
- Need to parse contract logs to understand the full operation
- Multiple token transfers in one transaction

#### 2. **Contract Log Parsing**
- Must decode event logs (Transfer, Mint, Swap events)
- Understand contract ABIs to parse correctly
- Handle different DEX protocols (Uniswap, SushiSwap, etc.)

#### 3. **Value Attribution**
- How to attribute gas fees across multiple operations?
- How to represent the "value" of a liquidity addition?
- LP token receipt needs special handling

### Proposed Solution

#### 1. **Enhanced Transaction Model**

```sql
-- Main transaction record
CREATE TABLE transactions (
    -- ... existing fields ...
    is_complex BOOLEAN DEFAULT FALSE,
    operation_type VARCHAR(50), -- 'swap', 'add_liquidity', 'remove_liquidity', etc.
    protocol VARCHAR(50), -- 'uniswap_v2', 'uniswap_v3', 'sushiswap', etc.
);

-- Sub-operations within a complex transaction
CREATE TABLE transaction_operations (
    id BIGSERIAL PRIMARY KEY,
    transaction_hash VARCHAR(66) NOT NULL,
    operation_index INTEGER NOT NULL,
    operation_type VARCHAR(50), -- 'token_transfer_in', 'token_transfer_out', 'lp_mint', etc.
    token_address VARCHAR(42),
    token_symbol VARCHAR(50),
    amount DECIMAL(36, 18),
    direction VARCHAR(10), -- 'in', 'out'
    FOREIGN KEY (transaction_hash) REFERENCES transactions(transaction_hash)
);
```

#### 2. **Contract Log Parser**

```python
class ContractLogParser:
    """Parse contract event logs to understand complex operations."""
    
    # Known contract ABIs and event signatures
    UNISWAP_V2_ROUTER_ABI = {...}
    UNISWAP_V2_PAIR_ABI = {...}
    
    def parse_transaction(self, tx_hash: str, logs: List[Dict]) -> Dict:
        """Parse transaction logs to identify operation type and sub-operations."""
        
        # Identify protocol by contract address
        protocol = self._identify_protocol(logs)
        
        # Parse based on protocol
        if protocol == "uniswap_v2":
            return self._parse_uniswap_v2(logs)
        elif protocol == "uniswap_v3":
            return self._parse_uniswap_v3(logs)
        # ... other protocols
        
    def _parse_uniswap_v2(self, logs: List[Dict]) -> Dict:
        """Parse Uniswap V2 operation."""
        operations = []
        
        for log in logs:
            event_signature = log['topics'][0]
            
            if event_signature == TRANSFER_EVENT:
                # Parse Transfer event
                operations.append({
                    'type': 'token_transfer',
                    'token': log['address'],
                    'from': decode_address(log['topics'][1]),
                    'to': decode_address(log['topics'][2]),
                    'amount': decode_uint256(log['data'])
                })
            elif event_signature == MINT_EVENT:
                # Parse Mint event (LP token minting)
                operations.append({
                    'type': 'lp_mint',
                    'amount': decode_uint256(log['data'])
                })
            elif event_signature == SYNC_EVENT:
                # Parse Sync event (liquidity update)
                operations.append({
                    'type': 'liquidity_sync',
                    'reserve0': decode_uint112(log['data'][:32]),
                    'reserve1': decode_uint112(log['data'][32:64])
                })
        
        # Determine operation type
        if any(op['type'] == 'lp_mint' for op in operations):
            return {
                'operation_type': 'add_liquidity',
                'protocol': 'uniswap_v2',
                'operations': operations
            }
        # ... other operation types
```

#### 3. **Enhanced CSV Export**

For complex transactions, the CSV could include:

```csv
Transaction Hash,Date & Time,Transaction Type,Operation Type,Protocol,Asset,Amount,Direction,...
0x5151...,2024-01-15,Contract Interaction,Add Liquidity,Uniswap V2,USDC,-1000.0,out,...
0x5151...,2024-01-15,Contract Interaction,Add Liquidity,Uniswap V2,ETH,-0.5,out,...
0x5151...,2024-01-15,Contract Interaction,Add Liquidity,Uniswap V2,UNI-V2,0.001,in,...
```

Or a separate "Complex Transactions" sheet with detailed breakdown.

#### 4. **Trade-offs for Complex Transactions**

| Aspect | Simple Approach | Complex Approach | Trade-off |
|--------|----------------|------------------|-----------|
| **Storage** | Store as single transaction | Store with sub-operations | More storage, better detail |
| **Processing** | Basic log parsing | Full ABI decoding | Slower processing, more accurate |
| **Maintenance** | Low maintenance | Requires ABI updates | Higher maintenance, better UX |
| **Accuracy** | May miss details | Complete operation view | More accurate, more complex |
| **Performance** | Fast | Slower (more parsing) | Performance vs. completeness |

#### 5. **Recommended Approach**

**Hybrid Strategy:**

1. **Phase 1: Basic Complex Transaction Handling**
   - Mark transactions as "complex" if they have multiple token transfers
   - Store all token transfers separately
   - Add a note field indicating it's a DEX interaction

2. **Phase 2: Protocol-Specific Parsing**
   - Implement parsers for top 5-10 protocols (Uniswap, SushiSwap, etc.)
   - Use contract ABIs to decode events
   - Store operation metadata

3. **Phase 3: Generic Event Parser**
   - Generic parser for unknown protocols
   - Extract all Transfer events
   - Allow manual categorization

**Implementation Priority:**
1. ✅ Handle multiple token transfers in one transaction
2. ✅ Identify DEX interactions (by contract address)
3. ⏳ Parse specific operation types (swap, add liquidity, etc.)
4. ⏳ Support for all major DeFi protocols

### Additional Considerations

1. **Gas Attribution**: For complex transactions, attribute gas proportionally or to the primary operation
2. **Value Calculation**: For liquidity operations, calculate "net value" based on LP token value
3. **Error Handling**: Gracefully handle unknown protocols or malformed logs
4. **Extensibility**: Design parser system to easily add new protocols

### Example Implementation Snippet

```python
def process_complex_transaction(tx: Dict, logs: List[Dict]) -> List[Dict]:
    """Process a complex transaction with multiple operations."""
    
    parser = ContractLogParser()
    parsed = parser.parse_transaction(tx['hash'], logs)
    
    operations = []
    for op in parsed['operations']:
        operations.append({
            'transaction_hash': tx['hash'],
            'date_time': format_timestamp(tx['timestamp']),
            'transaction_type': 'Contract Interaction',
            'operation_type': parsed['operation_type'],
            'protocol': parsed['protocol'],
            'asset_symbol': op['token_symbol'],
            'value_amount': op['amount'],
            'direction': op['direction'],
            # ... other fields
        })
    
    return operations
```

This approach provides:
- ✅ Detailed breakdown of complex operations
- ✅ Protocol identification
- ✅ Multiple asset tracking within one transaction
- ✅ Extensible architecture for new protocols
- ⚠️ Increased complexity and processing time
- ⚠️ Requires maintaining protocol ABIs

