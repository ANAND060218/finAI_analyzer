"""
NSE India Data Fetcher Service
Fetches publicly available data from NSE India
"""
import httpx
import asyncio
import time
from datetime import datetime, date
from typing import Optional, Dict, Any, List
import random

# Rate limiting: 1 request per 5-7 seconds
RATE_LIMIT_MIN = 5
RATE_LIMIT_MAX = 7
last_request_time = 0


class NSEFetcher:
    """Service to fetch data from NSE India public APIs"""
    
    BASE_URL = "https://www.nseindia.com"
    
    # Headers to mimic browser request
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
    }
    
    def __init__(self):
        self.session_cookies = None
        self.last_request = 0
    
    async def _rate_limit(self):
        """Enforce rate limiting"""
        global last_request_time
        now = time.time()
        wait_time = random.uniform(RATE_LIMIT_MIN, RATE_LIMIT_MAX)
        elapsed = now - last_request_time
        if elapsed < wait_time:
            await asyncio.sleep(wait_time - elapsed)
        last_request_time = time.time()
    
    async def _get_session(self, client: httpx.AsyncClient):
        """Initialize session by visiting homepage"""
        if self.session_cookies is None:
            response = await client.get(self.BASE_URL, headers=self.HEADERS)
            self.session_cookies = response.cookies
    
    async def _make_request(self, endpoint: str) -> Optional[Dict[Any, Any]]:
        """Make rate-limited request to NSE"""
        await self._rate_limit()
        
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            try:
                # Get session cookies first
                await self._get_session(client)
                
                url = f"{self.BASE_URL}{endpoint}"
                response = await client.get(
                    url, 
                    headers=self.HEADERS,
                    cookies=self.session_cookies
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    print(f"NSE API Error: {response.status_code} for {endpoint}")
                    return None
            except Exception as e:
                print(f"NSE Fetch Error: {e}")
                return None
    
    async def search_companies(self, query: str) -> List[Dict]:
        """Search for companies by name or symbol"""
        # Note: NSE doesn't have a direct search API
        # We'll use the symbol lookup endpoint
        endpoint = f"/api/search/autocomplete?q={query}"
        data = await self._make_request(endpoint)
        
        if data and "symbols" in data:
            return [
                {
                    "symbol": item.get("symbol", ""),
                    "name": item.get("symbol_info", ""),
                }
                for item in data["symbols"][:10]  # Limit to 10 results
            ]
        return []
    
    async def get_quote(self, symbol: str) -> Optional[Dict]:
        """Get current quote for a symbol"""
        endpoint = f"/api/quote-equity?symbol={symbol.upper()}"
        data = await self._make_request(endpoint)
        
        if data and "priceInfo" in data:
            info = data.get("info", {})
            price_info = data.get("priceInfo", {})
            metadata = data.get("metadata", {})
            
            return {
                "symbol": info.get("symbol"),
                "name": info.get("companyName"),
                "isin": metadata.get("isin"),
                "industry": metadata.get("industry"),
                "sector": metadata.get("sector"),
                "current_price": price_info.get("lastPrice"),
                "change": price_info.get("change"),
                "change_percent": price_info.get("pChange"),
                "open": price_info.get("open"),
                "high": price_info.get("dayHigh"),
                "low": price_info.get("dayLow"),
                "close": price_info.get("close"),
                "volume": data.get("preOpenMarket", {}).get("totalTradedVolume"),
                "52w_high": price_info.get("weekHighLow", {}).get("max"),
                "52w_low": price_info.get("weekHighLow", {}).get("min"),
            }
        return None
    
    async def get_financial_results(self, symbol: str) -> Optional[Dict]:
        """Get financial results from corporate filings"""
        endpoint = f"/api/corporates?symbol={symbol.upper()}"
        return await self._make_request(endpoint)
    
    async def get_shareholding_pattern(self, symbol: str) -> Optional[List[Dict]]:
        """Get shareholding pattern data"""
        endpoint = f"/api/quote-equity?symbol={symbol.upper()}&section=trade_info"
        data = await self._make_request(endpoint)
        
        if data and "shareholdingPattern" in data:
            return data["shareholdingPattern"]
        return None
    
    async def get_historical_data(
        self, 
        symbol: str, 
        from_date: date, 
        to_date: date
    ) -> Optional[List[Dict]]:
        """Get historical price data"""
        from_str = from_date.strftime("%d-%m-%Y")
        to_str = to_date.strftime("%d-%m-%Y")
        
        endpoint = f"/api/historical/cm/equity?symbol={symbol.upper()}&from={from_str}&to={to_str}"
        data = await self._make_request(endpoint)
        
        if data and "data" in data:
            return data["data"]
        return None
    
    async def get_corporate_actions(self, symbol: str) -> Optional[List[Dict]]:
        """Get corporate actions (dividends, bonuses, splits)"""
        endpoint = f"/api/corporates-corporateActions?symbol={symbol.upper()}"
        return await self._make_request(endpoint)
    
    async def get_board_meetings(self, symbol: str) -> Optional[List[Dict]]:
        """Get board meeting announcements"""
        endpoint = f"/api/corporate-board-meeting?symbol={symbol.upper()}"
        return await self._make_request(endpoint)


# Create singleton instance
nse_fetcher = NSEFetcher()


# ============ Sample/Demo Data Generator ============

def generate_sample_financials(symbol: str, years: int = 10) -> Dict:
    """
    Generate sample financial data for demo purposes.
    In production, this would be replaced with actual NSE data.
    """
    import random
    
    current_year = datetime.now().year
    
    # Base values (varies by company type)
    base_revenue = random.uniform(5000, 50000)  # In crores
    growth_rate = random.uniform(0.08, 0.20)
    
    financials = {
        "income_statements": [],
        "balance_sheets": [],
        "cash_flows": [],
        "shareholdings": [],
    }
    
    for i in range(years):
        year = current_year - years + i + 1
        
        # Income Statement
        revenue = base_revenue * ((1 + growth_rate) ** i)
        ebitda = revenue * random.uniform(0.15, 0.30)
        depreciation = ebitda * random.uniform(0.10, 0.20)
        ebit = ebitda - depreciation
        interest = revenue * random.uniform(0.02, 0.08)
        pbt = ebit - interest
        tax = pbt * 0.25
        net_profit = pbt - tax
        
        financials["income_statements"].append({
            "fiscal_year": year,
            "revenue": round(revenue, 2),
            "ebitda": round(ebitda, 2),
            "depreciation": round(depreciation, 2),
            "ebit": round(ebit, 2),
            "interest_expense": round(interest, 2),
            "pbt": round(pbt, 2),
            "tax": round(tax, 2),
            "net_profit": round(net_profit, 2),
            "eps": round(net_profit / 100, 2),  # Simplified
        })
        
        # Balance Sheet
        total_assets = revenue * random.uniform(1.5, 3.0)
        total_debt = total_assets * random.uniform(0.2, 0.5)
        equity = total_assets - total_debt
        
        financials["balance_sheets"].append({
            "fiscal_year": year,
            "total_assets": round(total_assets, 2),
            "fixed_assets": round(total_assets * 0.6, 2),
            "current_assets": round(total_assets * 0.4, 2),
            "cash_equivalents": round(total_assets * 0.1, 2),
            "inventory": round(total_assets * 0.15, 2),
            "receivables": round(total_assets * 0.12, 2),
            "total_liabilities": round(total_debt, 2),
            "current_liabilities": round(total_debt * 0.4, 2),
            "long_term_debt": round(total_debt * 0.6, 2),
            "shareholders_equity": round(equity, 2),
            "total_debt": round(total_debt, 2),
            "net_worth": round(equity, 2),
        })
        
        # Cash Flow
        ocf = net_profit + depreciation + random.uniform(-50, 50)
        capex = depreciation * random.uniform(0.8, 1.5)
        fcf = ocf - capex
        
        financials["cash_flows"].append({
            "fiscal_year": year,
            "operating_cash_flow": round(ocf, 2),
            "investing_cash_flow": round(-capex * 1.2, 2),
            "financing_cash_flow": round(random.uniform(-200, 100), 2),
            "capex": round(capex, 2),
            "free_cash_flow": round(fcf, 2),
        })
    
    # Shareholding (quarterly for last 2 years)
    for q in range(8):
        quarter_end = date(current_year - 1 + (q // 4), ((q % 4) + 1) * 3, 30 if ((q % 4) + 1) * 3 != 3 else 31)
        
        promoter = random.uniform(45, 75)
        pledged = promoter * random.uniform(0, 0.15)
        fii = random.uniform(10, 30)
        dii = random.uniform(10, 25)
        public = 100 - promoter - fii - dii
        
        financials["shareholdings"].append({
            "quarter_end": quarter_end.isoformat(),
            "promoter_holding": round(promoter, 2),
            "promoter_pledged": round(pledged, 2),
            "fii_holding": round(fii, 2),
            "dii_holding": round(dii, 2),
            "public_holding": round(public, 2),
        })
    
    return financials


# Sample company data for demo
SAMPLE_COMPANIES = {
    "RELIANCE": {
        "name": "Reliance Industries Limited",
        "isin": "INE002A01018",
        "sector": "Energy",
        "industry": "Refineries",
        "market_cap_category": "Large Cap",
        "business_description": "Reliance Industries Limited is an Indian multinational conglomerate company, headquartered in Mumbai. It has diverse businesses including energy, petrochemicals, natural gas, retail, telecommunications, mass media, and textiles.",
    },
    "TCS": {
        "name": "Tata Consultancy Services Limited",
        "isin": "INE467B01029",
        "sector": "Information Technology",
        "industry": "IT Services",
        "market_cap_category": "Large Cap",
        "business_description": "Tata Consultancy Services is an Indian multinational information technology services and consulting company headquartered in Mumbai. It is a part of the Tata Group and operates in 150 locations across 46 countries.",
    },
    "HDFCBANK": {
        "name": "HDFC Bank Limited",
        "isin": "INE040A01034",
        "sector": "Financial Services",
        "industry": "Banks",
        "market_cap_category": "Large Cap",
        "business_description": "HDFC Bank Limited is an Indian banking and financial services company, headquartered in Mumbai. It is India's largest private sector bank by assets and world's 10th largest bank by market capitalisation.",
    },
    "INFY": {
        "name": "Infosys Limited",
        "isin": "INE009A01021",
        "sector": "Information Technology",
        "industry": "IT Services",
        "market_cap_category": "Large Cap",
        "business_description": "Infosys Limited is an Indian multinational corporation that provides business consulting, information technology and outsourcing services. The company is headquartered in Bangalore.",
    },
    "ICICIBANK": {
        "name": "ICICI Bank Limited",
        "isin": "INE090A01021",
        "sector": "Financial Services",
        "industry": "Banks",
        "market_cap_category": "Large Cap",
        "business_description": "ICICI Bank Limited is an Indian multinational bank and financial services company headquartered in Mumbai. It offers a wide range of banking products and financial services.",
    },
    "HINDUNILVR": {
        "name": "Hindustan Unilever Limited",
        "isin": "INE030A01027",
        "sector": "FMCG",
        "industry": "Personal Products",
        "market_cap_category": "Large Cap",
        "business_description": "Hindustan Unilever Limited is a British-Indian fast-moving consumer goods company headquartered in Mumbai. It is a subsidiary of Unilever, a British company.",
    },
    "BHARTIARTL": {
        "name": "Bharti Airtel Limited",
        "isin": "INE397D01024",
        "sector": "Telecommunication",
        "industry": "Telecom Services",
        "market_cap_category": "Large Cap",
        "business_description": "Bharti Airtel Limited is an Indian multinational telecommunications services company based in New Delhi. It operates in 18 countries across South Asia and Africa.",
    },
    "ITC": {
        "name": "ITC Limited",
        "isin": "INE154A01025",
        "sector": "FMCG",
        "industry": "Tobacco & FMCG",
        "market_cap_category": "Large Cap",
        "business_description": "ITC Limited is an Indian multinational conglomerate company headquartered in Kolkata. ITC has a diversified presence in FMCG, Hotels, Packaging, Paperboards, Agri Business and Information Technology.",
    },
    "SBIN": {
        "name": "State Bank of India",
        "isin": "INE062A01020",
        "sector": "Financial Services",
        "industry": "Banks",
        "market_cap_category": "Large Cap",
        "business_description": "State Bank of India is an Indian multinational public sector bank and financial services statutory body headquartered in Mumbai. It is the largest bank in India with a 23% market share.",
    },
    "WIPRO": {
        "name": "Wipro Limited",
        "isin": "INE075A01022",
        "sector": "Information Technology",
        "industry": "IT Services",
        "market_cap_category": "Large Cap",
        "business_description": "Wipro Limited is an Indian multinational corporation that provides information technology, consulting and business process services. Headquartered in Bangalore.",
    },
}
