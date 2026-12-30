import json
import logging
from typing import Any, Dict
from fastapi import HTTPException, status

from .openai_service import parse_ai_json, require_ai_client

logger = logging.getLogger(__name__)


def evaluate_visa_readiness_ai(
    country: str,
    academic: int,
    financial: int,
    document: int,
    travel: int,
    interview: int,
) -> Dict[str, Any]:
    """Evaluates student visa readiness metrics against country rules via live AI."""
    ai_client = require_ai_client("AI Visa Readiness Coach")

    system_prompt = """You are an expert immigration officer and student visa consultant.
Evaluate the student's readiness scores (each out of 100) and target country. Return raw JSON (no markdown fences) with these exact fields:
- "overall_score": integer (0 to 100)
- "risk_level": string ("Low", "Medium", or "High")
- "critical_issues": array of strings
- "suggested_improvements": array of strings
- "estimated_approval_confidence": integer (0 to 100)
"""
    prompt = f"""Target Study Country: {country}
READINESS CATEGORY SCORES (out of 100):
- Academic Preparedness: {academic}
- Financial Soundness: {financial}
- Document Verifications: {document}
- Travel/Bio readiness: {travel}
- Interview confidence: {interview}
"""

    try:
        logger.info(f"Evaluating Visa Readiness via AI for {country}.")
        response = ai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content
        if not content:
            raise ValueError("Empty response received from AI Visa Readiness service.")
        return parse_ai_json(content)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI Visa Readiness evaluation failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI Visa Readiness evaluation failed: {str(e)}",
        )


def analyze_visa_interview_answer_ai(
    country: str,
    question: str,
    student_answer: str,
) -> Dict[str, Any]:
    """Evaluates a student's mock visa interview answer using live AI."""
    ai_client = require_ai_client("AI Visa Interview Coach")

    system_prompt = f"""You are an expert visa officer conducting student visa interviews for {country}.
Evaluate the student's answer and return raw JSON (no markdown fences) containing:
- "feedback": string
- "score": integer (0 to 100)
- "rating": string ("Excellent", "Good", "Needs Improvement", or "Critical Risk")
- "suggestions": string
"""
    prompt = f"""Target Country: {country}
Visa Question: {question}
Student's Answer: {student_answer}
"""

    try:
        logger.info(f"Analyzing Visa Interview response via AI for {country}.")
        response = ai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=0.4,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content
        if not content:
            raise ValueError("Empty response received from AI Visa Interview Coach.")
        return parse_ai_json(content)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI Visa Interview critique failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI Visa Interview critique failed: {str(e)}",
        )
