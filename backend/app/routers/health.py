from fastapi import APIRouter

from app.config import get_settings

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health_check():
    settings = get_settings()
    openai_configured = bool(
        settings.openai_api_key and not settings.openai_api_key.startswith("sk-your-")
    )
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "openai_configured": openai_configured,
        "database_backend": "postgresql" if "postgresql" in settings.database_url else "sqlite",
    }
