import json
import logging
from typing import Any, Dict, List
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from ..models import Scholarship
from .openai_service import parse_ai_json, require_ai_client

logger = logging.getLogger(__name__)


def evaluate_scholarship_matches_ai(db: Session, profile: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Matches student qualifications against catalog scholarships via live AI."""
    ai_client = require_ai_client("AI Scholarship Finder")

    db_scholars = db.query(Scholarship).all()
    scholar_list = [
        {
            "name": s.name,
            "provider": s.provider,
            "country": s.country,
            "university": s.university,
            "funding_amount": s.funding_amount,
            "coverage": s.coverage,
            "eligibility_criteria": s.eligibility_criteria,
            "difficulty_level": s.difficulty_level,
            "deadline": s.deadline,
            "website": s.website_placeholder,
        }
        for s in db_scholars
    ]

    system_prompt = """You are a senior global academic advisor, university scholarship evaluator, and financial aid counselor.
Match the student's profile against the provided scholarships catalog. Return raw JSON (no markdown fences) with a single root array field "matches" containing objects with these exact fields:
- "scholarship_name": string
- "provider": string
- "country": string
- "university": string
- "funding_amount": string
- "coverage": string
- "eligibility_criteria": string
- "required_documents": string
- "deadline": string
- "website": string
- "ai_match_percentage": integer (1 to 100)
- "difficulty_level": string ("High", "Medium", or "Low")
- "application_strategy": string
- "reason_for_recommendation": string
"""
    prompt = f"""STUDENT PROFILE:
{json.dumps(profile, indent=2)}

AVAILABLE SCHOLARSHIPS CATALOG:
{json.dumps(scholar_list, indent=2)}
"""

    try:
        logger.info("Matching Scholarships via AI API.")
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
            raise ValueError("Empty response received from AI Scholarship Finder.")
        res_json = parse_ai_json(content)
        return res_json.get("matches", [])
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI Scholarship matching failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI Scholarship matching failed: {str(e)}",
        )


def evaluate_funding_planner_ai(profile: Dict[str, Any], planner: Dict[str, Any]) -> Dict[str, Any]:
    """Generates a structured funding plan and recommendations via live AI."""
    ai_client = require_ai_client("AI Funding Planner")

    system_prompt = """You are a student financial aid officer and study abroad budget planner.
Return raw JSON (no markdown fences) containing:
- "suggested_plan": string
- "financial_readiness_score": integer (0 to 100)
- "recommendations": array of strings
"""
    prompt = f"""STUDENT BUDGET TARGETS:
{json.dumps(planner, indent=2)}
"""

    try:
        logger.info("Generating AI Funding roadmap advice.")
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
            raise ValueError("Empty response received from AI Funding Planner.")
        return parse_ai_json(content)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI Funding Planner failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI Funding Planner failed: {str(e)}",
        )
