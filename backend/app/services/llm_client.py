"""Unified chat client for Groq / Anthropic / Gemini (BYOK).

Caller: backend/app/routers/intelligence.py (POST /ai/providers/validate) and
backend/app/services/report_ai.py (_try_llm_summary / enrich_report_payload).
No prior llm_client or provider SDK wrapper exists under backend/app/services/.
I/O: messages[{role,content}] in → assistant text out; validate_key → {ok,provider,sample}.
User verbatim: « Implement the plan as specified » — Client unifié Groq/Anthropic/Gemini.
"""

from __future__ import annotations

from typing import Any, Literal

import httpx

Provider = Literal["groq", "anthropic", "gemini", "freellm"]

PROVIDERS: dict[str, dict[str, str]] = {
    "groq": {
        "label": "Groq",
        # Free/dev tier: llama-3.3-70b-versatile often 404; gpt-oss-20b is current.
        "default_model": "openai/gpt-oss-20b",
        "hint": "OpenAI-compatible — clé console.groq.com",
    },
    "anthropic": {
        "label": "Anthropic (Claude)",
        "default_model": "claude-3-5-haiku-20241022",
        "hint": "Messages API — clé console.anthropic.com",
    },
    "gemini": {
        "label": "Google Gemini",
        "default_model": "gemini-2.0-flash",
        "hint": "generateContent — clé AI Studio / Cloud",
    },
    "freellm": {
        "label": "FreeLLM API",
        "default_model": "auto",
        "hint": "OpenAI-compatible local/proxy — /v1/chat/completions",
    },
}

TIMEOUT_S = 18.0


def normalize_provider(raw: str) -> Provider:
    p = (raw or "").strip().lower()
    if p in ("claude", "anthropic"):
        return "anthropic"
    if p in ("google", "gemini"):
        return "gemini"
    if p in ("groq", "grok"):  # grok typo → Groq (not xAI)
        return "groq"
    if p in ("freellm", "free-llm", "freellmapi"):
        return "freellm"
    raise ValueError(f"Provider inconnu: {raw}")


def chat(
    provider: str,
    api_key: str,
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    max_tokens: int = 220,
    base_url: str | None = None,
) -> str:
    """Return assistant text. Raises ValueError on bad provider/key/response."""
    key = (api_key or "").strip()
    if not key and normalize_provider(provider) != "freellm":
        raise ValueError("api_key vide")
    prov = normalize_provider(provider)
    meta = PROVIDERS[prov]
    use_model = model or meta["default_model"]
    if prov == "groq":
        from app.config import settings

        groq_model = model or (settings.groq_model or "").strip() or use_model
        return _chat_openai_compat(
            "https://api.groq.com/openai/v1/chat/completions",
            key,
            groq_model,
            messages,
            max_tokens,
            provider_label="groq",
        )
    if prov == "freellm":
        from app.config import settings

        root = (base_url or settings.freellm_base_url or "").rstrip("/")
        if not root:
            raise ValueError("FREELLM_BASE_URL manquant")
        if root.endswith("/chat/completions"):
            url = root
        else:
            url = f"{root}/chat/completions"
        return _chat_openai_compat(
            url,
            key or "freellm",
            model or settings.freellm_model or use_model,
            messages,
            max_tokens,
            provider_label="freellm",
        )
    if prov == "anthropic":
        return _chat_anthropic(key, use_model, messages, max_tokens)
    return _chat_gemini(key, use_model, messages, max_tokens)


def validate_key(provider: str, api_key: str) -> dict[str, Any]:
    """Minimal round-trip to prove the key works."""
    text = chat(
        provider,
        api_key,
        [
            {
                "role": "system",
                "content": "Reply with the single word OK.",
            },
            {"role": "user", "content": "ping"},
        ],
        max_tokens=8,
    )
    return {
        "ok": True,
        "provider": normalize_provider(provider),
        "sample": (text or "")[:80],
    }


def _split_system(
    messages: list[dict[str, str]],
) -> tuple[str | None, list[dict[str, str]]]:
    system: str | None = None
    rest: list[dict[str, str]] = []
    for m in messages:
        role = m.get("role") or "user"
        content = m.get("content") or ""
        if role == "system" and system is None:
            system = content
        else:
            rest.append(
                {
                    "role": role if role != "system" else "user",
                    "content": content,
                }
            )
    return system, rest


def _chat_openai_compat(
    url: str,
    api_key: str,
    model: str,
    messages: list[dict[str, str]],
    max_tokens: int,
    *,
    provider_label: str = "openai",
) -> str:
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.2,
    }
    with httpx.Client(timeout=TIMEOUT_S) as client:
        resp = client.post(
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
    if resp.status_code >= 400:
        raise ValueError(_provider_error(provider_label, resp.status_code, resp.text))
    data = resp.json()
    try:
        return str(data["choices"][0]["message"]["content"]).strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError(f"Réponse {provider_label} inattendue") from exc


def _chat_anthropic(
    api_key: str,
    model: str,
    messages: list[dict[str, str]],
    max_tokens: int,
) -> str:
    system, rest = _split_system(messages)
    body: dict[str, Any] = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [
            {
                "role": m["role"] if m["role"] in ("user", "assistant") else "user",
                "content": m["content"],
            }
            for m in rest
        ],
    }
    if system:
        body["system"] = system
    with httpx.Client(timeout=TIMEOUT_S) as client:
        resp = client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            json=body,
        )
    if resp.status_code >= 400:
        raise ValueError(_provider_error("anthropic", resp.status_code, resp.text))
    data = resp.json()
    try:
        parts = data.get("content") or []
        texts = [p.get("text", "") for p in parts if isinstance(p, dict)]
        out = "".join(texts).strip()
        if not out:
            raise KeyError("empty")
        return out
    except (KeyError, TypeError) as exc:
        raise ValueError("Réponse Anthropic inattendue") from exc


def _chat_gemini(
    api_key: str,
    model: str,
    messages: list[dict[str, str]],
    max_tokens: int,
) -> str:
    system, rest = _split_system(messages)
    contents: list[dict[str, Any]] = []
    for m in rest:
        role = "model" if m["role"] == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": m["content"]}]})
    body: dict[str, Any] = {
        "contents": contents or [{"role": "user", "parts": [{"text": "ping"}]}],
        "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.2},
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent"
    )
    with httpx.Client(timeout=TIMEOUT_S) as client:
        resp = client.post(url, params={"key": api_key}, json=body)
    if resp.status_code >= 400:
        raise ValueError(_provider_error("gemini", resp.status_code, resp.text))
    data = resp.json()
    try:
        parts = data["candidates"][0]["content"]["parts"]
        return "".join(str(p.get("text") or "") for p in parts).strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("Réponse Gemini inattendue") from exc


def chat_with_fallback(
    candidates: list[tuple[str, str]],
    messages: list[dict[str, str]],
    *,
    max_tokens: int = 220,
) -> tuple[str, str]:
    """Try providers in order; skip billing/auth failures and continue.

    Returns (provider, text). Raises ValueError if all candidates fail.
    """
    errors: list[str] = []
    for provider, api_key in candidates:
        if not provider:
            continue
        try:
            text = chat(
                provider,
                api_key,
                messages,
                max_tokens=max_tokens,
            )
            if text and text.strip():
                return provider, text.strip()
            errors.append(f"{provider}: réponse vide")
        except ValueError as exc:
            errors.append(str(exc))
            continue
    detail = " | ".join(errors[:4]) if errors else "aucun provider"
    raise ValueError(f"Tous les providers LLM ont échoué ({detail})")


def _provider_error(provider: str, status: int, body: str) -> str:
    snippet = (body or "").replace("\n", " ")[:180]
    if status == 402 or "prepayment credits are depleted" in (body or "").lower():
        return (
            f"Crédits {provider} épuisés (402). "
            "Rechargez AI Studio ou utilisez Groq / une clé BYOK."
        )
    if status in (401, 403):
        return f"Clé {provider} refusée ({status}). Vérifiez la clé."
    if status == 429:
        return f"Quota {provider} dépassé (429). Réessayez plus tard."
    return f"Erreur {provider} HTTP {status}: {snippet or 'sans détail'}"
