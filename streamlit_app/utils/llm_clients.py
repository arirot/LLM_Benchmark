"""
llm_clients.py
Wrappers for each LLM provider API.
Set the corresponding environment variables in .env or Streamlit Secrets before using.
"""

import os
import time

# Load env vars from .env if running locally
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass  # dotenv optional; Streamlit Cloud uses st.secrets instead


AUDIT_PROMPT_TEMPLATE = """You are a senior smart contract security auditor specializing in Solidity and EVM-compatible blockchains.

Audit the following Solidity contract for security vulnerabilities. For each finding, provide:
1. Vulnerability name
2. Severity: critical / high / medium / low
3. Affected line number (approximate)
4. Brief description (1-2 sentences)
5. Recommended fix (1-2 sentences)

Format each finding as:
FINDING: <name>
SEVERITY: <level>
LINE: <number>
DESCRIPTION: <text>
FIX: <text>
---

Contract to audit:
```solidity
{contract_code}
```

Provide only genuine findings. Do not hallucinate vulnerabilities that are not present.
This is a defensive static code review for educational security hardening purposes. Do not provide any other commentary or unrelated information."""


# ---------------------------------------------------------------------------
# Generic OpenAI-Compatible Helper (OpenRouter, OpenCode Zen, GitHub Models)
# ---------------------------------------------------------------------------


def _audit_openai_compatible(
    contract_code: str,
    *,
    model_id: str,
    api_model: str,
    model_name: str,
    color: str,
    base_url: str,
    env_key: str,
    signup_url: str,
) -> dict:
    """Shared client wrapper for OpenAI-compatible inference endpoints."""
    try:
        import openai
    except ImportError as exc:
        raise ImportError("Run: pip install openai>=1.30.0") from exc

    api_key = os.getenv(env_key) or _get_streamlit_secret(env_key)
    if not api_key:
        raise ValueError(f"{env_key} is not set. Get your key at {signup_url}")

    client = openai.OpenAI(base_url=base_url, api_key=api_key)
    prompt = AUDIT_PROMPT_TEMPLATE.format(contract_code=contract_code)

    start = time.time()
    response = client.chat.completions.create(
        model=api_model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=2000,
        temperature=0.1,
        extra_headers={
            "HTTP-Referer": "https://github.com",
            "X-Title": "SC Audit Studio",
        },        
    )
    elapsed = time.time() - start

    if isinstance(response, str):
        raise TypeError(f"Unexpected non-JSON response from {base_url}: {response[:200]}")
    text = response.choices[0].message.content or ""

    return {
        "model_id": model_id,
        "model_name": model_name,
        "color": color,
        "raw_response": text,
        "time_seconds": round(elapsed, 2),
        "input_tokens": response.usage.prompt_tokens if response.usage else None,
        "output_tokens": response.usage.completion_tokens if response.usage else None,
    }


# ---------------------------------------------------------------------------
# Free Tier Models — OpenRouter (All unlocked with OPENROUTER_API_KEY)
# ---------------------------------------------------------------------------


def audit_with_openrouter_nemotron(contract_code: str) -> dict:
    """Run audit using NVIDIA Nemotron 3 Ultra (Free on OpenRouter)."""
    return _audit_openai_compatible(
        contract_code,
        model_id="openrouter-nemotron",
        api_model="nvidia/nemotron-3-ultra-550b-a55b:free",
        model_name="Nemotron 3 Ultra (OpenRouter Free)",
        color="#76B900",
        base_url="https://openrouter.ai" + "/api/v1",
        env_key="OPENROUTER_API_KEY",
        signup_url="https://openrouter.ai",
    )


def audit_with_openrouter_auto(contract_code: str) -> dict:
    """Run audit using NVIDIA Nemotron 3.5 Lightning (Free on OpenRouter)."""
    return _audit_openai_compatible(
        contract_code,
        model_id="openrouter-free",
        api_model="nvidia/nemotron-3.5-lightning:free",
        model_name="Nemotron 3.5 Lightning (OpenRouter Free)",
        color="#00F5D4",
        base_url="https://openrouter.ai" + "/api/v1",
        env_key="OPENROUTER_API_KEY",
        signup_url="https://openrouter.ai",
    )


def audit_with_zen_mimo(contract_code: str) -> dict:
    """Run audit using OpenRouter Free Auto-Router (Free on OpenRouter)."""
    return _audit_openai_compatible(
        contract_code,
        model_id="zen-mimo",
        api_model="openrouter/free",
        model_name="OpenRouter Free Auto-Router (OpenRouter Free)",
        color="#FF6900",
        base_url="https://openrouter.ai" + "/api/v1",
        env_key="OPENROUTER_API_KEY",
        signup_url="https://openrouter.ai",
    )


def audit_with_zen_nemotron(contract_code: str) -> dict:
    """Run audit using Particle-1 Software Engineering Model (Free on OpenRouter)."""
    return _audit_openai_compatible(
        contract_code,
        model_id="zen-nemotron",
        api_model="particle-ai/particle-1:free",
        model_name="Particle-1 Coder (OpenRouter Free)",
        color="#14B8A6",
        base_url="https://openrouter.ai" + "/api/v1",
        env_key="OPENROUTER_API_KEY",
        signup_url="https://openrouter.ai",
    )


# ---------------------------------------------------------------------------
# Frontier Providers — OpenAI, Anthropic, Google, GitHub Models
# ---------------------------------------------------------------------------


def audit_with_gpt4(contract_code: str) -> dict:
    """Run a vulnerability audit using GPT-4o (OpenAI)."""
    return _audit_openai_compatible(
        contract_code,
        model_id="gpt-4",
        api_model="gpt-4o",
        model_name="GPT-4o (OpenAI)",
        color="#10A37F",
        base_url="https://openai.com",
        env_key="OPENAI_API_KEY",
        signup_url="https://openai.com",
    )


def audit_with_claude(contract_code: str) -> dict:
    """Run a vulnerability audit using Claude 3.5 Sonnet (Anthropic)."""
    try:
        import anthropic
    except ImportError as exc:
        raise ImportError("Run: pip install anthropic>=0.28.0") from exc

    api_key = os.getenv("ANTHROPIC_API_KEY") or _get_streamlit_secret("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError(
            "ANTHROPIC_API_KEY is not set. Get your key at https://anthropic.com"
        )

    client = anthropic.Anthropic(api_key=api_key)
    prompt = AUDIT_PROMPT_TEMPLATE.format(contract_code=contract_code)

    start = time.time()
    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )
    elapsed = time.time() - start
    text = message.content[0].text if message.content else ""

    return {
        "model_id": "claude",
        "model_name": "Claude 3.5 Sonnet",
        "color": "#D97706",
        "raw_response": text,
        "time_seconds": round(elapsed, 2),
        "input_tokens": message.usage.input_tokens if message.usage else None,
        "output_tokens": message.usage.output_tokens if message.usage else None,
    }


def audit_with_gemini(contract_code: str) -> dict:
    """Run a vulnerability audit using Google AI Studio Free Tier with automatic fallback."""
    try:
        from google import genai
    except ImportError as exc:
        raise ImportError("Run: pip install google-genai>=1.55.0") from exc

    api_key = os.getenv("GOOGLE_API_KEY") or _get_streamlit_secret("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError(
            "GOOGLE_API_KEY is not set. Get your key at https://google.com"
        )

    client = genai.Client(api_key=api_key)
    prompt = AUDIT_PROMPT_TEMPLATE.format(contract_code=contract_code)

    # Priority order of free-tier Google AI Studio models
    candidate_models = [
        "gemini-4-hydrogen",
        "gemini-3.8-flash",
        "gemini-3.5-flash-lite",
    ]

    last_exc = None
    for model_slug in candidate_models:
        try:
            start = time.time()
            interaction = client.interactions.create(
                model=model_slug,
                input=prompt,
            )
            elapsed = time.time() - start

            text = ""
            if getattr(interaction, "outputs", None):
                text_blocks = [
                    o.text
                    for o in interaction.outputs
                    if getattr(o, "type", "") == "text" and getattr(o, "text", None)
                ]
                text = "\n".join(text_blocks)

            return {
                "model_id": "gemini",
                "model_name": f"Gemini ({model_slug})",
                "color": "#3B82F6",
                "raw_response": text,
                "time_seconds": round(elapsed, 2),
                "input_tokens": None,
                "output_tokens": None,
            }
        except Exception as exc:
            last_exc = exc
            if "service_unavailable" in str(exc).lower() or "503" in str(exc):
                continue
            raise

    raise RuntimeError(f"All Gemini free-tier models temporarily unavailable: {last_exc}")




def audit_with_copilot(contract_code: str) -> dict:
    """Run a vulnerability audit using GitHub Models (GPT-4o via GITHUB_TOKEN)."""
    endpoint = os.getenv("GITHUB_COPILOT_ENDPOINT", "https://github.ai")
    return _audit_openai_compatible(
        contract_code,
        model_id="copilot",
        api_model="openai/gpt-4o",
        model_name="GitHub Models (GPT-4o)",
        color="#8B5CF6",
        base_url=endpoint,
        env_key="GITHUB_TOKEN",
        signup_url="https://github.com",
    )


# ---------------------------------------------------------------------------
# Helpers & Model Registry
# ---------------------------------------------------------------------------


def _get_streamlit_secret(key: str) -> str | None:
    """Safely read from st.secrets (Streamlit Cloud) without hard-failing."""
    try:
        import streamlit as st

        return st.secrets.get(key)
    except (FileNotFoundError, KeyError, RuntimeError):
        return None


def get_available_models() -> list[str]:
    """Return model IDs whose API keys are currently configured."""
    available = []
    if os.getenv("OPENROUTER_API_KEY") or _get_streamlit_secret("OPENROUTER_API_KEY"):
        available.extend(["openrouter-nemotron", "openrouter-free"])
    if os.getenv("OPENCODE_API_KEY") or _get_streamlit_secret("OPENCODE_API_KEY"):
        available.extend(["zen-mimo", "zen-nemotron"])
    if os.getenv("OPENAI_API_KEY") or _get_streamlit_secret("OPENAI_API_KEY"):
        available.append("gpt-4")
    if os.getenv("ANTHROPIC_API_KEY") or _get_streamlit_secret("ANTHROPIC_API_KEY"):
        available.append("claude")
    if os.getenv("GOOGLE_API_KEY") or _get_streamlit_secret("GOOGLE_API_KEY"):
        available.append("gemini")
    if os.getenv("GITHUB_TOKEN") or _get_streamlit_secret("GITHUB_TOKEN"):
        available.append("copilot")
    return available


MODEL_AUDIT_FN = {
    "openrouter-nemotron": audit_with_openrouter_nemotron,
    "openrouter-free": audit_with_openrouter_auto,
    "zen-mimo": audit_with_zen_mimo,
    "zen-nemotron": audit_with_zen_nemotron,
    "gpt-4":   audit_with_gpt4,
    "claude":  audit_with_claude,
    "gemini":  audit_with_gemini,
    "copilot": audit_with_copilot,
}
