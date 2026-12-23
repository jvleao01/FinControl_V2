import hashlib
import secrets
import time
from collections import defaultdict
from datetime import timedelta
from threading import Lock

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Response
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import UserSession, utcnow

COOKIE_NAME = "fincontrol_session"
SESSION_LIFETIME = timedelta(days=30)

hasher = PasswordHasher()


def hash_secret(value: str) -> str:
    """Para tokens aleatorios. Senhas usam Argon2."""
    return hashlib.sha256(value.encode()).hexdigest()


def verify_password(password_hash: str | None, password: str) -> bool:
    """Sem usuario, gasta o mesmo tempo para nao revelar que ele nao existe."""
    if password_hash is None:
        hasher.hash(password)
        return False
    try:
        return hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def start_session(db: Session, response: Response, user_id: int) -> None:
    token = secrets.token_urlsafe(32)
    db.execute(delete(UserSession).where(UserSession.expires_at < utcnow()))
    db.add(
        UserSession(token_hash=hash_secret(token), user_id=user_id, expires_at=utcnow() + SESSION_LIFETIME)
    )
    db.commit()
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(SESSION_LIFETIME.total_seconds()),
        httponly=True,
        secure=get_settings().cookie_secure,
        samesite="lax",
    )


class LoginLimiter:
    """Limite em memoria: basta porque o servico roda em um unico processo."""

    WINDOW_SECONDS = 15 * 60
    MAX_PER_ADDRESS = 5
    # O endereco pode ser forjado em cabecalhos; este teto vale para a conta.
    MAX_PER_USER = 30

    def __init__(self) -> None:
        self._failures: dict[str, list[tuple[float, str]]] = defaultdict(list)
        self._lock = Lock()

    def _recent(self, username: str) -> list[tuple[float, str]]:
        limit = time.monotonic() - self.WINDOW_SECONDS
        recent = [entry for entry in self._failures.get(username, []) if entry[0] > limit]
        if recent:
            self._failures[username] = recent
        else:
            self._failures.pop(username, None)
        return recent

    def blocked(self, username: str, address: str) -> bool:
        with self._lock:
            recent = self._recent(username)
            from_address = sum(1 for _, origin in recent if origin == address)
            return from_address >= self.MAX_PER_ADDRESS or len(recent) >= self.MAX_PER_USER

    def fail(self, username: str, address: str) -> None:
        with self._lock:
            self._failures[username].append((time.monotonic(), address))

    def clear(self, username: str) -> None:
        with self._lock:
            self._failures.pop(username, None)
