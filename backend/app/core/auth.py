"""FastAPI dependency: resolve the authenticated shop from a Bearer token.

Usage in route:
    @router.get("/...")
    def my_route(shop: Shop = Depends(get_current_shop), db: Session = Depends(get_db)):
        ...
"""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.shop import Shop
from app.services.auth_service import decode_access_token

_bearer = HTTPBearer(auto_error=True)


def get_current_shop(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    db: Session = Depends(get_db),
) -> Shop:
    """Extract and validate the JWT, return the authenticated Shop row.

    Raises 401 for missing/invalid/expired tokens.
    Raises 404 if the shop no longer exists in the database.
    shop_id is ALWAYS read from the verified token — never from the request body.
    """
    token = credentials.credentials
    try:
        payload = decode_access_token(token)
        shop_id = int(payload["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    shop = db.get(Shop, shop_id)
    if shop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shop not found.")
    return shop
