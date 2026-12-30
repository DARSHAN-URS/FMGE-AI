import json
import logging
from typing import Any, Dict, Optional
from fastapi import HTTPException, status

from .openai_service import parse_ai_json, require_ai_client

logger = logging.getLogger(__name__)


def get_sop_system_prompt() -> str:
    """Returns system prompt instructing the model on SOP tone, constraints, and HTML structure."""
    return """You are a professional Statement of Purpose (SOP) writer, academic advisor, and admissions expert.
Your goal is to write a highly compelling, personalized, and university-ready Statement of Purpose.

CRITICAL INSTRUCTIONS FOR TONE AND LANGUAGE:
- BANNED CLICHÉS: Never start with clichés like "Since childhood...", "I have always wanted to...", "From my early years...", "Fast forward to today...", or "I am writing this application because...". Start directly with a compelling intellectual hook or professional thesis.
- BANNED TRANSITIONS: Avoid robotic transition words like "Furthermore", "Moreover", "In conclusion", "Additionally", "Last but not least", "It is worth mentioning".
- TONE: Professional, natural, human-like, confident, academic, and clear.
- PLAGIARISM AND ATS: Write custom prose with varied sentence structures and active verbs.

FORMATTING SPECIFICATION:
Output clean HTML using only <h2>, <p>, <ul>, and <li> tags (no <html>, <head>, or <body> tags).
TARGET LENGTH: 900 to 1200 words."""


def generate_sop_draft(profile: Dict[str, Any]) -> str:
    """Generates an HTML Statement of Purpose via live OpenAI/Replicate."""
    ai_client = require_ai_client("AI SOP Generator")

    p_info = profile.get("personal_info", {})
    a_info = profile.get("academic_background", {})
    w_info = profile.get("professional_experience", {})
    t_info = profile.get("target_education", {})
    g_info = profile.get("career_goals", {})
    add_info = profile.get("additional_info", {})

    prompt = f"""Write a Statement of Purpose based on the following applicant credentials:

APPLICANT PROFILE:
- Full Name: {p_info.get("full_name")}
- Nationality: {p_info.get("nationality")}
- Current Country: {p_info.get("current_country")}

ACADEMIC PROFILE:
- Highest Qualification: {a_info.get("highest_qualification")}
- University/Institution: {a_info.get("university")}
- GPA / Score: {a_info.get("cgpa_percentage")}
- Graduation Year: {a_info.get("graduation_year")}
- Academic Achievements: {a_info.get("academic_achievements", "N/A")}

PROFESSIONAL EXPERIENCE:
- Work Experience: {w_info.get("work_experience")}
- Internships: {w_info.get("internships", "N/A")}
- Projects/Skills: {w_info.get("projects", "N/A")} (Technical Skills: {w_info.get("technical_skills")})
- Certifications: {w_info.get("certifications", "N/A")}
- Research Experience: {w_info.get("research_experience", "N/A")}

TARGET ADMISSION GOAL:
- Target Country: {t_info.get("country")}
- Target University: {t_info.get("university")}
- Target Degree: {t_info.get("degree")}
- Target Course: {t_info.get("course")}
- Target Intake: {t_info.get("intake")}

CAREER & STUDY ASPIRATIONS:
- Short-Term Career Goals: {g_info.get("short_term_goals")}
- Long-Term Career Goals: {g_info.get("long_term_goals")}
- Reason for Course choice: {g_info.get("reason_course")}
- Reason for University choice: {g_info.get("reason_university")}
- Reason for Country choice: {g_info.get("reason_country")}
- Future Career Aspirations: {g_info.get("career_aspirations")}

ADDITIONAL BACKGROUND INFORMATION:
- Extracurriculars: {add_info.get("extracurriculars", "N/A")}
- Leadership experience: {add_info.get("leadership", "N/A")}
- Volunteer Work: {add_info.get("volunteer_work", "N/A")}
- Awards: {add_info.get("awards", "N/A")}
- Obstacles/Challenges: {add_info.get("challenges", "N/A")}
- Hobbies: {add_info.get("hobbies", "N/A")}
- Extra Notes: {add_info.get("notes", "N/A")}
"""

    try:
        logger.info("Requesting live SOP draft from AI...")
        response = ai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": get_sop_system_prompt()},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=2500,
        )
        content = response.choices[0].message.content
        if not content:
            raise ValueError("Empty response received from AI SOP service.")
        return content.replace("```html", "").replace("```", "").strip()
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI SOP generation failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI SOP draft generation failed: {str(e)}",
        )


def rewrite_sop_segment(content: str, instruction: str, selected_text: Optional[str] = None) -> str:
    """Rewrites a full SOP or selected snippet using live AI."""
    ai_client = require_ai_client("AI SOP Rewrite service")

    system_prompt = """You are an admissions editor. Modify the provided text block according to the instructions.
Keep the original HTML tags (e.g. <h2>, <p>) intact and return ONLY the edited HTML text with no preamble."""

    instruction_prompts = {
        "improve_grammar": "Improve grammar, correct typing mistakes, enhance sentence flow, and fix syntax issues.",
        "more_professional": "Elevate the tone of the text to be academically rigorous, clear, and ambitious.",
        "more_human": "Rewrite to sound natural and authentic, removing monotonous or robotic phrasing.",
        "reduce_ai": "Vary sentence structure and active voice to remove repetitive template phrasing.",
        "shorten": "Shorten and condense paragraphs cleanly while retaining all core facts.",
        "expand": "Elaborate with deeper analytical reflection and measurable impact.",
        "vocabulary": "Upgrade vocabulary terms with precise academic expressions.",
        "simple": "Simplify sentence structure for crisp readability.",
    }
    instruction_text = instruction_prompts.get(instruction, "Improve flow and clarity.")
    target_block = selected_text if selected_text else content

    try:
        response = ai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Instruction: {instruction_text}\n\nText:\n{target_block}"},
            ],
            temperature=0.6,
            max_tokens=2000,
        )
        revised = response.choices[0].message.content
        if not revised:
            raise ValueError("Empty response received from AI SOP rewrite service.")
        revised = revised.replace("```html", "").replace("```", "").strip()
        return content.replace(selected_text, revised) if selected_text else revised
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI SOP rewrite failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI SOP segment rewrite failed: {str(e)}",
        )


def evaluate_sop_quality_ai(content: str, university: str = "", course: str = "") -> Dict[str, Any]:
    """Evaluates genuine SOP writing quality, readability, and admissions alignment via AI."""
    ai_client = require_ai_client("AI SOP Evaluator")
    plain_text = content.replace("<", " <")
    system_prompt = """You are an admissions committee reviewer evaluating a Statement of Purpose.
Return raw JSON (no markdown fences) with these exact fields:
- "writing_quality": integer (0 to 100)
- "readability_score": integer (0 to 100)
- "readability_grade": string (e.g. "Grade 12 / Graduate")
- "professionalism": integer (0 to 100)
- "summary": string (2-3 sentence critique)
- "improvements": array of 3 actionable suggestions"""
    try:
        response = ai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": f"Target University: {university or 'N/A'}\nCourse: {course or 'N/A'}\n\nSOP Content:\n{plain_text[:12000]}",
                },
            ],
            temperature=0.3,
            max_tokens=700,
            response_format={"type": "json_object"},
        )
        return parse_ai_json(response.choices[0].message.content)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI SOP evaluation failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI SOP evaluation failed: {str(e)}",
        )
