"""Shared helper functions."""


def format_currency(value) -> str:
    """Format a dollar value into a readable string."""
    if value is None or value == 0:
        return "N/A"
    try:
        value = float(value)
        if abs(value) >= 1e12:
            return f"${value/1e12:.2f}T"
        if abs(value) >= 1e9:
            return f"${value/1e9:.2f}B"
        if abs(value) >= 1e6:
            return f"${value/1e6:.2f}M"
        if abs(value) >= 1e3:
            return f"${value/1e3:.1f}K"
        return f"${value:,.0f}"
    except Exception:
        return "N/A"


def get_sector_benchmark(ticker: str) -> dict:
    """
    Return rough sector benchmarks for context.
    In a production app this would query a financial data API.
    """
    # Simplified mapping for demo purposes
    tech    = ["AAPL", "MSFT", "GOOGL", "META", "NVDA", "AMD", "INTC", "ORCL", "CRM", "ADBE"]
    finance = ["JPM", "BAC", "WFC", "GS", "MS", "C", "AXP", "BLK", "SCHW"]
    retail  = ["AMZN", "WMT", "TGT", "COST", "HD", "LOW"]
    health  = ["JNJ", "UNH", "PFE", "ABBV", "MRK", "LLY", "ABT"]
    auto    = ["TSLA", "GM", "F", "TM", "STLA"]

    t = ticker.upper()
    if t in tech:
        return {"sector": "Technology",  "avg_net_margin": 22, "avg_current_ratio": 1.8, "avg_de": 0.8}
    if t in finance:
        return {"sector": "Financials",  "avg_net_margin": 18, "avg_current_ratio": None, "avg_de": 3.5}
    if t in retail:
        return {"sector": "Retail",      "avg_net_margin": 4,  "avg_current_ratio": 1.1, "avg_de": 1.5}
    if t in health:
        return {"sector": "Healthcare",  "avg_net_margin": 15, "avg_current_ratio": 1.6, "avg_de": 0.9}
    if t in auto:
        return {"sector": "Automotive",  "avg_net_margin": 6,  "avg_current_ratio": 1.2, "avg_de": 2.0}
    return {"sector": "General",         "avg_net_margin": 10, "avg_current_ratio": 1.5, "avg_de": 1.0}
