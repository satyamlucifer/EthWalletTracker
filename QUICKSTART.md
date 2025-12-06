# Quick Start Guide

Get up and running with the Ethereum Wallet Transaction Tracker in 5 minutes.

## Step 1: Get Your Etherscan API Key

1. Go to [https://etherscan.io/apis](https://etherscan.io/apis)
2. Sign up for a free account (if you don't have one)
3. Create a new API key
4. Copy your API key

## Step 2: Setup Project

```bash
# Clone or navigate to the project directory
cd EthWalletTracker

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Step 3: Configure API Key

Create a `.env` file in the project root:

```bash
# Create .env file
touch .env  # On Windows: type nul > .env
```

Add your API key to `.env`:

```
ETHERSCAN_API_KEY=your_api_key_here
```

Replace `your_api_key_here` with your actual Etherscan API key.

## Step 4: Run Your First Track

```bash
python main.py 0xa39b189482f984388a34460636fea9eb181ad1a6
```

This will:
1. Fetch all transactions for the wallet
2. Process and categorize them
3. Export to a CSV file in the `output/` directory

## Step 5: Check Your Results

The CSV file will be saved in the `output/` directory with a name like:
```
output/transactions_0xa39b1894...ad1a6_20240115_143022.csv
```

Open it in Excel, Google Sheets, or any CSV viewer to see your transaction history!

## Common Commands

**Track a specific wallet:**
```bash
python main.py 0xa39b189482f984388a34460636fea9eb181ad1a6
```

**Save to custom location:**
```bash
python main.py 0xa39b189482f984388a34460636fea9eb181ad1a6 --output my_transactions.csv
```

**Track specific block range:**
```bash
python main.py 0xa39b189482f984388a34460636fea9eb181ad1a6 --start-block 15000000 --end-block 16000000
```

**Get help:**
```bash
python main.py --help
```

## Troubleshooting

**"ETHERSCAN_API_KEY not found"**
- Make sure you created a `.env` file
- Check that the file is in the project root directory
- Verify the API key is correct (no quotes, no extra spaces)

**"Rate limit exceeded"**
- Wait a few minutes and try again
- Consider upgrading your Etherscan API plan for higher limits

**Empty CSV or no transactions**
- Verify the wallet address is correct
- Check if the wallet has transactions on Etherscan
- Try a different wallet address

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Check [TEST_SCENARIOS.md](TEST_SCENARIOS.md) for testing information
- Review [DESIGN_CONSIDERATIONS.md](DESIGN_CONSIDERATIONS.md) for architecture details

Happy tracking! 🚀

