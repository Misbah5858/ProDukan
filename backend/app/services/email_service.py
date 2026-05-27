import httpx
from fastapi import HTTPException, status

from app.core.config import settings


def _extract_provider_message(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return ""

    if not isinstance(payload, dict):
        return ""

    message = payload.get("message")
    return message if isinstance(message, str) else ""


def _raise_resend_delivery_error(response: httpx.Response) -> None:
    provider_message = _extract_provider_message(response).lower()

    sender_misconfigured = (
        "verify a domain" in provider_message
        or "from address" in provider_message
        or "`from` address" in provider_message
    )
    test_mode_restriction = "testing emails" in provider_message

    if sender_misconfigured or test_mode_restriction:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Email provider is in testing mode. Use your Resend account email "
                "as recipient or verify a domain and set RESEND_FROM_EMAIL to that domain."
            ),
        )

    if response.status_code in {
        status.HTTP_401_UNAUTHORIZED,
        status.HTTP_403_FORBIDDEN,
    }:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email verification service credentials are invalid or unauthorized",
        )

    if response.status_code == status.HTTP_429_TOO_MANY_REQUESTS:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email verification service is temporarily rate-limited",
        )

    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail="Unable to dispatch verification email",
    )


def send_verification_email(*, recipient_email: str, verification_link: str) -> None:
    if not settings.resend_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email verification service is not configured",
        )

    payload = {
        "from": settings.resend_from_email,
        "to": [recipient_email],
        "subject": "Verify your ProDukan email",
        "html": (
            "<p>Welcome to ProDukan.</p>"
            "<p>Click the link below to verify your email and continue setup:</p>"
            f'<p><a href="{verification_link}">Verify Email</a></p>'
            "<p>If you did not request this, ignore this email.</p>"
        ),
    }

    try:
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {settings.resend_api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=10,
        )
    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to reach email verification service",
        ) from error

    if response.status_code >= status.HTTP_400_BAD_REQUEST:
        _raise_resend_delivery_error(response)
