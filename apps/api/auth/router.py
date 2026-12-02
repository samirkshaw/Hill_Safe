"""Authentication routes. Public registration can only create citizen accounts."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from pydantic import BaseModel, Field, field_validator, ConfigDict
from sqlalchemy.orm import Session
from sqlalchemy import select
from apps.api.database import get_db
from apps.api.models import User
from apps.api.auth.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_jwt_token, REFRESH_TOKEN_EXPIRE_DAYS
from apps.api.auth.dependencies import get_current_user
from apps.api.auth.rate_limiter import auth_rate_limit
from apps.api.config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])

class RegisterRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=12, description="Use at least 12 characters")
    name: str = Field(..., min_length=2)
    org: Optional[str] = None
    region_id: Optional[str] = None

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, value: str) -> str:
        clean = value.strip().lower()
        if "@" not in clean or "." not in clean.split("@")[-1]:
            raise ValueError("Invalid email format")
        return clean

class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()

class RefreshRequest(BaseModel):
    refresh_token: Optional[str] = None

class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: str
    role: str
    name: str
    org: Optional[str]
    region_id: Optional[str]
    is_active: bool

class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in_seconds: int = 900
    user: UserProfileResponse

def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key="refresh_token", value=token, httponly=True,
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        samesite="lax", secure=settings.ENVIRONMENT.lower() == "production",
        path="/api/v1/auth"
    )

@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, response: Response, request: Request,
             db: Session = Depends(get_db), _: bool = Depends(auth_rate_limit)):
    """Create a least-privilege citizen account. Elevated roles require out-of-band provisioning."""
    email = payload.email.strip().lower()
    if db.execute(select(User).where(User.email == email)).scalar_one_or_none():
        raise HTTPException(status_code=409, detail="A user with this email address already exists.")
    user = User(email=email, password_hash=hash_password(payload.password),
                name=payload.name.strip(), role="citizen", org=payload.org,
                region_id=payload.region_id, is_active=True)
    db.add(user)
    db.commit()
    db.refresh(user)
    access = create_access_token(user.id, user.email, user.role, user.name)
    _set_refresh_cookie(response, create_refresh_token(user.id))
    return {"access_token": access, "token_type": "Bearer", "expires_in_seconds": 900, "user": user}

@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, response: Response, request: Request,
          db: Session = Depends(get_db), _: bool = Depends(auth_rate_limit)):
    user = db.execute(select(User).where(User.email == payload.email.strip().lower())).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password credentials.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated. Contact a disaster coordinator.")
    access = create_access_token(user.id, user.email, user.role, user.name)
    _set_refresh_cookie(response, create_refresh_token(user.id))
    return {"access_token": access, "token_type": "Bearer", "expires_in_seconds": 900, "user": user}

@router.post("/refresh")
def refresh_token_endpoint(request: Request, response: Response,
                            payload: Optional[RefreshRequest] = None,
                            db: Session = Depends(get_db)):
    token = request.cookies.get("refresh_token") or (payload.refresh_token if payload else None)
    decoded = decode_jwt_token(token) if token else None
    if not decoded or decoded.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token.")
    user = db.execute(select(User).where(User.id == decoded.get("sub"))).scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User no longer exists or is inactive.")
    return {"access_token": create_access_token(user.id, user.email, user.role, user.name),
            "token_type": "Bearer", "expires_in_seconds": 900}

@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(key="refresh_token", samesite="lax", path="/api/v1/auth")
    return {"message": "Logged out successfully."}

@router.get("/me", response_model=UserProfileResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
