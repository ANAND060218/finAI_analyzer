"""
Pydantic Schemas for API Request/Response
Updated for Screener.in data
"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


# ============ Company Schemas ============

class CompanySearchResult(BaseModel):
    symbol: str
    name: str
    slug: Optional[str] = None


class CompanyResponse(BaseModel):
    id: int
    symbol: str
    name: str
    screener_slug: Optional[str] = None
    sector: Optional[str] = None
    industry: Optional[str] = None
    market_cap_category: Optional[str] = None
    business_description: Optional[str] = None
    current_price: Optional[float] = None
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    book_value: Optional[float] = None
    dividend_yield: Optional[float] = None
    roce: Optional[float] = None
    roe: Optional[float] = None
    face_value: Optional[float] = None
    high_low: Optional[str] = None
    eps: Optional[float] = None
    pros: Optional[List[str]] = None
    cons: Optional[List[str]] = None
    growth_rates: Optional[Dict[str, Any]] = None
    data_fetched_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ============ Financial Statement Schemas ============

class IncomeStatementResponse(BaseModel):
    fiscal_year: int
    revenue: Optional[float] = None
    operating_profit: Optional[float] = None
    opm_percent: Optional[float] = None
    other_income: Optional[float] = None
    interest: Optional[float] = None
    depreciation: Optional[float] = None
    pbt: Optional[float] = None
    tax_percent: Optional[float] = None
    net_profit: Optional[float] = None
    eps: Optional[float] = None
    dividend_payout: Optional[float] = None

    class Config:
        from_attributes = True


class BalanceSheetResponse(BaseModel):
    fiscal_year: int
    equity_capital: Optional[float] = None
    reserves: Optional[float] = None
    borrowings: Optional[float] = None
    other_liabilities: Optional[float] = None
    total_liabilities: Optional[float] = None
    fixed_assets: Optional[float] = None
    cwip: Optional[float] = None
    investments: Optional[float] = None
    other_assets: Optional[float] = None
    total_assets: Optional[float] = None

    class Config:
        from_attributes = True


class CashFlowResponse(BaseModel):
    fiscal_year: int
    operating_cash_flow: Optional[float] = None
    investing_cash_flow: Optional[float] = None
    financing_cash_flow: Optional[float] = None
    net_cash_flow: Optional[float] = None

    class Config:
        from_attributes = True


class QuarterlyResultResponse(BaseModel):
    period: str
    sales: Optional[float] = None
    expenses: Optional[float] = None
    operating_profit: Optional[float] = None
    opm_percent: Optional[float] = None
    other_income: Optional[float] = None
    interest: Optional[float] = None
    depreciation: Optional[float] = None
    pbt: Optional[float] = None
    tax_percent: Optional[float] = None
    net_profit: Optional[float] = None
    eps: Optional[float] = None

    class Config:
        from_attributes = True


class RatioResponse(BaseModel):
    fiscal_year: int
    debtor_days: Optional[float] = None
    inventory_days: Optional[float] = None
    days_payable: Optional[float] = None
    cash_conversion_cycle: Optional[float] = None
    working_capital_days: Optional[float] = None
    roce_percent: Optional[float] = None

    class Config:
        from_attributes = True


class ShareholdingResponse(BaseModel):
    period: str
    promoters: Optional[float] = None
    fiis: Optional[float] = None
    diis: Optional[float] = None
    government: Optional[float] = None
    public: Optional[float] = None

    class Config:
        from_attributes = True


class PeerResponse(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    cmp: Optional[str] = None
    pe: Optional[str] = None
    mar_cap: Optional[str] = None
    div_yld: Optional[str] = None
    np_qtr: Optional[str] = None
    qtr_profit_var: Optional[str] = None
    sales_qtr: Optional[str] = None
    qtr_sales_var: Optional[str] = None
    roce: Optional[str] = None


# ============ Analysis Report Schemas ============

class ScoreBreakdown(BaseModel):
    quality: float = 50.0
    growth: float = 50.0
    valuation: float = 50.0
    risk: float = 50.0
    earnings_quality: float = 50.0
    financial_strength: float = 50.0

class RedFlagItem(BaseModel):
    flag_type: str
    severity: str
    title: str
    description: str

class AnalysisReport(BaseModel):
    verdict: str = "WATCH"
    confidence: str = "MEDIUM"
    overall_score: float = 50.0
    scores: ScoreBreakdown = ScoreBreakdown()
    summary: str = ""
    bull_case: str = ""
    bear_case: str = ""
    time_horizon: str = ""
    key_risks: List[str] = []
    red_flags: List[RedFlagItem] = []
    strengths: List[str] = []
    weaknesses: List[str] = []
    # Level 2: Forensic scores
    piotroski_score: Optional[int] = None
    altman_z_score: Optional[float] = None
    altman_zone: Optional[str] = None
    accrual_ratio: Optional[float] = None
    ocf_to_net_profit: Optional[float] = None
    earnings_quality: Optional[int] = None
    # Level 2: Valuation
    expected_return: Optional[float] = None
    intrinsic_value: Optional[float] = None
    margin_of_safety: Optional[float] = None
    # Level 2: Growth data
    growth_data: Optional[Dict[str, Any]] = None

# ============ Full Analysis Response ============

class CompanyAnalysis(BaseModel):
    company: CompanyResponse
    income_statements: List[IncomeStatementResponse] = []
    balance_sheets: List[BalanceSheetResponse] = []
    cash_flows: List[CashFlowResponse] = []
    quarterly_results: List[QuarterlyResultResponse] = []
    ratios: List[RatioResponse] = []
    shareholdings: List[ShareholdingResponse] = []
    peers: List[PeerResponse] = []
    report: Optional[AnalysisReport] = None
    documents: Optional[Dict[str, Any]] = None


# ============ Comparison Schemas ============

class ComparisonMetric(BaseModel):
    metric_name: str
    values: Dict[str, Any]  # symbol -> value
    best_symbol: Optional[str] = None
    worst_symbol: Optional[str] = None

class CompanyScore(BaseModel):
    symbol: str
    name: str
    overall_score: float = 50.0
    verdict: str = "WATCH"
    scores: ScoreBreakdown = ScoreBreakdown()

class ComparisonResult(BaseModel):
    companies: List[CompanyResponse]
    metrics: List[ComparisonMetric]
    company_scores: List[CompanyScore] = []
    ranking: List[str] = []  # symbols ordered best to worst
    summary: str = ""
