"""
Forensic Analysis Engine
Piotroski F-Score, Altman Z-Score, Accrual Ratio, Earnings Quality
"""
from typing import List, Dict, Any, Optional


class ForensicEngine:
    """
    Institutional-grade forensic analysis engine.
    Detects earnings manipulation, bankruptcy risk, and financial strength.
    """

    @classmethod
    def compute_all(
        cls,
        income_statements: List[Dict],
        balance_sheets: List[Dict],
        cash_flows: List[Dict],
        ratios: List[Dict],
    ) -> Dict[str, Any]:
        """Compute all forensic scores for a company."""
        result = {}

        piotroski = cls.calculate_piotroski_f_score(income_statements, balance_sheets, cash_flows)
        result["piotroski_score"] = piotroski["score"]
        result["piotroski_details"] = piotroski["details"]

        altman = cls.calculate_altman_z_score(income_statements, balance_sheets)
        result["altman_z_score"] = altman["z_score"]
        result["altman_zone"] = altman["zone"]
        result["altman_details"] = altman["details"]

        accrual = cls.calculate_accrual_ratio(income_statements, balance_sheets, cash_flows)
        result["accrual_ratio"] = accrual["accrual_ratio"]
        result["accrual_flag"] = accrual["flag"]

        ocf_np = cls.calculate_ocf_to_net_profit(income_statements, cash_flows)
        result["ocf_to_net_profit"] = ocf_np["ratio"]
        result["ocf_np_flag"] = ocf_np["flag"]

        eq = cls.calculate_earnings_quality_score(accrual, ocf_np, income_statements, cash_flows)
        result["earnings_quality"] = eq["score"]
        result["earnings_quality_label"] = eq["label"]

        return result

    # ═══════════════════════════════════════════════════════════════════
    # PIOTROSKI F-SCORE (0-9)
    # ═══════════════════════════════════════════════════════════════════

    @classmethod
    def calculate_piotroski_f_score(
        cls,
        income_statements: List[Dict],
        balance_sheets: List[Dict],
        cash_flows: List[Dict],
    ) -> Dict[str, Any]:
        """
        Piotroski F-Score: 9-point fundamental strength test.

        Scoring:
          Profitability (4 points):
            1. Positive Net Profit
            2. Positive Operating Cash Flow (OCF)
            3. Rising ROA (year-over-year)
            4. OCF > Net Profit (quality check)
          Leverage/Liquidity (3 points):
            5. Decreasing Debt/Assets ratio
            6. Increasing Current Ratio
            7. No new equity issuance (stable share capital)
          Operating Efficiency (2 points):
            8. Increasing Gross Margin (or OPM)
            9. Increasing Asset Turnover

        Returns: {"score": 0-9, "details": {...}}
        """
        details = {}
        score = 0

        if len(income_statements) < 2 or len(balance_sheets) < 2:
            return {"score": None, "details": {"error": "Insufficient data (need 2+ years)"}}

        curr_inc = income_statements[-1]
        prev_inc = income_statements[-2]
        curr_bs = balance_sheets[-1]
        prev_bs = balance_sheets[-2]

        # Safe getters
        def g(d, k):
            return d.get(k) or 0

        # --- PROFITABILITY ---

        # 1. Positive Net Profit
        np_curr = g(curr_inc, "net_profit")
        f1 = 1 if np_curr > 0 else 0
        details["positive_net_profit"] = {"pass": bool(f1), "value": np_curr}
        score += f1

        # 2. Positive OCF
        ocf_curr = 0
        if cash_flows:
            ocf_curr = g(cash_flows[-1], "operating_cash_flow")
        f2 = 1 if ocf_curr > 0 else 0
        details["positive_ocf"] = {"pass": bool(f2), "value": ocf_curr}
        score += f2

        # 3. Rising ROA
        curr_assets = g(curr_bs, "total_assets")
        prev_assets = g(prev_bs, "total_assets")
        np_prev = g(prev_inc, "net_profit")

        curr_roa = np_curr / curr_assets if curr_assets > 0 else 0
        prev_roa = np_prev / prev_assets if prev_assets > 0 else 0
        f3 = 1 if curr_roa > prev_roa else 0
        details["rising_roa"] = {
            "pass": bool(f3),
            "current": round(curr_roa * 100, 2),
            "previous": round(prev_roa * 100, 2),
        }
        score += f3

        # 4. OCF > Net Profit (earnings quality)
        f4 = 1 if ocf_curr > np_curr else 0
        details["ocf_gt_net_profit"] = {"pass": bool(f4), "ocf": ocf_curr, "net_profit": np_curr}
        score += f4

        # --- LEVERAGE / LIQUIDITY ---

        # 5. Decreasing Debt/Assets
        curr_debt = g(curr_bs, "borrowings")
        prev_debt = g(prev_bs, "borrowings")
        curr_da = curr_debt / curr_assets if curr_assets > 0 else 0
        prev_da = prev_debt / prev_assets if prev_assets > 0 else 0
        f5 = 1 if curr_da <= prev_da else 0
        details["decreasing_leverage"] = {
            "pass": bool(f5),
            "current": round(curr_da, 4),
            "previous": round(prev_da, 4),
        }
        score += f5

        # 6. Increasing Current Ratio (approximate from available data)
        # Current Assets ~ Other Assets, Current Liab ~ Other Liabilities (approximate)
        curr_ca = g(curr_bs, "other_assets")
        prev_ca = g(prev_bs, "other_assets")
        curr_cl = g(curr_bs, "other_liabilities")
        prev_cl = g(prev_bs, "other_liabilities")
        curr_cr = curr_ca / curr_cl if curr_cl > 0 else 0
        prev_cr = prev_ca / prev_cl if prev_cl > 0 else 0
        f6 = 1 if curr_cr >= prev_cr else 0
        details["increasing_current_ratio"] = {
            "pass": bool(f6),
            "current": round(curr_cr, 2),
            "previous": round(prev_cr, 2),
        }
        score += f6

        # 7. No equity dilution
        curr_eq_cap = g(curr_bs, "equity_capital")
        prev_eq_cap = g(prev_bs, "equity_capital")
        f7 = 1 if curr_eq_cap <= prev_eq_cap else 0
        details["no_dilution"] = {
            "pass": bool(f7),
            "current": curr_eq_cap,
            "previous": prev_eq_cap,
        }
        score += f7

        # --- OPERATING EFFICIENCY ---

        # 8. Increasing Gross Margin (use OPM as proxy)
        curr_opm = g(curr_inc, "opm_percent")
        prev_opm = g(prev_inc, "opm_percent")
        f8 = 1 if curr_opm >= prev_opm else 0
        details["increasing_margin"] = {
            "pass": bool(f8),
            "current": curr_opm,
            "previous": prev_opm,
        }
        score += f8

        # 9. Increasing Asset Turnover
        curr_rev = g(curr_inc, "revenue")
        prev_rev = g(prev_inc, "revenue")
        curr_at = curr_rev / curr_assets if curr_assets > 0 else 0
        prev_at = prev_rev / prev_assets if prev_assets > 0 else 0
        f9 = 1 if curr_at >= prev_at else 0
        details["increasing_asset_turnover"] = {
            "pass": bool(f9),
            "current": round(curr_at, 4),
            "previous": round(prev_at, 4),
        }
        score += f9

        return {"score": score, "details": details}

    # ═══════════════════════════════════════════════════════════════════
    # ALTMAN Z-SCORE
    # ═══════════════════════════════════════════════════════════════════

    @classmethod
    def calculate_altman_z_score(
        cls,
        income_statements: List[Dict],
        balance_sheets: List[Dict],
    ) -> Dict[str, Any]:
        """
        Altman Z-Score: Bankruptcy risk predictor (for non-financial companies).

        Formula:
          Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5

        Where:
          X1 = Working Capital / Total Assets
          X2 = Retained Earnings / Total Assets
          X3 = EBIT / Total Assets
          X4 = Market Value of Equity / Total Liabilities (we use Book Equity)
          X5 = Sales / Total Assets

        Zones:
          Z > 2.99  → Safe Zone
          1.81-2.99 → Grey Zone
          Z < 1.81  → Distress Zone
        """
        if not income_statements or not balance_sheets:
            return {"z_score": None, "zone": "N/A", "details": {}}

        inc = income_statements[-1]
        bs = balance_sheets[-1]

        def g(d, k):
            return d.get(k) or 0

        total_assets = g(bs, "total_assets")
        if total_assets <= 0:
            return {"z_score": None, "zone": "N/A", "details": {"error": "No total assets"}}

        # Approximate Working Capital = Other Assets (proxy CA) - Other Liabilities (proxy CL)
        working_capital = g(bs, "other_assets") - g(bs, "other_liabilities")
        retained_earnings = g(bs, "reserves")
        ebit = g(inc, "operating_profit")
        book_equity = g(bs, "equity_capital") + g(bs, "reserves")
        total_liabilities = g(bs, "total_liabilities") - book_equity
        if total_liabilities <= 0:
            total_liabilities = g(bs, "borrowings") + g(bs, "other_liabilities")
        sales = g(inc, "revenue")

        x1 = working_capital / total_assets
        x2 = retained_earnings / total_assets
        x3 = ebit / total_assets
        x4 = book_equity / total_liabilities if total_liabilities > 0 else 10  # Very safe if no liabilities
        x5 = sales / total_assets

        z_score = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 1.0 * x5

        if z_score > 2.99:
            zone = "Safe"
        elif z_score > 1.81:
            zone = "Grey"
        else:
            zone = "Distress"

        return {
            "z_score": round(z_score, 2),
            "zone": zone,
            "details": {
                "X1_wc_ta": round(x1, 4),
                "X2_re_ta": round(x2, 4),
                "X3_ebit_ta": round(x3, 4),
                "X4_eq_tl": round(x4, 4),
                "X5_sales_ta": round(x5, 4),
            },
        }

    # ═══════════════════════════════════════════════════════════════════
    # ACCRUAL RATIO
    # ═══════════════════════════════════════════════════════════════════

    @classmethod
    def calculate_accrual_ratio(
        cls,
        income_statements: List[Dict],
        balance_sheets: List[Dict],
        cash_flows: List[Dict],
    ) -> Dict[str, Any]:
        """
        Accrual Ratio = (Net Profit - Operating Cash Flow) / Total Assets

        High positive accrual ratio → earnings may be manipulated
        Low / negative ratio → earnings backed by real cash

        Interpretation:
          < 0.0  → Excellent (cash > profit)
          0-0.05 → Good
          0.05-0.10 → Watch
          > 0.10 → Warning — manipulation risk
        """
        if not income_statements or not balance_sheets or not cash_flows:
            return {"accrual_ratio": None, "flag": "N/A"}

        net_profit = (income_statements[-1].get("net_profit") or 0)
        ocf = (cash_flows[-1].get("operating_cash_flow") or 0)
        total_assets = (balance_sheets[-1].get("total_assets") or 0)

        if total_assets <= 0:
            return {"accrual_ratio": None, "flag": "N/A"}

        ratio = (net_profit - ocf) / total_assets

        if ratio < 0:
            flag = "Excellent"
        elif ratio < 0.05:
            flag = "Good"
        elif ratio < 0.10:
            flag = "Watch"
        else:
            flag = "Warning"

        return {"accrual_ratio": round(ratio, 4), "flag": flag}

    # ═══════════════════════════════════════════════════════════════════
    # OCF / NET PROFIT RATIO
    # ═══════════════════════════════════════════════════════════════════

    @classmethod
    def calculate_ocf_to_net_profit(
        cls,
        income_statements: List[Dict],
        cash_flows: List[Dict],
    ) -> Dict[str, Any]:
        """
        OCF / Net Profit Ratio

        Healthy companies have OCF/NP consistently > 0.8
        Weak if < 0.8 → profits not converting to cash

        Uses 3-year average for stability.
        """
        if not income_statements or not cash_flows:
            return {"ratio": None, "flag": "N/A"}

        # 3-year average
        years = min(len(income_statements), len(cash_flows), 3)
        ratios = []
        for i in range(1, years + 1):
            np_val = income_statements[-i].get("net_profit") or 0
            ocf_val = cash_flows[-i].get("operating_cash_flow") or 0
            if np_val > 0:
                ratios.append(ocf_val / np_val)

        if not ratios:
            return {"ratio": None, "flag": "N/A"}

        avg_ratio = sum(ratios) / len(ratios)

        if avg_ratio >= 1.0:
            flag = "Excellent"
        elif avg_ratio >= 0.8:
            flag = "Good"
        elif avg_ratio >= 0.5:
            flag = "Weak"
        else:
            flag = "Poor"

        return {"ratio": round(avg_ratio, 2), "flag": flag}

    # ═══════════════════════════════════════════════════════════════════
    # EARNINGS QUALITY COMPOSITE
    # ═══════════════════════════════════════════════════════════════════

    @classmethod
    def calculate_earnings_quality_score(
        cls,
        accrual: Dict,
        ocf_np: Dict,
        income_statements: List[Dict],
        cash_flows: List[Dict],
    ) -> Dict[str, Any]:
        """
        Composite Earnings Quality Score (0-100).

        Components:
          - Accrual ratio (40 weight)
          - OCF/NP ratio (40 weight)
          - OCF growth consistency (20 weight)
        """
        score = 0

        # 1. Accrual component (40 points)
        ar = accrual.get("accrual_ratio")
        if ar is not None:
            if ar < 0:
                score += 40
            elif ar < 0.03:
                score += 35
            elif ar < 0.05:
                score += 25
            elif ar < 0.10:
                score += 15
            else:
                score += 5

        # 2. OCF/NP component (40 points)
        r = ocf_np.get("ratio")
        if r is not None:
            if r >= 1.2:
                score += 40
            elif r >= 1.0:
                score += 35
            elif r >= 0.8:
                score += 25
            elif r >= 0.5:
                score += 15
            else:
                score += 5

        # 3. OCF consistency (20 points)
        if len(cash_flows) >= 3:
            positive_ocf = sum(
                1 for cf in cash_flows[-5:]
                if (cf.get("operating_cash_flow") or 0) > 0
            )
            ratio = positive_ocf / min(len(cash_flows), 5)
            score += int(ratio * 20)

        if score >= 80:
            label = "Excellent"
        elif score >= 60:
            label = "Good"
        elif score >= 40:
            label = "Average"
        elif score >= 20:
            label = "Weak"
        else:
            label = "Poor"

        return {"score": score, "label": label}


# Singleton instance
forensic_engine = ForensicEngine()
