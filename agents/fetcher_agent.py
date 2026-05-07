"""
AGENT 1 · FETCHER AGENT
Queries the SEC EDGAR full-text search API to retrieve company filings.
No API key required — public government data.
"""

import requests
import re
import json

EDGAR_BASE   = "https://data.sec.gov"
EDGAR_SEARCH = "https://efts.sec.gov/LATEST/search-index"
HEADERS      = {
    "User-Agent": "FinDueAI research@findue.ai",
    "Accept-Encoding": "gzip, deflate",
    "Host": "data.sec.gov",
}

# ── Well-known CIK map (fallback when SEC API is unreachable) ─────────────────
KNOWN_CIKS = {
    "AAPL":  ("0000320193", "Apple Inc."),
    "MSFT":  ("0000789019", "Microsoft Corporation"),
    "GOOGL": ("0001652044", "Alphabet Inc."),
    "GOOG":  ("0001652044", "Alphabet Inc."),
    "AMZN":  ("0001018724", "Amazon.com Inc."),
    "TSLA":  ("0001318605", "Tesla Inc."),
    "NVDA":  ("0001045810", "NVIDIA Corporation"),
    "META":  ("0001326801", "Meta Platforms Inc."),
    "JPM":   ("0000019617", "JPMorgan Chase & Co."),
    "BAC":   ("0000070858", "Bank of America Corporation"),
    "WMT":   ("0000104169", "Walmart Inc."),
    "JNJ":   ("0000200406", "Johnson & Johnson"),
    "V":     ("0001403161", "Visa Inc."),
    "MA":    ("0001141391", "Mastercard Incorporated"),
    "UNH":   ("0000731766", "UnitedHealth Group Incorporated"),
    "HD":    ("0000354950", "The Home Depot Inc."),
    "PG":    ("0000080424", "Procter & Gamble Co."),
    "XOM":   ("0000034088", "Exxon Mobil Corporation"),
    "COST":  ("0000909832", "Costco Wholesale Corporation"),
    "NFLX":  ("0001065280", "Netflix Inc."),
    "AMD":   ("0000002488", "Advanced Micro Devices Inc."),
    "INTC":  ("0000050863", "Intel Corporation"),
    "CRM":   ("0001108524", "Salesforce Inc."),
    "ADBE":  ("0000796343", "Adobe Inc."),
    "GS":    ("0000886982", "Goldman Sachs Group Inc."),
    "MS":    ("0000895421", "Morgan Stanley"),
}


def fetch_company_data(ticker: str, form_type: str = "10-K") -> dict:
    """
    Main entry point for the Fetcher Agent.
    Returns a structured dict with company metadata and filing text.
    """
    ticker = ticker.upper().strip()

    # Step 1: resolve ticker → CIK (try API first, then known map)
    cik, company_name = _resolve_cik(ticker)

    # Step 2: get most recent filing index
    filing_url, filing_date, accession = _get_latest_filing(cik, form_type)

    # Step 3: fetch the actual document text (trimmed for context)
    filing_text = _fetch_filing_text(cik, accession, form_type)

    # Step 4: try to parse key financials from the XBRL facts API
    facts = _fetch_xbrl_facts(cik)

    return {
        "ticker":       ticker,
        "cik":          cik,
        "company_name": company_name,
        "form_type":    form_type,
        "filing_date":  filing_date,
        "filing_url":   filing_url,
        "filing_text":  filing_text,
        "facts":        facts,
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _resolve_cik(ticker: str) -> tuple:
    """Convert ticker symbol to CIK number using known map or EDGAR API."""
    # Try the built-in known CIK map first (fast, no network)
    if ticker in KNOWN_CIKS:
        return KNOWN_CIKS[ticker]

    # Try the SEC EDGAR API
    try:
        tickers_url = "https://www.sec.gov/files/company_tickers.json"
        resp = requests.get(tickers_url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        for entry in data.values():
            if entry.get("ticker", "").upper() == ticker:
                cik = str(entry["cik_str"]).zfill(10)
                name = entry.get("title", ticker)
                return cik, name
    except Exception:
        pass

    raise ValueError(
        f"Ticker '{ticker}' not found. "
        f"Try one of these well-supported tickers: {', '.join(list(KNOWN_CIKS.keys())[:10])}"
    )


def _get_latest_filing(cik: str, form_type: str) -> tuple:
    """Return (filing_index_url, filing_date, accession_number) for the most recent filing."""
    url  = f"{EDGAR_BASE}/submissions/CIK{cik}.json"
    hdrs = {**HEADERS, "Host": "data.sec.gov"}
    resp = requests.get(url, headers=hdrs, timeout=15)
    resp.raise_for_status()
    sub  = resp.json()

    recent = sub.get("filings", {}).get("recent", {})
    forms  = recent.get("form", [])
    dates  = recent.get("filingDate", [])
    accs   = recent.get("accessionNumber", [])

    for i, form in enumerate(forms):
        if form == form_type:
            accession    = accs[i].replace("-", "")
            filing_date  = dates[i]
            acc_formatted = accs[i]
            url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession}/{acc_formatted}-index.htm"
            return url, filing_date, accession

    raise ValueError(f"No {form_type} filing found for CIK {cik}. Try '10-K' or '10-Q'.")


def _fetch_filing_text(cik: str, accession: str, form_type: str) -> str:
    """
    Retrieve the primary document text from the filing.
    Trims to ~30,000 chars to stay within LLM context efficiently.
    """
    # Get the filing index to find the primary document
    idx_url = f"{EDGAR_BASE}/Archives/edgar/data/{int(cik)}/{accession}/{accession}-index.json"
    try:
        resp = requests.get(idx_url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        idx = resp.json()
    except Exception:
        return ""

    # Find the primary HTM/HTML document
    primary_doc = None
    for doc in idx.get("documents", []):
        if doc.get("type") in [form_type, "10-K", "10-Q"]:
            primary_doc = doc.get("name")
            break

    if not primary_doc:
        # fallback: grab first .htm file
        for doc in idx.get("documents", []):
            if doc.get("name", "").endswith((".htm", ".html")):
                primary_doc = doc.get("name")
                break

    if not primary_doc:
        return ""

    doc_url = f"{EDGAR_BASE}/Archives/edgar/data/{int(cik)}/{accession}/{primary_doc}"
    try:
        resp = requests.get(doc_url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        raw = resp.text
    except Exception:
        return ""

    # Strip HTML tags
    clean = re.sub(r"<[^>]+>", " ", raw)
    clean = re.sub(r"\s+", " ", clean).strip()

    # Return first 40,000 chars (enough for LLM analysis)
    return clean[:40000]


def _fetch_xbrl_facts(cik: str) -> dict:
    """
    Pull structured financial facts from the SEC XBRL companyfacts API.
    Returns a dict of key metrics with their most recent values.
    """
    url  = f"{EDGAR_BASE}/api/xbrl/companyfacts/CIK{cik}.json"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return {}

    us_gaap = data.get("facts", {}).get("us-gaap", {})

    def _latest(concept: str):
        """Get the most recent annual value for a concept."""
        entries = us_gaap.get(concept, {}).get("units", {}).get("USD", [])
        annual = [e for e in entries if e.get("form") in ("10-K", "10-Q") and "frame" not in e.get("accn","")]
        if not annual:
            annual = entries
        if not annual:
            return None
        annual.sort(key=lambda x: x.get("end", ""), reverse=True)
        return annual[0].get("val")

    def _latest_pure(concept: str):
        """Get the most recent pure (non-USD) value."""
        entries = us_gaap.get(concept, {}).get("units", {}).get("pure", [])
        if not entries:
            return None
        entries.sort(key=lambda x: x.get("end",""), reverse=True)
        return entries[0].get("val")

    def _prev(concept: str):
        """Get the second most recent annual value."""
        entries = us_gaap.get(concept, {}).get("units", {}).get("USD", [])
        annual = [e for e in entries if e.get("form") in ("10-K","10-Q")]
        if not annual:
            annual = entries
        if len(annual) < 2:
            return None
        annual.sort(key=lambda x: x.get("end",""), reverse=True)
        return annual[1].get("val")

    return {
        "revenue":              _latest("Revenues") or _latest("RevenueFromContractWithCustomerExcludingAssessedTax"),
        "revenue_prev":         _prev("Revenues") or _prev("RevenueFromContractWithCustomerExcludingAssessedTax"),
        "net_income":           _latest("NetIncomeLoss"),
        "net_income_prev":      _prev("NetIncomeLoss"),
        "total_assets":         _latest("Assets"),
        "total_liabilities":    _latest("Liabilities"),
        "current_assets":       _latest("AssetsCurrent"),
        "current_liabilities":  _latest("LiabilitiesCurrent"),
        "stockholders_equity":  _latest("StockholdersEquity"),
        "long_term_debt":       _latest("LongTermDebt"),
        "gross_profit":         _latest("GrossProfit"),
        "gross_profit_prev":    _prev("GrossProfit"),
        "operating_income":     _latest("OperatingIncomeLoss"),
        "cash":                 _latest("CashAndCashEquivalentsAtCarryingValue"),
        "eps":                  _latest_pure("EarningsPerShareBasic"),
    }
