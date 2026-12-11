from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.customer import Customer
from app.services.security import decode_token
from app.services.sessions import has_active_session_family


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_customer(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Customer:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing access token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    try:
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access" or not payload.get("sub"):
            raise ValueError("Invalid token claims")
        customer_id = int(payload["sub"])
        session_id = payload.get("sid")
        if session_id is not None and (
            not isinstance(session_id, str)
            or not has_active_session_family(db, session_id, customer_id)
        ):
            raise ValueError("Inactive token session")
    except (jwt.InvalidTokenError, ValueError, TypeError) as exc:
        raise unauthorized from exc

    customer = db.get(Customer, customer_id)
    if customer is None or not customer.is_active:
        raise unauthorized
    return customer
