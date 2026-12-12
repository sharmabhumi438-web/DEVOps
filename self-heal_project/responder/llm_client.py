"""Provider-agnostic, FREE LLM client.

LLM_PROVIDER=ollama         -> local Ollama (https://ollama.com), no account, no cost
LLM_PROVIDER=github_models  -> GitHub Models free tier (uses a GitHub token with `models: read`)
LLM_PROVIDER=none           -> skip the LLM; callers fall back to rule-based analysis

`chat()` NEVER raises: on any failure it returns None so the platform degrades gracefully.
"""
import logging
import os
from typing import Optional

import requests

log = logging.getLogger("llm")

GITHUB_MODELS_URL = "https://models.github.ai/inference/chat/completions"


def provider_name() -> str:
    return os.getenv("LLM_PROVIDER", "none").strip().lower()


def chat(system: str, user: str, json_mode: bool = False, timeout: int = 90) -> Optional[str]:
    provider = provider_name()
    try:
        if provider == "ollama":
            return _ollama(system, user, json_mode, timeout)
        if provider == "github_models":
            return _github_models(system, user, json_mode, timeout)
        if provider not in ("none", ""):
            log.warning("Unknown LLM_PROVIDER=%s; skipping LLM", provider)
    except Exception as exc:  # noqa: BLE001 - deliberate: never crash the pipeline
        log.warning("LLM call failed (%s): %s", provider, exc)
    return None


def _ollama(system: str, user: str, json_mode: bool, timeout: int) -> Optional[str]:
    url = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
    payload = {
        "model": os.getenv("OLLAMA_MODEL", "llama3.2:3b"),
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "stream": False,
        "options": {"temperature": 0.1},
    }
    if json_mode:
        payload["format"] = "json"
    r = requests.post(f"{url}/api/chat", json=payload, timeout=timeout)
    r.raise_for_status()
    return r.json()["message"]["content"]


def _github_models(system: str, user: str, json_mode: bool, timeout: int) -> Optional[str]:
    token = os.getenv("GITHUB_TOKEN", "")
    if not token:
        log.warning("GITHUB_TOKEN missing; cannot call GitHub Models")
        return None
    payload = {
        "model": os.getenv("GITHUB_MODELS_MODEL", "openai/gpt-4o-mini"),
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": 0.1,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    r = requests.post(GITHUB_MODELS_URL, json=payload, headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]
