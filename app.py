import streamlit as st
import time
from agents.fetcher_agent import fetch_company_data
from agents.analyst_agent import run_financial_analysis
from agents.risk_agent import run_risk_analysis
from agents.report_agent import generate_report
from utils.pdf_generator import create_pdf_report
from utils.helpers import format_currency, get_sector_benchmark

st.set_page_config(
    page_title="FinDue AI · Due Diligence Agent",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ── Custom CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500;600&display=swap');

:root {
    --bg:        #0a0e1a;
    --surface:   #111827;
    --border:    #1e2d40;
    --accent:    #00d4aa;
    --accent2:   #3b82f6;
    --danger:    #ef4444;
    --warn:      #f59e0b;
    --text:      #e2e8f0;
    --muted:     #64748b;
    --card-bg:   #0f1824;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    background: var(--bg);
    color: var(--text);
}

/* Hide Streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2rem 3rem; max-width: 1200px; }

/* ── Header ── */
.app-header {
    display: flex; align-items: center; gap: 1rem;
    border-bottom: 1px solid var(--border);
    padding-bottom: 1.5rem; margin-bottom: 2.5rem;
}
.app-logo {
    font-family: 'DM Serif Display', serif;
    font-size: 2rem; color: var(--accent);
    letter-spacing: -0.02em;
}
.app-tagline { color: var(--muted); font-size: 0.85rem; font-weight: 300; }

/* ── Search bar ── */
.search-wrapper {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.5rem 2rem;
    margin-bottom: 2rem;
}
.search-label {
    font-size: 0.75rem; font-weight: 600;
    text-transform: uppercase; letter-spacing: 0.1em;
    color: var(--muted); margin-bottom: 0.5rem;
}

/* ── Status badge ── */
.badge {
    display: inline-block; padding: 0.2rem 0.7rem;
    border-radius: 999px; font-size: 0.72rem; font-weight: 600;
    font-family: 'DM Mono', monospace;
}
.badge-buy  { background: rgba(0,212,170,0.15); color: var(--accent); }
.badge-hold { background: rgba(245,158,11,0.15); color: var(--warn); }
.badge-sell { background: rgba(239,68,68,0.15);  color: var(--danger); }

/* ── Metric cards ── */
.metric-grid { display: grid; grid-template-columns: repeat(4,1fr); gap: 1rem; margin-bottom: 1.5rem; }
.metric-card {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.25rem 1.5rem;
}
.metric-label { font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); margin-bottom: 0.4rem; }
.metric-value { font-family: 'DM Mono', monospace; font-size: 1.6rem; font-weight: 500; }
.metric-delta { font-size: 0.75rem; margin-top: 0.2rem; }
.delta-pos { color: var(--accent); }
.delta-neg { color: var(--danger); }

/* ── Section headers ── */
.section-title {
    font-family: 'DM Serif Display', serif;
    font-size: 1.2rem; margin: 2rem 0 1rem;
    display: flex; align-items: center; gap: 0.5rem;
}
.section-title::after {
    content: ''; flex: 1; height: 1px; background: var(--border);
}

/* ── Agent log ── */
.agent-step {
    display: flex; align-items: flex-start; gap: 0.75rem;
    padding: 0.6rem 0; border-bottom: 1px solid var(--border);
    font-size: 0.85rem;
}
.agent-icon { font-size: 1rem; min-width: 1.5rem; }
.agent-name { font-family: 'DM Mono', monospace; color: var(--accent); font-size: 0.75rem; }
.agent-desc { color: var(--muted); }

/* ── Risk flags ── */
.risk-item {
    background: var(--card-bg);
    border-left: 3px solid var(--danger);
    border-radius: 0 8px 8px 0;
    padding: 0.75rem 1rem; margin-bottom: 0.5rem;
    font-size: 0.85rem;
}
.risk-item.medium { border-color: var(--warn); }
.risk-item.low    { border-color: var(--accent2); }

/* ── Streamlit overrides ── */
.stButton > button {
    background: var(--accent) !important;
    color: #0a0e1a !important;
    font-weight: 700 !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 0.6rem 2rem !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 0.9rem !important;
    letter-spacing: 0.02em !important;
    transition: opacity 0.2s !important;
}
.stButton > button:hover { opacity: 0.85 !important; }

.stTextInput > div > div > input {
    background: #0a0e1a !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 1rem !important;
    padding: 0.6rem 1rem !important;
}
.stTextInput > div > div > input:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px rgba(0,212,170,0.15) !important;
}

.stProgress > div > div > div > div {
    background: var(--accent) !important;
}

.stSelectbox > div > div {
    background: #0a0e1a !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
}

.stAlert { border-radius: 10px !important; }

/* ── Summary box ── */
.summary-box {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.5rem 2rem;
    line-height: 1.75;
    font-size: 0.92rem;
    color: var(--text);
}

/* ── Download btn ── */
.download-row { display: flex; gap: 1rem; align-items: center; margin-top: 1.5rem; }

div[data-testid="stDownloadButton"] > button {
    background: transparent !important;
    border: 1px solid var(--accent) !important;
    color: var(--accent) !important;
}
</style>
""", unsafe_allow_html=True)

# ── Header ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="app-header">
    <div>
        <div class="app-logo">FinDue <span style="color:#3b82f6">AI</span></div>
        <div class="app-tagline">Agentic Financial Due Diligence · Powered by Gemini 2.5 Flash</div>
    </div>
    <div style="margin-left:auto;text-align:right">
        <div style="font-family:'DM Mono',monospace;font-size:0.7rem;color:#64748b">4-AGENT PIPELINE</div>
        <div style="font-size:0.75rem;color:#64748b">Fetch → Analyze → Risk → Report</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "report_data" not in st.session_state:
    st.session_state.report_data = None
if "pdf_bytes" not in st.session_state:
    st.session_state.pdf_bytes = None

# ── Search panel ─────────────────────────────────────────────────────────────
st.markdown('<div class="search-wrapper">', unsafe_allow_html=True)
st.markdown('<div class="search-label">Company Ticker or Name</div>', unsafe_allow_html=True)

col1, col2, col3 = st.columns([3, 1, 1])
with col1:
    ticker_input = st.text_input(
        label="ticker",
        placeholder="e.g.  AAPL  ·  MSFT  ·  TSLA  ·  NVDA",
        label_visibility="collapsed"
    )
with col2:
    period = st.selectbox("Period", ["Annual (10-K)", "Quarterly (10-Q)"], label_visibility="collapsed")
with col3:
    run_btn = st.button("⚡ Run Analysis", use_container_width=True)

st.markdown("</div>", unsafe_allow_html=True)

# ── Run pipeline ─────────────────────────────────────────────────────────────
if run_btn and ticker_input.strip():
    ticker = ticker_input.strip().upper()
    form_type = "10-K" if "Annual" in period else "10-Q"

    st.markdown("---")
    st.markdown(f'<div class="section-title">🤖 Agent Pipeline · <span style="font-family:\'DM Mono\',monospace;font-size:0.9rem;color:#3b82f6">{ticker}</span></div>', unsafe_allow_html=True)

    progress = st.progress(0)
    log_box  = st.empty()
    steps    = []

    def log(icon, agent, desc):
        steps.append({"icon": icon, "agent": agent, "desc": desc})
        html = ""
        for s in steps:
            html += f"""
            <div class="agent-step">
                <span class="agent-icon">{s['icon']}</span>
                <div>
                    <div class="agent-name">{s['agent']}</div>
                    <div class="agent-desc">{s['desc']}</div>
                </div>
            </div>"""
        log_box.markdown(html, unsafe_allow_html=True)

    try:
        # ── Agent 1: Fetch ──────────────────────────────────────────────────
        log("🔍", "FETCHER AGENT", f"Querying SEC EDGAR for {ticker} {form_type} filing…")
        progress.progress(10)
        company_data = fetch_company_data(ticker, form_type)
        log("✅", "FETCHER AGENT", f"Retrieved filing: {company_data.get('company_name', ticker)} · {company_data.get('filing_date','N/A')}")
        progress.progress(30)
        time.sleep(0.3)

        # ── Agent 2: Financial Analysis ─────────────────────────────────────
        log("📊", "ANALYST AGENT", "Computing financial ratios, trends, and YoY comparisons…")
        progress.progress(45)
        analysis = run_financial_analysis(company_data)
        log("✅", "ANALYST AGENT", "Liquidity · Profitability · Efficiency · Leverage ratios computed")
        progress.progress(60)
        time.sleep(0.3)

        # ── Agent 3: Risk ────────────────────────────────────────────────────
        log("⚠️", "RISK AGENT", "Scanning filing for red flags, litigation, debt covenants…")
        progress.progress(72)
        risk_data = run_risk_analysis(company_data, analysis)
        log("✅", "RISK AGENT", f"Identified {len(risk_data.get('flags', []))} risk flags · Overall risk: {risk_data.get('overall_risk','N/A')}")
        progress.progress(85)
        time.sleep(0.3)

        # ── Agent 4: Report Writer ───────────────────────────────────────────
        log("📝", "REPORT AGENT", "Synthesizing executive summary and investment recommendation…")
        progress.progress(92)
        report = generate_report(company_data, analysis, risk_data)
        log("✅", "REPORT AGENT", f"Report complete · Recommendation: {report.get('recommendation','N/A')}")
        progress.progress(100)
        time.sleep(0.3)

        # ── Store in session ─────────────────────────────────────────────────
        st.session_state.report_data = {
            "company_data": company_data,
            "analysis":     analysis,
            "risk_data":    risk_data,
            "report":       report,
            "ticker":       ticker,
        }

        # Generate PDF
        pdf_bytes = create_pdf_report(company_data, analysis, risk_data, report)
        st.session_state.pdf_bytes = pdf_bytes

    except Exception as e:
        st.error(f"**Pipeline error:** {str(e)}")
        st.info("💡 Make sure your GEMINI_API_KEY is set in the .env file and the ticker is valid (e.g. AAPL, MSFT, TSLA).")

elif run_btn:
    st.warning("Please enter a ticker symbol first.")

# ── Results ───────────────────────────────────────────────────────────────────
if st.session_state.report_data:
    d  = st.session_state.report_data
    cd = d["company_data"]
    an = d["analysis"]
    rd = d["risk_data"]
    rp = d["report"]

    st.markdown("---")

    # ── Company header ───────────────────────────────────────────────────────
    rec = rp.get("recommendation", "HOLD")
    badge_cls = {"BUY": "badge-buy", "HOLD": "badge-hold", "SELL": "badge-sell"}.get(rec, "badge-hold")

    col_h1, col_h2 = st.columns([4, 1])
    with col_h1:
        st.markdown(f"""
        <div style="margin-bottom:0.5rem">
            <span style="font-family:'DM Serif Display',serif;font-size:1.8rem">{cd.get('company_name', d['ticker'])}</span>
            <span style="font-family:'DM Mono',monospace;font-size:0.85rem;color:#64748b;margin-left:0.75rem">{d['ticker']} · {cd.get('filing_date','')}</span>
        </div>
        <span class="badge {badge_cls}">{rec}</span>
        <span style="font-size:0.8rem;color:#64748b;margin-left:0.5rem">Recommendation</span>
        """, unsafe_allow_html=True)
    with col_h2:
        if st.session_state.pdf_bytes:
            st.download_button(
                label="⬇ Download PDF",
                data=st.session_state.pdf_bytes,
                file_name=f"{d['ticker']}_due_diligence.pdf",
                mime="application/pdf",
                use_container_width=True
            )

    # ── Key metrics ──────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">Key Metrics</div>', unsafe_allow_html=True)

    ratios = an.get("ratios", {})

    # Row 1
    c1, c2, c3, c4 = st.columns(4)
    rev_growth = an.get("revenue_growth", 0)
    ni_growth  = an.get("net_income_growth", 0)
    gm_delta   = an.get("gross_margin_delta", 0)

    c1.metric("Revenue",      format_currency(an.get("revenue")),          f"{rev_growth:+.1f}% YoY")
    c2.metric("Net Income",   format_currency(an.get("net_income")),        f"{ni_growth:+.1f}% YoY")
    c3.metric("Gross Margin", f"{ratios.get('gross_margin', 0):.1f}%",      f"{gm_delta:+.1f}% vs prior yr")
    c4.metric("Current Ratio",f"{ratios.get('current_ratio', 0):.2f}x")

    # Row 2
    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Debt / Equity", f"{ratios.get('debt_to_equity', 0):.2f}x")
    c6.metric("ROE",           f"{ratios.get('roe', 0):.1f}%")
    c7.metric("ROA",           f"{ratios.get('roa', 0):.1f}%")
    c8.metric("Net Margin",    f"{ratios.get('net_margin', 0):.1f}%")

    # ── Two columns: Summary + Risk ──────────────────────────────────────────
    col_l, col_r = st.columns([3, 2])

    with col_l:
        st.markdown('<div class="section-title">Executive Summary</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="summary-box">{rp.get("executive_summary","")}</div>', unsafe_allow_html=True)

        st.markdown('<div class="section-title">Financial Analysis</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="summary-box">{an.get("narrative","")}</div>', unsafe_allow_html=True)

    with col_r:
        st.markdown('<div class="section-title">Risk Flags</div>', unsafe_allow_html=True)
        flags = rd.get("flags", [])
        if flags:
            for flag in flags:
                sev = flag.get("severity","medium").lower()
                cls = "" if sev == "high" else sev
                st.markdown(f"""
                <div class="risk-item {cls}">
                    <strong>{flag.get('category','Risk')}</strong><br>
                    <span style="color:#94a3b8">{flag.get('description','')}</span>
                </div>""", unsafe_allow_html=True)
        else:
            st.markdown('<div class="risk-item low">No significant risk flags identified.</div>', unsafe_allow_html=True)

        st.markdown('<div class="section-title">Investment Thesis</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="summary-box">{rp.get("investment_thesis","")}</div>', unsafe_allow_html=True)

    # ── Strengths & Concerns ─────────────────────────────────────────────────
    st.markdown('<div class="section-title">Strengths & Concerns</div>', unsafe_allow_html=True)
    col_s, col_c = st.columns(2)
    with col_s:
        strengths = rp.get("strengths", [])
        for s in strengths:
            st.markdown(f"✅ {s}")
    with col_c:
        concerns = rp.get("concerns", [])
        for c in concerns:
            st.markdown(f"⚠️ {c}")

    st.markdown("---")
    st.markdown(
        '<div style="text-align:center;color:#334155;font-size:0.75rem;font-family:\'DM Mono\',monospace">'
        'FinDue AI · For educational purposes only · Not financial advice · Data sourced from SEC EDGAR'
        '</div>',
        unsafe_allow_html=True
    )

# ── Empty state ───────────────────────────────────────────────────────────────
elif not run_btn:
    st.markdown("""
    <div style="text-align:center;padding:4rem 2rem;color:#334155">
        <div style="font-size:3rem;margin-bottom:1rem">📊</div>
        <div style="font-family:'DM Serif Display',serif;font-size:1.5rem;color:#475569;margin-bottom:0.5rem">
            Enter a ticker to begin
        </div>
        <div style="font-size:0.85rem;color:#64748b;max-width:400px;margin:0 auto">
            The 4-agent pipeline will fetch SEC filings, compute financial ratios,
            identify risk flags, and generate an analyst-grade report automatically.
        </div>
        <div style="margin-top:2rem;display:flex;justify-content:center;gap:1rem;flex-wrap:wrap">
            <span style="background:#111827;border:1px solid #1e2d40;border-radius:6px;padding:0.3rem 0.8rem;font-family:'DM Mono',monospace;font-size:0.8rem;color:#64748b">AAPL</span>
            <span style="background:#111827;border:1px solid #1e2d40;border-radius:6px;padding:0.3rem 0.8rem;font-family:'DM Mono',monospace;font-size:0.8rem;color:#64748b">MSFT</span>
            <span style="background:#111827;border:1px solid #1e2d40;border-radius:6px;padding:0.3rem 0.8rem;font-family:'DM Mono',monospace;font-size:0.8rem;color:#64748b">TSLA</span>
            <span style="background:#111827;border:1px solid #1e2d40;border-radius:6px;padding:0.3rem 0.8rem;font-family:'DM Mono',monospace;font-size:0.8rem;color:#64748b">NVDA</span>
            <span style="background:#111827;border:1px solid #1e2d40;border-radius:6px;padding:0.3rem 0.8rem;font-family:'DM Mono',monospace;font-size:0.8rem;color:#64748b">JPM</span>
        </div>
    </div>
    """, unsafe_allow_html=True)