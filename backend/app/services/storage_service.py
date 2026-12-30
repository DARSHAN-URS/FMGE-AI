import json
import logging
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Tuple
from fastapi import HTTPException, status

from ..config import settings

logger = logging.getLogger(__name__)


def _get_supabase_storage_creds() -> Tuple[str, str]:
    supabase_url = (
        settings.supabase_url
        or os.getenv("SUPABASE_URL")
        or os.getenv("NEXT_PUBLIC_SUPABASE_URL")
        or ""
    ).strip()
    supabase_key = (
        settings.supabase_service_role_key
        or settings.supabase_key
        or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        or os.getenv("SUPABASE_KEY")
        or ""
    ).strip()

    if (
        not supabase_url
        or not supabase_key
        or "your-supabase-project" in supabase_url
        or "placeholder" in supabase_url
    ):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Storage is not configured on the server.",
        )

    if not supabase_url.startswith("http"):
        supabase_url = f"https://{supabase_url}"
    return supabase_url.rstrip("/"), supabase_key


def upload_file_to_supabase(
    bucket: str,
    file_path: str,
    file_content: bytes,
    content_type: str = "application/octet-stream",
) -> str:
    """
    Uploads a file to a Supabase Storage bucket via REST API and returns the authenticated object URL.
    Fails explicitly with HTTP 503 if storage is unconfigured or HTTP 502 if upload fails.
    """
    supabase_url, supabase_key = _get_supabase_storage_creds()
    safe_path = urllib.parse.quote(file_path.lstrip("/"), safe="/")
    url = f"{supabase_url}/storage/v1/object/{bucket}/{safe_path}"

    req = urllib.request.Request(url, data=file_content, method="POST")
    req.add_header("Authorization", f"Bearer {supabase_key}")
    req.add_header("apikey", supabase_key)
    req.add_header("Content-Type", content_type)
    req.add_header("x-upsert", "true")

    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            res_body = response.read().decode("utf-8")
            res_data = json.loads(res_body) if res_body else {}
            key_path = res_data.get("Key", f"{bucket}/{safe_path}")
            return f"{supabase_url}/storage/v1/object/authenticated/{key_path}"
    except Exception as e:
        logger.error(f"Supabase Storage upload failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to upload file to Supabase Storage: {str(e)}",
        )


def download_file_from_supabase(file_url_or_path: str) -> bytes:
    """
    Downloads raw file bytes from Supabase Storage using service credentials.
    """
    if not file_url_or_path or file_url_or_path.startswith("/simulated-storage/"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document file is not stored in remote cloud storage.",
        )

    supabase_url, supabase_key = _get_supabase_storage_creds()

    if file_url_or_path.startswith("http"):
        target_url = file_url_or_path
    else:
        safe_path = urllib.parse.quote(file_url_or_path.lstrip("/"), safe="/")
        target_url = f"{supabase_url}/storage/v1/object/authenticated/{safe_path}"

    req = urllib.request.Request(target_url, method="GET")
    req.add_header("Authorization", f"Bearer {supabase_key}")
    req.add_header("apikey", supabase_key)

    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            return response.read()
    except urllib.error.HTTPError as e:
        logger.error(f"Supabase Storage download HTTP error {e.code}: {e.reason}")
        if e.code == 404:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Stored document object not found in Supabase Storage.",
            )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to retrieve document from Supabase Storage ({e.code}).",
        )
    except Exception as e:
        logger.error(f"Supabase Storage download failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to retrieve document from Supabase Storage: {str(e)}",
        )


def delete_file_from_supabase(bucket: str, file_path: str) -> bool:
    """
    Deletes a file from a Supabase Storage bucket. Raises cleanly when unconfigured or upstream fails.
    """
    supabase_url, supabase_key = _get_supabase_storage_creds()
    safe_path = urllib.parse.quote(file_path.lstrip("/"), safe="/")
    url = f"{supabase_url}/storage/v1/object/{bucket}/{safe_path}"

    req = urllib.request.Request(url, method="DELETE")
    req.add_header("Authorization", f"Bearer {supabase_key}")
    req.add_header("apikey", supabase_key)

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status in (200, 204)
    except Exception as e:
        logger.error(f"Supabase Storage delete failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to delete file from Supabase Storage: {str(e)}",
        )
