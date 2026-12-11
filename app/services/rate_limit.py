import hmac
from hashlib import sha256
from math import ceil
from time import time

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.dialects.postgresql import insert as postgres_insert

from app.models.security import AuthRateLimitBucket


class PersistentRateLimiter:
    def __init__(self, hmac_secret: str, retention_seconds: int = 60 * 60) -> None:
        self._hmac_secret = hmac_secret.encode("utf-8")
        self._retention_seconds = retention_seconds

    def check(
        self,
        db: Session,
        action: str,
        client_host: str,
        limit: int,
        window_seconds: int,
    ) -> int | None:
        now = int(time())
        bucket_start = now
        client_hash = hmac.new(
            self._hmac_secret,
            client_host.encode("utf-8"),
            sha256,
        ).hexdigest()

        db.execute(
            delete(AuthRateLimitBucket).where(
                AuthRateLimitBucket.last_attempt_at <= now - self._retention_seconds
            )
        )
        table = AuthRateLimitBucket.__table__
        dialect_name = db.bind.dialect.name if db.bind is not None else "sqlite"
        insert_values = {
            "action": action,
            "client_hash": client_hash,
            "bucket_start": bucket_start,
            "attempts": 1,
            "last_attempt_at": now,
        }
        conflict_values = {
            "attempts": table.c.attempts + 1,
            "last_attempt_at": now,
        }
        index_elements = [
            AuthRateLimitBucket.action,
            AuthRateLimitBucket.client_hash,
            AuthRateLimitBucket.bucket_start,
        ]
        if dialect_name == "postgresql":
            statement = postgres_insert(AuthRateLimitBucket).values(**insert_values)
            statement = statement.on_conflict_do_update(
                index_elements=index_elements,
                set_=conflict_values,
            )
        else:
            statement = sqlite_insert(AuthRateLimitBucket).values(**insert_values)
            statement = statement.on_conflict_do_update(
                index_elements=index_elements,
                set_=conflict_values,
            )
        db.execute(statement)

        cutoff = now - window_seconds
        attempts, oldest_attempt = db.execute(
            select(
                func.sum(AuthRateLimitBucket.attempts),
                func.min(AuthRateLimitBucket.bucket_start),
            ).where(
                AuthRateLimitBucket.action == action,
                AuthRateLimitBucket.client_hash == client_hash,
                AuthRateLimitBucket.bucket_start > cutoff,
            )
        ).one()
        db.commit()

        if attempts is not None and attempts > limit:
            return max(1, ceil(window_seconds - (now - oldest_attempt)))
        return None
