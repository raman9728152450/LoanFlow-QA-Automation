import logging
from hashlib import sha256
from secrets import token_urlsafe
from time import time
from uuid import uuid4

import jwt
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.customer import Customer
from app.models.security import RefreshTokenSession
from app.schemas.auth import TokenResponse
from app.services.security import create_token, decode_token


logger = logging.getLogger(__name__)
_SECONDS_PER_DAY = 24 * 60 * 60


class InvalidRefreshToken(ValueError):
    pass


class RefreshTokenReuse(InvalidRefreshToken):
    pass


def _token_hash(token_id: str) -> str:
    return sha256(token_id.encode("utf-8")).hexdigest()


def _revoke_family(db: Session, family_id: str, now: int) -> None:
    db.execute(
        update(RefreshTokenSession)
        .where(
            RefreshTokenSession.family_id == family_id,
            RefreshTokenSession.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


def _issue_pair(
    db: Session,
    customer_id: int,
    family_id: str,
    now: int,
    token_id: str | None = None,
) -> TokenResponse:
    if token_id is None:
        token_id = token_urlsafe(32)
    token_hash = _token_hash(token_id)
    expires_at = now + settings.refresh_token_expire_days * _SECONDS_PER_DAY
    db.add(
        RefreshTokenSession(
            token_hash=token_hash,
            family_id=family_id,
            customer_id=customer_id,
            issued_at=now,
            expires_at=expires_at,
        )
    )
    return TokenResponse(
        access_token=create_token(
            str(customer_id),
            "access",
            session_id=family_id,
        ),
        refresh_token=create_token(
            str(customer_id),
            "refresh",
            session_id=family_id,
            token_id=token_id,
        ),
    )


def issue_token_pair(db: Session, customer_id: int) -> TokenResponse:
    now = int(time())
    db.execute(
        delete(RefreshTokenSession).where(RefreshTokenSession.expires_at <= now)
    )
    tokens = _issue_pair(db, customer_id, uuid4().hex, now)
    db.commit()
    return tokens


def rotate_refresh_token(db: Session, token: str) -> TokenResponse:
    try:
        claims = decode_token(token)
        if claims.get("type") != "refresh":
            raise InvalidRefreshToken("Unexpected token type")
        customer_id = int(claims["sub"])
        family_id = claims["sid"]
        token_id = claims["jti"]
        if not isinstance(family_id, str) or not isinstance(token_id, str):
            raise InvalidRefreshToken("Missing refresh token identifiers")
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError) as exc:
        raise InvalidRefreshToken("Invalid or expired refresh token") from exc

    now = int(time())
    old_hash = _token_hash(token_id)
    consumed = db.execute(
        update(RefreshTokenSession)
        .where(
            RefreshTokenSession.token_hash == old_hash,
            RefreshTokenSession.family_id == family_id,
            RefreshTokenSession.customer_id == customer_id,
            RefreshTokenSession.expires_at > now,
            RefreshTokenSession.revoked_at.is_(None),
        )
        .values(revoked_at=now)
        .returning(RefreshTokenSession.token_hash)
    ).first()

    if consumed is None:
        previous = db.get(RefreshTokenSession, old_hash)
        if (
            previous is not None
            and previous.family_id == family_id
            and previous.customer_id == customer_id
            and previous.revoked_at is not None
        ):
            _revoke_family(db, family_id, now)
            db.commit()
            logger.warning("Refresh token reuse detected; session family revoked.")
            raise RefreshTokenReuse("Invalid or expired refresh token")
        raise InvalidRefreshToken("Invalid or expired refresh token")

    customer = db.get(Customer, customer_id)
    if customer is None or not customer.is_active:
        _revoke_family(db, family_id, now)
        db.commit()
        raise InvalidRefreshToken("Invalid or expired refresh token")

    new_token_id = token_urlsafe(32)
    new_hash = _token_hash(new_token_id)
    db.execute(
        update(RefreshTokenSession)
        .where(RefreshTokenSession.token_hash == old_hash)
        .values(replaced_by_hash=new_hash)
    )
    db.execute(
        delete(RefreshTokenSession).where(RefreshTokenSession.expires_at <= now)
    )
    tokens = _issue_pair(db, customer_id, family_id, now, new_token_id)
    db.commit()
    return tokens


def revoke_refresh_token_family(db: Session, token: str) -> None:
    try:
        claims = decode_token(token)
        if claims.get("type") != "refresh":
            raise InvalidRefreshToken("Unexpected token type")
        customer_id = int(claims["sub"])
        family_id = claims["sid"]
        token_id = claims["jti"]
        if not isinstance(family_id, str) or not isinstance(token_id, str):
            raise InvalidRefreshToken("Missing refresh token identifiers")
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError) as exc:
        raise InvalidRefreshToken("Invalid or expired refresh token") from exc

    session = db.get(RefreshTokenSession, _token_hash(token_id))
    if (
        session is None
        or session.family_id != family_id
        or session.customer_id != customer_id
    ):
        raise InvalidRefreshToken("Invalid or expired refresh token")
    _revoke_family(db, family_id, int(time()))
    db.commit()


def has_active_session_family(
    db: Session,
    family_id: str,
    customer_id: int,
    now: int | None = None,
) -> bool:
    current_time = int(time()) if now is None else now
    active_token = db.scalar(
        select(RefreshTokenSession.token_hash)
        .where(
            RefreshTokenSession.family_id == family_id,
            RefreshTokenSession.customer_id == customer_id,
            RefreshTokenSession.revoked_at.is_(None),
            RefreshTokenSession.expires_at > current_time,
        )
        .limit(1)
    )
    return active_token is not None
