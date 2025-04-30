"""
Screener.in Data Fetcher Service
=================================
Scrapes company pages from Screener.in and parses financial data.
Uses the search API for company lookups.
"""
import httpx
import json
import os
import re
import time
from datetime import datetime
from typing import Optional, Dict, Any, List
from bs4 import BeautifulSoup


# ── Configuration ──────────────────────────────────────────────────────────────
BASE_URL = "https://www.screener.in"
SEARCH_URL = f"{BASE_URL}/api/company/search/"
COMPANY_URL = f"{BASE_URL}/company"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "X-Requested-With": "XMLHttpRequest",
}

# Rate limiting
MIN_REQUEST_DELAY = 1.0
_last_request_time = 0.0

# Slug map cache
_slug_map: Optional[Dict[str, Dict]] = None
_symbol_to_slug: Optional[Dict[str, str]] = None


# ── Slug Map ───────────────────────────────────────────────────────────────────

def _load_slug_map() -> Dict[str, Dict]:
    """Load the screener slug map from JSON file"""
    global _slug_map, _symbol_to_slug
    if _slug_map is not None:
        return _slug_map

    slug_map_path = os.path.join(
        os.path.dirname(__file__), "..", "..", "..", "screener_slug_map.json"
    )
    slug_map_path = os.path.normpath(slug_map_path)

    try:
        with open(slug_map_path, "r", encoding="utf-8") as f:
            _slug_map = json.load(f)
    except FileNotFoundError:
        print(f"⚠ Slug map not found at {slug_map_path}")
        _slug_map = {}

    # Build reverse lookup: symbol -> slug
    _symbol_to_slug = {}
    for name, data in _slug_map.items():
        sym = data.get("symbol", "").upper()
        slug = data.get("slug")
        if sym and slug:
            _symbol_to_slug[sym] = slug

    print(f"Loaded {len(_slug_map)} company slugs, {len(_symbol_to_slug)} symbol mappings")
    return _slug_map


def get_slug_for_symbol(symbol: str) -> Optional[str]:
    """Get Screener slug for an NSE symbol"""
    _load_slug_map()
    return _symbol_to_slug.get(symbol.upper())


def search_slug_map(query: str, limit: int = 15) -> List[Dict]:
    """Search the slug map by symbol or company name"""
    _load_slug_map()
    query_upper = query.upper().strip()
    query_lower = query.lower().strip()
    results = []
    exact_matches = []
    prefix_matches = []
    contains_matches = []

    for name, data in _slug_map.items():
        sym = data.get("symbol", "").upper()
        slug = data.get("slug")
        if not slug:
            continue

        entry = {
            "symbol": sym,
            "name": name,
            "slug": slug,
            "url": data.get("url", ""),
        }

        # Exact symbol match
        if sym == query_upper:
            exact_matches.append(entry)
        # Symbol starts with query
        elif sym.startswith(query_upper):
            prefix_matches.append(entry)
        # Name contains query
        elif query_lower in name.lower():
            contains_matches.append(entry)

    results = exact_matches + prefix_matches + contains_matches
    return results[:limit]


# ── Rate Limiting ──────────────────────────────────────────────────────────────

def _rate_limit():
    """Simple rate limiting"""
    global _last_request_time
    now = time.time()
    elapsed = now - _last_request_time
    if elapsed < MIN_REQUEST_DELAY:
        time.sleep(MIN_REQUEST_DELAY - elapsed)
    _last_request_time = time.time()


# ── Screener Search API ───────────────────────────────────────────────────────

def search_screener_api(query: str) -> List[Dict]:
    """Search companies using Screener's search API"""
    _rate_limit()
    try:
        resp = httpx.get(
            SEARCH_URL,
            params={"q": query, "v": "3", "fts": "1"},
            headers=HEADERS,
            timeout=15,
        )
        resp.raise_for_status()
        results = resp.json()

        output = []
        for item in results:
            url = item.get("url", "")
            slug_match = re.search(r"/company/([^/]+)/", url)
            slug = slug_match.group(1) if slug_match else None
            output.append({
                "name": item.get("name", ""),
                "slug": slug,
                "url": url,
            })
        return output
    except Exception as e:
        print(f"Screener search API error: {e}")
        return []


# ── HTML Parsing Helpers ─────────────────────────────────────────────────────

def _parse_number(text: str) -> Optional[float]:
    """Parse a number from text, handling commas, ₹, %, Cr, etc."""
    if not text:
        return None
    text = text.strip()
    text = text.replace("₹", "").replace(",", "").replace("%", "").strip()
    text = text.replace("Cr.", "").replace("Cr", "").strip()

    # Handle negative in parentheses
    if text.startswith("(") and text.endswith(")"):
        text = "-" + text[1:-1]

    try:
        return float(text)
    except (ValueError, TypeError):
        return None


def _parse_table_rows(section) -> List[Dict]:
    """Parse a financial data table from a Screener section"""
    table = section.find("table")
    if not table:
        return []

    # Get headers (years/quarters)
    thead = table.find("thead")
    if not thead:
        return []

    header_row = thead.find("tr")
    if not header_row:
        return []

    headers = []
    for th in header_row.find_all("th"):
        text = th.get_text(strip=True)
        headers.append(text)

    # Get data rows
    tbody = table.find("tbody")
    if not tbody:
        return []

    rows_data = {}
    for tr in tbody.find_all("tr"):
        cells = tr.find_all("td")
        if not cells:
            continue

        # First cell is the row label (may be a button)
        label_cell = cells[0]
        label = label_cell.get_text(strip=True)
        # Remove trailing + sign used for expandable rows
        label = label.rstrip("+").strip()

        values = []
        for cell in cells[1:]:
            val = cell.get_text(strip=True)
            values.append(val)

        rows_data[label] = values

    # Build column-wise data (each column is a period)
    periods = headers[1:]  # Skip the first header (label column)
    result = []
    for i, period in enumerate(periods):
        period_data = {"period": period}
        for label, values in rows_data.items():
            if i < len(values):
                period_data[label] = values[i]
        result.append(period_data)

    return result


def _parse_financial_table(section) -> List[Dict]:
    """Parse financial table and return structured data with numeric values"""
    raw_data = _parse_table_rows(section)
    parsed = []
    for entry in raw_data:
        period = entry.get("period", "")
        numeric_entry = {"period": period}
        for key, val in entry.items():
            if key == "period":
                continue
            numeric_entry[key] = _parse_number(val)
        parsed.append(numeric_entry)
    return parsed


# ── Main Scraper ─────────────────────────────────────────────────────────────

def scrape_company_page(slug: str, consolidated: bool = True) -> Optional[Dict]:
    """
    Scrape a company's page from Screener.in and return structured data.

    Returns a dict with:
    - about: company description
    - key_metrics: dict of key metrics (market_cap, pe, etc.)
    - pros: list of pros
    - cons: list of cons
    - quarterly_results: list of quarterly data
    - profit_loss: list of annual P&L data
    - balance_sheet: list of annual BS data
    - cash_flows: list of annual CF data
    - ratios: list of annual ratio data
    - shareholding: list of quarter-wise shareholding data
    - peers: list of peer companies
    - growth_rates: dict of CAGR data
    """
    _rate_limit()

    suffix = "consolidated" if consolidated else ""
    url = f"{COMPANY_URL}/{slug}/{suffix}/"

    try:
        resp = httpx.get(url, headers={
            "User-Agent": HEADERS["User-Agent"],
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }, timeout=30, follow_redirects=True)
        resp.raise_for_status()
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        # Try standalone if consolidated fails
        if consolidated:
            return scrape_company_page(slug, consolidated=False)
        return None

    soup = BeautifulSoup(resp.text, "html.parser")
    data = {}

    # ── Company Name ──────────────────────────────────────────────────────
    h1 = soup.find("h1")
    data["company_name"] = h1.get_text(strip=True) if h1 else slug

    # ── About Section ─────────────────────────────────────────────────────
    about_div = soup.find("div", class_="about")
    if not about_div:
        about_div = soup.find("div", id="company-info")
    data["about"] = ""
    if about_div:
        p = about_div.find("p")
        data["about"] = p.get_text(strip=True) if p else about_div.get_text(strip=True)

    # ── Key Metrics (top ratios) ──────────────────────────────────────────
    data["key_metrics"] = _extract_key_metrics(soup)

    # ── Pros & Cons ───────────────────────────────────────────────────────
    data["pros"] = _extract_pros_cons(soup, "pros")
    data["cons"] = _extract_pros_cons(soup, "cons")

    # ── Financial Sections ────────────────────────────────────────────────
    sections = soup.find_all("section")
    for section in sections:
        section_id = section.get("id", "")

        if section_id == "quarters":
            data["quarterly_results"] = _parse_financial_table(section)
        elif section_id == "profit-loss":
            data["profit_loss"] = _parse_financial_table(section)
            data["growth_rates"] = _extract_growth_rates(section)
        elif section_id == "balance-sheet":
            data["balance_sheet"] = _parse_financial_table(section)
        elif section_id == "cash-flow":
            data["cash_flows"] = _parse_financial_table(section)
        elif section_id == "ratios":
            data["ratios"] = _parse_financial_table(section)
        elif section_id == "shareholding":
            data["shareholding"] = _parse_shareholding(section)
        elif section_id == "peers":
            data["peers"] = _parse_peers(section)

    # ── Documents Section (Announcements, Annual Reports, Credit Ratings, Concalls)
    data["documents"] = _extract_documents(soup)

    # Set defaults for missing sections
    for key in ["quarterly_results", "profit_loss", "balance_sheet",
                 "cash_flows", "ratios", "shareholding", "peers", "growth_rates"]:
        if key not in data:
            data[key] = [] if key != "growth_rates" else {}

    return data


# ── Extraction Helpers ────────────────────────────────────────────────────────

def _extract_key_metrics(soup) -> Dict[str, Any]:
    """Extract key metrics from the top ratios list"""
    metrics = {}

    # Top ratios are usually in a <ul> with id="top-ratios" or similar
    ratio_list = soup.find("ul", id="top-ratios")
    if not ratio_list:
        # Try finding by class
        ratio_list = soup.find("ul", class_="flex-list")

    if ratio_list:
        items = ratio_list.find_all("li")
        for item in items:
            name_el = item.find("span", class_="name")
            value_el = item.find("span", class_="number") or item.find("span", class_="value")

            if not name_el:
                # Try getting all text
                full_text = item.get_text(strip=True)
                parts = full_text.split("\n")
                if len(parts) >= 2:
                    name = parts[0].strip()
                    val = parts[-1].strip()
                    metrics[_clean_metric_name(name)] = _parse_number(val)
                continue

            name = name_el.get_text(strip=True)
            value = value_el.get_text(strip=True) if value_el else ""
            metrics[_clean_metric_name(name)] = _parse_number(value)

    # Also try to get from the company-ratios section
    ratios_div = soup.find("div", id="company-ratios")
    if ratios_div:
        items = ratios_div.find_all("li")
        for item in items:
            text_parts = item.get_text("\n", strip=True).split("\n")
            if len(text_parts) >= 2:
                name = text_parts[0].strip()
                val = text_parts[-1].strip()
                clean_name = _clean_metric_name(name)
                if clean_name and clean_name not in metrics:
                    metrics[clean_name] = _parse_number(val)

    # Try the primary info section with data from the top of the page
    top_ratios = soup.select("#top-ratios li, .company-ratios li, .flex-list li")
    for item in top_ratios:
        text = item.get_text("\n", strip=True)
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        if len(lines) >= 2:
            name = _clean_metric_name(lines[0])
            val = _parse_number(lines[-1])
            if name and name not in metrics:
                metrics[name] = val

    return metrics


def _clean_metric_name(name: str) -> str:
    """Normalize metric names"""
    name = name.strip().rstrip(":").strip()
    mapping = {
        "Market Cap": "market_cap",
        "Current Price": "current_price",
        "High / Low": "high_low",
        "Stock P/E": "pe_ratio",
        "Book Value": "book_value",
        "Dividend Yield": "dividend_yield",
        "ROCE": "roce",
        "ROE": "roe",
        "Face Value": "face_value",
        "Industry PE": "industry_pe",
        "Intrinsic Value": "intrinsic_value",
        "PEG Ratio": "peg_ratio",
        "Debt to equity": "debt_to_equity",
        "Promoter holding": "promoter_holding",
        "Price to Earning": "pe_ratio",
        "EPS": "eps",
    }
    return mapping.get(name, name.lower().replace(" ", "_").replace("/", "_"))


def _extract_pros_cons(soup, section_type: str) -> List[str]:
    """Extract pros or cons list"""
    items = []

    # Look for the specific section
    for div in soup.find_all("div", class_=True):
        classes = div.get("class", [])
        if section_type in " ".join(classes).lower():
            for li in div.find_all("li"):
                text = li.get_text(strip=True)
                if text:
                    items.append(text)
            if items:
                return items

    # Fallback: search by heading text
    for heading in soup.find_all(["h3", "h4", "strong", "p"]):
        text = heading.get_text(strip=True).lower()
        if section_type in text:
            ul = heading.find_next("ul")
            if ul:
                for li in ul.find_all("li"):
                    t = li.get_text(strip=True)
                    if t:
                        items.append(t)
                break

    return items


def _extract_growth_rates(section) -> Dict[str, Dict[str, str]]:
    """Extract compounded growth rates from the P&L section"""
    growth = {}

    # Look for growth rate divs after the main table
    growth_divs = section.find_all("div", class_="growth-table") if section else []
    if not growth_divs:
        growth_divs = section.find_all("table", class_="ranges-table") if section else []

    # Also look for text content with CAGR details
    for div in (section.find_all("div") if section else []):
        text = div.get_text(strip=True)
        if "Compounded" in text and "Growth" in text:
            # Parse the growth rate section
            lines = text.split("\n")
            current_category = None
            for line in lines:
                line = line.strip()
                if "Compounded Sales Growth" in line:
                    current_category = "sales_growth"
                    growth[current_category] = {}
                elif "Compounded Profit Growth" in line:
                    current_category = "profit_growth"
                    growth[current_category] = {}
                elif "Stock Price CAGR" in line:
                    current_category = "stock_price_cagr"
                    growth[current_category] = {}
                elif "Return on Equity" in line:
                    current_category = "return_on_equity"
                    growth[current_category] = {}
                elif current_category and ":" in line:
                    parts = line.split(":")
                    if len(parts) == 2:
                        period = parts[0].strip()
                        value = parts[1].strip()
                        growth[current_category][period] = value

    return growth


def _parse_shareholding(section) -> List[Dict]:
    """Parse shareholding pattern data"""
    if not section:
        return []

    data = _parse_table_rows(section)
    parsed = []
    for entry in data:
        period = entry.get("period", "")
        parsed_entry = {"period": period}
        for key, val in entry.items():
            if key == "period":
                continue
            parsed_entry[key] = _parse_number(val)
        parsed.append(parsed_entry)
    return parsed


def _parse_peers(section) -> List[Dict]:
    """Parse peer comparison table"""
    if not section:
        return []

    table = section.find("table")
    if not table:
        return []

    # Get headers
    thead = table.find("thead")
    if not thead:
        return []

    headers = []
    for th in thead.find_all("th"):
        headers.append(th.get_text(strip=True))

    # Get rows
    tbody = table.find("tbody")
    if not tbody:
        return []

    peers = []
    for tr in tbody.find_all("tr"):
        cells = tr.find_all("td")
        if len(cells) < 2:
            continue

        peer = {}
        for i, cell in enumerate(cells):
            if i < len(headers):
                header = headers[i]
                # Get link if exists (for company name)
                link = cell.find("a")
                if link and i <= 1:
                    peer["name"] = link.get_text(strip=True)
                    href = link.get("href", "")
                    slug_match = re.search(r"/company/([^/]+)/", href)
                    if slug_match:
                        peer["slug"] = slug_match.group(1)
                else:
                    peer[header] = cell.get_text(strip=True)
        peers.append(peer)

    return peers


# ── Document Extraction ────────────────────────────────────────────────────

def _extract_documents(soup) -> Dict[str, List[Dict]]:
    """
    Extract documents section: announcements, annual reports, credit ratings, concalls.
    Screener uses a #documents section or separate divs for these.
    """
    documents = {
        "announcements": [],
        "annual_reports": [],
        "credit_ratings": [],
        "concalls": [],
    }

    doc_section = soup.find("section", id="documents")
    if not doc_section:
        return documents

    # Helper to find the container div for a specific section title
    def get_section_div(title_keyword):
        for h3 in doc_section.find_all("h3"):
            if title_keyword.lower() in h3.get_text(strip=True).lower():
                return h3.parent
        return None

    # ── Announcements ──
    ann_div = get_section_div("announcement")
    if ann_div:
        # Find the list of links, usually under a ul/li structure
        for li in ann_div.find_all("li"):
            ann = {}
            date_el = li.find("div", class_="ink-600") or li.find("span", class_="date")
            if date_el:
                ann["date"] = date_el.get_text(strip=True)

            link = li.find("a")
            if link:
                ann["url"] = f"https://www.screener.in{link.get('href', '')}" if link.get("href", "").startswith("/") else link.get("href", "")
                
                # Usually there's a strong tag or just text
                strong = link.find("strong")
                if strong:
                    ann["title"] = strong.get_text(strip=True)
                    # The description might be the text node after the strong
                    desc = link.get_text(separator=" ", strip=True).replace(ann["title"], "").strip()
                    if desc:
                        ann["description"] = desc[:300]
                else:
                    ann["title"] = link.get_text(strip=True)[:200]
            
            if ann.get("title"):
                documents["announcements"].append(ann)

    # ── Annual Reports ──
    ar_div = get_section_div("annual report")
    if ar_div:
        for li in ar_div.find_all("li"):
            report = {}
            link = li.find("a")
            if link:
                report["url"] = f"https://www.screener.in{link.get('href', '')}" if link.get("href", "").startswith("/") else link.get("href", "")
                full_text = link.get_text(separator=" ", strip=True)
                
                # Title usually says "Financial Year 2025"
                year_match = re.search(r"(20\d{2})", full_text)
                if year_match:
                    report["year"] = int(year_match.group(1))
                    report["title"] = f"Financial Year {report['year']}"
                else:
                    report["title"] = full_text.split("from")[0].strip()

                # Source (bse/nse)
                if "from bse" in full_text.lower():
                    report["source"] = "BSE"
                elif "from nse" in full_text.lower():
                    report["source"] = "NSE"
                
                if report.get("title") or report.get("year"):
                    documents["annual_reports"].append(report)

    # ── Credit Ratings ──
    cr_div = get_section_div("credit rating")
    if cr_div:
        for li in cr_div.find_all("li"):
            rating = {}
            link = li.find("a")
            if link:
                rating["url"] = f"https://www.screener.in{link.get('href', '')}" if link.get("href", "").startswith("/") else link.get("href", "")
                full_text = link.get_text(separator=" ", strip=True)
                
                # Extract agency (Usually "from icra", "from crisil" etc at the end)
                for agency in ["icra", "crisil", "care", "india ratings", "acuité", "brickwork"]:
                    if agency in full_text.lower():
                        rating["agency"] = agency.upper()
                        break
                
                # Clean up title (remove 'from agency')
                title_clean = full_text
                if rating.get("agency"):
                    title_clean = re.sub(f"(?i)from {rating['agency']}", "", title_clean).strip()
                
                # Try to extract date
                date_match = re.search(r"(\d{1,2}\s+\w+\s+20\d{2})", title_clean)
                if date_match:
                    rating["date"] = date_match.group(1)
                    title_clean = title_clean.replace(rating["date"], "").strip()
                
                rating["title"] = title_clean or "Rating Update"
                documents["credit_ratings"].append(rating)

    # ── Concalls ──
    cc_div = get_section_div("concall")
    if cc_div:
        for li in cc_div.find_all("li"):
            concall = {}
            
            # Period is usually the raw text of the li or a specific div
            period_div = li.find("div", class_="margin-bottom-4")
            if period_div:
                concall["period"] = period_div.get_text(strip=True)
            else:
                text = li.get_text(separator=" ", strip=True)
                period_match = re.search(r"(\w{3}\s+20\d{2})", text)
                if period_match:
                    concall["period"] = period_match.group(1)
            
            links = li.find_all("a")
            for link_el in links:
                link_text = link_el.get_text(strip=True).lower()
                href = link_el.get("href", "")
                href = f"https://www.screener.in{href}" if href.startswith("/") else href
                
                if "transcript" in link_text:
                    concall["transcript_url"] = href
                elif "ppt" in link_text:
                    concall["ppt_url"] = href
                elif "summary" in link_text or "ai" in link_text:
                    concall["summary_url"] = href
                elif "recording" in link_text or "audio" in link_text:
                    concall["recording_url"] = href
            
            if concall.get("period") or any(k.endswith("_url") for k in concall):
                if not concall.get("period"):
                    concall["period"] = "Concall"
                documents["concalls"].append(concall)

    return documents


# ── High-Level API ───────────────────────────────────────────────────────────

def get_company_data(symbol_or_slug: str) -> Optional[Dict]:
    """
    Get complete company data. Tries slug lookup first, then direct.
    Returns structured dict with all financial data.
    """
    slug = get_slug_for_symbol(symbol_or_slug)
    if not slug:
        # Maybe they passed a slug directly
        slug = symbol_or_slug

    data = scrape_company_page(slug, consolidated=True)
    if data:
        data["slug"] = slug
        data["symbol"] = symbol_or_slug.upper()
    return data


def transform_for_storage(raw_data: Dict) -> Dict:
    """
    Transform scraped data into the format expected by our DB models.
    Maps Screener fields to our schema.
    """
    result = {
        "company_info": {},
        "income_statements": [],
        "balance_sheets": [],
        "cash_flows": [],
        "ratios_data": [],
        "quarterly_results": [],
        "shareholding": [],
        "peers": [],
    }

    metrics = raw_data.get("key_metrics", {})

    # Company info
    result["company_info"] = {
        "name": raw_data.get("company_name", ""),
        "about": raw_data.get("about", ""),
        "current_price": metrics.get("current_price"),
        "market_cap": metrics.get("market_cap"),
        "pe_ratio": metrics.get("pe_ratio"),
        "book_value": metrics.get("book_value"),
        "dividend_yield": metrics.get("dividend_yield"),
        "roce": metrics.get("roce"),
        "roe": metrics.get("roe"),
        "face_value": metrics.get("face_value"),
        "high_low": metrics.get("high_low"),
        "pros": raw_data.get("pros", []),
        "cons": raw_data.get("cons", []),
        "growth_rates": raw_data.get("growth_rates", {}),
    }

    # Profit & Loss → Income Statements
    for entry in raw_data.get("profit_loss", []):
        period = entry.get("period", "")
        # Extract year from period (e.g., "Mar 2024" → 2024)
        year = _extract_year(period)
        if not year:
            continue

        result["income_statements"].append({
            "fiscal_year": year,
            "revenue": entry.get("Sales"),
            "operating_profit": entry.get("Operating Profit"),
            "opm_percent": entry.get("OPM %"),
            "other_income": entry.get("Other Income"),
            "interest": entry.get("Interest"),
            "depreciation": entry.get("Depreciation"),
            "pbt": entry.get("Profit before tax"),
            "tax_percent": entry.get("Tax %"),
            "net_profit": entry.get("Net Profit"),
            "eps": entry.get("EPS in Rs"),
            "dividend_payout": entry.get("Dividend Payout %"),
        })

    # Balance Sheet
    for entry in raw_data.get("balance_sheet", []):
        period = entry.get("period", "")
        year = _extract_year(period)
        if not year:
            continue

        result["balance_sheets"].append({
            "fiscal_year": year,
            "equity_capital": entry.get("Equity Capital"),
            "reserves": entry.get("Reserves"),
            "borrowings": entry.get("Borrowings"),
            "other_liabilities": entry.get("Other Liabilities"),
            "total_liabilities": entry.get("Total Liabilities"),
            "fixed_assets": entry.get("Fixed Assets"),
            "cwip": entry.get("CWIP"),
            "investments": entry.get("Investments"),
            "other_assets": entry.get("Other Assets"),
            "total_assets": entry.get("Total Assets"),
        })

    # Cash Flows
    for entry in raw_data.get("cash_flows", []):
        period = entry.get("period", "")
        year = _extract_year(period)
        if not year:
            continue

        result["cash_flows"].append({
            "fiscal_year": year,
            "operating_cash_flow": entry.get("Cash from Operating Activity"),
            "investing_cash_flow": entry.get("Cash from Investing Activity"),
            "financing_cash_flow": entry.get("Cash from Financing Activity"),
            "net_cash_flow": entry.get("Net Cash Flow"),
        })

    # Ratios
    for entry in raw_data.get("ratios", []):
        period = entry.get("period", "")
        year = _extract_year(period)
        if not year:
            continue

        result["ratios_data"].append({
            "fiscal_year": year,
            "debtor_days": entry.get("Debtor Days"),
            "inventory_days": entry.get("Inventory Days"),
            "days_payable": entry.get("Days Payable"),
            "cash_conversion_cycle": entry.get("Cash Conversion Cycle"),
            "working_capital_days": entry.get("Working Capital Days"),
            "roce_percent": entry.get("ROCE %"),
        })

    # Quarterly Results
    for entry in raw_data.get("quarterly_results", []):
        period = entry.get("period", "")
        result["quarterly_results"].append({
            "period": period,
            "sales": entry.get("Sales"),
            "expenses": entry.get("Expenses"),
            "operating_profit": entry.get("Operating Profit"),
            "opm_percent": entry.get("OPM %"),
            "other_income": entry.get("Other Income"),
            "interest": entry.get("Interest"),
            "depreciation": entry.get("Depreciation"),
            "pbt": entry.get("Profit before tax"),
            "tax_percent": entry.get("Tax %"),
            "net_profit": entry.get("Net Profit"),
            "eps": entry.get("EPS in Rs"),
        })

    # Shareholding
    result["shareholding"] = raw_data.get("shareholding", [])

    # Peers
    result["peers"] = raw_data.get("peers", [])

    return result


def _extract_year(period: str) -> Optional[int]:
    """Extract year from period string like 'Mar 2024' or 'Dec 2023'"""
    if not period:
        return None
    # Try to find a 4-digit year
    match = re.search(r"(\d{4})", period)
    if match:
        return int(match.group(1))
    return None
