"""
Red Flag Detection System
Automatically detects potential warning signs in company financials
"""
from typing import List, Dict, Any, Optional
from datetime import date


class RedFlagDetector:
    """
    Automated red flag detection system for fundamental analysis.
    Identifies potential warning signs based on financial data patterns.
    """
    
    # Flag type definitions with severity
    FLAG_DEFINITIONS = {
        "HIGH_PLEDGING": {
            "severity": "CRITICAL",
            "title": "High Promoter Share Pledging",
            "threshold": 50,  # % of promoter holding pledged
        },
        "MODERATE_PLEDGING": {
            "severity": "HIGH",
            "title": "Significant Promoter Share Pledging",
            "threshold": 25,
        },
        "DECLINING_PROMOTER": {
            "severity": "MEDIUM",
            "title": "Declining Promoter Holding",
            "threshold": -5,  # % change in 1 year
        },
        "AUDITOR_CHANGE": {
            "severity": "HIGH",
            "title": "Auditor Resignation/Change",
        },
        "MARGIN_COLLAPSE": {
            "severity": "HIGH",
            "title": "Operating Margin Collapse",
            "threshold": -500,  # bps YoY
        },
        "PERSISTENT_NEGATIVE_OCF": {
            "severity": "CRITICAL",
            "title": "Persistent Negative Operating Cash Flow",
            "threshold": 3,  # consecutive years
        },
        "NEGATIVE_FCF": {
            "severity": "MEDIUM",
            "title": "Negative Free Cash Flow",
            "threshold": 2,  # consecutive years
        },
        "HIGH_DEBT": {
            "severity": "HIGH",
            "title": "Dangerously High Debt Levels",
            "threshold": 2.0,  # D/E ratio
        },
        "RISING_DEBT": {
            "severity": "MEDIUM",
            "title": "Rapidly Rising Debt",
            "threshold": 50,  # % increase in 2 years
        },
        "LOW_INTEREST_COVERAGE": {
            "severity": "CRITICAL",
            "title": "Insufficient Interest Coverage",
            "threshold": 1.5,  # below this is concerning
        },
        "RECEIVABLES_SPIKE": {
            "severity": "MEDIUM",
            "title": "Unusual Receivables Growth",
            "threshold": 2.0,  # ratio vs revenue growth
        },
        "INVENTORY_BUILDUP": {
            "severity": "MEDIUM",
            "title": "Inventory Buildup Concern",
            "threshold": 1.5,  # ratio vs historical average
        },
        "EQUITY_DILUTION": {
            "severity": "MEDIUM",
            "title": "Significant Equity Dilution",
            "threshold": 10,  # % increase in share capital
        },
        "DECLINING_REVENUE": {
            "severity": "HIGH",
            "title": "Declining Revenue Trend",
            "threshold": 2,  # consecutive years
        },
        "DECLINING_PROFIT": {
            "severity": "HIGH",
            "title": "Declining Profit Trend",
            "threshold": 2,  # consecutive years
        },
        "LOW_ROE": {
            "severity": "LOW",
            "title": "Below-Average Return on Equity",
            "threshold": 10,  # below this %
        },
        "NEGATIVE_WORKING_CAPITAL": {
            "severity": "MEDIUM",
            "title": "Negative Working Capital",
        },
        "CASH_BURN": {
            "severity": "HIGH",
            "title": "Rapid Cash Burn",
            "threshold": -30,  # % cash decline YoY
        },
    }
    
    @classmethod
    def detect_all_flags(
        cls,
        company_id: int,
        income_statements: List[Dict],
        balance_sheets: List[Dict],
        cash_flows: List[Dict],
        shareholdings: List[Dict],
        ratios: List[Dict]
    ) -> List[Dict]:
        """
        Run all red flag detection rules on company data.
        Returns list of detected flags.
        """
        flags = []
        
        # Sort by fiscal year (most recent last)
        income_statements = sorted(income_statements, key=lambda x: x.get("fiscal_year", 0))
        balance_sheets = sorted(balance_sheets, key=lambda x: x.get("fiscal_year", 0))
        cash_flows = sorted(cash_flows, key=lambda x: x.get("fiscal_year", 0))
        shareholdings = sorted(shareholdings, key=lambda x: x.get("quarter_end", ""))
        ratios = sorted(ratios, key=lambda x: x.get("fiscal_year", 0))
        
        # Check each type of red flag
        flags.extend(cls._check_pledging(company_id, shareholdings))
        flags.extend(cls._check_promoter_trend(company_id, shareholdings))
        flags.extend(cls._check_margin_collapse(company_id, income_statements))
        flags.extend(cls._check_cash_flow_issues(company_id, cash_flows))
        flags.extend(cls._check_debt_levels(company_id, balance_sheets, ratios))
        flags.extend(cls._check_working_capital(company_id, balance_sheets))
        flags.extend(cls._check_receivables(company_id, income_statements, balance_sheets))
        flags.extend(cls._check_revenue_decline(company_id, income_statements))
        flags.extend(cls._check_profit_decline(company_id, income_statements))
        flags.extend(cls._check_roe(company_id, ratios))
        
        return flags
    
    @classmethod
    def _check_pledging(cls, company_id: int, shareholdings: List[Dict]) -> List[Dict]:
        """Check for high promoter pledging"""
        flags = []
        
        if not shareholdings:
            return flags
        
        latest = shareholdings[-1]
        pledged_pct = latest.get("promoter_pledged") or 0
        promoter_holding = latest.get("promoter_holding") or 0
        
        if promoter_holding > 0:
            pledged_ratio = (pledged_pct / promoter_holding) * 100
            
            if pledged_ratio >= 50:
                flags.append(cls._create_flag(
                    company_id,
                    "HIGH_PLEDGING",
                    f"Critical: {pledged_ratio:.1f}% of promoter shares are pledged. "
                    f"This indicates significant financial stress and increases risk of forced selling."
                ))
            elif pledged_ratio >= 25:
                flags.append(cls._create_flag(
                    company_id,
                    "MODERATE_PLEDGING",
                    f"Warning: {pledged_ratio:.1f}% of promoter shares are pledged. "
                    f"Monitor this closely for any increase."
                ))
        
        return flags
    
    @classmethod
    def _check_promoter_trend(cls, company_id: int, shareholdings: List[Dict]) -> List[Dict]:
        """Check for declining promoter holding trend"""
        flags = []
        
        if len(shareholdings) < 4:  # Need at least 1 year of data
            return flags
        
        recent = shareholdings[-1].get("promoter_holding") or 0
        year_ago = (shareholdings[-4].get("promoter_holding") or 0) if len(shareholdings) >= 4 else recent
        
        if year_ago > 0:
            change = ((recent - year_ago) / year_ago) * 100
            
            if change < -5:
                flags.append(cls._create_flag(
                    company_id,
                    "DECLINING_PROMOTER",
                    f"Promoter holding decreased by {abs(change):.1f}% over the past year "
                    f"(from {year_ago:.1f}% to {recent:.1f}%). This may indicate lack of confidence."
                ))
        
        return flags
    
    @classmethod
    def _check_margin_collapse(cls, company_id: int, income_statements: List[Dict]) -> List[Dict]:
        """Check for significant margin decline"""
        flags = []
        
        if len(income_statements) < 2:
            return flags
        
        current = income_statements[-1]
        previous = income_statements[-2]
        
        current_revenue = current.get("revenue") or 0
        previous_revenue = previous.get("revenue") or 0
        current_ebitda = current.get("ebitda") or 0
        previous_ebitda = previous.get("ebitda") or 0
        
        if current_revenue > 0 and previous_revenue > 0:
            current_margin = (current_ebitda / current_revenue) * 100
            previous_margin = (previous_ebitda / previous_revenue) * 100
            
            margin_change = (current_margin - previous_margin) * 100  # In basis points
            
            if margin_change < -500:  # 5% decline
                flags.append(cls._create_flag(
                    company_id,
                    "MARGIN_COLLAPSE",
                    f"Operating margin declined by {abs(margin_change/100):.1f}% YoY "
                    f"(from {previous_margin:.1f}% to {current_margin:.1f}%). "
                    f"This suggests deteriorating profitability."
                ))
        
        return flags
    
    @classmethod
    def _check_cash_flow_issues(cls, company_id: int, cash_flows: List[Dict]) -> List[Dict]:
        """Check for persistent negative cash flow"""
        flags = []
        
        if len(cash_flows) < 2:
            return flags
        
        # Check for negative OCF
        negative_ocf_years = sum(
            1 for cf in cash_flows[-3:] 
            if (cf.get("operating_cash_flow") or 0) < 0
        )
        
        if negative_ocf_years >= 3:
            flags.append(cls._create_flag(
                company_id,
                "PERSISTENT_NEGATIVE_OCF",
                f"Company has negative operating cash flow for {negative_ocf_years} consecutive years. "
                f"This is a critical warning sign indicating the business is not generating cash from operations."
            ))
        
        # Check for negative FCF
        negative_fcf_years = sum(
            1 for cf in cash_flows[-2:] 
            if (cf.get("free_cash_flow") or 0) < 0
        )
        
        if negative_fcf_years >= 2:
            flags.append(cls._create_flag(
                company_id,
                "NEGATIVE_FCF",
                f"Company has negative free cash flow for {negative_fcf_years} consecutive years. "
                f"The business is consuming more cash than it generates."
            ))
        
        return flags
    
    @classmethod
    def _check_debt_levels(cls, company_id: int, balance_sheets: List[Dict], ratios: List[Dict]) -> List[Dict]:
        """Check for high or rising debt"""
        flags = []
        
        if not balance_sheets:
            return flags
        
        # Check D/E ratio
        if ratios:
            latest_ratio = ratios[-1]
            de_ratio = latest_ratio.get("debt_to_equity") or 0
            interest_coverage = latest_ratio.get("interest_coverage") or 100
            
            if de_ratio and de_ratio > 2.0:
                flags.append(cls._create_flag(
                    company_id,
                    "HIGH_DEBT",
                    f"Debt-to-Equity ratio of {de_ratio:.2f} is dangerously high. "
                    f"High leverage increases financial risk significantly."
                ))
            
            if interest_coverage and interest_coverage < 1.5:
                flags.append(cls._create_flag(
                    company_id,
                    "LOW_INTEREST_COVERAGE",
                    f"Interest coverage ratio of {interest_coverage:.2f}x is critically low. "
                    f"Company may struggle to service its debt obligations."
                ))
        
        # Check for rising debt
        if len(balance_sheets) >= 3:
            current_debt = balance_sheets[-1].get("total_debt") or 0
            two_years_ago = balance_sheets[-3].get("total_debt") or 0
            
            if two_years_ago and two_years_ago > 0:
                debt_change = ((current_debt - two_years_ago) / two_years_ago) * 100
                
                if debt_change > 50:
                    flags.append(cls._create_flag(
                        company_id,
                        "RISING_DEBT",
                        f"Total debt increased by {debt_change:.1f}% over 2 years. "
                        f"Rapid debt accumulation requires scrutiny."
                    ))
        
        return flags
    
    @classmethod
    def _check_working_capital(cls, company_id: int, balance_sheets: List[Dict]) -> List[Dict]:
        """Check for negative working capital"""
        flags = []
        
        if not balance_sheets:
            return flags
        
        latest = balance_sheets[-1]
        current_assets = latest.get("current_assets") or 0
        current_liabilities = latest.get("current_liabilities") or 0
        
        working_capital = current_assets - current_liabilities
        
        if working_capital < 0:
            flags.append(cls._create_flag(
                company_id,
                "NEGATIVE_WORKING_CAPITAL",
                f"Negative working capital of ₹{abs(working_capital):.0f} Cr. "
                f"The company may face short-term liquidity challenges."
            ))
        
        return flags
    
    @classmethod
    def _check_receivables(cls, company_id: int, income_statements: List[Dict], balance_sheets: List[Dict]) -> List[Dict]:
        """Check for unusual receivables growth"""
        flags = []
        
        if len(income_statements) < 2 or len(balance_sheets) < 2:
            return flags
        
        # Revenue growth
        current_revenue = income_statements[-1].get("revenue") or 0
        previous_revenue = income_statements[-2].get("revenue") or 0
        
        # Receivables growth
        current_receivables = balance_sheets[-1].get("receivables") or 0
        previous_receivables = balance_sheets[-2].get("receivables") or 0
        
        if previous_revenue > 0 and previous_receivables > 0:
            revenue_growth = (current_revenue - previous_revenue) / previous_revenue
            receivables_growth = (current_receivables - previous_receivables) / previous_receivables
            
            if receivables_growth > 0 and revenue_growth > 0:
                ratio = receivables_growth / revenue_growth
                if ratio > 2.0:
                    flags.append(cls._create_flag(
                        company_id,
                        "RECEIVABLES_SPIKE",
                        f"Receivables growing {ratio:.1f}x faster than revenue. "
                        f"This could indicate aggressive revenue recognition or collection issues."
                    ))
        
        return flags
    
    @classmethod
    def _check_revenue_decline(cls, company_id: int, income_statements: List[Dict]) -> List[Dict]:
        """Check for consecutive revenue decline"""
        flags = []
        
        if len(income_statements) < 3:
            return flags
        
        declining_years = 0
        for i in range(len(income_statements) - 1, 0, -1):
            current = income_statements[i].get("revenue") or 0
            previous = income_statements[i-1].get("revenue") or 0
            if current and previous and current < previous:
                declining_years += 1
            else:
                break
        
        if declining_years >= 2:
            flags.append(cls._create_flag(
                company_id,
                "DECLINING_REVENUE",
                f"Revenue has declined for {declining_years} consecutive years. "
                f"This indicates fundamental business challenges."
            ))
        
        return flags
    
    @classmethod
    def _check_profit_decline(cls, company_id: int, income_statements: List[Dict]) -> List[Dict]:
        """Check for consecutive profit decline"""
        flags = []
        
        if len(income_statements) < 3:
            return flags
        
        declining_years = 0
        for i in range(len(income_statements) - 1, 0, -1):
            current = income_statements[i].get("net_profit") or 0
            previous = income_statements[i-1].get("net_profit") or 0
            if current and previous and current < previous:
                declining_years += 1
            else:
                break
        
        if declining_years >= 2:
            flags.append(cls._create_flag(
                company_id,
                "DECLINING_PROFIT",
                f"Net profit has declined for {declining_years} consecutive years. "
                f"Investigate the cause - is it temporary or structural?"
            ))
        
        return flags
    
    @classmethod
    def _check_roe(cls, company_id: int, ratios: List[Dict]) -> List[Dict]:
        """Check for low ROE"""
        flags = []
        
        if not ratios:
            return flags
        
        latest = ratios[-1]
        roe = latest.get("roe") or 0
        
        if roe and roe < 10:
            flags.append(cls._create_flag(
                company_id,
                "LOW_ROE",
                f"Return on Equity of {roe:.1f}% is below the typical benchmark of 15%. "
                f"The company may not be efficiently utilizing shareholder capital."
            ))
        
        return flags
    
    @classmethod
    def _create_flag(cls, company_id: int, flag_type: str, description: str) -> Dict:
        """Create a red flag entry"""
        definition = cls.FLAG_DEFINITIONS.get(flag_type, {})
        
        return {
            "company_id": company_id,
            "flag_type": flag_type,
            "severity": definition.get("severity", "MEDIUM"),
            "title": definition.get("title", flag_type),
            "description": description,
            "detected_date": date.today().isoformat(),
            "is_active": True,
        }


# Singleton instance
red_flag_detector = RedFlagDetector()
