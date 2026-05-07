"""
AGENT 2 · ANALYST AGENT
Computes financial ratios from XBRL facts and uses Gemini to generate
a qualitative narrative analysis of the company's financial health.
"""

import os
from dotenv import load_dotenv

load_dotenv()


def _generate_text(prompt: str) -> str:
    """Generate text using Gemini (new google-genai SDK)."""
    from google import genai as google_genai
    api_key = os.environ.get("GEMINI_API_KEY", "")
    try:
        import streamlit as st
        api_key = api_key or st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        pass
    client = google_genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return response.text.strip()


def run_financial_analysis(company_data: dict) -> dict:
    facts  = company_data.get("facts", {})
    ticker = company_data.get("ticker", "")
    name   = company_data.get("company_name", ticker)

    ratios = _compute_ratios(facts)

    rev      = facts.get("revenue") or 0
    rev_prev = facts.get("revenue_prev") or 0
    ni       = facts.get("net_income") or 0
    ni_prev  = facts.get("net_income_prev") or 0
    gp       = facts.get("gross_profit") or 0
    gp_prev  = facts.get("gross_profit_prev") or 0

    revenue_growth     = _pct_change(rev, rev_prev)
    net_income_growth  = _pct_change(ni, ni_prev)
    gross_margin_delta = _pct_change(gp, gp_prev)

    narrative = _generate_narrative(name, ticker, facts, ratios, revenue_growth, company_data.get("filing_text", ""))

    return {
        "revenue":            rev,
        "revenue_prev":       rev_prev,
        "revenue_growth":     revenue_growth,
        "net_income":         ni,
        "net_income_prev":    ni_prev,
        "net_income_growth":  net_income_growth,
        "gross_margin_delta": gross_margin_delta,
        "ratios":             ratios,
        "narrative":          narrative,
    }


def _compute_ratios(facts: dict) -> dict:
    def safe_div(a, b):
        try:
            if b and b != 0:
                return round(a / b, 4)
        except Exception:
            pass
        return 0

    rev    = facts.get("revenue") or 0
    ni     = facts.get("net_income") or 0
    gp     = facts.get("gross_profit") or 0
    assets = facts.get("total_assets") or 1
    eq     = facts.get("stockholders_equity") or 1
    ca     = facts.get("current_assets") or 0
    cl     = facts.get("current_liabilities") or 1
    ltd    = facts.get("long_term_debt") or 0
    liab   = facts.get("total_liabilities") or 0

    gross_margin  = safe_div(gp, rev)    * 100 if rev else 0
    net_margin    = safe_div(ni, rev)    * 100 if rev else 0
    current_ratio = safe_div(ca, cl)
    debt_to_eq    = safe_div(ltd, eq)    if eq > 0 else 0
    roe           = safe_div(ni, eq)     * 100 if eq > 0 else 0
    roa           = safe_div(ni, assets) * 100

    return {
        "gross_margin":      round(gross_margin, 2),
        "net_margin":        round(net_margin, 2),
        "current_ratio":     round(current_ratio, 3),
        "debt_to_equity":    round(abs(debt_to_eq), 3),
        "roe":               round(roe, 2),
        "roa":               round(roa, 2),
        "total_assets":      assets,
        "total_liabilities": liab,
    }


def _pct_change(current, previous) -> float:
    try:
        if previous and previous != 0 and current is not None:
            return round((current - previous) / abs(previous) * 100, 2)
    except Exception:
        pass
    return 0.0


def _generate_narrative(name, ticker, facts, ratios, rev_growth, filing_text) -> str:
    financials_summary = f"""
Company: {name} ({ticker})
Revenue Growth (YoY): {rev_growth:.1f}%
Gross Margin: {ratios['gross_margin']:.1f}%
Net Margin: {ratios['net_margin']:.1f}%
Current Ratio: {ratios['current_ratio']:.2f}x
Debt/Equity: {ratios['debt_to_equity']:.2f}x
ROE: {ratios['roe']:.1f}%
ROA: {ratios['roa']:.1f}%
Total Assets: ${facts.get('total_assets', 0):,.0f}
Long-term Debt: ${facts.get('long_term_debt', 0):,.0f}
Cash: ${facts.get('cash', 0):,.0f}
"""
    filing_excerpt = filing_text[:8000] if filing_text else "No filing text available."

    prompt = f"""You are a senior financial analyst writing a due diligence report.

FINANCIAL METRICS:
{financials_summary}

FILING EXCERPT:
{filing_excerpt}

Write a concise but insightful 3-4 paragraph financial analysis covering:
1. Revenue and profitability trends
2. Balance sheet strength (liquidity and leverage)
3. Return metrics and capital efficiency
4. Overall financial health assessment

Be specific, cite the numbers, and write like a professional analyst.
Do NOT use markdown formatting. Just plain paragraphs.
"""
    return _generate_text(prompt)
