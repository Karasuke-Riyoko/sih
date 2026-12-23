"""
Optional LLM provider abstraction.

The platform is designed so that *nothing breaks* when no LLM is configured: every
LLM-backed feature has a deterministic local NLP fallback. Set the environment
variables below to switch the intelligent assessment engine and the virtual assistant
from local generation to a hosted LLM.

    LLM_PROVIDER = openai | anthropic | gemini | none      (default: none)
    LLM_API_KEY  = <key>
    LLM_MODEL    = <model id>        (sensible per-provider default if unset)
    LLM_BASE_URL = <override>        (for a departmental / on-prem gateway, e.g. Bhashini
                                      or an internally hosted open-weights model)

Only the Python standard library is used for transport, so there is no extra dependency
and no vendor SDK to keep updated.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

_DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-20241022",
    "gemini": "gemini-1.5-flash",
}


def provider() -> str:
    return (os.environ.get("LLM_PROVIDER") or "none").strip().lower()


def api_key() -> str:
    return (os.environ.get("LLM_API_KEY") or "").strip()


def model() -> str:
    return os.environ.get("LLM_MODEL") or _DEFAULT_MODELS.get(provider(), "")


def available() -> bool:
    return provider() in _DEFAULT_MODELS and bool(api_key())


def status() -> dict:
    return {
        "enabled": available(),
        "provider": provider() if available() else "local-nlp",
        "model": model() if available() else "tfidf-lsa + rule-based NLG",
        "note": ("Hosted LLM configured." if available() else
                 "No LLM configured - running the deterministic local NLP engine. "
                 "Set LLM_PROVIDER and LLM_API_KEY to enable LLM generation."),
    }


def _post(url, payload, headers, timeout=45):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def complete(prompt: str, system: str = "", max_tokens: int = 1800,
             temperature: float = 0.3) -> str:
    """Return model text, or raise RuntimeError. Callers must have a fallback."""
    if not available():
        raise RuntimeError("No LLM provider configured")

    p, key, mdl = provider(), api_key(), model()
    base = os.environ.get("LLM_BASE_URL")

    try:
        if p == "openai":
            url = (base or "https://api.openai.com/v1") + "/chat/completions"
            msgs = ([{"role": "system", "content": system}] if system else []) + \
                   [{"role": "user", "content": prompt}]
            data = _post(url, {"model": mdl, "messages": msgs,
                               "max_tokens": max_tokens, "temperature": temperature},
                         {"Authorization": f"Bearer {key}"})
            return data["choices"][0]["message"]["content"]

        if p == "anthropic":
            url = (base or "https://api.anthropic.com/v1") + "/messages"
            payload = {"model": mdl, "max_tokens": max_tokens,
                       "temperature": temperature,
                       "messages": [{"role": "user", "content": prompt}]}
            if system:
                payload["system"] = system
            data = _post(url, payload,
                         {"x-api-key": key, "anthropic-version": "2023-06-01"})
            return "".join(b.get("text", "") for b in data.get("content", []))

        if p == "gemini":
            url = ((base or "https://generativelanguage.googleapis.com/v1beta")
                   + f"/models/{mdl}:generateContent?key={key}")
            payload = {"contents": [{"parts": [{"text": (system + "\n\n" + prompt).strip()}]}],
                       "generationConfig": {"maxOutputTokens": max_tokens,
                                            "temperature": temperature}}
            data = _post(url, payload, {})
            return data["candidates"][0]["content"]["parts"][0]["text"]

    except (urllib.error.URLError, KeyError, IndexError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"LLM call failed: {exc}") from exc

    raise RuntimeError(f"Unsupported provider {p!r}")


def complete_json(prompt: str, system: str = "", **kw):
    """Call the model and parse the first JSON object/array in the reply."""
    text = complete(prompt, system=system, **kw)
    start = min([i for i in (text.find("["), text.find("{")) if i >= 0] or [-1])
    if start < 0:
        raise RuntimeError("No JSON found in model reply")
    end = max(text.rfind("]"), text.rfind("}"))
    return json.loads(text[start:end + 1])
