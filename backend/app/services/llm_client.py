from dataclasses import dataclass
import json
import re
from typing import Any
import httpx

from app.core.config import Settings, get_settings


class LLMConfigurationError(Exception):
    """Raised when no LLM API key or local Ollama base URL is configured."""


class LLMProviderError(Exception):
    """Raised when the upstream LLM API fails, times out, or returns invalid output."""


@dataclass
class LLMConfigResolved:
    provider: str
    api_key: str
    base_url: str
    model: str
    timeout_seconds: int


@dataclass
class LLMResponse:
    content: str
    model: str
    provider: str


DEFAULT_BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "ollama": "http://127.0.0.1:11434/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
}

DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "groq": "llama-3.3-70b-versatile",
    "openrouter": "google/gemini-2.0-flash-001",
    "ollama": "llama3.1",
    "gemini": "gemini-3.5-flash-lite",
}


def resolve_llm_config(settings: Settings | None = None) -> LLMConfigResolved:
    """Resolve active LLM provider, base URL, model, and API key from backend env."""
    cfg = settings or get_settings()
    provider = (cfg.llm_provider or "auto").strip().lower()

    api_key = (
        cfg.llm_api_key
        or cfg.gemini_api_key
        or cfg.openai_api_key
        or cfg.groq_api_key
        or cfg.openrouter_api_key
        or ""
    ).strip()

    if provider == "auto":
        if cfg.gemini_api_key.strip() or api_key.startswith("AIza"):
            provider = "gemini"
        elif cfg.groq_api_key.strip() or api_key.startswith("gsk_"):
            provider = "groq"
        elif cfg.openrouter_api_key.strip() or api_key.startswith("sk-or-"):
            provider = "openrouter"
        elif cfg.openai_api_key.strip() or api_key:
            provider = "openai"
        elif cfg.llm_base_url.strip():
            provider = "openai"
        else:
            raise LLMConfigurationError(
                "No LLM API key is configured. Set LLM_API_KEY (or GEMINI_API_KEY / OPENAI_API_KEY / GROQ_API_KEY) in backend/.env."
            )

    if provider != "ollama" and not api_key:
        raise LLMConfigurationError(
            f"Provider '{provider}' requires an API key in backend/.env (LLM_API_KEY)."
        )

    base_url = (cfg.llm_base_url or DEFAULT_BASE_URLS.get(provider, DEFAULT_BASE_URLS["openai"])).rstrip("/")
    model = (cfg.llm_model or DEFAULT_MODELS.get(provider, "gpt-4o-mini")).strip()

    return LLMConfigResolved(
        provider=provider,
        api_key=api_key,
        base_url=base_url,
        model=model,
        timeout_seconds=cfg.llm_timeout_seconds,
    )


def get_llm_status_summary(settings: Settings | None = None) -> dict[str, Any]:
    """Return safe, non-secret LLM configuration status for UI display."""
    try:
        resolved = resolve_llm_config(settings)
        return {
            "configured": True,
            "provider": resolved.provider,
            "model": resolved.model,
            "message": f"Connected via {resolved.provider} ({resolved.model})",
        }
    except LLMConfigurationError as exc:
        return {
            "configured": False,
            "provider": "unconfigured",
            "model": "",
            "message": str(exc),
        }


def parse_llm_json(raw_text: str) -> Any:
    """Parse JSON from an LLM response, stripping optional markdown code fences."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Attempt to locate outermost JSON object or array
        start_obj = cleaned.find("{")
        start_arr = cleaned.find("[")
        candidates = [idx for idx in (start_obj, start_arr) if idx != -1]
        if candidates:
            start = min(candidates)
            end = max(cleaned.rfind("}"), cleaned.rfind("]"))
            if end > start:
                try:
                    return json.loads(cleaned[start : end + 1])
                except json.JSONDecodeError as exc:
                    raise LLMProviderError("LLM returned malformed JSON payload.") from exc
        raise LLMProviderError("LLM response was not valid JSON.")


async def _call_gemini(
    resolved: LLMConfigResolved,
    messages: list[dict[str, str]],
    temperature: float,
    json_mode: bool,
) -> LLMResponse:
    system_parts = [m["content"] for m in messages if m["role"] == "system"]
    contents = []
    for m in messages:
        if m["role"] == "system":
            continue
        role = "model" if m["role"] == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": m["content"]}]})

    payload: dict[str, Any] = {
        "contents": contents,
        "generationConfig": {
            "temperature": temperature,
        },
    }
    if system_parts:
        payload["systemInstruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}
    if json_mode:
        payload["generationConfig"]["responseMimeType"] = "application/json"

    url = f"{resolved.base_url}/models/{resolved.model}:generateContent"

    try:
        async with httpx.AsyncClient(timeout=resolved.timeout_seconds) as client:
            resp = await client.post(
                url,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": resolved.api_key,
                },
                json=payload,
            )
    except httpx.TimeoutException as exc:
        raise LLMProviderError("Gemini API request timed out.") from exc
    except httpx.HTTPError as exc:
        raise LLMProviderError(f"Network error contacting Gemini API: {exc}") from exc

    if resp.status_code >= 400:
        detail = _extract_provider_error(resp)
        raise LLMProviderError(f"Gemini API error ({resp.status_code}): {detail}")

    data = resp.json()
    try:
        parts = data["candidates"][0]["content"]["parts"]
        non_thought_texts = [
            p["text"] for p in parts if isinstance(p, dict) and "text" in p and not p.get("thought")
        ]
        if non_thought_texts:
            text = "\n".join(non_thought_texts)
        else:
            text = parts[-1]["text"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMProviderError("Gemini API returned an unexpected response structure.") from exc

    return LLMResponse(content=text, model=resolved.model, provider=resolved.provider)


async def _call_openai_compatible(
    resolved: LLMConfigResolved,
    messages: list[dict[str, str]],
    temperature: float,
    json_mode: bool,
) -> LLMResponse:
    url = f"{resolved.base_url}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if resolved.api_key:
        headers["Authorization"] = f"Bearer {resolved.api_key}"

    payload: dict[str, Any] = {
        "model": resolved.model,
        "messages": messages,
        "temperature": temperature,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    try:
        async with httpx.AsyncClient(timeout=resolved.timeout_seconds) as client:
            resp = await client.post(url, headers=headers, json=payload)
    except httpx.TimeoutException as exc:
        raise LLMProviderError(f"{resolved.provider} API request timed out.") from exc
    except httpx.HTTPError as exc:
        raise LLMProviderError(f"Network error contacting {resolved.provider} API: {exc}") from exc

    if resp.status_code >= 400:
        detail = _extract_provider_error(resp)
        raise LLMProviderError(f"{resolved.provider} API error ({resp.status_code}): {detail}")

    data = resp.json()
    try:
        text = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMProviderError(f"{resolved.provider} API returned an unexpected response structure.") from exc

    return LLMResponse(content=text, model=resolved.model, provider=resolved.provider)


def _extract_provider_error(resp: httpx.Response) -> str:
    try:
        err_json = resp.json()
        if isinstance(err_json.get("error"), dict):
            return str(err_json["error"].get("message") or resp.text[:200])
        if isinstance(err_json.get("error"), str):
            return err_json["error"]
    except Exception:
        pass
    return resp.text[:200] or "Unknown upstream error"


async def generate_llm_response(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.4,
    json_mode: bool = False,
    settings: Settings | None = None,
) -> LLMResponse:
    """Invoke the configured LLM API and return the live response."""
    resolved = resolve_llm_config(settings)
    if resolved.provider == "gemini":
        return await _call_gemini(resolved, messages, temperature, json_mode)
    return await _call_openai_compatible(resolved, messages, temperature, json_mode)
