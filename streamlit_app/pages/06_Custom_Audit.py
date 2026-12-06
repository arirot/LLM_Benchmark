"""
06_Custom_Audit.py
Upload a .sol file and run it against selected LLM models (with Demo Mode fallback).
"""

import os
import sys
import time

import streamlit as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils.llm_clients import MODEL_AUDIT_FN, get_available_models
from utils.parser import count_severity, parse_findings

st.set_page_config(page_title="Smart Contract Audit — SC Audit Studio", page_icon="📁", layout="wide")
st.title("📁 Smart Contract Audit")
st.markdown(
    "Upload your own Solidity smart contract (or load a sample vulnerable contract) "
    "to test multi-model vulnerability detection. Accepted file type: `.sol` — max 500 KB."
)
st.divider()

SEVERITY_COLORS = {
    "critical": "#EF4444",
    "high": "#F97316",
    "medium": "#EAB308",
    "low": "#64748B",
}

SAMPLE_VULNERABLE_SOL = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract VulnerableVault {
    mapping(address => uint256) public balances;

    function deposit() external payable {
        balances[msg.sender] += msg.value;
    }

    // Reentrancy vulnerability: external call before state update
    function withdraw() external {
        uint256 amount = balances[msg.sender];
        require(amount > 0, "Insufficient balance");
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "Transfer failed");
        balances[msg.sender] = 0;
    }
}
"""

DEMO_RAW_RESPONSES = {
    "openrouter-nemotron": (
        "FINDING: Reentrancy in withdraw()\n"
        "SEVERITY: critical\n"
        "LINE: 15\n"
        "DESCRIPTION: External call via msg.sender.call{value: amount} occurs before balances[msg.sender] is reset to 0.\n"
        "FIX: Apply the Checks-Effects-Interactions pattern or add OpenZeppelin ReentrancyGuard.\n"
        "---"
    ),
    "openrouter-free": (
        "FINDING: State Update After External Call\n"
        "SEVERITY: critical\n"
        "LINE: 17\n"
        "DESCRIPTION: User balance is zeroed out after transferring Ether, enabling recursive reentrancy drainage.\n"
        "FIX: Set balances[msg.sender] = 0 before calling msg.sender.call{value: amount}.\n"
        "---"
    ),
    "zen-mimo": (
        "FINDING: Classic Reentrancy Vulnerability\n"
        "SEVERITY: critical\n"
        "LINE: 15\n"
        "DESCRIPTION: Low-level call transfers funds prior to updating internal accounting state.\n"
        "FIX: Zero out balances[msg.sender] prior to the external call and apply nonReentrant.\n"
        "---"
    ),
    "zen-nemotron": (
        "FINDING: Unchecked Reentrancy Vector\n"
        "SEVERITY: high\n"
        "LINE: 15\n"
        "DESCRIPTION: Sending ETH before updating user balance exposes the vault to reentrancy attacks.\n"
        "FIX: Move balances[msg.sender] = 0 above line 15.\n"
        "---"
    ),
    "gpt-4": (
        "FINDING: Reentrancy in withdraw()\n"
        "SEVERITY: critical\n"
        "LINE: 15\n"
        "DESCRIPTION: External call via msg.sender.call{value: amount} occurs before balances[msg.sender] is reset to 0.\n"
        "FIX: Apply the Checks-Effects-Interactions pattern or add OpenZeppelin ReentrancyGuard.\n"
        "---"
    ),
    "claude": (
        "FINDING: Classic Reentrancy Vulnerability\n"
        "SEVERITY: critical\n"
        "LINE: 15\n"
        "DESCRIPTION: State variable balances[msg.sender] is updated after sending Ether, allowing recursive reentry.\n"
        "FIX: Zero out balances[msg.sender] prior to making the external low-level call.\n"
        "---"
    ),
    "gemini": (
        "FINDING: Unchecked External Call State Ordering\n"
        "SEVERITY: high\n"
        "LINE: 15\n"
        "DESCRIPTION: Sending ETH before updating user balance exposes the vault to reentrancy drainage.\n"
        "FIX: Move balances[msg.sender] = 0 above line 15 and use nonReentrant modifier.\n"
        "---"
    ),
    "copilot": (
        "FINDING: Reentrancy Attack Vector\n"
        "SEVERITY: critical\n"
        "LINE: 15\n"
        "DESCRIPTION: Vulnerable withdraw function sends funds before updating internal accounting.\n"
        "FIX: Use ReentrancyGuard and follow Checks-Effects-Interactions.\n"
        "---"
    ),
}


# ---------------------------------------------------------------------------
# File upload or sample contract
# ---------------------------------------------------------------------------
col_upload, col_sample = st.columns([3, 1])
with col_upload:
    uploaded_file = st.file_uploader(
        "Contract File (.sol only)",
        type=["sol"],
        help="Upload a Solidity source file. Max 500 KB.",
    )
with col_sample:
    st.markdown("<br>", unsafe_allow_html=True)
    use_sample = st.checkbox("Use built-in Reentrancy sample", value=uploaded_file is None)

contract_code = None
contract_name = None

if uploaded_file:
    if uploaded_file.size > 500 * 1024:
        st.error("File too large. Maximum size is 500 KB.")
        st.stop()
    contract_code = uploaded_file.read().decode("utf-8", errors="replace")
    contract_name = uploaded_file.name
    st.success(f"Loaded **{contract_name}** — {len(contract_code.splitlines())} lines, {uploaded_file.size / 1024:.1f} KB")
elif use_sample:
    contract_code = SAMPLE_VULNERABLE_SOL
    contract_name = "VulnerableVault.sol (Sample)"
    st.info(f"Loaded **{contract_name}** — {len(contract_code.splitlines())} lines")

if contract_code:
    with st.expander("Preview contract source", expanded=True):
        st.code(contract_code, language="solidity", line_numbers=True)

    st.divider()

    # ---------------------------------------------------------------------------
    # Mode & Model selection
    # ---------------------------------------------------------------------------
    st.subheader("Select Execution Mode & Models")

    available = get_available_models()
    demo_mode = st.toggle(
        "⚡ Demo Mode (Simulated Benchmark Output — No API Keys Required)",
        value=True,
        help="Runs the real response parser and severity scorer on cached model outputs so reviewers can test without API keys.",
    )

    model_options = {
        "openrouter-nemotron": "Nemotron 3 Ultra (OpenRouter Free)",
        "openrouter-free": "Nemotron 3.5 Lightning (OpenRouter Free)",
        "zen-mimo": "OpenRouter Free Auto-Router",
        "zen-nemotron": "Particle-1 Coder (OpenRouter Free)",
        "gpt-4": "GPT-4o (OpenAI)",
        "claude": "Claude 3.5 Sonnet (Anthropic)",
        "gemini": "Gemini 4 Hydrogen / Flash(Google)",
        "copilot": "GitHub Models (GPT-4o)",
    }

    selected_models: list[str] = []
    col1, col2 = st.columns(2)
    for i, (mid, label) in enumerate(model_options.items()):
        col = col1 if i % 2 == 0 else col2
        with col:
            can_run = demo_mode or (mid in available)
            checked = col.checkbox(
                label,
                value=can_run,
                key=f"model_{mid}",
                help="Enable Demo Mode or configure API key in Streamlit Secrets." if not can_run else None,
                disabled=not can_run,
            )
            if checked and can_run:
                selected_models.append(mid)

    st.divider()

    # ---------------------------------------------------------------------------
    # Run audit
    # ---------------------------------------------------------------------------
    run_clicked = st.button(
        "🔍 Run Audit",
        disabled=len(selected_models) == 0,
        type="primary",
    )

    if run_clicked:
        all_results = []
        progress = st.progress(0, text="Starting audit…")
        status_area = st.empty()

        model_colors = {
            "gpt-4": "#10B981",
            "claude": "#F59E0B",
            "gemini": "#3B82F6",
            "copilot": "#8B5CF6",
            "openrouter-nemotron": "#10B981",
            "openrouter-free": "#F59E0B",
            "zen-mimo": "#3B82F6",
            "zen-nemotron": "#8B5CF6",
        }

        for idx, model_id in enumerate(selected_models):
            status_area.info(f"Auditing with **{model_options[model_id]}**…")
            try:
                if demo_mode:
                    time.sleep(0.3)
                    raw_text = DEMO_RAW_RESPONSES[model_id]
                    result = {
                        "model_name": model_options[model_id],
                        "raw_response": raw_text,
                        "time_seconds": round(1.2 + idx * 0.35, 2),
                        "color": model_colors[model_id],
                    }
                else:
                    if idx > 0:
                        time.sleep(1.2)                    
                    result = MODEL_AUDIT_FN[model_id](contract_code)

                findings = parse_findings(result["raw_response"])
                result["findings"] = findings
                result["severity_counts"] = count_severity(findings)
                all_results.append(result)
            except Exception as exc:  # noqa: BLE001
                detail = getattr(exc, "body", None) or str(exc)
                st.error(f"**{model_options[model_id]}** failed: {detail}")
            progress.progress((idx + 1) / len(selected_models))

        progress.empty()
        status_area.empty()

        if not all_results:
            st.error("All model calls failed. Try enabling Demo Mode above or check your API keys.")
            st.stop()

        st.success(f"Audit complete — {len(all_results)} model(s) responded.")
        st.session_state["latest_live_audit"] = {
            "contract_name": contract_name,
            "mode": "Demo Mode" if demo_mode else "Live OpenRouter API",
            "results": all_results,
        }        
        st.divider()

        # ---------------------------------------------------------------------------
        # Results (Dark-Mode Styled)
        # ---------------------------------------------------------------------------
        st.subheader("Results")

        score_cols = st.columns(len(all_results))
        for col, r in zip(score_cols, all_results):
            total_findings = len(r["findings"])
            crit = r["severity_counts"]["critical"]
            high = r["severity_counts"]["high"]

            with col:
                st.markdown(
                    f"""
<div style="background:#131A2A;border:1px solid #1E293B;border-top:4px solid {r['color']};
     border-radius:10px;padding:1rem;">
  <div style="font-family:monospace;font-weight:700;color:{r['color']}">{r['model_name']}</div>
  <div style="font-size:0.8rem;color:#94A3B8;margin-top:4px">{r['time_seconds']}s response time</div>
  <div style="font-size:2rem;font-weight:800;color:{r['color']};margin-top:8px">{total_findings}</div>
  <div style="font-size:0.8rem;color:#94A3B8">findings detected</div>
  <hr style="margin:8px 0;border-color:#1E293B"/>
  <div style="font-size:0.85rem;color:#E2E8F0">
    🔴 Critical: <b>{crit}</b> &nbsp; 🟠 High: <b>{high}</b>
  </div>
</div>
""",
                    unsafe_allow_html=True,
                )

        st.divider()

        for r in all_results:
            with st.expander(f"**{r['model_name']}** — {len(r['findings'])} finding(s)", expanded=True):
                if not r["findings"]:
                    st.info("No vulnerabilities detected.")
                else:
                    for f in r["findings"]:
                        color = SEVERITY_COLORS.get(f.severity, "#64748B")
                        line_badge = (
                            f"<span style='margin-left:auto;font-family:monospace;font-size:0.8rem;color:#94A3B8'>"
                            f"Line {f.line}</span>"
                            if f.line
                            else ""
                        )
                        st.markdown(
                            f"""
<div style="border:1px solid {color}44;border-left:4px solid {color};
     background:#131A2A;border-radius:6px;padding:0.75rem 1rem;margin-bottom:0.6rem">
  <div style="display:flex;align-items:center;gap:8px">
    <span style="background:{color}25;color:{color};font-size:0.75rem;font-weight:700;
        font-family:monospace;padding:2px 8px;border-radius:4px">{f.severity.upper()}</span>
    <span style="font-weight:600">{f.title}</span>
    {"<span style='margin-left:auto;font-family:monospace;font-size:0.8rem;color:#64748B'>Line " + str(f.line) + "</span>" if f.line else ""}
  </div>
  <div style="margin-top:6px;font-size:0.9rem;color:#334155">{f.description}</div>
  <div style="margin-top:4px;font-size:0.85rem;color:#64748B">
    <b>Fix:</b> {f.recommendation}
  </div>
</div>
""", unsafe_allow_html=True)
        
                st.caption(f"Raw response time: {r['time_seconds']}s")
        
        st.divider()
        
        # Raw responses
        for r in all_results:
            with st.expander(f"Raw response — {r['model_name']}"):
                st.code(r["raw_response"], language="text")