from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps.auth import require_authenticated_actor
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import enforce_rate_limit
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    GoogleAuthUrlResponse,
    GoogleLoginRequest,
    GoogleSignupRequest,
    LoginRequest,
    SignupCompleteRequest,
    SignupStartRequest,
    SignupStartResponse,
    UserProfileResponse,
    UserProfileUpdateRequest,
)
from app.services.auth_service import AuthService, IssuedSession


router = APIRouter()


def _set_session_cookie(response: Response, session: IssuedSession) -> None:
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=session.access_token,
        max_age=session.access_expires_in,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite=settings.auth_cookie_samesite,
        path="/",
        domain=settings.auth_cookie_domain,
    )
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=session.refresh_token,
        max_age=session.refresh_expires_in,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite=settings.auth_cookie_samesite,
        path=settings.refresh_cookie_path,
        domain=settings.auth_cookie_domain,
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.auth_cookie_name,
        path="/",
        domain=settings.auth_cookie_domain,
    )
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path=settings.refresh_cookie_path,
        domain=settings.auth_cookie_domain,
    )


@router.post(
    "/signup/start",
    response_model=SignupStartResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def signup_start(
    request: Request,
    payload: SignupStartRequest,
    db: Session = Depends(get_db),
) -> SignupStartResponse:
    enforce_rate_limit(request, scope="signup", email=str(payload.email))
    return AuthService(db).signup_start(payload)


@router.post("/signup/complete", response_model=AuthResponse)
def signup_complete(
    request: Request,
    payload: SignupCompleteRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    enforce_rate_limit(request, scope="complete")
    auth_response, session = AuthService(db).signup_complete(payload)
    _set_session_cookie(response, session)
    return auth_response


@router.post("/login", response_model=AuthResponse)
def login(
    request: Request,
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    enforce_rate_limit(request, scope="login", email=str(payload.email))
    auth_response, session = AuthService(db).login(payload)
    _set_session_cookie(response, session)
    return auth_response


@router.post("/refresh", response_model=AuthResponse)
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    enforce_rate_limit(request, scope="refresh")
    refresh_token = request.cookies.get(settings.refresh_cookie_name)
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    auth_response, session = AuthService(db).refresh(refresh_token)
    _set_session_cookie(response, session)
    return auth_response


@router.get("/google/login/url", response_model=GoogleAuthUrlResponse)
def google_login_url(db: Session = Depends(get_db)) -> GoogleAuthUrlResponse:
    url = AuthService(db).google_login_url()
    return GoogleAuthUrlResponse(url=url)


@router.get("/google/signup/url", response_model=GoogleAuthUrlResponse)
def google_signup_url(db: Session = Depends(get_db)) -> GoogleAuthUrlResponse:
    url = AuthService(db).google_signup_url()
    return GoogleAuthUrlResponse(url=url)


@router.post("/google/login", response_model=AuthResponse)
def google_login(
    request: Request,
    payload: GoogleLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    enforce_rate_limit(request, scope="google")
    auth_response, session = AuthService(db).google_login(payload)
    _set_session_cookie(response, session)
    return auth_response


@router.post("/google/signup", response_model=AuthResponse)
def google_signup(
    request: Request,
    payload: GoogleSignupRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    enforce_rate_limit(request, scope="google")
    auth_response, session = AuthService(db).google_signup(payload)
    _set_session_cookie(response, session)
    return auth_response


@router.get("/me", response_model=AuthResponse)
def current_session(request: Request, db: Session = Depends(get_db)) -> AuthResponse:
    token = request.cookies.get(settings.auth_cookie_name)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
        )

    return AuthService(db).current_session(token)


@router.get("/profile", response_model=UserProfileResponse)
def get_user_profile(
    actor=Depends(require_authenticated_actor),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Return the signed-in member's profile."""
    return AuthService(db).get_profile(
        user_id=actor.user_id, shop_id=actor.shop_id
    )


@router.put("/profile", response_model=UserProfileResponse)
def update_user_profile(
    payload: UserProfileUpdateRequest,
    actor=Depends(require_authenticated_actor),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Update the signed-in member's own profile fields."""
    return AuthService(db).update_profile(
        user_id=actor.user_id,
        shop_id=actor.shop_id,
        payload=payload,
    )


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: ChangePasswordRequest,
    response: Response,
    actor=Depends(require_authenticated_actor),
    db: Session = Depends(get_db),
) -> None:
    session = AuthService(db).change_password(
        user_id=actor.user_id,
        shop_id=actor.shop_id,
        payload=payload,
    )
    _set_session_cookie(response, session)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> None:
    AuthService(db).logout(
        access_token=request.cookies.get(settings.auth_cookie_name),
        refresh_token=request.cookies.get(settings.refresh_cookie_name),
    )
    _clear_session_cookie(response)
