"""
AGENT 4 · REPORT AGENT
Synthesizes outputs from all prior agents into a final investment
report with executive summary, thesis, and BUY/HOLD/SELL recommendation.
"""

import os
import json
from dotenv import load_dotenv

load_dotenv()


def _generate_text(prompt: str) -> str:
    from google import genai as google_genai
    api_key = os.environ.get("GEMINI_API_KEY", "")
    try:
        import streamlit as st
        api_key = api_key or st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        pass
    client = google_genai.Client(api_key=api_key)
    response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
    return response.text.strip()


def generate_report(company_data: dict, analysis: dict, risk_data: dict) -> dict:
    name     = company_data.get("company_name", company_data.get("ticker", ""))
    ticker   = company_data.get("ticker", "")
    ratios   = analysis.get("ratios", {})
    flags    = risk_data.get("flags", [])
    risk_lvl = risk_data.get("overall_risk", "MEDIUM")

    score = _compute_score(analysis, risk_data)
    return _synthesize_report(name, ticker, analysis, risk_data, score)


def _compute_score(analysis: dict, risk_data: dict) -> int:
    score  = 50
    ratios = analysis.get("ratios", {})

    nm = ratios.get("net_margin", 0)
    if nm > 20:   score += 15
    elif nm > 10: score += 8
    elif nm < 0:  score -= 20
    elif nm < 5:  score -= 8

    rg = analysis.get("revenue_growth", 0)
    if rg > 20:    score += 15
    elif rg > 10:  score += 8
    elif rg < -10: score -= 15
    elif rg < 0:   score -= 5

    cr = ratios.get("current_ratio", 1)
    if cr > 2:   score += 8
    elif cr < 1: score -= 15

    de = ratios.get("debt_to_equity", 1)
    if de < 0.5: score += 8
    elif de > 3: score -= 12

    high_flags = sum(1 for f in risk_data.get("flags", []) if f["severity"] == "high")
    score -= high_flags * 8

    return max(0, min(100, score))


def _synthesize_report(name, ticker, analysis, risk_data, score) -> dict:
    ratios   = analysis.get("ratios", {})
    flags    = risk_data.get("flags", [])
    risk_lvl = risk_data.get("overall_risk", "MEDIUM")

    flags_text = "\n".join(
        f"- [{f['severity'].upper()}] {f['category']}: {f['description']}"
        for f in flags
    ) or "No significant flags identified."

    hint = "BUY" if score >= 65 else ("SELL" if score <= 35 else "HOLD")

    prompt = f"""You are a Managing Director at a top-tier investment bank writing a final due diligence report.

COMPANY: {name} ({ticker})
INTERNAL SCORE: {score}/100 (suggested recommendation: {hint})

FINANCIAL SNAPSHOT:
- Revenue Growth (YoY): {analysis.get('revenue_growth', 0):.1f}%
- Net Margin: {ratios.get('net_margin', 0):.1f}%
- Gross Margin: {ratios.get('gross_margin', 0):.1f}%
- Current Ratio: {ratios.get('current_ratio', 0):.2f}x
- Debt/Equity: {ratios.get('debt_to_equity', 0):.2f}x
- ROE: {ratios.get('roe', 0):.1f}%
- Overall Risk Level: {risk_lvl}

RISK FLAGS:
{flags_text}

ANALYST NARRATIVE:
{analysis.get('narrative', '')}

Generate a final investment report as a JSON object with EXACTLY these keys:
{{
  "recommendation": "BUY" or "HOLD" or "SELL",
  "executive_summary": "3-4 sentence high-level summary of the company's financial position.",
  "investment_thesis": "2-3 sentences explaining WHY the recommendation was made, citing specific metrics.",
  "strengths": ["strength 1", "strength 2", "strength 3"],
  "concerns": ["concern 1", "concern 2", "concern 3"],
  "analyst_note": "One sentence of final context or caveat."
}}

Rules:
- recommendation MUST be exactly "BUY", "HOLD", or "SELL"
- strengths and concerns must each have exactly 3 items
- No markdown formatting inside string values
- Return ONLY valid JSON, no markdown fences, no explanation
"""

    try:
        text = _generate_text(prompt)

        if "```" in text:
            parts = text.split("```")
            for part in parts:
                part = part.strip()
                if part.startswith("json"):
                    part = part[4:].strip()
                if part.startswith("{"):
                    text = part
                    break

        result = json.loads(text)
        if result.get("recommendation") not in ("BUY", "HOLD", "SELL"):
            result["recommendation"] = hint
        return result

    except Exception:
        return {
            "recommendation":    hint,
            "executive_summary": f"{name} shows a financial profile that warrants a {hint} recommendation based on quantitative analysis of its SEC filing.",
            "investment_thesis": f"With a composite score of {score}/100, the company's metrics suggest a {hint} posture.",
            "strengths": [
                f"Gross margin of {ratios.get('gross_margin',0):.1f}%",
                f"Current ratio of {ratios.get('current_ratio',0):.2f}x",
                "Established revenue base from public filings"
            ],
            "concerns": [
                f"Debt/equity at {ratios.get('debt_to_equity',0):.2f}x",
                f"Net margin at {ratios.get('net_margin',0):.1f}%",
                f"Risk level assessed as {risk_lvl}"
            ],
            "analyst_note": "This report is generated from public SEC data and should be supplemented with qualitative research."
        }
