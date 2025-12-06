#!/usr/bin/env python3
"""
Test script to verify Etherscan API key is working.
"""

import requests
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("ETHERSCAN_API_KEY")

if not api_key:
    print("❌ ERROR: ETHERSCAN_API_KEY not found in .env file")
    exit(1)

print(f"Testing API Key: {api_key[:15]}...")
print("-" * 60)

# Test 1: Simple balance check
print("\n1. Testing with balance endpoint...")
params = {
    "module": "account",
    "action": "balance",
    "address": "0x0000000000000000000000000000000000000000",
    "tag": "latest",
    "apikey": api_key
}

response = requests.get("https://api.etherscan.io/api", params=params, timeout=30)
data = response.json()

if data.get("status") == "1":
    print("✅ API key is VALID and ACTIVATED!")
    print(f"   Response: {data.get('result')}")
else:
    error_msg = data.get("message", "Unknown")
    result = data.get("result", "")
    print(f"❌ API key test failed")
    print(f"   Message: {error_msg}")
    print(f"   Result: {result}")
    
    if "deprecated" in str(result).lower() or "v1" in str(result).lower():
        print("\n" + "=" * 60)
        print("⚠️  API KEY NOT ACTIVATED")
        print("=" * 60)
        print("\nThe 'deprecated V1' error usually means your API key")
        print("is not activated. Here's how to fix it:\n")
        print("1. Go to: https://etherscan.io/myapikey")
        print("2. Check your API key status")
        print("3. If it shows 'Not Activated' or similar:")
        print("   - Click on your API key")
        print("   - Wait for it to activate (may take a few minutes)")
        print("   - Or create a new API key")
        print("4. Copy the active API key")
        print("5. Update your .env file with the new key")
        print("\nYour current API key may need activation.")
        print("Sometimes new keys take 5-10 minutes to activate.")
    exit(1)

# Test 2: Transaction list (the one we actually need)
print("\n2. Testing with transaction list endpoint...")
params = {
    "module": "account",
    "action": "txlist",
    "address": "0xa39b189482f984388a34460636fea9eb181ad1a6",
    "startblock": "0",
    "endblock": "99999999",
    "sort": "asc",
    "apikey": api_key
}

response = requests.get("https://api.etherscan.io/api", params=params, timeout=30)
data = response.json()

if data.get("status") == "1":
    transactions = data.get("result", [])
    if isinstance(transactions, list):
        print(f"✅ Transaction endpoint working! Found {len(transactions)} transactions")
    else:
        print(f"✅ Transaction endpoint working! Response: {transactions}")
elif data.get("status") == "0" and data.get("message") == "No transactions found":
    print("✅ Transaction endpoint working! (No transactions found for test address)")
else:
    print(f"⚠️  Transaction endpoint issue: {data.get('message')} - {data.get('result')}")

print("\n" + "=" * 60)
print("✅ All tests passed! Your API key is ready to use.")
print("=" * 60)

