"""Test script to verify API endpoints"""
import httpx
import json

BASE_URL = "http://localhost:8000"

def test_api():
    print("="*50)
    print("Testing FinAI API Endpoints")
    print("="*50)
    
    # Test 1: Root endpoint
    print("\n1. Testing root endpoint...")
    try:
        r = httpx.get(f"{BASE_URL}/")
        print(f"   Status: {r.status_code}")
        print(f"   Response: {r.json()}")
    except Exception as e:
        print(f"   ERROR: {e}")
    
    # Test 2: Search companies
    print("\n2. Testing company search...")
    try:
        r = httpx.get(f"{BASE_URL}/companies/search?q=RELIANCE")
        print(f"   Status: {r.status_code}")
        print(f"   Response: {json.dumps(r.json(), indent=2)}")
    except Exception as e:
        print(f"   ERROR: {e}")
    
    # Test 3: Get company (this should create sample data)
    print("\n3. Testing get company (first fetch)...")
    try:
        r = httpx.get(f"{BASE_URL}/companies/RELIANCE", timeout=30.0)
        print(f"   Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(f"   Company: {data.get('name', 'N/A')}")
            print(f"   Symbol: {data.get('symbol', 'N/A')}")
        else:
            print(f"   Error: {r.text}")
    except Exception as e:
        print(f"   ERROR: {e}")
    
    # Test 4: Get full analysis
    print("\n4. Testing full analysis...")
    try:
        r = httpx.get(f"{BASE_URL}/analysis/RELIANCE", timeout=60.0)
        print(f"   Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(f"   Company: {data.get('company', {}).get('name', 'N/A')}")
            print(f"   Income Statements: {len(data.get('income_statements', []))} years")
            print(f"   Balance Sheets: {len(data.get('balance_sheets', []))} years")
            print(f"   Cash Flows: {len(data.get('cash_flows', []))} years")
            print(f"   Ratios: {len(data.get('ratios', []))} years")
            print(f"   Red Flags: {len(data.get('red_flags', []))}")
            print(f"   Valuation: {data.get('valuation', {})}")
            print(f"   Investment Summary: {data.get('investment_summary', {}).get('verdict', 'N/A')}")
        else:
            print(f"   Error: {r.text}")
    except Exception as e:
        print(f"   ERROR: {e}")
    
    # Test 5: Comparison
    print("\n5. Testing comparison...")
    try:
        # First fetch TCS
        httpx.get(f"{BASE_URL}/companies/TCS", timeout=30.0)
        r = httpx.get(f"{BASE_URL}/comparison?symbols=RELIANCE,TCS", timeout=60.0)
        print(f"   Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(f"   Companies compared: {len(data.get('companies', []))}")
            print(f"   Metrics: {len(data.get('metrics', []))}")
            print(f"   Ranking: {data.get('ranking', {})}")
        else:
            print(f"   Error: {r.text}")
    except Exception as e:
        print(f"   ERROR: {e}")
    
    print("\n" + "="*50)
    print("API Testing Complete")
    print("="*50)

if __name__ == "__main__":
    test_api()
