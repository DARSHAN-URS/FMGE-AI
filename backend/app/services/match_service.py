import json
import logging
from typing import Any, Dict, List
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from ..models import IndianCollege, MBBSUniversity, University
from .openai_service import parse_ai_json, require_ai_client

logger = logging.getLogger(__name__)


def _query_matcher_ai(system_prompt: str, prompt: str, service_label: str) -> List[Dict[str, Any]]:
    ai_client = require_ai_client(service_label)
    try:
        logger.info(f"Querying AI for {service_label}...")
        response = ai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=0.4,
            max_tokens=3000,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content
        if not content:
            raise ValueError("AI service returned an empty response.")
        res_json = parse_ai_json(content)
        return res_json.get("recommendations", [])
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"{service_label} failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{service_label} failed: {str(e)}",
        )


def evaluate_university_matches_ai(db: Session, profile: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Matches and ranks catalog universities against the student's profile using live AI."""
    db_unis = db.query(University).all()
    uni_list = [
        {
            "name": u.name,
            "country": u.country,
            "world_ranking": u.world_ranking,
            "tuition_fee_range": u.tuition_fee_range,
            "average_living_cost": u.average_living_cost,
            "admission_rate": u.admission_rate,
        }
        for u in db_unis
    ]

    system_prompt = """You are an expert global education consultant, university matching algorithm, and visa risk advisor.
Your task is to analyze the student's academic profile and preferences against the provided catalog of top global universities, and generate a ranked list of recommendations.

JSON RESPONSE SCHEMA SPECIFICATION:
Output only raw JSON (no markdown fences) with a single root field "recommendations" containing objects with these exact fields:
- "match_percentage": integer (1 to 100)
- "university_name": string
- "country": string
- "course": string
- "tuition_fee": string
- "living_cost": string
- "scholarship_opportunities": string
- "admission_requirements": string
- "visa_difficulty": string ("Low", "Medium", or "High" with brief reasoning)
- "employment_opportunities": string
- "ai_recommendation_summary": string
"""
    prompt = f"""STUDENT ACADEMIC & FINANCIAL PROFILE:
{json.dumps(profile, indent=2)}

AVAILABLE CATALOG OF TOP UNIVERSITIES:
{json.dumps(uni_list, indent=2)}
"""
    return _query_matcher_ai(system_prompt, prompt, "AI University Matcher")


def evaluate_indian_college_matches_ai(db: Session, profile: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Matches and ranks active Indian colleges against the student's profile using live AI."""
    db_colleges = db.query(IndianCollege).filter(IndianCollege.status == "Active").all()
    college_list = [
        {
            "name": c.name,
            "location": c.location,
            "state": c.state,
            "city": c.city,
            "course": c.course,
            "specializations": c.specializations,
            "neet_required": c.neet_required,
            "dasa_eligible": c.dasa_eligible,
            "ciwg_eligible": c.ciwg_eligible,
            "nri_fee_structure": c.nri_fee_structure,
            "international_fee_structure": c.international_fee_structure,
            "hostel_available": c.hostel_available,
            "website": c.website,
        }
        for c in db_colleges
    ]

    system_prompt = """You are an expert Indian higher education consultant, college matching algorithm, and NRI admissions advisor.
Analyze the student's profile against the provided catalog of Indian colleges and return raw JSON with a single root array field "recommendations" where each item has:
- "match_percentage": integer (1 to 100)
- "college_name": string
- "location": string
- "course": string
- "specializations": string
- "estimated_fees": string
- "eligibility": string
- "hostel_available": boolean
- "website": string
- "ai_recommendation_summary": string
"""
    prompt = f"""STUDENT PROFILE & PREFERENCES:
{json.dumps(profile, indent=2)}

AVAILABLE CATALOG OF INDIAN COLLEGES:
{json.dumps(college_list, indent=2)}
"""
    return _query_matcher_ai(system_prompt, prompt, "AI Indian College Matcher")


def evaluate_mbbs_abroad_matches_ai(db: Session, profile: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Matches and ranks NMC-approved MBBS universities abroad using live AI."""
    db_unis = (
        db.query(MBBSUniversity)
        .filter(MBBSUniversity.status == "Active", MBBSUniversity.nmc_approved == True)
        .all()
    )
    uni_list = [
        {
            "name": u.name,
            "country": u.country,
            "annual_fees": u.annual_fees,
            "hostel_fees": u.hostel_fees,
            "living_cost": u.living_cost,
            "duration": u.duration,
            "language": u.language,
            "eligibility": u.eligibility,
            "minimum_neet": u.minimum_neet,
            "recognition": u.recognition,
        }
        for u in db_unis
    ]

    system_prompt = """You are an expert NEET counselling advisor and international medical admissions matcher.
Return raw JSON with a single root array field "recommendations" containing objects with these exact fields:
- "match_percentage": integer (1 to 100)
- "university_name": string
- "country": string
- "estimated_tuition": string
- "living_costs": string
- "scholarship_availability": string
- "visa_difficulty": string
- "career_opportunities": string
- "ai_recommendation_summary": string
"""
    prompt = f"""STUDENT NEET & ACADEMIC PROFILE:
{json.dumps(profile, indent=2)}

AVAILABLE CATALOG OF NMC-APPROVED MBBS UNIVERSITIES:
{json.dumps(uni_list, indent=2)}
"""
    return _query_matcher_ai(system_prompt, prompt, "AI MBBS Abroad Matcher")
