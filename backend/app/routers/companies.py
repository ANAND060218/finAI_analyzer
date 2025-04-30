"""
Companies API Router
Handles company search, info, and data fetching from Screener.in
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta

from ..database import get_db
from ..models import (
    Company, IncomeStatement, BalanceSheet, CashFlow,
    QuarterlyResult, RatioEntry, ShareholdingPattern
)
from ..schemas import CompanyResponse, CompanySearchResult
from ..services import search_slug_map, search_screener_api, get_company_data, transform_for_storage, get_slug_for_symbol

router = APIRouter(prefix="/companies", tags=["Companies"])

# Cache expiry: 24 hours
CACHE_EXPIRY_HOURS = 24


@router.get("/search", response_model=List[CompanySearchResult])
async def search_companies(
    q: str = Query(..., min_length=1, description="Search query"),
    db: Session = Depends(get_db)
):
    """
    Search for companies by name or symbol.
    Uses local slug map for instant results + Screener API as fallback.
    """
    query = q.strip()
    results = []

    # 1. Search local slug map (instant, covers ~2400 companies)
    slug_results = search_slug_map(query, limit=10)
    for item in slug_results:
        results.append(CompanySearchResult(
            symbol=item["symbol"],
            name=item["name"],
            slug=item.get("slug"),
        ))

    # 2. If not enough results, search Screener API
    if len(results) < 5:
        try:
            api_results = search_screener_api(query)
            for item in api_results:
                if not any(r.name == item["name"] for r in results):
                    results.append(CompanySearchResult(
                        symbol=item.get("name", ""),
                        name=item.get("name", ""),
                        slug=item.get("slug"),
                    ))
        except Exception as e:
            print(f"Screener API search error: {e}")

    return results[:15]


@router.get("/{symbol}", response_model=CompanyResponse)
async def get_company(
    symbol: str,
    db: Session = Depends(get_db)
):
    """
    Get company details by symbol.
    Fetches from Screener.in if not cached or cache is stale.
    """
    symbol = symbol.upper().strip()

    # Check database cache first
    company = db.query(Company).filter(Company.symbol == symbol).first()

    if company and company.data_fetched_at:
        # Check if cache is still fresh
        cache_age = datetime.utcnow() - company.data_fetched_at
        if cache_age < timedelta(hours=CACHE_EXPIRY_HOURS):
            return company

    # Fetch from Screener.in
    raw_data = get_company_data(symbol)
    if not raw_data:
        if company:
            return company  # Return stale cache if scrape fails
        raise HTTPException(
            status_code=404,
            detail=f"Company {symbol} not found. Please check the symbol and try again."
        )

    transformed = transform_for_storage(raw_data)
    info = transformed["company_info"]

    if company:
        # Update existing
        _update_company(company, info, raw_data)
        _clear_financial_data(company.id, db)
    else:
        # Create new
        company = Company(
            symbol=symbol,
            screener_slug=raw_data.get("slug"),
            name=info.get("name", symbol),
            business_description=info.get("about"),
            current_price=info.get("current_price"),
            market_cap=info.get("market_cap"),
            pe_ratio=info.get("pe_ratio"),
            book_value=info.get("book_value"),
            dividend_yield=info.get("dividend_yield"),
            roce=info.get("roce"),
            roe=info.get("roe"),
            face_value=info.get("face_value"),
            high_low=info.get("high_low"),
            eps=info.get("eps"),
            pros=info.get("pros", []),
            cons=info.get("cons", []),
            growth_rates=info.get("growth_rates", {}),
            data_fetched_at=datetime.utcnow(),
        )
        db.add(company)
        db.flush()

    # Store financial data
    _store_financial_data(company.id, transformed, db)

    db.commit()
    db.refresh(company)
    return company


@router.post("/{symbol}/refresh")
async def refresh_company_data(
    symbol: str,
    db: Session = Depends(get_db)
):
    """Force refresh company data from Screener.in"""
    symbol = symbol.upper().strip()

    company = db.query(Company).filter(Company.symbol == symbol).first()

    # Fetch fresh data
    raw_data = get_company_data(symbol)
    if not raw_data:
        raise HTTPException(status_code=404, detail=f"Could not fetch data for {symbol}")

    transformed = transform_for_storage(raw_data)
    info = transformed["company_info"]

    if company:
        _update_company(company, info, raw_data)
        _clear_financial_data(company.id, db)
    else:
        company = Company(
            symbol=symbol,
            screener_slug=raw_data.get("slug"),
            name=info.get("name", symbol),
            data_fetched_at=datetime.utcnow(),
        )
        _update_company(company, info, raw_data)
        db.add(company)
        db.flush()

    _store_financial_data(company.id, transformed, db)
    db.commit()

    return {"message": f"Data refreshed for {symbol}", "timestamp": company.data_fetched_at}


@router.get("/{symbol}/raw")
async def get_company_raw(symbol: str):
    """Get raw scraped data from Screener.in (debugging endpoint)"""
    raw_data = get_company_data(symbol.upper().strip())
    if not raw_data:
        raise HTTPException(status_code=404, detail=f"Company {symbol} not found")
    return raw_data


# ── Helper Functions ─────────────────────────────────────────────────────────

def _update_company(company: Company, info: dict, raw_data: dict):
    """Update company fields from scraped data"""
    company.name = info.get("name", company.name)
    company.screener_slug = raw_data.get("slug", company.screener_slug)
    company.business_description = info.get("about", company.business_description)
    company.current_price = info.get("current_price")
    company.market_cap = info.get("market_cap")
    company.pe_ratio = info.get("pe_ratio")
    company.book_value = info.get("book_value")
    company.dividend_yield = info.get("dividend_yield")
    company.roce = info.get("roce")
    company.roe = info.get("roe")
    company.face_value = info.get("face_value")
    company.high_low = info.get("high_low")
    company.eps = info.get("eps")
    company.pros = info.get("pros", [])
    company.cons = info.get("cons", [])
    company.growth_rates = info.get("growth_rates", {})
    company.data_fetched_at = datetime.utcnow()


def _clear_financial_data(company_id: int, db: Session):
    """Delete all existing financial data for a company"""
    db.query(IncomeStatement).filter(IncomeStatement.company_id == company_id).delete()
    db.query(BalanceSheet).filter(BalanceSheet.company_id == company_id).delete()
    db.query(CashFlow).filter(CashFlow.company_id == company_id).delete()
    db.query(QuarterlyResult).filter(QuarterlyResult.company_id == company_id).delete()
    db.query(RatioEntry).filter(RatioEntry.company_id == company_id).delete()
    db.query(ShareholdingPattern).filter(ShareholdingPattern.company_id == company_id).delete()


def _store_financial_data(company_id: int, data: dict, db: Session):
    """Store all financial data for a company"""
    # Income Statements
    for entry in data.get("income_statements", []):
        db.add(IncomeStatement(company_id=company_id, **entry))

    # Balance Sheets
    for entry in data.get("balance_sheets", []):
        db.add(BalanceSheet(company_id=company_id, **entry))

    # Cash Flows
    for entry in data.get("cash_flows", []):
        db.add(CashFlow(company_id=company_id, **entry))

    # Quarterly Results
    for entry in data.get("quarterly_results", []):
        db.add(QuarterlyResult(company_id=company_id, **entry))

    # Ratios
    for entry in data.get("ratios_data", []):
        db.add(RatioEntry(company_id=company_id, **entry))

    # Shareholding
    for entry in data.get("shareholding", []):
        period = entry.get("period", "")
        if not period:
            continue
        sh = ShareholdingPattern(
            company_id=company_id,
            period=period,
            promoters=entry.get("Promoters") or entry.get("promoters"),
            fiis=entry.get("FIIs") or entry.get("fiis"),
            diis=entry.get("DIIs") or entry.get("diis"),
            government=entry.get("Government") or entry.get("government"),
            public=entry.get("Public") or entry.get("public"),
            no_of_shareholders=entry.get("No. of Shareholders") or entry.get("no_of_shareholders"),
        )
        db.add(sh)
