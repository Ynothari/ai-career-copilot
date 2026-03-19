from fastapi import APIRouter

from app.api.v1.resume import router as resume_router
from app.api.v1.meta import router as meta_router

router = APIRouter()
router.include_router(resume_router, prefix="/v1/resume", tags=["resume"])
router.include_router(meta_router, prefix="/v1", tags=["meta"])

