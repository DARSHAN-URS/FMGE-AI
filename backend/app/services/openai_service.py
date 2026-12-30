import json
import logging
import os
import re
from typing import Any, List, Optional
import openai
import replicate
from fastapi import HTTPException, status

from ..config import settings
from ..prompts.eligibility_prompts import SYSTEM_PROMPT, format_eligibility_prompt
from ..schemas import AIResultEvaluation

logger = logging.getLogger(__name__)


class ReplicateOpenAIMock:
    """Thin adapter exposing OpenAI-style chat.completions.create over Replicate's Llama-3 API."""

    def __init__(self, api_key: str):
        if api_key:
            os.environ["REPLICATE_API_TOKEN"] = api_key

        class ChatCompletions:
            def create(self, model, messages, **kwargs):
                system_prompt = ""
                user_prompt = ""
                for msg in messages:
                    role = msg.get("role") if isinstance(msg, dict) else getattr(msg, "role", "")
                    content = msg.get("content") if isinstance(msg, dict) else getattr(msg, "content", "")
                    if isinstance(content, list):
                        text_parts = [
                            p.get("text", "")
                            for p in content
                            if isinstance(p, dict) and p.get("type") == "text"
                        ]
                        content = "\n".join(text_parts)
                    if role == "system":
                        system_prompt = content or ""
                    elif role == "user":
                        user_prompt = content or ""

                if isinstance(kwargs.get("response_format"), dict) and kwargs["response_format"].get("type") == "json_object":
                    system_prompt = (
                        f"{system_prompt}\n"
                        "Respond strictly with a single valid JSON object only, with no markdown code fences or commentary."
                    ).strip()

                rep_input = {
                    "prompt": user_prompt,
                    "system_prompt": system_prompt,
                    "temperature": kwargs.get("temperature", 0.2),
                }
                if kwargs.get("max_tokens"):
                    rep_input["max_tokens"] = kwargs["max_tokens"]

                output = replicate.run(
                    "meta/meta-llama-3-70b-instruct",
                    input=rep_input,
                )
                content = "".join(output)

                class Message:
                    def __init__(self, text: str):
                        self.content = text

                class Choice:
                    def __init__(self, text: str):
                        self.message = Message(text)

                class Response:
                    def __init__(self, text: str):
                        self.choices = [Choice(text)]

                return Response(content)

        class Chat:
            def __init__(self):
                self.completions = ChatCompletions()

        self.chat = Chat()


def parse_ai_json(raw_text: str) -> Any:
    """Strips optional markdown code fences or surrounding prose and parses a JSON payload."""
    cleaned = (raw_text or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned.strip())
    except json.JSONDecodeError:
        # Handle models (e.g. Llama-3 on Replicate) that prepend prose or embed ```json blocks
        fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", raw_text or "", flags=re.IGNORECASE)
        if fenced:
            return json.loads(fenced.group(1).strip())
        for open_ch, close_ch in (("{", "}"), ("[", "]")):
            start = cleaned.find(open_ch)
            end = cleaned.rfind(close_ch)
            if start != -1 and end > start:
                return json.loads(cleaned[start : end + 1])
        raise


def get_ai_client():
    """Returns a configured OpenAI or Replicate client, or None if no AI key is present."""
    api_key = (settings.openai_api_key or os.getenv("OPENAI_API_KEY") or "").strip()
    rep_token = (settings.replicate_api_token or os.getenv("REPLICATE_API_TOKEN") or "").strip()

    if api_key.startswith("sk-"):
        return openai.OpenAI(api_key=api_key)
    if rep_token:
        return ReplicateOpenAIMock(api_key=rep_token)
    if api_key:
        return ReplicateOpenAIMock(api_key=api_key)
    return None


def require_ai_client(service_name: str = "AI service"):
    """Returns the configured AI client or raises HTTP 503 if unconfigured."""
    ai_client = get_ai_client()
    if not ai_client:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{service_name} is not configured on the server.",
        )
    return ai_client


client = get_ai_client()
if not client:
    logger.warning("Neither OPENAI_API_KEY nor REPLICATE_API_TOKEN configured in settings.")


def evaluate_student_profile(
    profile_dict: dict,
    allowed_countries: Optional[List[str]] = None,
) -> AIResultEvaluation:
    """
    Sends the student profile details to the configured AI model and returns a structured evaluation.
    Fails explicitly with HTTP 503/502 if unconfigured or upstream fails.
    """
    ai_client = require_ai_client("AI profile evaluation service")

    user_prompt = format_eligibility_prompt(profile_dict)
    if allowed_countries:
        user_prompt += (
            "\n\nCRITICAL SYSTEM FILTER CONSTRAINT: You are ONLY allowed to recommend "
            f"universities and countries from the following list: {', '.join(allowed_countries)}. "
            "DO NOT output any recommendations outside this list."
        )

    try:
        logger.info("Calling AI API for student profile evaluation...")
        response = ai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            timeout=20.0,
        )
        content = response.choices[0].message.content
        raw_evaluation = parse_ai_json(content)
        return AIResultEvaluation(**raw_evaluation)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI profile evaluation failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI service request failed: {str(e)}",
        )
