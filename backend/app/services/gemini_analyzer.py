"""
Gemini AI Analyzer
Connects to Google Gemini API for AI-powered investment narrative and news sentiment analysis.
"""
import os
import json
from typing import Dict, Any, Optional, List


class GeminiAnalyzer:
    """
    AI-powered analysis using Google Gemini API.
    Provides structured investment narratives and news sentiment.
    """

    def __init__(self):
        self.api_key = os.environ.get("GEMINI_API_KEY")
        self.model = None
        self._initialized = False

    def _ensure_init(self):
        """Lazy-initialize the Gemini client."""
        if self._initialized:
            return self.model is not None
        self._initialized = True

        if not self.api_key:
            print("[GeminiAnalyzer] No GEMINI_API_KEY set. AI features disabled.")
            return False

        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel("gemini-2.0-flash")
            print("[GeminiAnalyzer] Gemini API initialized successfully.")
            return True
        except ImportError:
            print("[GeminiAnalyzer] google-generativeai not installed. Run: pip install google-generativeai")
            return False
        except Exception as e:
            print(f"[GeminiAnalyzer] Failed to initialize: {e}")
            return False

    def is_available(self) -> bool:
        """Check if Gemini API is available."""
        return self._ensure_init()

    def analyze_company(self, company_data: Dict[str, Any]) -> Optional[str]:
        """
        Generate an AI-powered investment narrative for a company.
        
        Args:
            company_data: Dict with company info, key metrics, scores, strengths, weaknesses
            
        Returns:
            AI-generated investment narrative string, or None if unavailable
        """
        if not self._ensure_init():
            return None

        prompt = f"""You are a professional equity research analyst at a top-tier investment firm in India.

Generate a concise, institutional-quality investment narrative for this company.

RULES:
1. Be objective and conservative.
2. Do NOT give buy/sell advice.
3. Focus on business quality, growth sustainability, risks, and valuation context.
4. Keep it to 4-6 sentences maximum.
5. Use specific numbers from the data provided.
6. Mention sector context where relevant.
7. If data is insufficient, say so.

COMPANY DATA:
Name: {company_data.get('name', 'N/A')}
Sector: {company_data.get('sector', 'N/A')}
Market Cap: {company_data.get('market_cap', 'N/A')} Cr
Current Price: Rs {company_data.get('current_price', 'N/A')}
P/E Ratio: {company_data.get('pe_ratio', 'N/A')}
ROE: {company_data.get('roe', 'N/A')}%
ROCE: {company_data.get('roce', 'N/A')}%
Overall Score: {company_data.get('overall_score', 'N/A')}/100
Verdict: {company_data.get('verdict', 'N/A')}
Piotroski F-Score: {company_data.get('piotroski_score', 'N/A')}/9
Altman Z-Score Zone: {company_data.get('altman_zone', 'N/A')}
Revenue CAGR 5Y: {company_data.get('revenue_cagr_5y', 'N/A')}%
Profit CAGR 5Y: {company_data.get('profit_cagr_5y', 'N/A')}%
Strengths: {json.dumps(company_data.get('strengths', []))}
Weaknesses: {json.dumps(company_data.get('weaknesses', []))}
Red Flags: {json.dumps(company_data.get('red_flag_titles', []))}

Generate the investment narrative now:"""

        try:
            response = self.model.generate_content(
                prompt,
                generation_config={
                    "temperature": 0.3,
                    "max_output_tokens": 500,
                }
            )
            return response.text.strip() if response and response.text else None
        except Exception as e:
            print(f"[GeminiAnalyzer] Error generating narrative: {e}")
            return None

    def analyze_news(self, company_name: str, news_text: str) -> Optional[Dict]:
        """
        Analyze news sentiment for a company.
        
        Returns structured JSON with sentiment score, category, risk level.
        """
        if not self._ensure_init():
            return None

        prompt = f"""You are a professional equity research analyst.

Analyze this company news objectively and conservatively.

RULES:
1. Do NOT speculate or exaggerate.
2. Base analysis only on provided text.
3. Be risk-focused and conservative.
4. Return ONLY valid JSON, no markdown.

OUTPUT FORMAT (strict JSON):
{{
  "summary": "3-4 sentence factual summary",
  "category": "Earnings|Regulation|Debt|Management|Litigation|Macro|Operations|Other",
  "sentiment_score": -2 to +2,
  "sentiment_label": "Very Negative|Negative|Neutral|Positive|Very Positive",
  "risk_level": "Low|Medium|High",
  "time_horizon_impact": "Short-term|Medium-term|Long-term",
  "key_risks_identified": ["list"],
  "key_positive_signals": ["list"],
  "requires_monitoring": true/false
}}

COMPANY: {company_name}
NEWS: {news_text}

Respond with JSON only:"""

        try:
            response = self.model.generate_content(
                prompt,
                generation_config={
                    "temperature": 0.2,
                    "max_output_tokens": 500,
                }
            )
            if response and response.text:
                # Try to parse JSON from response
                text = response.text.strip()
                # Remove markdown code blocks if present
                if text.startswith("```"):
                    text = text.split("\n", 1)[1] if "\n" in text else text[3:]
                if text.endswith("```"):
                    text = text[:-3]
                text = text.strip()
                return json.loads(text)
        except json.JSONDecodeError:
            print("[GeminiAnalyzer] Failed to parse JSON from news analysis response")
        except Exception as e:
            print(f"[GeminiAnalyzer] Error analyzing news: {e}")

        return None

    def generate_comparison_narrative(self, companies_data: List[Dict]) -> Optional[str]:
        """
        Generate AI narrative for multi-company comparison.
        """
        if not self._ensure_init():
            return None

        companies_summary = []
        for c in companies_data[:5]:
            companies_summary.append(
                f"- {c.get('name', 'N/A')} ({c.get('symbol', '')}): "
                f"Score {c.get('overall_score', 'N/A')}/100, "
                f"ROE {c.get('roe', 'N/A')}%, "
                f"Revenue Growth {c.get('revenue_cagr_5y', 'N/A')}%, "
                f"P/E {c.get('pe_ratio', 'N/A')}"
            )

        prompt = f"""You are a professional equity research analyst.

Compare these companies and provide a concise comparative analysis (4-6 sentences).

RULES:
1. Be objective. No buy/sell advice.
2. Highlight key differentiators.
3. Mention which company leads on quality, growth, and value metrics.
4. Note any risk outliers.

COMPANIES:
{chr(10).join(companies_summary)}

Generate the comparison narrative:"""

        try:
            response = self.model.generate_content(
                prompt,
                generation_config={"temperature": 0.3, "max_output_tokens": 400}
            )
            return response.text.strip() if response and response.text else None
        except Exception as e:
            print(f"[GeminiAnalyzer] Error generating comparison narrative: {e}")
            return None


# Singleton
gemini_analyzer = GeminiAnalyzer()
