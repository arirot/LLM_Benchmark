"""
app.py — SC Audit Studio: LLM Benchmark
Main Streamlit entry point.

Run locally:
    streamlit run streamlit_app/app.py

Deploy to Streamlit Cloud:
    See docs/deployment.md
"""
import os
import sys

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import google.generativeai as genai

from config import GOOGLE_API_KEY

genai.configure(api_key=GOOGLE_API_KEY)


import streamlit as st

st.set_page_config(
    page_title="SC Audit Studio — LLM Benchmark",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS — light theme matching the React dashboard
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    /* Light theme overrides */
    [data-testid="stAppViewContainer"] { background: #F8FAFC; }
    [data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #E2E8F0; }
    [data-testid="stSidebar"] .stMarkdown h2 { font-size: 1.1rem; color: #1E293B; }

    /* Cards */
    .metric-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 1.2rem 1.4rem;
    }
    .rank-badge {
        display: inline-block;
        font-family: monospace;
        font-size: 0.75rem;
        font-weight: 700;
        background: #EDE9FE;
        color: #6D28D9;
        padding: 2px 8px;
        border-radius: 4px;
    }
    /* Hide default Streamlit branding on the main page */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

import pandas as pd
import plotly.graph_objects as go
from data.benchmark_data import CATEGORY_BREAKDOWN, LEADERBOARD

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
# Home — Leaderboard summary
# ---------------------------------------------------------------------------
st.title("🏆 Leaderboard")
st.markdown("Rankings of LLM performance on smart contract vulnerability detection.")
st.divider()

# Top model cards
cols = st.columns(4)
for col, entry in zip(cols, LEADERBOARD):
    with col:
        st.markdown(f"""
<div class="metric-card">
  <div><span class="rank-badge">Rank #{entry['rank']}</span></div>
  <div style="font-size:1.3rem;font-weight:700;margin-top:8px;font-family:monospace">
    {entry['model_name']}
  </div>
  <div style="color:#64748B;font-size:0.85rem;margin-top:4px">Composite Score</div>
  <div style="font-size:2rem;font-weight:800;color:{entry['color']}">
    {entry['composite_score']:.3f}
  </div>
</div>
""", unsafe_allow_html=True)

st.divider()

# Detailed rankings table
st.subheader("Detailed Rankings")
df = pd.DataFrame([
    {
        "Rank": f"#{r['rank']}",
        "Model": r["model_name"],
        "Composite Score": f"{r['composite_score']:.3f}",
        "Detection Rate": f"{r['detection_rate']*100:.1f}%",
        "Precision": f"{r['precision']*100:.1f}%",
        "Severity Accuracy": f"{r['severity_accuracy']*100:.1f}%",
        "Time to Discovery": f"{r['time_to_discovery']*100:.1f}",
    }
    for r in LEADERBOARD
])
st.dataframe(df, use_container_width=True, hide_index=True)

st.divider()

# Category heatmap
st.subheader("Detection Rate by Vulnerability Category")
categories = list(CATEGORY_BREAKDOWN.keys())
model_ids  = ["gpt-4", "claude", "gemini", "copilot"]
model_labels = ["GPT-4", "Claude", "Gemini", "Copilot"]
z_values = [[CATEGORY_BREAKDOWN[cat][mid] for mid in model_ids] for cat in categories]

fig = go.Figure(go.Heatmap(
    z=z_values,
    x=model_labels,
    y=categories,
    colorscale="Blues",
    text=[[f"{v}%" for v in row] for row in z_values],
    texttemplate="%{text}",
    showscale=True,
    colorbar={"title": "Detection %"},
))
fig.update_layout(
    height=380,
    margin={"l": 0, "r": 0, "t": 20, "b": 0},
    plot_bgcolor="white",
    paper_bgcolor="white",
    font={"family": "Inter, sans-serif"},
)
st.plotly_chart(fig, use_container_width=True)
