"""
Comparison API Router
Compare multiple companies side-by-side with scored analysis
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import Company, IncomeStatement, BalanceSheet, RatioEntry
from ..schemas import (
    ComparisonResult, ComparisonMetric, CompanyResponse,
    CompanyScore, ScoreBreakdown
)
from .analysis import _extract_growth_data

router = APIRouter(prefix="/comparison", tags=["Comparison"])


@router.get("", response_model=ComparisonResult)
async def compare_companies(
    symbols: str = Query(..., description="Comma-separated list of symbols"),
    db: Session = Depends(get_db)
):
    """
    Compare multiple companies (2-5) on key financial metrics with scored analysis.
    """
    symbol_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]

    if len(symbol_list) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 symbols to compare")
    if len(symbol_list) > 5:
        raise HTTPException(status_code=400, detail="Maximum 5 companies for comparison")

    companies = []
    for symbol in symbol_list:
        company = db.query(Company).filter(Company.symbol == symbol).first()
        if not company:
            # Try fetching
            from .companies import get_company
            try:
                company = await get_company(symbol, db)
            except HTTPException:
                raise HTTPException(status_code=404, detail=f"Company {symbol} not found")

        companies.append(company)

    # Build comparison metrics
    metrics = _build_comparison_metrics(companies, db)

    # Build per-company scores
    company_scores = _build_company_scores(companies, db)

    # Build ranking (sorted by overall_score descending)
    ranking = sorted(company_scores, key=lambda x: x.overall_score, reverse=True)
    ranking_symbols = [cs.symbol for cs in ranking]

    # Build rich summary
    summary = _build_comparison_summary(company_scores, metrics)

    return ComparisonResult(
        companies=[CompanyResponse.model_validate(c) for c in companies],
        metrics=metrics,
        company_scores=company_scores,
        ranking=ranking_symbols,
        summary=summary,
    )


def _build_comparison_metrics(companies: list, db: Session) -> List[ComparisonMetric]:
    """Build side-by-side comparison metrics"""
    metrics = []

    # Direct company metrics
    direct_metrics = [
        ("Market Cap (Cr.)", "market_cap", True),
        ("Current Price (₹)", "current_price", None),
        ("P/E Ratio", "pe_ratio", False),
        ("Book Value (₹)", "book_value", True),
        ("Dividend Yield (%)", "dividend_yield", True),
        ("ROCE (%)", "roce", True),
        ("ROE (%)", "roe", True),
        ("EPS (₹)", "eps", True),
    ]

    for label, attr, higher_is_better in direct_metrics:
        values = {}
        for c in companies:
            val = getattr(c, attr, None)
            values[c.symbol] = val

        metric = ComparisonMetric(metric_name=label, values=values)

        # Determine best/worst
        numeric_vals = {k: v for k, v in values.items() if v is not None}
        if numeric_vals and higher_is_better is not None:
            if higher_is_better:
                metric.best_symbol = max(numeric_vals, key=numeric_vals.get)
                metric.worst_symbol = min(numeric_vals, key=numeric_vals.get)
            else:
                metric.best_symbol = min(numeric_vals, key=numeric_vals.get)
                metric.worst_symbol = max(numeric_vals, key=numeric_vals.get)

        metrics.append(metric)

    # Latest year financials (revenue, net profit)
    for c in companies:
        latest_income = db.query(IncomeStatement).filter(
            IncomeStatement.company_id == c.id
        ).order_by(IncomeStatement.fiscal_year.desc()).first()

        if latest_income:
            _add_or_update_metric(metrics, "Revenue (Cr.)", c.symbol, latest_income.revenue, True)
            _add_or_update_metric(metrics, "Net Profit (Cr.)", c.symbol, latest_income.net_profit, True)
            _add_or_update_metric(metrics, "OPM (%)", c.symbol, latest_income.opm_percent, True)

        # Latest balance sheet
        latest_bs = db.query(BalanceSheet).filter(
            BalanceSheet.company_id == c.id
        ).order_by(BalanceSheet.fiscal_year.desc()).first()

        if latest_bs:
            _add_or_update_metric(metrics, "Total Assets (Cr.)", c.symbol, latest_bs.total_assets, True)
            _add_or_update_metric(metrics, "Borrowings (Cr.)", c.symbol, latest_bs.borrowings, False)

            # Compute D/E ratio
            equity = (latest_bs.equity_capital or 0) + (latest_bs.reserves or 0)
            if equity > 0:
                de_ratio = round((latest_bs.borrowings or 0) / equity, 2)
                _add_or_update_metric(metrics, "Debt/Equity", c.symbol, de_ratio, False)

    # Recalculate best/worst for added metrics
    for m in metrics:
        if m.best_symbol is None:
            numeric_vals = {k: v for k, v in m.values.items() if v is not None}
            if numeric_vals:
                m.best_symbol = max(numeric_vals, key=numeric_vals.get)
                m.worst_symbol = min(numeric_vals, key=numeric_vals.get)

    return metrics


def _build_company_scores(companies: list, db: Session) -> List[CompanyScore]:
    """Compute analysis scores for each company in the comparison."""
    from ..services.red_flags import red_flag_detector
    from ..services.report import report_generator
    from ..models import CashFlow, ShareholdingPattern

    scores = []
    for company in companies:
        try:
            income_stmts = db.query(IncomeStatement).filter(
                IncomeStatement.company_id == company.id
            ).order_by(IncomeStatement.fiscal_year).all()

            balance_sheets = db.query(BalanceSheet).filter(
                BalanceSheet.company_id == company.id
            ).order_by(BalanceSheet.fiscal_year).all()

            cash_flows = db.query(CashFlow).filter(
                CashFlow.company_id == company.id
            ).order_by(CashFlow.fiscal_year).all()

            shareholdings = db.query(ShareholdingPattern).filter(
                ShareholdingPattern.company_id == company.id
            ).all()

            ratios = db.query(RatioEntry).filter(
                RatioEntry.company_id == company.id
            ).order_by(RatioEntry.fiscal_year).all()

            # Build ratio dicts with computed fields
            ratio_dicts = []
            income_dicts = [
                {"fiscal_year": i.fiscal_year, "revenue": i.revenue,
                 "net_profit": i.net_profit, "operating_profit": i.operating_profit,
                 "interest": i.interest}
                for i in income_stmts
            ]
            balance_dicts = [
                {"fiscal_year": b.fiscal_year, "borrowings": b.borrowings,
                 "equity_capital": b.equity_capital, "reserves": b.reserves,
                 "total_assets": b.total_assets}
                for b in balance_sheets
            ]

            for r in ratios:
                rd = {
                    "roe": company.roe, "roce": company.roce,
                    "net_margin": None, "debt_to_equity": None,
                    "interest_coverage": None, "fiscal_year": r.fiscal_year,
                    "roce_percent": r.roce_percent,
                }
                inc = next((x for x in income_dicts if x["fiscal_year"] == r.fiscal_year), None)
                bs = next((x for x in balance_dicts if x["fiscal_year"] == r.fiscal_year), None)
                if inc and bs:
                    rev = inc.get("revenue") or 0
                    np = inc.get("net_profit") or 0
                    eq = (bs.get("equity_capital") or 0) + (bs.get("reserves") or 0)
                    if rev > 0:
                        rd["net_margin"] = (np / rev) * 100
                    if eq > 0:
                        rd["debt_to_equity"] = (bs.get("borrowings") or 0) / eq
                    interest = inc.get("interest") or 0
                    if interest > 0:
                        rd["interest_coverage"] = (inc.get("operating_profit") or 0) / interest
                ratio_dicts.append(rd)

            # Red flags (simplified dicts)
            red_flags = red_flag_detector.detect_all_flags(
                company_id=company.id,
                income_statements=income_dicts,
                balance_sheets=balance_dicts,
                cash_flows=[{"fiscal_year": c.fiscal_year, "operating_cash_flow": c.operating_cash_flow,
                             "investing_cash_flow": c.investing_cash_flow, "financing_cash_flow": c.financing_cash_flow,
                             "net_cash_flow": c.net_cash_flow} for c in cash_flows],
                shareholdings=[{"period": s.period, "promoters": s.promoters, "promoter_holding": s.promoters} for s in shareholdings],
                ratios=ratio_dicts,
            )

            # Growth data (FIXED: handles nested dict format)
            growth_data = _extract_growth_data(company)

            company_dict = {"name": company.name, "symbol": company.symbol, "sector": company.sector}

            summary = report_generator.generate_investment_summary(
                company=company_dict, ratios=ratio_dicts,
                red_flags=red_flags, growth=growth_data if growth_data else None,
            )

            s = summary.get("scores", {})
            scores.append(CompanyScore(
                symbol=company.symbol,
                name=company.name,
                overall_score=summary.get("overall_score", 50),
                verdict=summary.get("verdict", "WATCH"),
                scores=ScoreBreakdown(
                    quality=s.get("quality", 50),
                    growth=s.get("growth", 50),
                    valuation=s.get("valuation", 50),
                    risk=s.get("risk", 50),
                ),
            ))
        except Exception as e:
            print(f"Error scoring {company.symbol}: {e}")
            scores.append(CompanyScore(symbol=company.symbol, name=company.name))

    return scores


def _build_comparison_summary(company_scores: List[CompanyScore], metrics: List[ComparisonMetric]) -> str:
    """Build a rich comparison summary."""
    if not company_scores:
        return "Unable to generate comparison summary."

    sorted_scores = sorted(company_scores, key=lambda x: x.overall_score, reverse=True)
    best = sorted_scores[0]
    worst = sorted_scores[-1]

    parts = [f"Comparing {len(company_scores)} companies: "]

    # Best company
    parts.append(f"{best.name} ({best.symbol}) leads with a score of {best.overall_score:.0f}/100 — verdict: {best.verdict}. ")

    if len(sorted_scores) > 1 and worst.symbol != best.symbol:
        parts.append(f"{worst.name} ({worst.symbol}) scores lowest at {worst.overall_score:.0f}/100. ")

    # Add metric highlights
    highlights = []
    for m in metrics[:4]:
        if m.best_symbol and m.worst_symbol and m.best_symbol != m.worst_symbol:
            highlights.append(f"{m.metric_name}: {m.best_symbol} leads")
    if highlights:
        parts.append("Key metric leaders: " + ", ".join(highlights) + ".")

    return "".join(parts)


def _add_or_update_metric(metrics, label, symbol, value, higher_is_better):
    """Add a value to an existing metric or create new one"""
    for m in metrics:
        if m.metric_name == label:
            m.values[symbol] = value
            return

    metrics.append(ComparisonMetric(
        metric_name=label,
        values={symbol: value},
    ))
