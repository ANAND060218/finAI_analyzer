"""
Sector Benchmark Data
Median financial ratios for Indian stock sectors, used for sector-normalized scoring.
Sources: Industry medians from screener.in/BSE sector data (approximated).
"""
from typing import Dict, Optional


# Sector median benchmarks
# Format: {sector_key: {metric: median_value}}
SECTOR_BENCHMARKS = {
    "Information Technology": {
        "roe": 22, "roce": 28, "opm": 24, "net_margin": 16,
        "debt_to_equity": 0.1, "revenue_growth_5y": 12,
        "pe_median": 25, "current_ratio": 2.5,
    },
    "IT - Software": {
        "roe": 22, "roce": 28, "opm": 24, "net_margin": 16,
        "debt_to_equity": 0.1, "revenue_growth_5y": 12,
        "pe_median": 25, "current_ratio": 2.5,
    },
    "Banks": {
        "roe": 14, "roce": None, "opm": None, "net_margin": 18,
        "debt_to_equity": None, "revenue_growth_5y": 15,
        "pe_median": 15, "current_ratio": None,
    },
    "Financial Services": {
        "roe": 15, "roce": 12, "opm": 30, "net_margin": 20,
        "debt_to_equity": 2.0, "revenue_growth_5y": 18,
        "pe_median": 20, "current_ratio": 1.2,
    },
    "Pharmaceuticals": {
        "roe": 14, "roce": 16, "opm": 18, "net_margin": 12,
        "debt_to_equity": 0.3, "revenue_growth_5y": 10,
        "pe_median": 30, "current_ratio": 1.8,
    },
    "FMCG": {
        "roe": 25, "roce": 30, "opm": 20, "net_margin": 14,
        "debt_to_equity": 0.2, "revenue_growth_5y": 10,
        "pe_median": 45, "current_ratio": 1.5,
    },
    "Consumer Goods": {
        "roe": 25, "roce": 30, "opm": 20, "net_margin": 14,
        "debt_to_equity": 0.2, "revenue_growth_5y": 10,
        "pe_median": 45, "current_ratio": 1.5,
    },
    "Automobile": {
        "roe": 14, "roce": 16, "opm": 12, "net_margin": 7,
        "debt_to_equity": 0.5, "revenue_growth_5y": 12,
        "pe_median": 25, "current_ratio": 1.2,
    },
    "Chemicals": {
        "roe": 15, "roce": 18, "opm": 16, "net_margin": 10,
        "debt_to_equity": 0.4, "revenue_growth_5y": 12,
        "pe_median": 30, "current_ratio": 1.5,
    },
    "Metals & Mining": {
        "roe": 12, "roce": 14, "opm": 18, "net_margin": 8,
        "debt_to_equity": 0.8, "revenue_growth_5y": 8,
        "pe_median": 10, "current_ratio": 1.3,
    },
    "Steel": {
        "roe": 10, "roce": 12, "opm": 14, "net_margin": 6,
        "debt_to_equity": 1.0, "revenue_growth_5y": 8,
        "pe_median": 8, "current_ratio": 1.0,
    },
    "Oil & Gas": {
        "roe": 12, "roce": 14, "opm": 12, "net_margin": 6,
        "debt_to_equity": 0.6, "revenue_growth_5y": 10,
        "pe_median": 12, "current_ratio": 1.2,
    },
    "Power": {
        "roe": 10, "roce": 10, "opm": 25, "net_margin": 10,
        "debt_to_equity": 1.5, "revenue_growth_5y": 8,
        "pe_median": 15, "current_ratio": 0.8,
    },
    "Cement": {
        "roe": 10, "roce": 12, "opm": 18, "net_margin": 8,
        "debt_to_equity": 0.5, "revenue_growth_5y": 8,
        "pe_median": 30, "current_ratio": 1.0,
    },
    "Real Estate": {
        "roe": 8, "roce": 8, "opm": 25, "net_margin": 12,
        "debt_to_equity": 1.0, "revenue_growth_5y": 10,
        "pe_median": 20, "current_ratio": 1.5,
    },
    "Telecom": {
        "roe": 5, "roce": 8, "opm": 30, "net_margin": 5,
        "debt_to_equity": 2.0, "revenue_growth_5y": 10,
        "pe_median": 40, "current_ratio": 0.5,
    },
    "Healthcare": {
        "roe": 12, "roce": 14, "opm": 15, "net_margin": 10,
        "debt_to_equity": 0.3, "revenue_growth_5y": 12,
        "pe_median": 30, "current_ratio": 1.8,
    },
    "Infrastructure": {
        "roe": 10, "roce": 12, "opm": 12, "net_margin": 5,
        "debt_to_equity": 1.0, "revenue_growth_5y": 12,
        "pe_median": 20, "current_ratio": 1.0,
    },
    "Textiles": {
        "roe": 8, "roce": 10, "opm": 10, "net_margin": 4,
        "debt_to_equity": 0.8, "revenue_growth_5y": 6,
        "pe_median": 15, "current_ratio": 1.2,
    },
}

# Default benchmark for unmatched sectors
DEFAULT_BENCHMARK = {
    "roe": 15, "roce": 15, "opm": 15, "net_margin": 10,
    "debt_to_equity": 0.5, "revenue_growth_5y": 10,
    "pe_median": 20, "current_ratio": 1.5,
}


def get_sector_benchmark(sector: Optional[str], industry: Optional[str] = None) -> Dict:
    """
    Get sector benchmark data. Tries exact match on sector name,
    then industry name, then falls back to default.
    """
    if not sector and not industry:
        return DEFAULT_BENCHMARK

    # Try exact match
    for key, bench in SECTOR_BENCHMARKS.items():
        if sector and key.lower() in sector.lower():
            return bench
        if industry and key.lower() in industry.lower():
            return bench

    # Try partial word match
    if sector:
        sector_words = sector.lower().split()
        for key in SECTOR_BENCHMARKS:
            key_words = key.lower().split()
            if any(w in sector_words for w in key_words):
                return SECTOR_BENCHMARKS[key]

    if industry:
        industry_words = industry.lower().split()
        for key in SECTOR_BENCHMARKS:
            key_words = key.lower().split()
            if any(w in industry_words for w in key_words):
                return SECTOR_BENCHMARKS[key]

    return DEFAULT_BENCHMARK


def sector_normalize(value: float, metric: str, sector_benchmark: Dict) -> float:
    """
    Normalize a company metric relative to sector median.
    Returns ratio: > 1.0 means above median, < 1.0 means below.
    
    For debt_to_equity, lower is better so we invert.
    """
    median = sector_benchmark.get(metric)
    if median is None or median == 0:
        return 1.0  # Neutral if no benchmark

    ratio = value / median

    # For debt, lower is better → invert
    if metric in ("debt_to_equity",):
        ratio = median / value if value > 0 else 2.0

    return round(ratio, 2)
