import httpx
import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.services.email_service import send_verification_email


def test_send_verification_email_requires_api_key(monkeypatch) -> None:
    monkeypatch.setattr(settings, "resend_api_key", "")

    with pytest.raises(HTTPException) as raised_error:
        send_verification_email(
            recipient_email="owner@example.com",
            verification_link="http://localhost:3000/signup/verify?token=test",
        )

    assert raised_error.value.status_code == 503
    assert raised_error.value.detail == "Email verification service is not configured"


def test_send_verification_email_maps_test_mode_provider_error(monkeypatch) -> None:
    def fake_post(*args, **kwargs):
        return httpx.Response(
            status_code=403,
            json={
                "message": (
                    "You can only send testing emails to your own email address. "
                    "Please verify a domain and change the from address."
                )
            },
        )

    monkeypatch.setattr("app.services.email_service.httpx.post", fake_post)

    with pytest.raises(HTTPException) as raised_error:
        send_verification_email(
            recipient_email="owner@example.com",
            verification_link="http://localhost:3000/signup/verify?token=test",
        )

    assert raised_error.value.status_code == 503
    assert (
        raised_error.value.detail
        == "Email provider is in testing mode. Use your Resend account email as recipient or verify a domain and set RESEND_FROM_EMAIL to that domain."
    )


def test_send_verification_email_maps_unreachable_provider(monkeypatch) -> None:
    request = httpx.Request("POST", "https://api.resend.com/emails")

    def raise_connect_error(*args, **kwargs):
        raise httpx.ConnectError("network down", request=request)

    monkeypatch.setattr("app.services.email_service.httpx.post", raise_connect_error)

    with pytest.raises(HTTPException) as raised_error:
        send_verification_email(
            recipient_email="owner@example.com",
            verification_link="http://localhost:3000/signup/verify?token=test",
        )

    assert raised_error.value.status_code == 502
    assert raised_error.value.detail == "Unable to reach email verification service"


def test_send_verification_email_maps_generic_provider_failure(monkeypatch) -> None:
    def fake_post(*args, **kwargs):
        return httpx.Response(
            status_code=500,
            json={"message": "provider failure"},
        )

    monkeypatch.setattr("app.services.email_service.httpx.post", fake_post)

    with pytest.raises(HTTPException) as raised_error:
        send_verification_email(
            recipient_email="owner@example.com",
            verification_link="http://localhost:3000/signup/verify?token=test",
        )

    assert raised_error.value.status_code == 502
    assert raised_error.value.detail == "Unable to dispatch verification email"
