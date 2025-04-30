"""
SQLAlchemy Models for FinAI Database
Updated to use Screener.in data structure
"""
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, Date, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class Company(Base):
    """Company master table"""
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), unique=True, index=True, nullable=False)
    screener_slug = Column(String(50), index=True)
    name = Column(String(255), nullable=False)
    isin = Column(String(12))
    sector = Column(String(100))
    industry = Column(String(100))
    market_cap_category = Column(String(20))  # Large/Mid/Small

    # Business info
    business_description = Column(Text)

    # Market data (from Screener key metrics)
    current_price = Column(Float)
    market_cap = Column(Float)  # In Cr.
    pe_ratio = Column(Float)
    book_value = Column(Float)
    dividend_yield = Column(Float)
    roce = Column(Float)
    roe = Column(Float)
    face_value = Column(Float)
    high_low = Column(String(50))  # "3,710 / 2,561"
    industry_pe = Column(Float)
    eps = Column(Float)

    # Analysis
    pros = Column(JSON)   # List of pros strings
    cons = Column(JSON)   # List of cons strings
    growth_rates = Column(JSON)  # Dict of growth rate data

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    data_fetched_at = Column(DateTime)

    # Relationships
    income_statements = relationship("IncomeStatement", back_populates="company", cascade="all, delete-orphan")
    balance_sheets = relationship("BalanceSheet", back_populates="company", cascade="all, delete-orphan")
    cash_flows = relationship("CashFlow", back_populates="company", cascade="all, delete-orphan")
    quarterly_results = relationship("QuarterlyResult", back_populates="company", cascade="all, delete-orphan")
    ratio_entries = relationship("RatioEntry", back_populates="company", cascade="all, delete-orphan")
    shareholdings = relationship("ShareholdingPattern", back_populates="company", cascade="all, delete-orphan")


class IncomeStatement(Base):
    """Annual income statement data (Profit & Loss)"""
    __tablename__ = "income_statements"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    fiscal_year = Column(Integer, nullable=False)

    revenue = Column(Float)  # Sales
    operating_profit = Column(Float)
    opm_percent = Column(Float)
    other_income = Column(Float)
    interest = Column(Float)
    depreciation = Column(Float)
    pbt = Column(Float)  # Profit before tax
    tax_percent = Column(Float)
    net_profit = Column(Float)
    eps = Column(Float)
    dividend_payout = Column(Float)

    created_at = Column(DateTime, default=datetime.utcnow)
    company = relationship("Company", back_populates="income_statements")


class BalanceSheet(Base):
    """Annual balance sheet data"""
    __tablename__ = "balance_sheets"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    fiscal_year = Column(Integer, nullable=False)

    equity_capital = Column(Float)
    reserves = Column(Float)
    borrowings = Column(Float)
    other_liabilities = Column(Float)
    total_liabilities = Column(Float)
    fixed_assets = Column(Float)
    cwip = Column(Float)
    investments = Column(Float)
    other_assets = Column(Float)
    total_assets = Column(Float)

    created_at = Column(DateTime, default=datetime.utcnow)
    company = relationship("Company", back_populates="balance_sheets")


class CashFlow(Base):
    """Annual cash flow statement"""
    __tablename__ = "cash_flows"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    fiscal_year = Column(Integer, nullable=False)

    operating_cash_flow = Column(Float)
    investing_cash_flow = Column(Float)
    financing_cash_flow = Column(Float)
    net_cash_flow = Column(Float)

    created_at = Column(DateTime, default=datetime.utcnow)
    company = relationship("Company", back_populates="cash_flows")


class QuarterlyResult(Base):
    """Quarterly financial results"""
    __tablename__ = "quarterly_results"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    period = Column(String(20), nullable=False)  # e.g., "Dec 2024"

    sales = Column(Float)
    expenses = Column(Float)
    operating_profit = Column(Float)
    opm_percent = Column(Float)
    other_income = Column(Float)
    interest = Column(Float)
    depreciation = Column(Float)
    pbt = Column(Float)
    tax_percent = Column(Float)
    net_profit = Column(Float)
    eps = Column(Float)

    created_at = Column(DateTime, default=datetime.utcnow)
    company = relationship("Company", back_populates="quarterly_results")


class RatioEntry(Base):
    """Annual financial ratios from Screener"""
    __tablename__ = "ratio_entries"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    fiscal_year = Column(Integer, nullable=False)

    debtor_days = Column(Float)
    inventory_days = Column(Float)
    days_payable = Column(Float)
    cash_conversion_cycle = Column(Float)
    working_capital_days = Column(Float)
    roce_percent = Column(Float)

    created_at = Column(DateTime, default=datetime.utcnow)
    company = relationship("Company", back_populates="ratio_entries")


class ShareholdingPattern(Base):
    """Quarterly shareholding pattern"""
    __tablename__ = "shareholding_patterns"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    period = Column(String(20), nullable=False)  # e.g., "Dec 2024"

    promoters = Column(Float)
    fiis = Column(Float)
    diis = Column(Float)
    government = Column(Float)
    public = Column(Float)
    no_of_shareholders = Column(Float)

    created_at = Column(DateTime, default=datetime.utcnow)
    company = relationship("Company", back_populates="shareholdings")
