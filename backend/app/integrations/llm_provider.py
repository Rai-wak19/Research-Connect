import json
import logging
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import httpx

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class LLMUnavailableError(Exception):
    """Raised when no LLM provider is configured."""


class LLMRequestError(Exception):
    """Raised when an external LLM provider returns an error or times out."""


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str


def _extract_json_block(text: str) -> Dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise


class LLMProvider:
    """Configurable LLM provider abstraction supporting hosted and local dev backends."""

    OPENAI_COMPATIBLE_URLS = {
        "openai": "https://api.openai.com/v1/chat/completions",
        "groq": "https://api.groq.com/openai/v1/chat/completions",
        "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    }

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()

    @property
    def provider_name(self) -> str:
        return (self.settings.LLM_PROVIDER or "none").lower().strip()

    @property
    def model_name(self) -> str:
        return self.settings.LLM_MODEL or "unconfigured"

    def is_available(self) -> bool:
        return self.settings.is_llm_configured

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1800,
    ) -> LLMResponse:
        if not self.is_available():
            raise LLMUnavailableError(
                "No LLM provider is configured. Set LLM_PROVIDER and LLM_API_KEY in backend environment variables."
            )

        provider = self.provider_name
        if provider in self.OPENAI_COMPATIBLE_URLS or provider == "openai_compatible":
            return await self._call_openai_compatible(
                provider, system_prompt, user_prompt, temperature, max_tokens
            )
        if provider == "gemini":
            return await self._call_gemini(system_prompt, user_prompt, temperature, max_tokens)
        if provider == "huggingface":
            return await self._call_huggingface(system_prompt, user_prompt, temperature, max_tokens)
        if provider == "ollama":
            return await self._call_ollama(system_prompt, user_prompt, temperature, max_tokens)

        raise LLMUnavailableError(f"Unsupported LLM_PROVIDER '{provider}'.")

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        max_tokens: int = 2200,
    ) -> tuple[Dict[str, Any], str, str]:
        resp = await self.generate(
            system_prompt=system_prompt + "\nReturn valid JSON only without markdown commentary.",
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        try:
            parsed = _extract_json_block(resp.content)
        except Exception as exc:
            logger.warning("LLM JSON parsing failed: %s", type(exc).__name__)
            raise LLMRequestError("AI provider returned a non-JSON response.")
        return parsed, resp.provider, resp.model

    async def _call_openai_compatible(
        self,
        provider: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> LLMResponse:
        url = self.settings.LLM_BASE_URL.strip() or self.OPENAI_COMPATIBLE_URLS.get(provider, "")
        if not url:
            raise LLMUnavailableError("LLM_BASE_URL is required for openai_compatible provider.")
        if not url.endswith("/chat/completions"):
            url = url.rstrip("/") + "/chat/completions"

        headers = {
            "Authorization": f"Bearer {self.settings.LLM_API_KEY}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        try:
            async with httpx.AsyncClient(timeout=self.settings.LLM_TIMEOUT_SECONDS) as client:
                resp = await client.post(url, headers=headers, json=body)
            if resp.status_code == 429:
                raise LLMRequestError("AI provider rate limit exceeded. Please try again shortly.")
            if resp.status_code >= 400:
                logger.warning("LLM provider %s HTTP %s", provider, resp.status_code)
                raise LLMRequestError(f"AI provider error (HTTP {resp.status_code}).")
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            return LLMResponse(content=content, provider=provider, model=self.model_name)
        except httpx.TimeoutException:
            raise LLMRequestError("AI provider request timed out.")
        except httpx.HTTPError as exc:
            raise LLMRequestError(f"AI provider network error: {type(exc).__name__}")

    async def _call_gemini(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> LLMResponse:
        model = self.model_name or "gemini-2.5-flash"
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            f"?key={self.settings.LLM_API_KEY}"
        )
        body = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        try:
            async with httpx.AsyncClient(timeout=self.settings.LLM_TIMEOUT_SECONDS) as client:
                resp = await client.post(url, json=body)
            if resp.status_code == 429:
                raise LLMRequestError("Gemini rate limit exceeded. Please try again shortly.")
            if resp.status_code >= 400:
                err_msg = ""
                try:
                    err_msg = (resp.json().get("error") or {}).get("message", "")
                except Exception:
                    pass
                detail = f": {err_msg}" if err_msg else ""
                raise LLMRequestError(f"Gemini API error (HTTP {resp.status_code}){detail}")
            data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                raise LLMRequestError("Gemini returned no candidates.")
            parts = candidates[0].get("content", {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts)
            return LLMResponse(content=text, provider="gemini", model=model)
        except httpx.TimeoutException:
            raise LLMRequestError("Gemini request timed out.")
        except httpx.HTTPError as exc:
            raise LLMRequestError(f"Gemini network error: {type(exc).__name__}")

    async def _call_huggingface(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> LLMResponse:
        model = self.model_name or "Qwen/Qwen2.5-7B-Instruct"
        url = self.settings.LLM_BASE_URL.strip() or "https://router.huggingface.co/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.LLM_API_KEY}",
            "Content-Type": "application/json",
        }
        body = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        try:
            async with httpx.AsyncClient(timeout=self.settings.LLM_TIMEOUT_SECONDS) as client:
                resp = await client.post(url, headers=headers, json=body)
            if resp.status_code == 429:
                raise LLMRequestError("Hugging Face rate limit exceeded.")
            if resp.status_code >= 400:
                raise LLMRequestError(f"Hugging Face inference error (HTTP {resp.status_code}).")
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            return LLMResponse(content=content, provider="huggingface", model=model)
        except httpx.TimeoutException:
            raise LLMRequestError("Hugging Face request timed out.")
        except httpx.HTTPError as exc:
            raise LLMRequestError(f"Hugging Face network error: {type(exc).__name__}")

    async def _call_ollama(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> LLMResponse:
        base = (self.settings.LLM_BASE_URL or "http://localhost:11434").rstrip("/")
        url = f"{base}/api/chat"
        body = {
            "model": self.model_name or "llama3.1",
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=self.settings.LLM_TIMEOUT_SECONDS) as client:
                resp = await client.post(url, json=body)
            if resp.status_code >= 400:
                raise LLMRequestError(f"Ollama error (HTTP {resp.status_code}).")
            data = resp.json()
            content = (data.get("message") or {}).get("content", "")
            return LLMResponse(content=content, provider="ollama", model=self.model_name)
        except httpx.HTTPError as exc:
            raise LLMRequestError(f"Ollama connection error: {type(exc).__name__}")


def get_llm_provider() -> LLMProvider:
    return LLMProvider(get_settings())

