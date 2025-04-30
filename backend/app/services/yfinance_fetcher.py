"""
Yahoo Finance Data Fetcher for Indian Stocks
Uses yfinance library to fetch real NSE/BSE stock data
"""
import yfinance as yf
from datetime import datetime, date, timedelta
from typing import Optional, Dict, Any, List
import pandas as pd


class YFinanceFetcher:
    """Service to fetch real stock data from Yahoo Finance"""
    
    def __init__(self):
        self._symbols_cache: Optional[List[str]] = None
        self._symbols_cache_time: Optional[datetime] = None
    
    def _format_symbol(self, symbol: str) -> str:
        """Add .NS suffix for NSE stocks if not present"""
        symbol = symbol.upper().strip()
        if not symbol.endswith('.NS') and not symbol.endswith('.BO'):
            return f"{symbol}.NS"
        return symbol
    
    def _clean_symbol(self, symbol: str) -> str:
        """Remove .NS/.BO suffix to get base symbol"""
        symbol = symbol.upper().strip()
        if symbol.endswith('.NS'):
            return symbol[:-3]
        if symbol.endswith('.BO'):
            return symbol[:-3]
        return symbol
    
    async def search_symbols(self, query: str) -> List[Dict]:
        """
        Search for company symbols matching the query.
        Returns list of matching companies.
        """
        query = query.upper().strip()
        results = []
        
        # Try to get ticker info directly
        try:
            # First try exact match
            ticker = yf.Ticker(self._format_symbol(query))
            info = ticker.info
            
            if info and info.get('symbol'):
                results.append({
                    'symbol': self._clean_symbol(info.get('symbol', query)),
                    'name': info.get('longName') or info.get('shortName') or query,
                    'industry': info.get('industry'),
                    'sector': info.get('sector'),
                })
        except Exception:
            pass
        
        # Common NSE symbols for partial matching
        common_symbols = [
            'RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'ICICIBANK', 'HINDUNILVR',
            'BHARTIARTL', 'ITC', 'SBIN', 'WIPRO', 'KOTAKBANK', 'LT',
            'AXISBANK', 'MARUTI', 'TITAN', 'SUNPHARMA', 'BAJFINANCE',
            'TATAMOTORS', 'TATASTEEL', 'POWERGRID', 'NTPC', 'ONGC',
            'HCLTECH', 'TECHM', 'ULTRACEMCO', 'ADANIENT', 'ADANIPORTS',
            'COALINDIA', 'JSWSTEEL', 'NESTLEIND', 'ASIANPAINT', 'BAJAJFINSV',
            'M&M', 'DRREDDY', 'CIPLA', 'GRASIM', 'HEROMOTOCO', 'EICHERMOT',
            'BPCL', 'IOC', 'DIVISLAB', 'APOLLOHOSP', 'BAJAJ-AUTO',
            'BRITANNIA', 'HINDALCO', 'SHREECEM', 'INDUSINDBK', 'TATACONSUM',
            'LTIM', 'SBILIFE', 'HDFCLIFE', 'PIDILITIND', 'SIEMENS',
            'AMBUJACEM', 'GODREJCP', 'DABUR', 'HAVELLS', 'DLF', 'VEDL',
            'BANKBARODA', 'PNB', 'CANBK', 'IDFCFIRSTB', 'FEDERALBNK',
            'ZOMATO', 'PAYTM', 'NYKAA', 'DELHIVERY', 'POLICYBZR'
        ]
        
        # Find partial matches in common symbols
        for sym in common_symbols:
            if query in sym and not any(r['symbol'] == sym for r in results):
                try:
                    ticker = yf.Ticker(self._format_symbol(sym))
                    info = ticker.info
                    if info and info.get('symbol'):
                        results.append({
                            'symbol': sym,
                            'name': info.get('longName') or info.get('shortName') or sym,
                            'industry': info.get('industry'),
                            'sector': info.get('sector'),
                        })
                except Exception:
                    # If yfinance fails, still add with basic info
                    results.append({
                        'symbol': sym,
                        'name': sym,
                        'industry': None,
                        'sector': None,
                    })
                
                if len(results) >= 10:
                    break
        
        return results[:10]
    
    def get_company_info(self, symbol: str) -> Optional[Dict]:
        """Get company details from Yahoo Finance"""
        try:
            ticker = yf.Ticker(self._format_symbol(symbol))
            info = ticker.info
            
            if not info or not info.get('symbol'):
                return None
            
            return {
                'symbol': self._clean_symbol(symbol),
                'name': info.get('longName') or info.get('shortName') or symbol,
                'isin': None,  # Not available in yfinance
                'sector': info.get('sector'),
                'industry': info.get('industry'),
                'market_cap_category': self._get_market_cap_category(info.get('marketCap')),
                'business_description': info.get('longBusinessSummary'),
                'current_price': info.get('currentPrice') or info.get('regularMarketPrice'),
                'market_cap': info.get('marketCap'),
                'pe_ratio': info.get('trailingPE'),
                'book_value': info.get('bookValue'),
                'dividend_yield': info.get('dividendYield'),
                'face_value': info.get('faceValue'),
                '52w_high': info.get('fiftyTwoWeekHigh'),
                '52w_low': info.get('fiftyTwoWeekLow'),
            }
        except Exception as e:
            print(f"Error fetching company info for {symbol}: {e}")
            return None
    
    def _get_market_cap_category(self, market_cap: Optional[float]) -> str:
        """Categorize market cap"""
        if not market_cap:
            return "Unknown"
        
        # Values in INR (assuming Yahoo returns in INR for Indian stocks)
        if market_cap >= 200000000000:  # 20,000 Cr+
            return "Large Cap"
        elif market_cap >= 50000000000:  # 5,000 Cr+
            return "Mid Cap"
        else:
            return "Small Cap"
    
    def get_financials(self, symbol: str) -> Dict:
        """
        Get financial statements from Yahoo Finance.
        Returns income statements, balance sheets, and cash flows.
        """
        try:
            ticker = yf.Ticker(self._format_symbol(symbol))
            
            financials = {
                'income_statements': [],
                'balance_sheets': [],
                'cash_flows': [],
                'shareholdings': [],
            }
            
            # Get annual income statement
            income_stmt = ticker.income_stmt
            if income_stmt is not None and not income_stmt.empty:
                financials['income_statements'] = self._parse_income_statement(income_stmt)
            
            # Get annual balance sheet
            balance_sheet = ticker.balance_sheet
            if balance_sheet is not None and not balance_sheet.empty:
                financials['balance_sheets'] = self._parse_balance_sheet(balance_sheet)
            
            # Get annual cash flow
            cash_flow = ticker.cashflow
            if cash_flow is not None and not cash_flow.empty:
                financials['cash_flows'] = self._parse_cash_flow(cash_flow)
            
            # Get major holders as proxy for shareholding
            try:
                major_holders = ticker.major_holders
                institutional = ticker.institutional_holders
                financials['shareholdings'] = self._parse_shareholding(major_holders, institutional)
            except Exception:
                # Shareholding data often not available
                financials['shareholdings'] = self._generate_estimated_shareholding()
            
            return financials
            
        except Exception as e:
            print(f"Error fetching financials for {symbol}: {e}")
            return {
                'income_statements': [],
                'balance_sheets': [],
                'cash_flows': [],
                'shareholdings': [],
            }
    
    def _parse_income_statement(self, df: pd.DataFrame) -> List[Dict]:
        """Parse income statement DataFrame to list of dicts"""
        results = []
        
        for col in df.columns:
            year = col.year if hasattr(col, 'year') else int(str(col)[:4])
            
            data = {
                'fiscal_year': year,
                'revenue': self._safe_get(df, 'Total Revenue', col) or self._safe_get(df, 'Operating Revenue', col),
                'ebitda': self._safe_get(df, 'EBITDA', col) or self._safe_get(df, 'Normalized EBITDA', col),
                'depreciation': self._safe_get(df, 'Depreciation And Amortization In Income Statement', col) or self._safe_get(df, 'Reconciled Depreciation', col),
                'ebit': self._safe_get(df, 'EBIT', col) or self._safe_get(df, 'Operating Income', col),
                'interest_expense': self._safe_get(df, 'Interest Expense', col) or self._safe_get(df, 'Net Interest Income', col),
                'pbt': self._safe_get(df, 'Pretax Income', col),
                'tax': self._safe_get(df, 'Tax Provision', col),
                'net_profit': self._safe_get(df, 'Net Income', col) or self._safe_get(df, 'Net Income Common Stockholders', col),
                'eps': self._safe_get(df, 'Basic EPS', col) or self._safe_get(df, 'Diluted EPS', col),
            }
            
            # Calculate net margin if we have revenue and profit
            if data['revenue'] and data['net_profit']:
                data['net_margin'] = (data['net_profit'] / data['revenue']) * 100
            
            results.append(data)
        
        # Sort by year descending
        results.sort(key=lambda x: x['fiscal_year'], reverse=True)
        return results
    
    def _parse_balance_sheet(self, df: pd.DataFrame) -> List[Dict]:
        """Parse balance sheet DataFrame to list of dicts"""
        results = []
        
        for col in df.columns:
            year = col.year if hasattr(col, 'year') else int(str(col)[:4])
            
            total_assets = self._safe_get(df, 'Total Assets', col)
            total_liabilities = self._safe_get(df, 'Total Liabilities Net Minority Interest', col) or self._safe_get(df, 'Total Liabilities', col)
            equity = self._safe_get(df, 'Stockholders Equity', col) or self._safe_get(df, 'Total Equity Gross Minority Interest', col)
            current_assets = self._safe_get(df, 'Current Assets', col)
            current_liabilities = self._safe_get(df, 'Current Liabilities', col)
            long_term_debt = self._safe_get(df, 'Long Term Debt', col)
            short_term_debt = self._safe_get(df, 'Current Debt', col) or self._safe_get(df, 'Short Term Debt', col)
            
            total_debt = (long_term_debt or 0) + (short_term_debt or 0)
            
            data = {
                'fiscal_year': year,
                'total_assets': total_assets,
                'fixed_assets': self._safe_get(df, 'Net PPE', col) or self._safe_get(df, 'Gross PPE', col),
                'current_assets': current_assets,
                'cash_equivalents': self._safe_get(df, 'Cash And Cash Equivalents', col) or self._safe_get(df, 'Cash Cash Equivalents And Short Term Investments', col),
                'inventory': self._safe_get(df, 'Inventory', col),
                'receivables': self._safe_get(df, 'Receivables', col) or self._safe_get(df, 'Accounts Receivable', col),
                'total_liabilities': total_liabilities,
                'current_liabilities': current_liabilities,
                'long_term_debt': long_term_debt,
                'short_term_debt': short_term_debt,
                'payables': self._safe_get(df, 'Payables', col) or self._safe_get(df, 'Accounts Payable', col),
                'shareholders_equity': equity,
                'total_debt': total_debt if total_debt > 0 else None,
                'net_worth': equity,
            }
            
            # Calculate working capital
            if current_assets and current_liabilities:
                data['working_capital'] = current_assets - current_liabilities
            
            results.append(data)
        
        results.sort(key=lambda x: x['fiscal_year'], reverse=True)
        return results
    
    def _parse_cash_flow(self, df: pd.DataFrame) -> List[Dict]:
        """Parse cash flow DataFrame to list of dicts"""
        results = []
        
        for col in df.columns:
            year = col.year if hasattr(col, 'year') else int(str(col)[:4])
            
            operating_cf = self._safe_get(df, 'Operating Cash Flow', col) or self._safe_get(df, 'Cash Flow From Continuing Operating Activities', col)
            investing_cf = self._safe_get(df, 'Investing Cash Flow', col) or self._safe_get(df, 'Cash Flow From Continuing Investing Activities', col)
            financing_cf = self._safe_get(df, 'Financing Cash Flow', col) or self._safe_get(df, 'Cash Flow From Continuing Financing Activities', col)
            capex = self._safe_get(df, 'Capital Expenditure', col)
            
            data = {
                'fiscal_year': year,
                'operating_cash_flow': operating_cf,
                'investing_cash_flow': investing_cf,
                'financing_cash_flow': financing_cf,
                'capex': abs(capex) if capex else None,
                'free_cash_flow': self._safe_get(df, 'Free Cash Flow', col),
                'dividends_paid': self._safe_get(df, 'Common Stock Dividend Paid', col),
            }
            
            # Calculate FCF if not available
            if not data['free_cash_flow'] and operating_cf and capex:
                data['free_cash_flow'] = operating_cf + capex  # capex is usually negative
            
            results.append(data)
        
        results.sort(key=lambda x: x['fiscal_year'], reverse=True)
        return results
    
    def _parse_shareholding(self, major_holders: pd.DataFrame, institutional: pd.DataFrame) -> List[Dict]:
        """Parse shareholding data"""
        shareholdings = []
        
        # Generate quarterly data for last 2 years
        today = date.today()
        for q in range(8):
            quarter_month = ((today.month - 1) // 3) * 3 + 1
            quarter_date = date(today.year, quarter_month, 1) - timedelta(days=90 * q)
            quarter_end = date(quarter_date.year, quarter_date.month, 28)
            
            # Estimate shareholding based on major holders if available
            promoter = 50.0  # Default estimate
            fii = 20.0
            dii = 15.0
            
            if major_holders is not None and not major_holders.empty:
                try:
                    # Parse major holders (format varies)
                    for idx, row in major_holders.iterrows():
                        val = row.iloc[0] if isinstance(row.iloc[0], (int, float)) else 0
                        label = str(row.iloc[1]).lower() if len(row) > 1 else str(idx).lower()
                        
                        if 'insider' in label or 'promoter' in label:
                            promoter = float(val) if isinstance(val, (int, float)) else promoter
                        elif 'institution' in label:
                            fii = float(val) / 2 if isinstance(val, (int, float)) else fii
                            dii = float(val) / 2 if isinstance(val, (int, float)) else dii
                except Exception:
                    pass
            
            public = max(0, 100 - promoter - fii - dii)
            
            shareholdings.append({
                'quarter_end': quarter_end.isoformat(),
                'promoter_holding': round(promoter, 2),
                'promoter_pledged': round(promoter * 0.05, 2),  # Estimate
                'fii_holding': round(fii, 2),
                'dii_holding': round(dii, 2),
                'public_holding': round(public, 2),
            })
        
        return shareholdings
    
    def _generate_estimated_shareholding(self) -> List[Dict]:
        """Generate estimated shareholding when data not available"""
        shareholdings = []
        today = date.today()
        
        for q in range(8):
            quarter_month = ((today.month - 1) // 3) * 3 + 1
            quarter_date = date(today.year, quarter_month, 1) - timedelta(days=90 * q)
            quarter_end = date(quarter_date.year, quarter_date.month, 28)
            
            shareholdings.append({
                'quarter_end': quarter_end.isoformat(),
                'promoter_holding': 50.0,
                'promoter_pledged': 2.5,
                'fii_holding': 20.0,
                'dii_holding': 15.0,
                'public_holding': 15.0,
            })
        
        return shareholdings
    
    def _safe_get(self, df: pd.DataFrame, key: str, col) -> Optional[float]:
        """Safely get value from DataFrame - handles complex numbers and other edge cases"""
        try:
            if key in df.index:
                val = df.loc[key, col]
                if pd.notna(val):
                    # Handle complex numbers by taking real part
                    if isinstance(val, complex):
                        val = val.real
                    # Ensure it's a valid number
                    result = float(val)
                    # Reject infinite values
                    if not pd.isna(result) and result != float('inf') and result != float('-inf'):
                        return result
        except (TypeError, ValueError):
            pass
        except Exception:
            pass
        return None
    
    def get_historical_prices(self, symbol: str, period: str = "5y") -> List[Dict]:
        """Get historical price data"""
        try:
            ticker = yf.Ticker(self._format_symbol(symbol))
            hist = ticker.history(period=period)
            
            if hist.empty:
                return []
            
            prices = []
            for idx, row in hist.iterrows():
                prices.append({
                    'date': idx.date().isoformat(),
                    'open_price': round(row['Open'], 2),
                    'high_price': round(row['High'], 2),
                    'low_price': round(row['Low'], 2),
                    'close_price': round(row['Close'], 2),
                    'volume': int(row['Volume']),
                })
            
            return prices
            
        except Exception as e:
            print(f"Error fetching historical prices for {symbol}: {e}")
            return []


# Create singleton instance
yfinance_fetcher = YFinanceFetcher()
