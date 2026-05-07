# FinDue AI — Agentic Financial Due Diligence

> **An AI agent that reads SEC filings and produces analyst-grade due diligence reports in under 60 seconds.**  
> Built with Gemini 2.5 Flash (free tier) + SEC EDGAR public API + Streamlit.

---

## 🎯 Business Problem

Investment analysts, CFOs, and PE associates spend **2–3 days** manually reviewing 10-K filings to conduct due diligence on a company. This process is:
- **Slow** — junior analysts read hundreds of pages manually
- **Expensive** — $80K+/year analyst cost per head  
- **Inconsistent** — different analysts flag different risks

**FinDue AI** compresses this to **~60 seconds** at near-zero cost.

---

## 🤖 The 4-Agent Pipeline

```
User Input (Ticker)
        │
        ▼
┌──────────────────┐
│  FETCHER AGENT   │  → Queries SEC EDGAR API, retrieves 10-K/10-Q filing
│  (No API cost)   │    + structured XBRL financial facts
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  ANALYST AGENT   │  → Computes 8+ financial ratios (liquidity, leverage,
│  (Gemini call 1) │    profitability, efficiency) + writes narrative analysis
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│   RISK AGENT     │  → Rule-based quantitative flags + Gemini scans filing
│  (Gemini call 2) │    text for qualitative risks (litigation, debt covenants...)
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  REPORT AGENT    │  → Synthesizes everything into BUY/HOLD/SELL recommendation
│  (Gemini call 3) │    with executive summary, thesis, strengths & concerns
└────────┬─────────┘
         │
         ▼
  PDF Report + Live Dashboard
```

---

## 🚀 Setup (Local)

### 1. Clone / download this folder

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Get your FREE Gemini API key
1. Go to https://aistudio.google.com/app/apikey
2. Sign in with Google account (no credit card needed)
3. Click "Create API Key"

### 4. Add your key
```bash
cp .env.example .env
# Edit .env and paste your key
```

### 5. Run the app
```bash
streamlit run app.py
```

---

## ☁️ Deploy FREE on Streamlit Cloud (Extra Credit)

1. Push this folder to a **GitHub repo** (can be private)
2. Go to https://share.streamlit.io
3. Connect your GitHub, select the repo, set `app.py` as the main file
4. In **Advanced Settings → Secrets**, paste:
   ```toml
   GEMINI_API_KEY = "your_key_here"
   ```
5. Click Deploy → you get a **live public URL** in ~2 minutes ✅

> Note: For Streamlit Cloud, the app uses `st.secrets` automatically.
> The `agents/` files already handle both `.env` (local) and `st.secrets` (cloud).

---

## 💰 Cost Analysis

| Resource        | Cost         |
|----------------|--------------|
| Gemini 2.5 Flash | **$0** (1,500 req/day free) |
| SEC EDGAR API   | **$0** (public government data) |
| Streamlit Cloud | **$0** (free tier) |
| **Per report**  | **~$0.00** |

Compare to: Junior analyst reviewing a 10-K → **$150–500 in labor cost**.

---

## 📊 ROI Story (For Your Slides)

| Metric | Traditional | FinDue AI |
|--------|------------|-----------|
| Time per report | 2–3 days | ~60 seconds |
| Cost per report | $150–500 | ~$0 |
| Consistency | Variable | Standardized |
| Scale | 1 analyst = 2–3 reports/week | Unlimited |

**Annual savings for a 10-person PE firm:** ~$400K–$1M in analyst hours.

---

## 📁 File Structure

```
findue_agent/
├── app.py                    # Main Streamlit UI
├── requirements.txt
├── .env.example              # Copy to .env and add your key
├── .streamlit/
│   ├── config.toml           # Dark theme config
│   └── secrets.toml          # For Streamlit Cloud deployment
├── agents/
│   ├── fetcher_agent.py      # Agent 1: SEC EDGAR data retrieval
│   ├── analyst_agent.py      # Agent 2: Financial ratio + narrative
│   ├── risk_agent.py         # Agent 3: Risk flag identification
│   └── report_agent.py       # Agent 4: Final synthesis + recommendation
└── utils/
    ├── pdf_generator.py      # PDF report creation
    └── helpers.py            # Shared utilities
```

---

## 🎤 Slide Talking Points

**Slide 1 — Business Problem**
> "A 10-K filing averages 200+ pages. Analysts read these manually. One due diligence report takes 2-3 analyst days and costs hundreds of dollars in labor. FinDue AI does this in 60 seconds."

**Slide 2 — Workflow**  
> "Four specialized agents work in sequence: one fetches raw data, one does the math, one hunts for red flags, and one writes the final recommendation — exactly like a real analyst team."

**Slide 3 — Why Agentic?**
> "This isn't a chatbot. It's an autonomous pipeline. The user just enters a ticker — the agents do everything else: data retrieval, quantitative analysis, qualitative risk scanning, and report generation."

**Slide 4 — Demo**
> Live demo: enter AAPL, watch the agent log, show the dashboard and PDF.

**Slide 5 — ROI**
> "At a 10-person PE firm, associates spend ~30% of their time on initial due diligence screening. This agent eliminates that entirely for the first-pass review, saving $400K+ annually."

---

## ⚠️ Disclaimer

This tool is for **educational purposes only**. It is not financial advice.  
All data is sourced from SEC EDGAR public filings.
