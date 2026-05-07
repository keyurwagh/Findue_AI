"""
AGENT 3 · RISK AGENT
Scans the SEC filing text and financial data for red flags,
using Gemini to identify risks that a human analyst would flag.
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


def run_risk_analysis(company_data: dict, analysis: dict) -> dict:
    filing_text = company_data.get("filing_text", "")
    facts       = company_data.get("facts", {})
    ratios      = analysis.get("ratios", {})
    name        = company_data.get("company_name", company_data.get("ticker", ""))

    quant_flags = _quantitative_flags(ratios, facts, analysis)
    llm_flags   = _llm_risk_scan(name, filing_text, ratios, analysis)
    all_flags   = quant_flags + llm_flags

    high_count   = sum(1 for f in all_flags if f["severity"] == "high")
    medium_count = sum(1 for f in all_flags if f["severity"] == "medium")

    if high_count >= 3:
        overall = "HIGH"
    elif high_count >= 1 or medium_count >= 3:
        overall = "MEDIUM"
    else:
        overall = "LOW"

    return {
        "flags":        all_flags,
        "overall_risk": overall,
        "flag_count":   len(all_flags),
    }


def _quantitative_flags(ratios: dict, facts: dict, analysis: dict) -> list:
    flags = []

    cr  = ratios.get("current_ratio", 999)
    de  = ratios.get("debt_to_equity", 0)
    nm  = ratios.get("net_margin", 100)
    rg  = analysis.get("revenue_growth", 0)

    if cr < 1.0:
        flags.append({
            "category":    "Liquidity Risk",
            "description": f"Current ratio of {cr:.2f}x is below 1.0, indicating potential short-term liquidity stress.",
            "severity":    "high"
        })
    elif cr < 1.5:
        flags.append({
            "category":    "Liquidity Warning",
            "description": f"Current ratio of {cr:.2f}x is below the healthy threshold of 1.5x.",
            "severity":    "medium"
        })

    if de > 3.0:
        flags.append({
            "category":    "High Leverage",
            "description": f"Debt-to-equity ratio of {de:.2f}x is elevated, increasing financial risk in a rising rate environment.",
            "severity":    "high"
        })
    elif de > 1.5:
        flags.append({
            "category":    "Moderate Leverage",
            "description": f"Debt-to-equity of {de:.2f}x warrants monitoring as interest costs could pressure margins.",
            "severity":    "medium"
        })

    if nm < 0:
        flags.append({
            "category":    "Negative Profitability",
            "description": f"Net margin of {nm:.1f}% indicates the company is currently unprofitable.",
            "severity":    "high"
        })
    elif nm < 5:
        flags.append({
            "category":    "Thin Margins",
            "description": f"Net margin of {nm:.1f}% leaves little buffer for operational or economic shocks.",
            "severity":    "medium"
        })

    if rg < -10:
        flags.append({
            "category":    "Revenue Decline",
            "description": f"Revenue declined {abs(rg):.1f}% YoY, a significant negative trend.",
            "severity":    "high"
        })
    elif rg < 0:
        flags.append({
            "category":    "Revenue Contraction",
            "description": f"Revenue contracted {abs(rg):.1f}% YoY, suggesting demand headwinds.",
            "severity":    "medium"
        })

    cash = facts.get("cash", 0) or 0
    ltd  = facts.get("long_term_debt", 0) or 0
    if ltd > 0 and cash > 0 and cash < ltd * 0.1:
        flags.append({
            "category":    "Cash vs Debt Coverage",
            "description": f"Cash position (${cash/1e9:.1f}B) is less than 10% of long-term debt (${ltd/1e9:.1f}B).",
            "severity":    "medium"
        })

    return flags


def _llm_risk_scan(company_name: str, filing_text: str, ratios: dict, analysis: dict) -> list:
    if not filing_text:
        return []

    text_sample = filing_text[5000:20000] if len(filing_text) > 5000 else filing_text

    prompt = f"""You are a senior risk analyst reviewing an SEC filing for {company_name}.

Analyze the following excerpt and identify the TOP 3-5 most significant risk factors.
Focus on: litigation, regulatory issues, going-concern language, customer concentration,
competition threats, macroeconomic exposure, management changes, and unusual disclosures.

FILING EXCERPT:
{text_sample}

Respond ONLY with a valid JSON array. No markdown, no explanation.
Format:
[
  {{
    "category": "Risk Category Name",
    "description": "One or two sentence description of the risk and its potential impact.",
    "severity": "high" or "medium" or "low"
  }}
]

Return 3-5 items.
"""

    try:
        text = _generate_text(prompt)

        if "```" in text:
            parts = text.split("```")
            for part in parts:
                part = part.strip()
                if part.startswith("json"):
                    part = part[4:].strip()
                if part.startswith("["):
                    text = part
                    break

        flags = json.loads(text)
        valid = []
        for f in flags:
            if isinstance(f, dict) and "category" in f and "description" in f:
                f["severity"] = f.get("severity", "medium").lower()
                if f["severity"] not in ("high", "medium", "low"):
                    f["severity"] = "medium"
                valid.append(f)
        return valid

    except Exception:
        return [{
            "category":    "Filing Review",
            "description": "Manual review of risk factors section recommended for qualitative assessment.",
            "severity":    "low"
        }]
