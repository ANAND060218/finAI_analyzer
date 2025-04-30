"""Quick test for new company symbols not in original sample list"""
import httpx
import json

BASE_URL = "http://localhost:8000"

def test_new_company():
    print("Testing companies NOT in original sample data...")
    
    # Test TATASTEEL - not in original 10 sample companies
    print("\n1. Testing TATASTEEL search...")
    try:
        r = httpx.get(f"{BASE_URL}/companies/search?q=TATASTEEL", timeout=30.0)
        print(f"   Status: {r.status_code}")
        print(f"   Response: {json.dumps(r.json(), indent=2)}")
    except Exception as e:
        print(f"   ERROR: {e}")
    
    print("\n2. Getting full analysis for TATASTEEL...")
    try:
        r = httpx.get(f"{BASE_URL}/analysis/TATASTEEL", timeout=60.0)
        print(f"   Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(f"   Company: {data.get('company', {}).get('name')}")
            print(f"   Sector: {data.get('company', {}).get('sector')}")
            print(f"   Industry: {data.get('company', {}).get('industry')}")
            print(f"   Income Statements: {len(data.get('income_statements', []))} years")
            print(f"   Balance Sheets: {len(data.get('balance_sheets', []))} years")
            print(f"   Ratios: {len(data.get('ratios', []))} years")
            print(f"   Verdict: {data.get('investment_summary', {}).get('verdict')}")
            
            # Print latest income statement revenue
            if data.get('income_statements'):
                latest = data['income_statements'][0]
                print(f"   Latest Revenue (FY{latest.get('fiscal_year')}): Rs. {latest.get('revenue'):,.0f} Cr" if latest.get('revenue') else "   Revenue: N/A")
        else:
            print(f"   Error: {r.text[:500]}")
    except Exception as e:
        print(f"   ERROR: {e}")
    
    # Test ZOMATO - new age stock
    print("\n3. Getting data for ZOMATO...")
    try:
        r = httpx.get(f"{BASE_URL}/analysis/ZOMATO", timeout=60.0)
        print(f"   Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(f"   Company: {data.get('company', {}).get('name')}")
            print(f"   Sector: {data.get('company', {}).get('sector')}")
            print(f"   Income Statements: {len(data.get('income_statements', []))} years")
            print(f"   Verdict: {data.get('investment_summary', {}).get('verdict')}")
        else:
            print(f"   Error: {r.text[:300]}")
    except Exception as e:
        print(f"   ERROR: {e}")

if __name__ == "__main__":
    test_new_company()
