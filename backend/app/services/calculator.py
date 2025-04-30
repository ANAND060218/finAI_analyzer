"""
Financial Calculation Engine
All ratio calculations and financial analysis
"""
from typing import List, Dict, Optional, Any
from datetime import datetime
import math


class CalculationEngine:
    """
    Core calculation engine for all financial ratios and metrics.
    All formulas are based on standard CFA-level financial analysis.
    """
    
    @staticmethod
    def safe_divide(numerator: float, denominator: float, default: float = 0) -> float:
        """Safe division handling zero/None values"""
        if denominator is None or denominator == 0:
            return default
        if numerator is None:
            return default
        return numerator / denominator
    
    @staticmethod
    def calculate_cagr(start_value: float, end_value: float, years: int) -> Optional[float]:
        """
        Compound Annual Growth Rate
        CAGR = (End/Start)^(1/n) - 1
        """
        if not start_value or start_value <= 0 or not end_value or years <= 0:
            return None
        try:
            return (pow(end_value / start_value, 1 / years) - 1) * 100
        except:
            return None
    
    @staticmethod
    def calculate_yoy_growth(current: float, previous: float) -> Optional[float]:
        """Year-over-Year Growth Rate"""
        if not previous or previous == 0:
            return None
        return ((current - previous) / abs(previous)) * 100
    
    # ============ Profitability Ratios ============
    
    @staticmethod
    def calculate_roe(net_income: float, shareholders_equity: float) -> Optional[float]:
        """
        Return on Equity (ROE)
        ROE = Net Income / Shareholders' Equity × 100
        Measures how efficiently equity is used to generate profits
        """
        result = CalculationEngine.safe_divide(net_income, shareholders_equity)
        return round(result * 100, 2) if result else None
    
    @staticmethod
    def calculate_roce(ebit: float, capital_employed: float) -> Optional[float]:
        """
        Return on Capital Employed (ROCE)
        ROCE = EBIT / Capital Employed × 100
        Capital Employed = Total Assets - Current Liabilities
        """
        result = CalculationEngine.safe_divide(ebit, capital_employed)
        return round(result * 100, 2) if result else None
    
    @staticmethod
    def calculate_roa(net_income: float, total_assets: float) -> Optional[float]:
        """
        Return on Assets (ROA)
        ROA = Net Income / Total Assets × 100
        """
        result = CalculationEngine.safe_divide(net_income, total_assets)
        return round(result * 100, 2) if result else None
    
    @staticmethod
    def calculate_gross_margin(revenue: float, cogs: float) -> Optional[float]:
        """Gross Margin = (Revenue - COGS) / Revenue × 100"""
        if not revenue:
            return None
        gross_profit = revenue - (cogs or 0)
        return round((gross_profit / revenue) * 100, 2)
    
    @staticmethod
    def calculate_operating_margin(ebit: float, revenue: float) -> Optional[float]:
        """Operating Margin = EBIT / Revenue × 100"""
        result = CalculationEngine.safe_divide(ebit, revenue)
        return round(result * 100, 2) if result else None
    
    @staticmethod
    def calculate_net_margin(net_income: float, revenue: float) -> Optional[float]:
        """Net Profit Margin = Net Income / Revenue × 100"""
        result = CalculationEngine.safe_divide(net_income, revenue)
        return round(result * 100, 2) if result else None
    
    @staticmethod
    def calculate_ebitda_margin(ebitda: float, revenue: float) -> Optional[float]:
        """EBITDA Margin = EBITDA / Revenue × 100"""
        result = CalculationEngine.safe_divide(ebitda, revenue)
        return round(result * 100, 2) if result else None
    
    # ============ Valuation Ratios ============
    
    @staticmethod
    def calculate_pe_ratio(price: float, eps: float) -> Optional[float]:
        """
        Price to Earnings Ratio (P/E)
        P/E = Market Price per Share / Earnings per Share
        """
        result = CalculationEngine.safe_divide(price, eps)
        return round(result, 2) if result and result > 0 else None
    
    @staticmethod
    def calculate_pb_ratio(price: float, book_value_per_share: float) -> Optional[float]:
        """
        Price to Book Ratio (P/B)
        P/B = Market Price / Book Value per Share
        """
        result = CalculationEngine.safe_divide(price, book_value_per_share)
        return round(result, 2) if result and result > 0 else None
    
    @staticmethod
    def calculate_ev_ebitda(
        market_cap: float, 
        total_debt: float, 
        cash: float, 
        ebitda: float
    ) -> Optional[float]:
        """
        Enterprise Value to EBITDA
        EV = Market Cap + Total Debt - Cash
        EV/EBITDA = EV / EBITDA
        """
        if not ebitda or ebitda <= 0:
            return None
        ev = (market_cap or 0) + (total_debt or 0) - (cash or 0)
        return round(ev / ebitda, 2)
    
    @staticmethod
    def calculate_peg_ratio(pe: float, earnings_growth: float) -> Optional[float]:
        """
        PEG Ratio = P/E / Earnings Growth Rate
        Lower PEG suggests undervaluation relative to growth
        """
        if not earnings_growth or earnings_growth <= 0:
            return None
        result = CalculationEngine.safe_divide(pe, earnings_growth)
        return round(result, 2) if result else None
    
    @staticmethod
    def calculate_price_to_sales(market_cap: float, revenue: float) -> Optional[float]:
        """Price to Sales = Market Cap / Revenue"""
        result = CalculationEngine.safe_divide(market_cap, revenue)
        return round(result, 2) if result else None
    
    # ============ Efficiency Ratios ============
    
    @staticmethod
    def calculate_asset_turnover(revenue: float, total_assets: float) -> Optional[float]:
        """Asset Turnover = Revenue / Total Assets"""
        result = CalculationEngine.safe_divide(revenue, total_assets)
        return round(result, 2) if result else None
    
    @staticmethod
    def calculate_inventory_turnover(cogs: float, avg_inventory: float) -> Optional[float]:
        """Inventory Turnover = COGS / Average Inventory"""
        result = CalculationEngine.safe_divide(cogs, avg_inventory)
        return round(result, 2) if result else None
    
    @staticmethod
    def calculate_receivables_turnover(revenue: float, avg_receivables: float) -> Optional[float]:
        """Receivables Turnover = Revenue / Average Receivables"""
        result = CalculationEngine.safe_divide(revenue, avg_receivables)
        return round(result, 2) if result else None
    
    @staticmethod
    def calculate_inventory_days(inventory_turnover: float) -> Optional[int]:
        """Days Inventory Outstanding = 365 / Inventory Turnover"""
        if not inventory_turnover or inventory_turnover <= 0:
            return None
        return round(365 / inventory_turnover)
    
    @staticmethod
    def calculate_receivable_days(receivables_turnover: float) -> Optional[int]:
        """Days Sales Outstanding = 365 / Receivables Turnover"""
        if not receivables_turnover or receivables_turnover <= 0:
            return None
        return round(365 / receivables_turnover)
    
    @staticmethod
    def calculate_payable_days(payables: float, cogs: float) -> Optional[int]:
        """Days Payable Outstanding = (Payables / COGS) × 365"""
        result = CalculationEngine.safe_divide(payables, cogs)
        return round(result * 365) if result else None
    
    @staticmethod
    def calculate_working_capital_days(
        receivable_days: int, 
        inventory_days: int, 
        payable_days: int
    ) -> Optional[int]:
        """
        Cash Conversion Cycle / Working Capital Days
        = Receivable Days + Inventory Days - Payable Days
        """
        if None in [receivable_days, inventory_days, payable_days]:
            return None
        return receivable_days + inventory_days - payable_days
    
    # ============ Solvency Ratios ============
    
    @staticmethod
    def calculate_debt_to_equity(total_debt: float, shareholders_equity: float) -> Optional[float]:
        """
        Debt to Equity Ratio = Total Debt / Shareholders' Equity
        Lower is generally better, but varies by industry
        """
        result = CalculationEngine.safe_divide(total_debt, shareholders_equity)
        return round(result, 2) if result is not None else None
    
    @staticmethod
    def calculate_interest_coverage(ebit: float, interest_expense: float) -> Optional[float]:
        """
        Interest Coverage Ratio = EBIT / Interest Expense
        Higher is better, <1.5 is concerning
        """
        if not interest_expense or interest_expense <= 0:
            return None  # No debt or negligible interest
        result = CalculationEngine.safe_divide(ebit, interest_expense)
        return round(result, 2) if result else None
    
    @staticmethod
    def calculate_current_ratio(current_assets: float, current_liabilities: float) -> Optional[float]:
        """
        Current Ratio = Current Assets / Current Liabilities
        Measures short-term liquidity, ideal 1.5-3
        """
        result = CalculationEngine.safe_divide(current_assets, current_liabilities)
        return round(result, 2) if result else None
    
    @staticmethod
    def calculate_quick_ratio(
        current_assets: float, 
        inventory: float, 
        current_liabilities: float
    ) -> Optional[float]:
        """
        Quick Ratio = (Current Assets - Inventory) / Current Liabilities
        More stringent liquidity test
        """
        if current_liabilities is None or current_liabilities == 0:
            return None
        quick_assets = (current_assets or 0) - (inventory or 0)
        return round(quick_assets / current_liabilities, 2)
    
    # ============ DCF Valuation ============
    
    @staticmethod
    def calculate_dcf_intrinsic_value(
        free_cash_flows: List[float],
        growth_rate: float = 0.10,
        terminal_growth: float = 0.03,
        discount_rate: float = 0.12,
        shares_outstanding: float = 100,
        net_debt: float = 0
    ) -> Optional[Dict[str, float]]:
        """
        Simplified DCF Model for intrinsic value estimation.
        
        Args:
            free_cash_flows: Historical FCF (most recent last)
            growth_rate: Expected FCF growth rate (default 10%)
            terminal_growth: Long-term growth rate (default 3%)
            discount_rate: WACC or required return (default 12%)
            shares_outstanding: Number of shares (in crores)
            net_debt: Total Debt - Cash
        
        Returns:
            Dict with intrinsic value, margin of safety, etc.
        """
        if not free_cash_flows or len(free_cash_flows) < 3:
            return None
        
        # Use average of last 3 years FCF as base
        base_fcf = sum(free_cash_flows[-3:]) / 3
        
        if base_fcf <= 0:
            return {"intrinsic_value": 0, "error": "Negative base FCF"}
        
        # Project FCF for next 5 years
        projected_fcf = []
        for year in range(1, 6):
            fcf = base_fcf * ((1 + growth_rate) ** year)
            projected_fcf.append(fcf)
        
        # Present value of projected FCF
        pv_fcf = sum(
            fcf / ((1 + discount_rate) ** year)
            for year, fcf in enumerate(projected_fcf, 1)
        )
        
        # Terminal value (Gordon Growth Model)
        terminal_fcf = projected_fcf[-1] * (1 + terminal_growth)
        terminal_value = terminal_fcf / (discount_rate - terminal_growth)
        pv_terminal = terminal_value / ((1 + discount_rate) ** 5)
        
        # Enterprise value
        enterprise_value = pv_fcf + pv_terminal
        
        # Equity value
        equity_value = enterprise_value - net_debt
        
        # Intrinsic value per share
        intrinsic_value = equity_value / shares_outstanding if shares_outstanding > 0 else 0
        
        return {
            "intrinsic_value": round(intrinsic_value, 2),
            "enterprise_value": round(enterprise_value, 2),
            "pv_fcf": round(pv_fcf, 2),
            "pv_terminal": round(pv_terminal, 2),
            "base_fcf": round(base_fcf, 2),
        }
    
    @staticmethod
    def calculate_margin_of_safety(
        current_price: float, 
        intrinsic_value: float
    ) -> Optional[Dict[str, Any]]:
        """
        Calculate margin of safety
        MOS = (Intrinsic Value - Current Price) / Intrinsic Value × 100
        """
        if not intrinsic_value or intrinsic_value <= 0:
            return None
        
        mos = ((intrinsic_value - current_price) / intrinsic_value) * 100
        
        if mos > 30:
            status = "Significantly Undervalued"
        elif mos > 15:
            status = "Undervalued"
        elif mos > -15:
            status = "Fairly Valued"
        elif mos > -30:
            status = "Overvalued"
        else:
            status = "Significantly Overvalued"
        
        return {
            "margin_of_safety": round(mos, 2),
            "valuation_status": status,
        }
    
    # ============ Full Ratio Calculation ============
    
    @classmethod
    def calculate_all_ratios(
        cls,
        income: Dict,
        balance: Dict,
        cashflow: Dict,
        price: float = None,
        market_cap: float = None,
        shares: float = 100
    ) -> Dict[str, Any]:
        """Calculate all ratios for a given year"""
        
        ratios = {}
        
        # Extract values with defaults - use 'or 0' to handle None values
        revenue = income.get("revenue") or 0
        ebitda = income.get("ebitda") or 0
        ebit = income.get("ebit") or 0
        net_profit = income.get("net_profit") or 0
        interest = income.get("interest_expense") or 0
        eps = income.get("eps") or 0
        cogs = income.get("cost_of_goods_sold") or 0
        
        total_assets = balance.get("total_assets") or 0
        current_assets = balance.get("current_assets") or 0
        current_liabilities = balance.get("current_liabilities") or 0
        equity = balance.get("shareholders_equity") or 0
        total_debt = balance.get("total_debt") or 0
        inventory = balance.get("inventory") or 0
        receivables = balance.get("receivables") or 0
        payables = balance.get("payables") or 0
        cash = balance.get("cash_equivalents") or 0
        
        capital_employed = total_assets - current_liabilities
        book_value_per_share = equity / shares if shares > 0 else 0
        
        # Profitability
        ratios["roe"] = cls.calculate_roe(net_profit, equity)
        ratios["roce"] = cls.calculate_roce(ebit, capital_employed)
        ratios["roa"] = cls.calculate_roa(net_profit, total_assets)
        ratios["gross_margin"] = cls.calculate_gross_margin(revenue, cogs)
        ratios["operating_margin"] = cls.calculate_operating_margin(ebit, revenue)
        ratios["net_margin"] = cls.calculate_net_margin(net_profit, revenue)
        ratios["ebitda_margin"] = cls.calculate_ebitda_margin(ebitda, revenue)
        
        # Valuation (if price available)
        if price:
            ratios["pe_ratio"] = cls.calculate_pe_ratio(price, eps)
            ratios["pb_ratio"] = cls.calculate_pb_ratio(price, book_value_per_share)
        if market_cap and ebitda:
            ratios["ev_ebitda"] = cls.calculate_ev_ebitda(market_cap, total_debt, cash, ebitda)
            ratios["price_to_sales"] = cls.calculate_price_to_sales(market_cap, revenue)
        
        # Efficiency
        ratios["asset_turnover"] = cls.calculate_asset_turnover(revenue, total_assets)
        inv_turnover = cls.calculate_inventory_turnover(cogs or revenue * 0.6, inventory)
        rec_turnover = cls.calculate_receivables_turnover(revenue, receivables)
        ratios["inventory_turnover"] = inv_turnover
        ratios["receivables_turnover"] = rec_turnover
        
        inv_days = cls.calculate_inventory_days(inv_turnover)
        rec_days = cls.calculate_receivable_days(rec_turnover)
        pay_days = cls.calculate_payable_days(payables, cogs or revenue * 0.6)
        
        ratios["inventory_days"] = inv_days
        ratios["receivable_days"] = rec_days
        ratios["payable_days"] = pay_days
        ratios["working_capital_days"] = cls.calculate_working_capital_days(rec_days, inv_days, pay_days)
        
        # Solvency
        ratios["debt_to_equity"] = cls.calculate_debt_to_equity(total_debt, equity)
        ratios["interest_coverage"] = cls.calculate_interest_coverage(ebit, interest)
        ratios["current_ratio"] = cls.calculate_current_ratio(current_assets, current_liabilities)
        ratios["quick_ratio"] = cls.calculate_quick_ratio(current_assets, inventory, current_liabilities)
        
        return ratios


# Singleton instance
calculator = CalculationEngine()
