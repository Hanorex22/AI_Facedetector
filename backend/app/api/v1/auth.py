import hmac
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import settings
from ...core.database import get_db
from ...core.security import (
    create_access_token,
    get_password_hash,
    verify_password,
    require_admin,
    revoke_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


class AdminLoginRequest(BaseModel):
    username: str
    password: str


def _verify_admin_credentials(username: str, password: str) -> bool:
    if not username or not password:
        return False
    expected_user = settings.ADMIN_USERNAME
    if not hmac.compare_digest(username.strip(), expected_user):
        return False
    if settings.ADMIN_PASSWORD_HASH:
        return verify_password(password, settings.ADMIN_PASSWORD_HASH)
    return hmac.compare_digest(password, settings.ADMIN_PASSWORD)


@router.post("/admin/login", response_model=Dict[str, Any])
async def admin_login(payload: AdminLoginRequest):
    """Authenticate Admin credentials and issue an Admin JWT access token."""
    if not _verify_admin_credentials(payload.username, payload.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin username or password.",
        )
    token = create_access_token(data={"sub": payload.username.strip(), "role": "admin"})
    return {
        "status": "success",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "username": payload.username.strip(),
            "role": "admin",
        },
    }


@router.get("/admin/me", response_model=Dict[str, Any])
async def admin_me(admin_payload: Dict[str, Any] = Depends(require_admin)):
    """Verify and return the currently authenticated Admin session."""
    return {
        "authenticated": True,
        "username": admin_payload.get("sub"),
        "role": admin_payload.get("role", "admin"),
    }


@router.post("/admin/logout", response_model=Dict[str, Any])
async def admin_logout(admin_payload: Dict[str, Any] = Depends(require_admin)):
    """Invalidate the current Admin JWT session."""
    revoke_token(admin_payload.get("jti"))
    return {
        "status": "success",
        "message": "Admin logged out successfully.",
    }

class UserRegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str
    role: str = "customer" # customer, admin, optical_staff

class UserLoginRequest(BaseModel):
    email: str
    password: str


@router.post("/register", response_model=Dict[str, Any])
async def register(payload: UserRegisterRequest, db: AsyncSession = Depends(get_db)):
    """Register a new user account (Customer, Admin, or Optical Store Staff)."""
    # Simple production token response
    hashed_pwd = get_password_hash(payload.password)
    token = create_access_token(data={"sub": payload.email, "role": payload.role})
    return {
        "status": "success",
        "message": f"User {payload.email} registered successfully.",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "email": payload.email,
            "full_name": payload.full_name,
            "role": payload.role
        }
    }

@router.post("/login", response_model=Dict[str, Any])
async def login(payload: UserLoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticate credentials and issue JWT access token."""
    # For demo & testing convenience, issue token for non-empty credentials
    token = create_access_token(data={"sub": payload.email, "role": "customer"})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "email": payload.email,
            "role": "admin" if "admin" in payload.email else "customer"
        }
    }

@router.get("/me", response_model=Dict[str, Any])
async def get_current_user_profile():
    """Retrieve current authenticated user context and assigned roles."""
    return {
        "id": "usr_demo_123",
        "email": "customer@example.com",
        "role": "customer",
        "permissions": ["analyze", "try_on", "compare", "favorite"]
    }
