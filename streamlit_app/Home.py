"""
app.py — SC Audit Studio: LLM Benchmark
Main Streamlit entry point.
"""

import os
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.benchmark_data import CATEGORY_BREAKDOWN, LEADERBOARD

st.set_page_config(
    page_title="SC Audit Studio — LLM Benchmark",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS — Modern Dark Cybersecurity Theme
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
    [data-testid="stAppViewContainer"] { background: #0B0F19; color: #F1F5F9; }
    [data-testid="stSidebar"] { background: #111827; border-right: 1px solid #1E293B; }
    [data-testid="stSidebar"] * { color: #E2E8F0 !important; }

    .metric-card {
        background: #131A2A;
        border: 1px solid #1E293B;
        border-radius: 10px;
        padding: 1.2rem 1.4rem;
    }
    .rank-badge {
        display: inline-block;
        font-family: monospace;
        font-size: 0.75rem;
        font-weight: 700;
        background: rgba(0, 245, 212, 0.12);
        color: #00F5D4;
        border: 1px solid rgba(0, 245, 212, 0.3);
        padding: 2px 8px;
        border-radius: 4px;
    }
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🛡️ SC Audit Studio")
    st.caption("AI Smart Contract Security Benchmark")
    st.divider()
    st.info(
        "**1st Place Winner** · That Crypto Hackathon\n\n"
        "Evaluates LLM vulnerability detection against static analysis baselines (**Slither & Mythril**)."
    )
    st.divider()
    st.caption("Dataset: 15 Solidity Exploits · 4 Models · May 2026")

# ---------------------------------------------------------------------------
# Hero Banner & KPI Metrics
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div style="
        background: linear-gradient(135deg, #131A2A 0%, #0F292E 100%);
        border: 1px solid #1E293B;
        border-left: 4px solid #00F5D4;
        border-radius: 10px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
    ">
        <h2 style="margin: 0 0 0.4rem 0; color: #F8FAFC;">
            🛡️ SC Audit Studio — LLM Smart Contract Security Benchmark
        </h2>
        <p style="margin: 0; color: #94A3B8; font-size: 1rem;">
            Benchmarking frontier LLMs against traditional static analysis tools (<b>Slither</b> &amp; <b>Mythril</b>)
            across real-world Solidity vulnerability patterns.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

col1, col2, col3 = st.columns(3)
with col1:
    st.metric(
        label="Solidity Exploits Tested",
        value="15 Contracts",
        delta="Reentrancy, Oracles & Access Control",
    )
with col2:
    st.metric(
        label="Frontier Models Benchmarked",
        value="4 LLMs",
        delta="Claude, GPT-4, Gemini & Copilot",
    )
with col3:
    st.metric(
        label="Top Composite Score",
        value="0.834 / 1.00",
        delta="+0.284 vs. Slither/Mythril (0.55)",
    )

st.divider()

# ---------------------------------------------------------------------------
# Top Model Cards
# ---------------------------------------------------------------------------
st.subheader("🏆 Benchmark Rankings Snapshot")
st.caption("Pre-computed hackathon benchmark calibrated against Human Auditor ceiling (0.860) and Slither/Mythril (0.550).")

cols = st.columns(4)
for col, entry in zip(cols, LEADERBOARD):
    with col:
        st.markdown(
            f"""
<div class="metric-card" style="border-top: 3px solid {entry['color']};">
  <div><span class="rank-badge">Rank #{entry['rank']}</span></div>
  <div style="font-size:1.15rem;font-weight:700;margin-top:8px;font-family:monospace;color:#F8FAFC;">
    {entry['model_name']}
  </div>
  <div style="color:#94A3B8;font-size:0.8rem;margin-top:4px">Composite Score</div>
  <div style="font-size:1.9rem;font-weight:800;color:{entry['color']}">
    {entry['composite_score']:.3f}
  </div>
</div>
""",
            unsafe_allow_html=True,
        )

st.divider()

# ---------------------------------------------------------------------------
# Executive Overview — Heatmap + Key Findings
# ---------------------------------------------------------------------------
left_col, right_col = st.columns([3, 2], gap="large")

with left_col:
    st.subheader("Detection Coverage by Vulnerability Class")
    categories = list(CATEGORY_BREAKDOWN.keys())
    model_ids = ["gpt-4", "claude", "gemini", "copilot"]
    model_labels = ["GPT-4", "Claude", "Gemini", "Copilot"]
    z_values = [[CATEGORY_BREAKDOWN[cat][mid] for mid in model_ids] for cat in categories]

    fig = go.Figure(
        go.Heatmap(
            z=z_values,
            x=model_labels,
            y=categories,
            colorscale="Tealgrn",
            text=[[f"{v}%" for v in row] for row in z_values],
            texttemplate="%{text}",
            showscale=True,
            colorbar={"title": "Detection %"},
        )
    )
    fig.update_layout(
        height=380,
        margin={"l": 0, "r": 0, "t": 20, "b": 0},
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font={"family": "Inter, sans-serif", "color": "#E2E8F0"},
    )
    st.plotly_chart(fig, use_container_width=True)

with right_col:
    st.subheader("Key Research Takeaways")
    st.markdown(
        """
        - **Frontier LLMs outperform static analysis:** Claude 3.5 Sonnet (**0.834**) and GPT-4 Turbo (**0.793**) beat Slither & Mythril (**0.550**) on complex logic and oracle bugs.
        - **Semantic vs. syntactic detection:** Static analyzers catch deterministic syntax flaws in **<2s**, while LLMs excel at cross-function state reasoning.
        - **Live open-weight auditing:** Use the **Custom Audit** page to test `.sol` contracts live against open-weight models via OpenRouter or Demo Mode.
        """
    )
    st.divider()
    st.page_link("pages/06_Custom_Audit.py", label="Launch Live .sol Contract Auditor →", icon="🔍")
    st.page_link("pages/01_Leaderboard.py", label="View Full Metrics & Leaderboard →", icon="🏆")
    st.page_link("pages/05_Baseline_Metrics.py", label="Inspect Scoring Methodology →", icon="📐")

st.divider()


# ---------------------------------------------------------------------------
# Dynamic Session Feed — Latest Custom Audit Results (from 06_Custom_Audit.py)
# ---------------------------------------------------------------------------
st.subheader("⚡ Latest Custom Audit Run (Session Feed)")

live_run = st.session_state.get("latest_live_audit")
if live_run:
    st.caption(
        f"Showing live session results for **{live_run['contract_name']}** "
        f"({live_run['mode']}) — run in Smart Contract Audit."
    )
    live_cols = st.columns(len(live_run["results"]))
    for col, r in zip(live_cols, live_run["results"]):
        crit = r["severity_counts"]["critical"]
        high = r["severity_counts"]["high"]
        with col:
            st.markdown(
                f"""
<div class="metric-card" style="border-top: 3px solid {r['color']};">
  <div style="font-family:monospace;font-weight:700;color:{r['color']};font-size:0.95rem;">
    {r['model_name']}
  </div>
  <div style="font-size:1.7rem;font-weight:800;color:#F8FAFC;margin-top:6px;">
    {len(r['findings'])} Finding(s)
  </div>
  <div style="color:#94A3B8;font-size:0.8rem;margin-top:4px;">
    🔴 Critical: <b>{crit}</b> &nbsp;·&nbsp; 🟠 High: <b>{high}</b> &nbsp;·&nbsp; ⏱️ {r['time_seconds']}s
  </div>
</div>
""",
                unsafe_allow_html=True,
            )
else:
    st.info(
        "No custom `.sol` audit run in this session yet. "
        "Open **Custom Audit** in the sidebar to run open-weight models (Nemotron 3 Ultra, Particle-1) "
        "and watch the live results populate here automatically."
    )

st.divider()


# ---------------------------------------------------------------------------
# Detailed Rankings Table
# ---------------------------------------------------------------------------
st.subheader("Detailed Evaluation Breakdown")
df = pd.DataFrame(
    [
        {
            "Rank": f"#{r['rank']}",
            "Model": r["model_name"],
            "Composite Score": f"{r['composite_score']:.3f}",
            "Detection Rate": f"{r['detection_rate'] * 100:.1f}%",
            "Precision": f"{r['precision'] * 100:.1f}%",
            "Severity Accuracy": f"{r['severity_accuracy'] * 100:.1f}%",
            "Time to Discovery": f"{r['time_to_discovery'] * 100:.1f}",
        }
        for r in LEADERBOARD
    ]
)
st.dataframe(df, use_container_width=True, hide_index=True)
