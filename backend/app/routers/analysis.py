"""
Analysis API Router
Returns complete company analysis with computed scores, verdicts, and reports
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
import re

from ..database import get_db
from ..models import (
    Company, IncomeStatement, BalanceSheet, CashFlow,
    QuarterlyResult, RatioEntry, ShareholdingPattern
)
from ..schemas import (
    CompanyAnalysis, CompanyResponse, IncomeStatementResponse,
    BalanceSheetResponse, CashFlowResponse, QuarterlyResultResponse,
    RatioResponse, ShareholdingResponse, PeerResponse,
    AnalysisReport, ScoreBreakdown, RedFlagItem
)
from ..services import get_company_data, transform_for_storage, get_slug_for_symbol
from ..services.red_flags import red_flag_detector
from ..services.report import report_generator

router = APIRouter(prefix="/analysis", tags=["Analysis"])


def _parse_growth_value(val):
    """Parse growth value like '10%' or '10' to float"""
    if val is None:
        return 0
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        cleaned = re.sub(r'[^0-9.\-]', '', val.strip())
        try:
            return float(cleaned)
        except ValueError:
            return 0
    return 0


def _extract_growth_data(company):
    """Extract growth data from company.growth_rates, handling nested dict format.
    
    growth_rates can be:
      {"sales_growth": {"10 Years": "10%", "5 Years": "10%", ...}, 
       "profit_growth": {...}, "stock_price_cagr": {...}, "return_on_equity": {...}}
    OR flat:
      {"sales_5y": 10, "profit_5y": 8}
    """
    growth_data = {}
    if not company.growth_rates:
        return growth_data
    
    gr = company.growth_rates
    
    # Handle nested dict format (from screener)
    if "sales_growth" in gr and isinstance(gr["sales_growth"], dict):
        sg = gr["sales_growth"]
        growth_data["revenue_cagr_5y"] = _parse_growth_value(
            sg.get("5 Years") or sg.get("5 Years:") or sg.get("5Years") or 0
        )
        growth_data["revenue_cagr_3y"] = _parse_growth_value(
            sg.get("3 Years") or sg.get("3 Years:") or 0
        )
        growth_data["revenue_cagr_10y"] = _parse_growth_value(
            sg.get("10 Years") or sg.get("10 Years:") or 0
        )
    
    if "profit_growth" in gr and isinstance(gr["profit_growth"], dict):
        pg = gr["profit_growth"]
        growth_data["profit_cagr_5y"] = _parse_growth_value(
            pg.get("5 Years") or pg.get("5 Years:") or pg.get("5Years") or 0
        )
        growth_data["profit_cagr_3y"] = _parse_growth_value(
            pg.get("3 Years") or pg.get("3 Years:") or 0
        )
    
    if "stock_price_cagr" in gr and isinstance(gr["stock_price_cagr"], dict):
        sp = gr["stock_price_cagr"]
        growth_data["eps_cagr_5y"] = _parse_growth_value(
            sp.get("5 Years") or sp.get("5 Years:") or 0
        )
    
    if "return_on_equity" in gr and isinstance(gr["return_on_equity"], dict):
        roe = gr["return_on_equity"]
        growth_data["roe_5y_avg"] = _parse_growth_value(
            roe.get("5 Years") or roe.get("5 Years:") or 0
        )
        growth_data["roe_3y_avg"] = _parse_growth_value(
            roe.get("3 Years") or roe.get("3 Years:") or 0
        )
    
    # Handle flat format (fallback)
    if not growth_data:
        growth_data["revenue_cagr_5y"] = _parse_growth_value(gr.get("sales_5y") or 0)
        growth_data["profit_cagr_5y"] = _parse_growth_value(gr.get("profit_5y") or 0)
        growth_data["eps_cagr_5y"] = _parse_growth_value(gr.get("stock_price_5y") or 0)
    
    return growth_data


def _build_shareholding_dicts(shareholdings):
    """Build shareholding dicts with both DB field names AND engine field names."""
    return [
        {
            "period": s.period,
            "promoters": s.promoters,
            "promoter_holding": s.promoters,  # FIX: engines expect this key
            "fiis": s.fiis, "diis": s.diis,
            "government": s.government, "public": s.public,
        } for s in shareholdings
    ]


def _build_analysis_report(company, income_statements, balance_sheets, cash_flows, shareholdings, ratios):
    """Build computed analysis report using the engine services."""
    try:
        # Convert ORM objects to dicts for the engines
        income_dicts = [
            {
                "fiscal_year": i.fiscal_year,
                "revenue": i.revenue, "operating_profit": i.operating_profit,
                "opm_percent": i.opm_percent, "net_profit": i.net_profit,
                "interest": i.interest, "depreciation": i.depreciation,
                "eps": i.eps, "other_income": i.other_income,
                "pbt": i.pbt, "tax_percent": i.tax_percent,
            } for i in income_statements
        ]
        balance_dicts = [
            {
                "fiscal_year": b.fiscal_year,
                "equity_capital": b.equity_capital, "reserves": b.reserves,
                "borrowings": b.borrowings, "other_liabilities": b.other_liabilities,
                "total_liabilities": b.total_liabilities, "fixed_assets": b.fixed_assets,
                "cwip": b.cwip, "investments": b.investments,
                "other_assets": b.other_assets, "total_assets": b.total_assets,
            } for b in balance_sheets
        ]
        cashflow_dicts = [
            {
                "fiscal_year": c.fiscal_year,
                "operating_cash_flow": c.operating_cash_flow,
                "investing_cash_flow": c.investing_cash_flow,
                "financing_cash_flow": c.financing_cash_flow,
                "net_cash_flow": c.net_cash_flow,
            } for c in cash_flows
        ]
        shareholding_dicts = _build_shareholding_dicts(shareholdings)

        # Build ratio dicts with computed fields
        ratio_dicts = []
        for r in ratios:
            rd = {
                "fiscal_year": r.fiscal_year,
                "debtor_days": r.debtor_days, "inventory_days": r.inventory_days,
                "days_payable": r.days_payable, "cash_conversion_cycle": r.cash_conversion_cycle,
                "working_capital_days": r.working_capital_days, "roce_percent": r.roce_percent,
                "roe": company.roe, "roce": company.roce,
                "net_margin": None, "debt_to_equity": None,
                "interest_coverage": None, "current_ratio": None,
                "revenue_growth": None, "profit_growth": None,
            }
            
            fy = rd["fiscal_year"]
            inc = next((x for x in income_dicts if x["fiscal_year"] == fy), None)
            bs = next((x for x in balance_dicts if x["fiscal_year"] == fy), None)

            if inc and bs:
                revenue = inc.get("revenue") or 0
                net_profit = inc.get("net_profit") or 0
                borrowings = bs.get("borrowings") or 0
                equity = (bs.get("equity_capital") or 0) + (bs.get("reserves") or 0)

                if revenue > 0:
                    rd["net_margin"] = (net_profit / revenue) * 100
                if equity > 0:
                    rd["debt_to_equity"] = borrowings / equity
                    rd["roe"] = (net_profit / equity) * 100 if net_profit else rd["roe"]
                interest = inc.get("interest") or 0
                if interest > 0:
                    operating_profit = inc.get("operating_profit") or 0
                    rd["interest_coverage"] = operating_profit / interest

            # Compute YoY growth
            prev_inc = next((x for x in income_dicts if x["fiscal_year"] == fy - 1), None)
            if prev_inc and inc:
                prev_rev = prev_inc.get("revenue") or 0
                curr_rev = inc.get("revenue") or 0
                if prev_rev > 0:
                    rd["revenue_growth"] = ((curr_rev - prev_rev) / prev_rev) * 100
                prev_np = prev_inc.get("net_profit") or 0
                curr_np = inc.get("net_profit") or 0
                if prev_np > 0:
                    rd["profit_growth"] = ((curr_np - prev_np) / prev_np) * 100

            ratio_dicts.append(rd)

        # Detect red flags
        red_flags = red_flag_detector.detect_all_flags(
            company_id=company.id,
            income_statements=income_dicts,
            balance_sheets=balance_dicts,
            cash_flows=cashflow_dicts,
            shareholdings=shareholding_dicts,
            ratios=ratio_dicts,
        )

        # Extract growth data (FIXED: handles nested dict format)
        growth_data = _extract_growth_data(company)

        # Build company dict for report
        company_dict = {
            "name": company.name, "symbol": company.symbol,
            "sector": company.sector, "industry": company.industry,
            "market_cap": company.market_cap, "current_price": company.current_price,
            "pe_ratio": company.pe_ratio, "roe": company.roe, "roce": company.roce,
        }

        # --- Run forensic engine if available ---
        forensic_scores = {}
        try:
            from ..services.forensic import forensic_engine
            forensic_scores = forensic_engine.compute_all(
                income_dicts, balance_dicts, cashflow_dicts, ratio_dicts
            )
        except Exception as e:
            print(f"Forensic engine error (non-fatal): {e}")

        # --- Run advanced DCF if available ---
        valuation_data = None
        try:
            from ..services.calculator import calculator
            ocf_list = [c.get("operating_cash_flow") or 0 for c in cashflow_dicts[-5:]]
            capex_estimate = [abs(c.get("investing_cash_flow") or 0) * 0.7 for c in cashflow_dicts[-5:]]
            fcf_list = [ocf - cap for ocf, cap in zip(ocf_list, capex_estimate)]
            
            if len(fcf_list) >= 3 and any(f > 0 for f in fcf_list):
                # Use growth-adjusted DCF
                rev_growth = (growth_data.get("revenue_cagr_5y") or 10) / 100
                dcf = calculator.calculate_dcf_intrinsic_value(
                    free_cash_flows=fcf_list,
                    growth_rate=min(rev_growth, 0.20),  # Cap at 20%
                    terminal_growth=0.03,
                    discount_rate=0.12,
                    shares_outstanding=company.market_cap / company.current_price if company.current_price and company.market_cap else 100,
                    net_debt=(balance_dicts[-1].get("borrowings") or 0) - (balance_dicts[-1].get("investments") or 0) * 0.3 if balance_dicts else 0,
                )
                if dcf and dcf.get("intrinsic_value", 0) > 0:
                    mos = calculator.calculate_margin_of_safety(
                        company.current_price or 0, dcf["intrinsic_value"]
                    )
                    valuation_data = {**(dcf or {}), **(mos or {})}
        except Exception as e:
            print(f"DCF calculation error (non-fatal): {e}")

        # --- Get sector benchmarks ---
        sector_benchmark = None
        try:
            from ..services.sector_data import get_sector_benchmark
            sector_benchmark = get_sector_benchmark(company.sector, company.industry)
        except Exception as e:
            print(f"Sector benchmark error (non-fatal): {e}")

        # Generate investment summary (scores + verdict) — Level 2 with forensic + sector
        summary = report_generator.generate_investment_summary(
            company=company_dict,
            ratios=ratio_dicts,
            red_flags=red_flags,
            valuation=valuation_data,
            growth=growth_data if growth_data else None,
            forensic=forensic_scores if forensic_scores else None,
            sector_benchmark=sector_benchmark,
        )

        # --- Gemini AI narrative (optional) ---
        ai_summary = None
        try:
            from ..services.gemini_analyzer import gemini_analyzer
            if gemini_analyzer.is_available():
                ai_data = {
                    **company_dict,
                    "overall_score": summary.get("overall_score"),
                    "verdict": summary.get("verdict"),
                    "piotroski_score": forensic_scores.get("piotroski_score"),
                    "altman_zone": forensic_scores.get("altman_zone"),
                    "revenue_cagr_5y": growth_data.get("revenue_cagr_5y"),
                    "profit_cagr_5y": growth_data.get("profit_cagr_5y"),
                    "strengths": [],
                    "weaknesses": [],
                    "red_flag_titles": [rf.get("title", "") for rf in red_flags],
                }
                ai_summary = gemini_analyzer.analyze_company(ai_data)
                if ai_summary:
                    # Prepend AI narrative to summary
                    summary["summary"] = ai_summary
        except Exception as e:
            print(f"Gemini AI error (non-fatal): {e}")

        # Generate strengths & weaknesses
        sw = report_generator.generate_strengths_weaknesses(
            company=company_dict,
            ratios=ratio_dicts,
            red_flags=red_flags,
            shareholdings=shareholding_dicts,
        )

        # Build report response
        red_flag_items = []
        for rf in red_flags:
            red_flag_items.append(RedFlagItem(
                flag_type=rf.get("flag_type", "UNKNOWN"),
                severity=rf.get("severity", "LOW"),
                title=rf.get("title", ""),
                description=rf.get("description", ""),
            ))

        scores = summary.get("scores", {})
        report = AnalysisReport(
            verdict=summary.get("verdict", "WATCH"),
            confidence=summary.get("confidence", "MEDIUM"),
            overall_score=summary.get("overall_score", 50),
            scores=ScoreBreakdown(
                quality=scores.get("quality", 50),
                growth=scores.get("growth", 50),
                valuation=scores.get("valuation", 50),
                risk=scores.get("risk", 50),
                earnings_quality=scores.get("earnings_quality", 50),
                financial_strength=scores.get("financial_strength", 50),
            ),
            summary=summary.get("summary", ""),
            bull_case=summary.get("bull_case", ""),
            bear_case=summary.get("bear_case", ""),
            time_horizon=summary.get("time_horizon", ""),
            key_risks=summary.get("key_risks", []),
            red_flags=red_flag_items,
            strengths=sw.get("strengths", []),
            weaknesses=sw.get("weaknesses", []),
            # New Level 2 fields
            piotroski_score=forensic_scores.get("piotroski_score"),
            altman_z_score=forensic_scores.get("altman_z_score"),
            altman_zone=forensic_scores.get("altman_zone"),
            accrual_ratio=forensic_scores.get("accrual_ratio"),
            ocf_to_net_profit=forensic_scores.get("ocf_to_net_profit"),
            earnings_quality=forensic_scores.get("earnings_quality"),
            expected_return=summary.get("expected_return"),
            intrinsic_value=valuation_data.get("intrinsic_value") if valuation_data else None,
            margin_of_safety=valuation_data.get("margin_of_safety") if valuation_data else None,
            growth_data=growth_data if growth_data else None,
        )

        return report

    except Exception as e:
        print(f"Error building analysis report: {e}")
        import traceback
        traceback.print_exc()
        return AnalysisReport()


@router.get("/{symbol}", response_model=CompanyAnalysis)
async def get_full_analysis(
    symbol: str,
    db: Session = Depends(get_db)
):
    """
    Get complete analysis for a company.
    Returns all financial data, ratios, shareholding, peers, and computed analysis report.
    """
    symbol = symbol.upper().strip()

    # Get or fetch company
    company = db.query(Company).filter(Company.symbol == symbol).first()

    if not company:
        from .companies import get_company
        company = await get_company(symbol, db)

    if not company:
        raise HTTPException(status_code=404, detail=f"Company {symbol} not found")

    # FIX: Ensure EPS is populated from latest income statement if null
    if company.eps is None:
        latest_income = db.query(IncomeStatement).filter(
            IncomeStatement.company_id == company.id
        ).order_by(IncomeStatement.fiscal_year.desc()).first()
        if latest_income and latest_income.eps:
            company.eps = latest_income.eps
            db.commit()

    # Get all financial data from DB
    income_statements = db.query(IncomeStatement).filter(
        IncomeStatement.company_id == company.id
    ).order_by(IncomeStatement.fiscal_year).all()

    balance_sheets = db.query(BalanceSheet).filter(
        BalanceSheet.company_id == company.id
    ).order_by(BalanceSheet.fiscal_year).all()

    cash_flows = db.query(CashFlow).filter(
        CashFlow.company_id == company.id
    ).order_by(CashFlow.fiscal_year).all()

    quarterly_results = db.query(QuarterlyResult).filter(
        QuarterlyResult.company_id == company.id
    ).all()

    ratios = db.query(RatioEntry).filter(
        RatioEntry.company_id == company.id
    ).order_by(RatioEntry.fiscal_year).all()

    shareholdings = db.query(ShareholdingPattern).filter(
        ShareholdingPattern.company_id == company.id
    ).all()

    # Get peers and documents from data source
    peers = []
    documents = None
    try:
        raw_data = get_company_data(symbol)
        if raw_data:
            for p in raw_data.get("peers", []):
                peers.append(PeerResponse(
                    name=p.get("name"),
                    slug=p.get("slug"),
                    cmp=p.get("CMP Rs.", ""),
                    pe=p.get("P/E", ""),
                    mar_cap=p.get("Mar Cap Rs.Cr.", ""),
                    div_yld=p.get("Div Yld %", ""),
                    np_qtr=p.get("NP Qtr Rs.Cr.", ""),
                    qtr_profit_var=p.get("Qtr Profit Var %", ""),
                    sales_qtr=p.get("Sales Qtr Rs.Cr.", ""),
                    qtr_sales_var=p.get("Qtr Sales Var %", ""),
                    roce=p.get("ROCE %", ""),
                ))
            # Extract documents
            documents = raw_data.get("documents")
    except Exception as e:
        print(f"Error fetching peers/documents for {symbol}: {e}")

    # Build computed analysis report
    report = _build_analysis_report(
        company, income_statements, balance_sheets,
        cash_flows, shareholdings, ratios
    )

    return CompanyAnalysis(
        company=CompanyResponse.model_validate(company),
        income_statements=[IncomeStatementResponse.model_validate(i) for i in income_statements],
        balance_sheets=[BalanceSheetResponse.model_validate(b) for b in balance_sheets],
        cash_flows=[CashFlowResponse.model_validate(c) for c in cash_flows],
        quarterly_results=[QuarterlyResultResponse.model_validate(q) for q in quarterly_results],
        ratios=[RatioResponse.model_validate(r) for r in ratios],
        shareholdings=[ShareholdingResponse.model_validate(s) for s in shareholdings],
        peers=peers,
        report=report,
        documents=documents,
    )
