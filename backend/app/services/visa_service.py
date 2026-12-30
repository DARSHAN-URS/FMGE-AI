import base64
import json
import logging
import os
import re
import zlib
from typing import Any, Dict, List
from fastapi import HTTPException, status

from ..config import settings
from .openai_service import parse_ai_json, require_ai_client
from .storage_service import download_file_from_supabase

logger = logging.getLogger(__name__)


def load_country_visa_rules(country: str) -> Dict[str, Any]:
    """
    Loads country-specific visa validation rules from backend/data/visa_rules/*.json.
    Raises HTTP 404 if no rules file exists for the requested destination.
    """
    country_clean = country.lower().strip().replace(" ", "_")
    candidate_paths = [
        os.path.join("backend", "data", "visa_rules", f"{country_clean}.json"),
        os.path.join("data", "visa_rules", f"{country_clean}.json"),
        os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "data",
            "visa_rules",
            f"{country_clean}.json",
        ),
    ]
    for path in candidate_paths:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Visa checklist rules not found for destination: {country}",
    )


def _extract_pdf_text_bytes(raw_bytes: bytes) -> str:
    """
    Extracts readable text streams (including FlateDecode compressed streams) from PDF bytes
    using Python stdlib without any mock/synthetic text.
    """
    extracted_chunks: List[str] = []

    for match in re.finditer(rb"stream[\r\n]+(.*?)[\r\n]+endstream", raw_bytes, flags=re.DOTALL):
        stream_data = match.group(1)
        for candidate in (stream_data,):
            try:
                decompressed = zlib.decompress(candidate)
            except Exception:
                decompressed = candidate
            text_hits = re.findall(rb"\(([^()\\]{2,200})\)", decompressed)
            for hit in text_hits:
                decoded = hit.decode("latin-1", errors="ignore").strip()
                if decoded:
                    extracted_chunks.append(decoded)

    # Also capture uncompressed readable ASCII lines
    if not extracted_chunks:
        printable = re.findall(rb"[A-Za-z0-9,.;:/\-@#() ]{12,}", raw_bytes)
        for item in printable[:200]:
            line = item.decode("latin-1", errors="ignore").strip()
            if not line.startswith(("%PDF", "endobj", "xref", "trailer")):
                extracted_chunks.append(line)

    return "\n".join(extracted_chunks)[:12000]


def evaluate_visa_documents_ai(
    country: str,
    visa_type: str,
    uploaded_files: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Loads country rules, retrieves the real uploaded document bytes from Supabase Storage,
    and sends actual extracted text / vision images to OpenAI for auditing.
    """
    rules = load_country_visa_rules(country)
    ai_client = require_ai_client("AI Visa Document Checker")
    openai_key = (settings.openai_api_key or os.getenv("OPENAI_API_KEY") or "").strip()
    is_openai_vision = openai_key.startswith("sk-")

    user_content_parts: List[Dict[str, Any]] = []
    documents_metadata: List[Dict[str, Any]] = []
    vision_attachments: List[Dict[str, Any]] = []

    for file_info in uploaded_files:
        filename = file_info.get("filename", "document.pdf")
        doc_type = file_info.get("document_type", "Other")
        file_path = file_info.get("file_path") or ""
        content_type = file_info.get("content_type") or "application/octet-stream"
        ext = os.path.splitext(filename)[1].lower()

        raw_bytes = download_file_from_supabase(file_path)

        if ext in (".jpg", ".jpeg", ".png"):
            if not is_openai_vision:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Auditing image documents requires an OpenAI vision-capable key (OPENAI_API_KEY) configured on the server.",
                )
            mime = content_type if content_type.startswith("image/") else (
                "image/png" if ext == ".png" else "image/jpeg"
            )
            b64 = base64.b64encode(raw_bytes).decode("ascii")
            documents_metadata.append({
                "id": file_info.get("id"),
                "document_type": doc_type,
                "filename": filename,
                "extraction_mode": "vision_image_attached",
            })
            vision_attachments.append({
                "type": "text",
                "text": f"Attached Image Document — filename: {filename}, category: {doc_type}",
            })
            vision_attachments.append({
                "type": "image_url",
                "image_url": {"url": f"data:{mime};base64,{b64}", "detail": "high"},
            })
        elif ext == ".pdf":
            pdf_text = _extract_pdf_text_bytes(raw_bytes)
            if pdf_text:
                documents_metadata.append({
                    "id": file_info.get("id"),
                    "document_type": doc_type,
                    "filename": filename,
                    "extracted_text": pdf_text,
                })
            elif is_openai_vision:
                b64 = base64.b64encode(raw_bytes).decode("ascii")
                documents_metadata.append({
                    "id": file_info.get("id"),
                    "document_type": doc_type,
                    "filename": filename,
                    "extraction_mode": "pdf_file_attached",
                })
                vision_attachments.append({
                    "type": "file",
                    "file": {
                        "filename": filename,
                        "file_data": f"data:application/pdf;base64,{b64}",
                    },
                })
            else:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"No selectable text found in PDF '{filename}'. Upload a text-based PDF or configure OpenAI Vision/File analysis.",
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format for '{filename}'. Allowed: PDF, JPG, PNG.",
            )

    system_prompt = """You are an expert visa officer, academic admissions document analyst, and immigration advisor.
Analyze ONLY the real uploaded documents and extracted text against the country immigration rules.
Never fabricate names, balances, dates, or pass/fail status that were not observed in the uploaded documents.

Return a single JSON object (no markdown fences) containing:
- "readiness_score": integer (0 to 100)
- "status": string ("Ready", "Needs Improvement", or "Critical Issues")
- "passed_checks": array of strings
- "failed_checks": array of strings
- "missing_documents": array of strings
- "warnings": array of strings
- "risk_assessment": string
- "recommendations": array of strings
- "next_steps": array of strings
- "estimated_approval": string (e.g. "85%")
- "document_analyses": array of objects with:
  * "document_name": string
  * "status": string ("Passed", "Warning", or "Failed")
  * "issues": array of strings
  * "suggestions": array of strings
  * "confidence_score": float (0.0 to 1.0)
  * "critical": boolean
"""

    prompt_text = f"""Target Destination: {country}
Visa Type: {visa_type}

COUNTRY IMMIGRATION RULES:
{json.dumps(rules, indent=2)}

UPLOADED DOCUMENTS DATA:
{json.dumps(documents_metadata, indent=2)}
"""
    user_content_parts.append({"type": "text", "text": prompt_text})
    user_content_parts.extend(vision_attachments)

    try:
        logger.info(f"Running real AI visa document analysis for {country}")
        user_msg_payload: Any = user_content_parts if vision_attachments else prompt_text
        response = ai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_msg_payload},
            ],
            temperature=0.2,
            max_tokens=3000,
            response_format={"type": "json_object"},
        )
        report_str = response.choices[0].message.content
        if not report_str:
            raise ValueError("Empty response received from AI Visa Checker.")
        return parse_ai_json(report_str)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI Visa Document analysis failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI Visa Document analysis failed: {str(e)}",
        )
