# Test Scenarios Documentation

This document outlines the critical test cases and scenarios that should be covered when testing the Ethereum Wallet Transaction Tracker.

## 1. API Integration Tests

### 1.1 Successful API Response
- **Test**: Verify successful retrieval of transactions from Etherscan API
- **Input**: Valid wallet address with known transactions
- **Expected**: All transaction types are fetched successfully
- **Validation**: Check that API responses contain expected fields

### 1.2 Rate Limiting
- **Test**: Verify rate limiting prevents API limit violations
- **Input**: Multiple rapid requests
- **Expected**: Requests are spaced appropriately (4 calls/sec)
- **Validation**: Monitor request timestamps and verify spacing

### 1.3 API Error Handling
- **Test**: Handle invalid API key
- **Input**: Invalid or missing API key
- **Expected**: Clear error message indicating API key issue
- **Validation**: Error is caught and user-friendly message displayed

### 1.4 Network Failures
- **Test**: Handle network timeouts and connection errors
- **Input**: Simulated network failure
- **Expected**: Graceful error handling with retry logic
- **Validation**: Error logged and operation fails gracefully

### 1.5 Empty Response Handling
- **Test**: Handle wallets with no transactions
- **Input**: Wallet address with zero transactions
- **Expected**: Empty CSV or appropriate message
- **Validation**: No crashes, appropriate handling of empty data

## 2. Transaction Processing Tests

### 2.1 Normal ETH Transfer
- **Test**: Process standard ETH send/receive
- **Input**: Transaction with value > 0, no contract interaction
- **Expected**: Categorized as "ETH Transfer"
- **Validation**: All fields populated correctly (hash, addresses, value, gas)

### 2.2 Contract Interaction Detection
- **Test**: Identify contract interactions vs simple transfers
- **Input**: Transaction with input data to a contract
- **Expected**: Categorized as "Contract Interaction"
- **Validation**: Transaction type correctly identified

### 2.3 Internal Transaction Processing
- **Test**: Process internal transactions (contract-to-contract)
- **Input**: Internal transaction data
- **Expected**: Categorized as "Internal Transfer"
- **Validation**: From/to addresses and value correctly extracted

### 2.4 ERC-20 Token Transfer
- **Test**: Process standard token transfers
- **Input**: ERC-20 transfer transaction
- **Expected**: Categorized as "ERC-20", contract address and symbol included
- **Validation**: Token amount calculated correctly using decimals

### 2.5 ERC-721 NFT Transfer
- **Test**: Process NFT transfers
- **Input**: ERC-721 transfer transaction
- **Expected**: Categorized as "ERC-721", token ID included
- **Validation**: Token ID, contract address, and collection name present

### 2.6 ERC-1155 Transfer
- **Test**: Process ERC-1155 multi-token transfers
- **Input**: ERC-1155 transfer transaction
- **Expected**: Categorized as "ERC-1155", token ID and value included
- **Validation**: All relevant fields populated

### 2.7 Zero Address Handling
- **Test**: Handle zero address (0x0000...0000) correctly
- **Input**: Transaction involving zero address (e.g., token burn)
- **Expected**: Zero address displayed correctly, not filtered out
- **Validation**: Transaction appears in CSV with zero address

### 2.8 Invalid/Missing Data
- **Test**: Handle transactions with missing or invalid fields
- **Input**: Transaction with missing timestamp, value, or other fields
- **Expected**: Default values used, no crashes
- **Validation**: Graceful handling, logging of issues

## 3. Data Validation Tests

### 3.1 Address Format Validation
- **Test**: Validate Ethereum address format
- **Input**: Various address formats (valid, invalid, missing 0x, wrong length)
- **Expected**: Only valid addresses accepted
- **Validation**: Error messages for invalid addresses

### 3.2 Block Number Validation
- **Test**: Validate block number ranges
- **Input**: start_block > end_block, negative numbers, very large numbers
- **Expected**: Appropriate validation and error messages
- **Validation**: Invalid ranges rejected

### 3.3 CSV Output Validation
- **Test**: Verify CSV format and completeness
- **Input**: Various transaction types
- **Expected**: All required columns present, data correctly formatted
- **Validation**: CSV opens correctly in Excel/Google Sheets, all fields populated

### 3.4 Data Type Consistency
- **Test**: Verify consistent data types across transactions
- **Input**: Mixed transaction types
- **Expected**: Consistent formatting (dates, numbers, addresses)
- **Validation**: All rows follow same format

## 4. Edge Cases

### 4.1 Empty Wallet
- **Test**: Handle wallet with zero transactions
- **Input**: New wallet address with no activity
- **Expected**: Empty CSV or message indicating no transactions
- **Validation**: No errors, graceful handling

### 4.2 Large Wallet (160,000+ transactions)
- **Test**: Process wallet with massive transaction history
- **Input**: Wallet address with 160,000+ transactions
- **Expected**: All transactions processed, CSV generated
- **Validation**: Performance acceptable, all data present

### 4.3 Token-Only Wallet
- **Test**: Wallet with only token transfers, no ETH transfers
- **Input**: Wallet that only interacts with tokens
- **Expected**: Only token transfers in CSV
- **Validation**: No ETH transfers, all token transfers present

### 4.4 NFT-Only Wallet
- **Test**: Wallet with only NFT transfers
- **Input**: Wallet that only trades NFTs
- **Expected**: Only NFT transfers in CSV
- **Validation**: Token IDs present, correct categorization

### 4.5 Historical Transactions
- **Test**: Process very old transactions (pre-2016)
- **Input**: Wallet with transactions from early Ethereum
- **Expected**: All historical transactions included
- **Validation**: Timestamps correct, data complete

### 4.6 Mixed Transaction Types
- **Test**: Wallet with all transaction types
- **Input**: Wallet with ETH, tokens, NFTs, and contract interactions
- **Expected**: All types correctly categorized and exported
- **Validation**: CSV contains all types with correct labels

## 5. Integration Tests

### 5.1 End-to-End Workflow
- **Test**: Complete workflow from CLI to CSV generation
- **Input**: Sample wallet address via command line
- **Expected**: CSV file generated with all transactions
- **Validation**: File exists, contains expected data, format correct

### 5.2 Custom Output Path
- **Test**: Specify custom output file path
- **Input**: Wallet address + custom output path
- **Expected**: CSV saved to specified location
- **Validation**: File at correct location, data correct

### 5.3 Block Range Filtering
- **Test**: Filter transactions by block range
- **Input**: Wallet address + start/end block numbers
- **Expected**: Only transactions in range included
- **Validation**: CSV contains only transactions within range

### 5.4 Output Directory Creation
- **Test**: Automatic creation of output directory
- **Input**: Run with default output (output/ directory)
- **Expected**: Directory created if doesn't exist
- **Validation**: Directory exists, file saved correctly

## 6. Performance Tests

### 6.1 Response Time
- **Test**: Measure time to process various wallet sizes
- **Input**: Wallets with 10, 100, 1000, 10000, 100000+ transactions
- **Expected**: Reasonable processing time (considering rate limits)
- **Validation**: Time scales appropriately, no timeouts

### 6.2 Memory Usage
- **Test**: Monitor memory consumption for large wallets
- **Input**: Wallet with 160,000+ transactions
- **Expected**: Memory usage remains reasonable
- **Validation**: No memory leaks, efficient data structures

### 6.3 Concurrent Requests
- **Test**: Handle multiple wallet tracking requests
- **Input**: Multiple wallet addresses processed simultaneously
- **Expected**: Rate limiting prevents API violations
- **Validation**: All requests complete successfully

## 7. Error Recovery Tests

### 7.1 Partial Failure Recovery
- **Test**: Handle partial API failures gracefully
- **Input**: Some API calls succeed, others fail
- **Expected**: Successful calls processed, failures logged
- **Validation**: Partial data exported, errors clearly indicated

### 7.2 Interrupted Execution
- **Test**: Handle user interruption (Ctrl+C)
- **Input**: Interrupt during execution
- **Expected**: Graceful shutdown, no corrupted files
- **Validation**: No partial CSV files, clean exit

## Test Data

### Sample Addresses for Testing

1. **Small Wallet**: `0xa39b189482f984388a34460636fea9eb181ad1a6`
   - Moderate transaction count
   - Good for basic testing

2. **Large Wallet**: `0xfb50526f49894b78541b776f5aaefe43e3bd8590`
   - 160,000+ transactions
   - Stress testing

3. **Token-Heavy Wallet**: `0xd620AADaBaA20d2af700853C4504028cba7C3333`
   - Many token transfers
   - Token processing validation

## Implementation Notes

When implementing these tests:

1. **Unit Tests**: Use pytest or unittest for individual component testing
2. **Integration Tests**: Test full workflow with mock API responses
3. **Mocking**: Use libraries like `responses` or `unittest.mock` for API mocking
4. **Fixtures**: Create test fixtures with sample transaction data
5. **CI/CD**: Integrate tests into CI pipeline for automated validation

## Priority Levels

- **P0 (Critical)**: Tests 1.1, 1.3, 2.1, 2.4, 3.1, 5.1
- **P1 (High)**: Tests 1.2, 2.2, 2.3, 2.5, 4.2, 5.2
- **P2 (Medium)**: Tests 1.4, 2.6, 2.7, 3.2, 4.1, 6.1
- **P3 (Low)**: Tests 1.5, 2.8, 3.3, 3.4, 4.3-4.6, 6.2, 6.3, 7.1, 7.2

