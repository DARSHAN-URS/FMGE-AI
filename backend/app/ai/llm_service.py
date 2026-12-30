from datetime import datetime
import logging
import os
from typing import Any, Dict, Optional
import httpx
from fastapi import HTTPException, status

from ..config import settings
from ..services.openai_service import get_ai_client

logger = logging.getLogger(__name__)


class SharedAIService:
    """Unified AI Engine supporting OpenAI, Replicate, Gemini, and Anthropic across Aura Routes, NursePass, and FMGE AI."""

    def __init__(self):
        self.default_provider = (
            settings.default_ai_provider
            or os.getenv("DEFAULT_AI_PROVIDER")
            or "openai"
        ).lower()
        self.default_model = (
            settings.default_ai_model
            or os.getenv("DEFAULT_AI_MODEL")
            or "gpt-4o-mini"
        )

    async def generate_completion(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        application_type: str = "AURA",
        provider: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        response_json: bool = False,
    ) -> Dict[str, Any]:
        """Generates a real AI completion and raises HTTP 503/502 on missing config or provider errors."""
        selected_provider = (provider or self.default_provider).lower()
        sys_text = system_prompt or "You are an expert clinical and academic AI assistant."

        if selected_provider == "google" or (selected_provider == "auto" and settings.gemini_api_key):
            gemini_key = (settings.gemini_api_key or os.getenv("GEMINI_API_KEY") or "").strip()
            if not gemini_key:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Gemini API key is not configured on the server.",
                )
            model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
            body: Dict[str, Any] = {
                "system_instruction": {"parts": [{"text": sys_text}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
            }
            if response_json:
                body["generationConfig"]["responseMimeType"] = "application/json"

            async with httpx.AsyncClient(timeout=30.0) as http:
                resp = await http.post(url, json=body)
            if resp.status_code >= 400:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Gemini API error ({resp.status_code}): {resp.text[:250]}",
                )
            data = resp.json()
            text = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
            )
            usage = data.get("usageMetadata", {})
            return {
                "application_type": application_type,
                "provider": "google",
                "model": model,
                "completion": text,
                "prompt_tokens": usage.get("promptTokenCount", 0),
                "completion_tokens": usage.get("candidatesTokenCount", 0),
                "timestamp": datetime.utcnow().isoformat(),
            }

        if selected_provider == "anthropic":
            anth_key = (settings.anthropic_api_key or os.getenv("ANTHROPIC_API_KEY") or "").strip()
            if not anth_key:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Anthropic API key is not configured on the server.",
                )
            model = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")
            async with httpx.AsyncClient(timeout=30.0) as http:
                resp = await http.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": anth_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": model,
                        "max_tokens": max_tokens,
                        "temperature": temperature,
                        "system": sys_text,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
            if resp.status_code >= 400:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Anthropic API error ({resp.status_code}): {resp.text[:250]}",
                )
            data = resp.json()
            text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
            usage = data.get("usage", {})
            return {
                "application_type": application_type,
                "provider": "anthropic",
                "model": model,
                "completion": text,
                "prompt_tokens": usage.get("input_tokens", 0),
                "completion_tokens": usage.get("output_tokens", 0),
                "timestamp": datetime.utcnow().isoformat(),
            }

        # OpenAI / Replicate path
        ai_client = get_ai_client()
        if not ai_client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI provider is not configured on the server. Configure OPENAI_API_KEY, REPLICATE_API_TOKEN, GEMINI_API_KEY, or ANTHROPIC_API_KEY.",
            )

        kwargs: Dict[str, Any] = {
            "model": self.default_model if self.default_model != "gpt-4o" else "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": sys_text},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_json:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = ai_client.chat.completions.create(**kwargs)
            completion = response.choices[0].message.content or ""
            usage = getattr(response, "usage", None)
            return {
                "application_type": application_type,
                "provider": selected_provider,
                "model": kwargs["model"],
                "completion": completion.strip(),
                "prompt_tokens": getattr(usage, "prompt_tokens", 0) if usage else 0,
                "completion_tokens": getattr(usage, "completion_tokens", 0) if usage else 0,
                "timestamp": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.error(f"SharedAIService completion error ({application_type}): {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"AI request failed: {str(e)}",
            )


shared_ai_service = SharedAIService()
