"""
Investment Report Generator — Level 2 Professional
6-category weighted scoring with sector normalization and min-max normalization.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime


class ReportGenerator:
    """
    Generates professional-grade investment analysis reports.
    Uses 6-category weighted scoring with sector normalization.
    """

    @classmethod
    def generate_investment_summary(
        cls,
        company: Dict,
        ratios: List[Dict],
        red_flags: List[Dict],
        valuation: Dict = None,
        growth: Dict = None,
        forensic: Dict = None,
        sector_benchmark: Dict = None,
    ) -> Dict[str, Any]:
        """
        Generate comprehensive investment summary with Level 2 scoring.
        
        Scoring weights:
          Business Quality   30%
          Growth Sustain.     20%
          Earnings Quality    15%
          Financial Strength  15%
          Valuation            15%
          Risk & Governance    5%
        """
        # Calculate individual scores
        quality_score = cls._calculate_quality_score(ratios, sector_benchmark)
        growth_score = cls._calculate_growth_score(growth, sector_benchmark)
        earnings_quality_score = cls._calculate_earnings_quality_score(ratios, forensic)
        financial_strength_score = cls._calculate_financial_strength_score(ratios, forensic)
        valuation_score = cls._calculate_valuation_score(valuation)
        risk_score = cls._calculate_risk_score(red_flags, forensic)

        # Overall weighted score
        overall_score = (
            quality_score * 0.30 +
            growth_score * 0.20 +
            earnings_quality_score * 0.15 +
            financial_strength_score * 0.15 +
            valuation_score * 0.15 +
            risk_score * 0.05
        )

        # Determine verdict
        verdict, confidence = cls._determine_verdict(overall_score, red_flags, forensic)

        # Generate texts
        summary = cls._generate_summary_text(company, ratios, red_flags, valuation, growth, forensic)
        bull_case = cls._generate_bull_case(company, ratios, growth, valuation, forensic)
        bear_case = cls._generate_bear_case(company, red_flags, ratios, forensic)
        time_horizon = cls._suggest_time_horizon(quality_score, growth_score, risk_score, forensic)
        key_risks = cls._extract_key_risks(red_flags, ratios)

        # Expected return
        expected_return = None
        if valuation and valuation.get("intrinsic_value") and company.get("current_price"):
            iv = valuation["intrinsic_value"]
            cp = company["current_price"]
            if iv > 0 and cp > 0:
                expected_return = round(((iv / cp) ** (1 / 5) - 1) * 100, 1)

        return {
            "verdict": verdict,
            "confidence": confidence,
            "overall_score": round(overall_score, 1),
            "scores": {
                "quality": round(quality_score, 1),
                "growth": round(growth_score, 1),
                "valuation": round(valuation_score, 1),
                "risk": round(risk_score, 1),
                # Extra (returned under same key for backward compat)
                "earnings_quality": round(earnings_quality_score, 1),
                "financial_strength": round(financial_strength_score, 1),
            },
            "summary": summary,
            "bull_case": bull_case,
            "bear_case": bear_case,
            "time_horizon": time_horizon,
            "key_risks": key_risks,
            "expected_return": expected_return,
        }

    @classmethod
    def generate_strengths_weaknesses(
        cls,
        company: Dict,
        ratios: List[Dict],
        red_flags: List[Dict],
        shareholdings: List[Dict],
    ) -> Dict[str, List[str]]:
        """Identify key strengths and weaknesses."""
        strengths = []
        weaknesses = []

        if not ratios:
            return {"strengths": strengths, "weaknesses": weaknesses}

        latest = ratios[-1] if ratios else {}

        # Profitability
        roe = latest.get("roe", 0)
        if roe and roe > 20:
            strengths.append(f"Excellent ROE of {roe:.1f}% indicates efficient capital utilization")
        elif roe and roe > 15:
            strengths.append(f"Good ROE of {roe:.1f}% shows healthy profitability")
        elif roe and roe < 10:
            weaknesses.append(f"Low ROE of {roe:.1f}% suggests poor capital efficiency")

        roce = latest.get("roce", 0)
        if roce and roce > 20:
            strengths.append(f"High ROCE of {roce:.1f}% demonstrates strong business economics")

        # Margins
        net_margin = latest.get("net_margin", 0)
        if net_margin and net_margin > 15:
            strengths.append(f"Strong net profit margin of {net_margin:.1f}%")
        elif net_margin and net_margin < 5:
            weaknesses.append(f"Thin profit margin of {net_margin:.1f}% leaves little room for error")

        # Leverage
        de_ratio = latest.get("debt_to_equity", 0)
        if de_ratio is not None:
            if de_ratio < 0.3:
                strengths.append("Conservative capital structure with minimal debt")
            elif de_ratio > 1.5:
                weaknesses.append(f"High debt-to-equity of {de_ratio:.2f} increases financial risk")

        interest_coverage = latest.get("interest_coverage", 0)
        if interest_coverage and interest_coverage > 5:
            strengths.append(f"Strong interest coverage of {interest_coverage:.1f}x")
        elif interest_coverage and interest_coverage < 2:
            weaknesses.append(f"Weak interest coverage of {interest_coverage:.1f}x")

        # Liquidity
        current_ratio = latest.get("current_ratio", 0)
        if current_ratio and current_ratio > 2:
            strengths.append("Healthy liquidity position")
        elif current_ratio and current_ratio < 1:
            weaknesses.append("Potential liquidity concerns with current ratio below 1")

        # Growth
        revenue_growth = latest.get("revenue_growth", 0)
        if revenue_growth and revenue_growth > 15:
            strengths.append(f"Strong revenue growth of {revenue_growth:.1f}% YoY")
        elif revenue_growth and revenue_growth < 0:
            weaknesses.append(f"Revenue decline of {abs(revenue_growth):.1f}% is concerning")

        profit_growth = latest.get("profit_growth", 0)
        if profit_growth and profit_growth > 20:
            strengths.append(f"Excellent profit growth of {profit_growth:.1f}% YoY")
        elif profit_growth and profit_growth < -10:
            weaknesses.append(f"Significant profit decline of {abs(profit_growth):.1f}%")

        # Shareholding — FIX: check both key names
        if shareholdings:
            latest_sh = shareholdings[-1]
            promoter = latest_sh.get("promoter_holding") or latest_sh.get("promoters") or 0
            pledged = latest_sh.get("promoter_pledged") or latest_sh.get("pledged") or 0

            if promoter > 60:
                strengths.append(f"High promoter holding of {promoter:.1f}% shows skin in the game")
            elif promoter > 0 and promoter < 30:
                weaknesses.append(f"Low promoter holding of {promoter:.1f}% may indicate lack of commitment")

            if pledged and promoter and promoter > 0:
                pledge_ratio = (pledged / promoter) * 100
                if pledge_ratio > 20:
                    weaknesses.append(f"Significant promoter pledge of {pledge_ratio:.1f}%")

        # Critical red flags
        critical_flags = [f for f in red_flags if f.get("severity") == "CRITICAL"]
        if critical_flags:
            for flag in critical_flags:
                weaknesses.append(f"CRITICAL: {flag.get('title', 'Critical issue detected')}")

        return {"strengths": strengths, "weaknesses": weaknesses}

    # ═══════════════════════════════════════════════════════════════
    # SCORING FUNCTIONS — Level 2
    # ═══════════════════════════════════════════════════════════════

    @classmethod
    def _calculate_quality_score(cls, ratios: List[Dict], benchmark: Dict = None) -> float:
        """Business Quality Score (0-100). ROE, ROCE, margins, consistency."""
        if not ratios:
            return 50

        latest = ratios[-1]
        score = 50  # Base

        roe = latest.get("roe", 0) or 0
        roce = latest.get("roce", 0) or 0
        net_margin = latest.get("net_margin", 0) or 0
        interest_coverage = latest.get("interest_coverage", 0)

        # Sector-adjusted ROE scoring
        if benchmark and benchmark.get("roe"):
            roe_ratio = roe / benchmark["roe"]
            if roe_ratio > 1.5:
                score += 20
            elif roe_ratio > 1.0:
                score += 15
            elif roe_ratio > 0.7:
                score += 5
            elif roe_ratio < 0.5:
                score -= 10
        else:
            if roe > 25: score += 20
            elif roe > 15: score += 15
            elif roe > 10: score += 10
            elif roe < 5: score -= 10

        # Net margin
        if benchmark and benchmark.get("net_margin"):
            nm_ratio = net_margin / benchmark["net_margin"] if benchmark["net_margin"] else 1
            if nm_ratio > 1.5: score += 15
            elif nm_ratio > 1.0: score += 10
            elif nm_ratio > 0.7: score += 5
            elif nm_ratio < 0.5: score -= 10
        else:
            if net_margin > 20: score += 15
            elif net_margin > 10: score += 10
            elif net_margin > 5: score += 5
            elif net_margin < 0: score -= 15

        # Interest coverage
        if interest_coverage:
            if interest_coverage > 5: score += 15
            elif interest_coverage > 3: score += 10
            elif interest_coverage < 1.5: score -= 15

        return min(max(score, 0), 100)

    @classmethod
    def _calculate_growth_score(cls, growth: Dict, benchmark: Dict = None) -> float:
        """Growth Sustainability Score (0-100). Revenue/Profit CAGR."""
        if not growth:
            return 50

        score = 50
        revenue_cagr = growth.get("revenue_cagr_5y", 0) or 0
        profit_cagr = growth.get("profit_cagr_5y", 0) or 0
        eps_cagr = growth.get("eps_cagr_5y", 0) or 0

        # Revenue CAGR
        if benchmark and benchmark.get("revenue_growth_5y"):
            rg_ratio = revenue_cagr / benchmark["revenue_growth_5y"] if benchmark["revenue_growth_5y"] else 1
            if rg_ratio > 1.5: score += 20
            elif rg_ratio > 1.0: score += 15
            elif rg_ratio > 0.7: score += 5
            elif rg_ratio < 0: score -= 20
        else:
            if revenue_cagr > 20: score += 20
            elif revenue_cagr > 15: score += 15
            elif revenue_cagr > 10: score += 10
            elif revenue_cagr < 0: score -= 20

        # Profit CAGR
        if profit_cagr > 25: score += 20
        elif profit_cagr > 15: score += 15
        elif profit_cagr > 10: score += 10
        elif profit_cagr < 0: score -= 20

        # EPS CAGR
        if eps_cagr > 20: score += 10
        elif eps_cagr < 0: score -= 10

        return min(max(score, 0), 100)

    @classmethod
    def _calculate_earnings_quality_score(cls, ratios: List[Dict], forensic: Dict = None) -> float:
        """Earnings Quality Score (0-100). Accrual, OCF/NP, consistency."""
        if forensic and forensic.get("earnings_quality") is not None:
            return min(max(forensic["earnings_quality"], 0), 100)

        # Fallback if no forensic data
        return 50

    @classmethod
    def _calculate_financial_strength_score(cls, ratios: List[Dict], forensic: Dict = None) -> float:
        """Financial Strength Score (0-100). Piotroski, leverage, liquidity."""
        score = 50

        # Piotroski F-Score contribution (huge weight)
        if forensic and forensic.get("piotroski_score") is not None:
            f_score = forensic["piotroski_score"]
            # Map 0-9 to score contribution
            piotroski_contribution = (f_score / 9) * 40  # 0-40 points from Piotroski
            score = 30 + piotroski_contribution  # Base 30 + up to 40 = 30-70

        # Altman Z-Score contribution
        if forensic:
            zone = forensic.get("altman_zone", "")
            if zone == "Safe":
                score += 20
            elif zone == "Grey":
                score += 10
            elif zone == "Distress":
                score -= 20

        # Leverage from ratios
        if ratios:
            latest = ratios[-1]
            de = latest.get("debt_to_equity", 0)
            if de is not None:
                if de < 0.3: score += 10
                elif de > 2.0: score -= 15

        return min(max(score, 0), 100)

    @classmethod
    def _calculate_valuation_score(cls, valuation: Dict) -> float:
        """Valuation attractiveness Score (0-100). DCF margin of safety."""
        if not valuation:
            return 50

        mos = valuation.get("margin_of_safety", 0) or 0

        if mos > 30: return 90
        elif mos > 20: return 80
        elif mos > 10: return 70
        elif mos > 0: return 60
        elif mos > -10: return 50
        elif mos > -20: return 40
        elif mos > -30: return 30
        else: return 20

    @classmethod
    def _calculate_risk_score(cls, red_flags: List[Dict], forensic: Dict = None) -> float:
        """Risk & Governance Score (0-100). Higher = less risk."""
        score = 100

        for flag in red_flags:
            severity = flag.get("severity", "LOW")
            if severity == "CRITICAL": score -= 25
            elif severity == "HIGH": score -= 15
            elif severity == "MEDIUM": score -= 8
            else: score -= 3

        # Forensic bonus/penalty
        if forensic:
            if forensic.get("altman_zone") == "Distress":
                score -= 20
            elif forensic.get("altman_zone") == "Safe":
                score += 5
            
            accrual_flag = forensic.get("accrual_flag", "")
            if accrual_flag == "Warning":
                score -= 10
            elif accrual_flag == "Watch":
                score -= 5

        return max(score, 0)

    # ═══════════════════════════════════════════════════════════════
    # VERDICT & TEXT GENERATION
    # ═══════════════════════════════════════════════════════════════

    @classmethod
    def _determine_verdict(cls, overall_score: float, red_flags: List[Dict], forensic: Dict = None) -> tuple:
        """Determine investment verdict and confidence."""
        critical_flags = [f for f in red_flags if f.get("severity") == "CRITICAL"]
        high_flags = [f for f in red_flags if f.get("severity") == "HIGH"]

        # Override for critical issues
        if len(critical_flags) >= 2:
            return "AVOID", "HIGH"

        # Override for distress
        if forensic and forensic.get("altman_zone") == "Distress":
            return "AVOID", "MEDIUM"

        if overall_score >= 75:
            verdict = "INVEST"
            confidence = "HIGH" if len(high_flags) == 0 else "MEDIUM"
        elif overall_score >= 55:
            verdict = "WATCH"
            confidence = "MEDIUM"
        else:
            verdict = "AVOID"
            confidence = "MEDIUM" if overall_score >= 40 else "HIGH"

        if len(red_flags) > 3 and confidence == "HIGH":
            confidence = "MEDIUM"

        return verdict, confidence

    @classmethod
    def _generate_summary_text(cls, company, ratios, red_flags, valuation, growth, forensic=None):
        """Generate narrative summary."""
        name = company.get("name", "The company")
        sector = company.get("sector", "")
        parts = [f"{name}"]

        if sector:
            parts.append(f"operates in the {sector} sector.")

        if ratios:
            latest = ratios[-1]
            roe = latest.get("roe", 0)
            if roe:
                if roe > 20:
                    parts.append(f"The company demonstrates excellent capital efficiency with ROE of {roe:.1f}%.")
                elif roe > 15:
                    parts.append(f"Profitability is healthy with ROE at {roe:.1f}%.")

        if growth:
            profit_cagr = growth.get("profit_cagr_5y", 0)
            rev_cagr = growth.get("revenue_cagr_5y", 0)
            if profit_cagr:
                if profit_cagr > 15:
                    parts.append(f"Historical profit growth has been strong at {profit_cagr:.0f}% CAGR over 5 years.")
                elif profit_cagr < 0:
                    parts.append(f"Profitability has declined at {profit_cagr:.0f}% CAGR, which needs attention.")
            if rev_cagr and rev_cagr > 0:
                parts.append(f"Revenue CAGR stands at {rev_cagr:.0f}% over 5 years.")

        if forensic:
            f_score = forensic.get("piotroski_score")
            z_zone = forensic.get("altman_zone")
            if f_score is not None:
                if f_score >= 7:
                    parts.append(f"Piotroski F-Score of {f_score}/9 signals strong fundamentals.")
                elif f_score <= 3:
                    parts.append(f"Piotroski F-Score of {f_score}/9 signals fundamental weakness.")
            if z_zone == "Distress":
                parts.append("Altman Z-Score indicates financial distress risk.")

        if valuation:
            status = valuation.get("valuation_status", "")
            if status:
                parts.append(f"Current valuation appears {status.lower()}.")

        if red_flags:
            critical = len([f for f in red_flags if f.get("severity") == "CRITICAL"])
            high = len([f for f in red_flags if f.get("severity") == "HIGH"])
            if critical > 0:
                parts.append(f"There are {critical} critical red flags requiring immediate attention.")
            elif high > 0:
                parts.append(f"Note: {high} high-priority concerns have been identified.")

        return " ".join(parts)

    @classmethod
    def _generate_bull_case(cls, company, ratios, growth, valuation, forensic=None):
        """Generate bullish thesis."""
        points = []

        if ratios:
            latest = ratios[-1]
            roe = latest.get("roe", 0)
            if roe and roe > 15:
                points.append(f"strong profitability (ROE: {roe:.1f}%)")
            de = latest.get("debt_to_equity", 0)
            if de is not None and de < 0.5:
                points.append("conservative leverage")

        if growth:
            profit_cagr = growth.get("profit_cagr_5y", 0)
            if profit_cagr and profit_cagr > 10:
                points.append(f"consistent profit growth ({profit_cagr:.0f}% CAGR)")

        if forensic:
            f_score = forensic.get("piotroski_score")
            if f_score and f_score >= 7:
                points.append(f"strong fundamentals (Piotroski: {f_score}/9)")

        if valuation:
            mos = valuation.get("margin_of_safety", 0)
            if mos and mos > 15:
                points.append(f"attractive valuation (MOS: {mos:.1f}%)")

        sector = company.get("sector", "")
        if sector:
            points.append(f"exposure to {sector} sector tailwinds")

        if not points:
            return "The company has potential for value creation with improving fundamentals."

        return f"Bullish thesis rests on {', '.join(points[:-1])}{' and ' + points[-1] if len(points) > 1 else points[0] if points else ''}."

    @classmethod
    def _generate_bear_case(cls, company, red_flags, ratios, forensic=None):
        """Generate bearish thesis."""
        points = []

        for flag in red_flags[:3]:
            points.append(flag.get("title", "").lower())

        if forensic:
            if forensic.get("altman_zone") == "Distress":
                points.append("bankruptcy risk (Altman Z-Score in distress zone)")
            if forensic.get("accrual_flag") == "Warning":
                points.append("potential earnings manipulation (high accrual ratio)")

        if ratios:
            latest = ratios[-1]
            profit_growth = latest.get("profit_growth", 0)
            if profit_growth and profit_growth < -10:
                points.append("declining profitability")

        if not points:
            return "Key risks include competitive pressure and market volatility."

        return f"Key concerns include {', '.join(points)}."

    @classmethod
    def _suggest_time_horizon(cls, quality, growth, risk, forensic=None):
        """Suggest investment time horizon."""
        f_score = forensic.get("piotroski_score", 5) if forensic else 5

        if quality > 70 and growth > 60 and risk > 70 and f_score >= 6:
            return "LONG-TERM (5+ years) - Quality business suitable for long-term compounding"
        elif quality > 50 and growth > 50 and f_score >= 4:
            return "MEDIUM-TERM (2-5 years) - Monitor for continued improvement"
        else:
            return "SHORT-TERM (< 2 years) or AVOID - Higher risk profile requires careful monitoring"

    @classmethod
    def _extract_key_risks(cls, red_flags, ratios) -> List[str]:
        """Extract top key risks."""
        risks = []

        severity_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
        for flag in sorted(red_flags, key=lambda x: severity_order.get(x.get("severity", "LOW"), 4))[:3]:
            risks.append(flag.get("title", "Unknown risk"))

        if len(risks) < 3:
            risks.append("Market volatility and economic cycles")
        if len(risks) < 3:
            risks.append("Competitive pressure in the industry")

        return risks[:5]

    @classmethod
    def generate_comparison_summary(cls, comparison_data: Dict) -> str:
        """Generate summary for multi-company comparison."""
        companies = comparison_data.get("companies", [])
        ranking = comparison_data.get("ranking", {})

        if not companies or not ranking:
            return "Unable to generate comparison summary."

        best_symbol = min(ranking.items(), key=lambda x: x[1])[0]
        worst_symbol = max(ranking.items(), key=lambda x: x[1])[0]

        best_company = next((c for c in companies if c.get("symbol") == best_symbol), None)
        worst_company = next((c for c in companies if c.get("symbol") == worst_symbol), None)

        summary = f"Based on comparative analysis of {len(companies)} companies, "
        if best_company:
            summary += f"{best_company.get('name', best_symbol)} ranks highest overall due to superior fundamentals. "
        if worst_company and worst_symbol != best_symbol:
            summary += f"{worst_company.get('name', worst_symbol)} shows the weakest metrics in this comparison."

        return summary


# Singleton instance
report_generator = ReportGenerator()
