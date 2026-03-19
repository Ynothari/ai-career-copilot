from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi import Header

from app.core.settings import settings
from app.core.logging import get_logger
from app.services.resume_parser import parse_resume_to_text, UnsupportedResumeFormat
from app.services.career_copilot import CareerCopilotService
from app.services.llm_client import LLMError
from app.services.schemas import CareerCopilotResponse
from app.services.memory_store import MemoryStore, StoredAnalysis

router = APIRouter()
log = get_logger(__name__)


@router.post("/analyze", response_model=CareerCopilotResponse)
async def analyze_resume(
    file: UploadFile = File(...),
    target_role: str | None = Form(default=None),
    x_user_id: str | None = Header(default=None),
):
    """
    Main endpoint for Resume Analysis. 
    Accepts PDF/DOCX/TXT files, extracts text, sizes constraints, and runs the LLM Copilot workflow.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing file name.")

    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    raw = await file.read()
    if len(raw) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Limit is {settings.MAX_UPLOAD_MB}MB.",
        )

    try:
        resume_text = parse_resume_to_text(
            filename=file.filename,
            content_type=file.content_type or "",
            data=raw,
        )
    except UnsupportedResumeFormat as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        log.exception("resume_parse_failed", filename=file.filename)
        raise HTTPException(status_code=500, detail="Failed to parse resume.") from e

    try:
        service = CareerCopilotService()
        result = await service.analyze(resume_text=resume_text, target_role=target_role)

        # Lightweight memory: store previous analyses keyed by X-User-Id
        user_id = (x_user_id or "").strip() or "anonymous"
        store = MemoryStore()
        store.append(
            user_id,
            StoredAnalysis(
                created_at_iso=datetime.now(timezone.utc).isoformat(),
                target_role=(target_role or "").strip() or None,
                result=result.model_dump(),
            ),
        )
        return result
    except LLMError as e:
        log.warning("resume_analysis_config_error", error=str(e))
        raise HTTPException(status_code=400, detail=f"Configuration Error: {str(e)} Please update your backend/.env file.") from e
    except Exception as e:
        log.exception("resume_analysis_failed", filename=file.filename)
        raise HTTPException(status_code=500, detail="AI analysis failed. Please ensure your API keys (e.g., OPENAI_API_KEY, ANTHROPIC_API_KEY) are valid and set in backend/.env.") from e


@router.get("/history")
def get_history(x_user_id: str | None = Header(default=None)):
    """
    Retrieves the minimal history of analyses run for the specific user session.
    """
    user_id = (x_user_id or "").strip() or "anonymous"
    store = MemoryStore()
    items = store.load(user_id)
    return {
        "user_id": user_id,
        "items": [
            {
                "created_at_iso": it.created_at_iso,
                "target_role": it.target_role,
                "roles": (it.result or {}).get("roles", []),
            }
            for it in items
        ],
    }

