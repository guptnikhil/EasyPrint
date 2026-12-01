"""Auth endpoints: login, token refresh, current shop profile.

POST /api/auth/login  — email + password → JWT
GET  /api/auth/me     — returns current authenticated shop
POST /api/auth/setup  — first-time shop creation (only when no shops exist)
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import get_current_shop
from app.core.database import get_db
from app.models.shop import Shop
from app.schemas.auth import LoginRequest, SetupRequest, ShopAuthResponse, TokenResponse
from app.services.auth_service import create_access_token, hash_password, verify_password

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate a shop owner by email + password, return a JWT."""
    shop = db.scalar(select(Shop).where(Shop.email == body.email))
    if shop is None or not shop.hashed_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not verify_password(body.password, shop.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    token = create_access_token(shop.id, shop.name)
    logger.info("Shop %s logged in.", shop.id)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        shop_id=shop.id,
        shop_name=shop.name,
    )


@router.get("/me", response_model=ShopAuthResponse)
def me(shop: Shop = Depends(get_current_shop)) -> ShopAuthResponse:
    """Return the authenticated shop's profile."""
    return ShopAuthResponse(
        id=shop.id,
        name=shop.name,
        email=shop.email,
        phone=shop.phone,
        address=shop.address,
    )


@router.post("/setup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def setup(body: SetupRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """First-time setup: create the initial shop owner account.

    Only succeeds when NO shops exist yet. Idempotent guard prevents reuse.
    """
    count = db.scalar(select(func.count()).select_from(Shop))
    if count and count > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Setup already complete. Use /api/auth/login.",
        )
    shop = Shop(
        name=body.shop_name,
        email=body.email,
        phone=body.phone,
        address=body.address,
        hashed_password=hash_password(body.password),
    )
    db.add(shop)
    db.commit()
    db.refresh(shop)
    token = create_access_token(shop.id, shop.name)
    logger.info("Initial shop %s created via setup.", shop.id)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        shop_id=shop.id,
        shop_name=shop.name,
    )
