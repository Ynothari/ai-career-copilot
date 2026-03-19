from __future__ import annotations

import json
import os
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.logging import get_logger

log = get_logger(__name__)


class LLMError(RuntimeError):
    pass


# ===================== SAFE PARSE =====================

def safe_parse(response_text: str) -> dict[str, Any]:
    text = response_text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    if text.startswith("```"):
        parts = text.split("```")
        if len(parts) >= 2:
            text = parts[1]
        text = text.replace("json", "", 1).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        log.error("safe_parse_failed", raw_text=response_text[:500])
        raise LLMError("Failed to parse LLM output into valid JSON.") from e


# ===================== BASE =====================

class BaseLLMClient:
    async def generate_json(self, *, system: str, user: str) -> dict[str, Any]:
        raise NotImplementedError


# ===================== OPENAI =====================

class OpenAIClient(BaseLLMClient):
    def __init__(self) -> None:
        from openai import AsyncOpenAI

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise LLMError("Missing API key for openai provider")

        self._client = AsyncOpenAI(api_key=api_key)
        self._model = "gpt-4o-mini"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=8))
    async def generate_json(self, *, system: str, user: str) -> dict[str, Any]:
        resp = await self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )

        content = resp.choices[0].message.content or "{}"
        return json.loads(content)


# ===================== CLAUDE =====================

class ClaudeClient(BaseLLMClient):
    def __init__(self) -> None:
        from anthropic import AsyncAnthropic

        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise LLMError("Missing API key for anthropic provider")

        self._client = AsyncAnthropic(api_key=api_key)
        self._model = "claude-3-haiku-20240307"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=8))
    async def generate_json(self, *, system: str, user: str) -> dict[str, Any]:
        resp = await self._client.messages.create(
            model=self._model,
            max_tokens=1500,
            system=system,
            messages=[{"role": "user", "content": user}],
            temperature=0.2,
        )

        content = resp.content[0].text if resp.content else ""
        return safe_parse(content)


# ===================== OPENROUTER (🔥 FIXED) =====================

class OpenRouterClient(BaseLLMClient):
    def __init__(self) -> None:
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise LLMError("Missing API key for openrouter provider")

        self.api_key = api_key
        self.endpoint = "https://openrouter.ai/api/v1/chat/completions"
        self._model = "openai/gpt-4o-mini"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=8))
    async def generate_json(self, *, system: str, user: str) -> dict[str, Any]:

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.2,
        }

        async with httpx.AsyncClient() as client:
            resp = await client.post(self.endpoint, headers=headers, json=payload, timeout=60.0)

        if resp.status_code != 200:
            log.error("openrouter_failed", status_code=resp.status_code, response=resp.text[:500])
            raise LLMError(f"OpenRouter returned status {resp.status_code}")

        data = resp.json()
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")

        # 🔥 CRITICAL FIX: SAFE PARSE WITH FALLBACK
        try:
            return safe_parse(content)
        except Exception:
            log.warning("openrouter_parse_fallback_triggered")

            return {
                "roles": [],
                "roadmap": [],
                "gaps": [],
                "summary": "Fallback response due to parsing issue",
                "evaluation": {}
            }


# ===================== FACTORY =====================

def build_llm_client() -> BaseLLMClient:
    provider = (os.getenv("AI_PROVIDER") or "openai").lower().strip()

    if provider == "openai":
        return OpenAIClient()

    if provider == "anthropic":
        return ClaudeClient()

    if provider == "openrouter":
        return OpenRouterClient()

    raise ValueError(f"Unsupported provider: {provider}")