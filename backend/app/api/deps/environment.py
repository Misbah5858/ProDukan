from fastapi import HTTPException, status

from app.core.config import settings


def require_non_production() -> None:
    """Hide development-only helpers outside development and test."""
    if settings.app_env == "production":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not Found",
        )
