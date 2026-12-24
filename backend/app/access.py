"""Roles, sign-in and what each role may see.

Solo mode has no sign-in: the one person is Admin. Team mode signs in with a username and password.
The public demo (CALCULATOR_DEMO=1) has no sign-in either: each browser is its own anonymous visitor, a PowerUser.
Everyday users (Creator, Reader) never receive a rate or a cost; configurators (PowerUser, Admin) see everything.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import timedelta

from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .settings_store import seed_settings
from .store import SignIn, Store, User, now

ROLES = ("Reader", "Creator", "PowerUser", "Admin")
CONFIGURATORS = ("PowerUser", "Admin")
SIGN_IN_HOURS = 12
COST_KEYS = {"rate", "rates", "cost", "cost_share", "cost_per_unit", "total_cost"}


@dataclass(frozen=True)
class Who:
    name: str
    role: str
    # On the public demo, the hash of this browser's visitor cookie; never shown on screen or in an export.
    visitor: str | None = None

    @property
    def key(self) -> str:
        """Whose last inputs and, on the public demo, whose saved results: the visitor, else the name."""
        return self.visitor or self.name

    @property
    def configurator(self) -> bool:
        return self.role in CONFIGURATORS

    @property
    def can_run(self) -> bool:
        return self.role != "Reader"

    @property
    def can_manage(self) -> bool:
        return self.role == "Admin"


SOLO = Who("Solo user", "Admin")
DEMO_VISITOR = "Public demo visitor"  # every visitor's name on the public demo; the visitor field tells them apart
VISITOR_COOKIE = "calculator_visitor"


SCRYPT_LOG_N, SCRYPT_R, SCRYPT_P = 17, 8, 1  # N = 2^17, the OWASP minimum for scrypt
SCRYPT_MAXMEM = 2**28


def _scrypt(password: str, salt: bytes, log_n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**log_n, r=r, p=p, maxmem=SCRYPT_MAXMEM)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = _scrypt(password, salt, SCRYPT_LOG_N, SCRYPT_R, SCRYPT_P)
    return f"scrypt${SCRYPT_LOG_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${digest.hex()}"


def password_matches(password: str, stored: str) -> bool:
    parts = stored.split("$")
    try:
        if len(parts) == 3:  # the first format, before the parameters were kept with the hash
            log_n, r, p, salt, digest = 14, 8, 1, parts[1], parts[2]
        else:
            _, log_n, r, p, salt, digest = parts
            log_n, r, p = int(log_n), int(r), int(p)
        check = _scrypt(password, bytes.fromhex(salt), log_n, r, p)
    except ValueError:
        return False
    return hmac.compare_digest(check.hex(), digest)


DUMMY_HASH = hash_password(secrets.token_urlsafe(16))  # an unknown username costs the same time as a wrong password


class SignInGuard:
    """Counts failed sign-ins per username; after five in fifteen minutes that username waits."""

    LIMIT, WINDOW = 5, timedelta(minutes=15)

    def __init__(self) -> None:
        self.failures: dict[str, list] = {}

    def _recent(self, username: str) -> list:
        cutoff = now() - self.WINDOW
        kept = [t for t in self.failures.get(username.lower(), []) if t > cutoff]
        self.failures[username.lower()] = kept
        return kept

    def check(self, username: str) -> None:
        recent = self._recent(username)
        if len(recent) >= self.LIMIT:
            wait = max(1, int((recent[0] + self.WINDOW - now()).total_seconds() // 60) + 1)
            raise HTTPException(429, f"Too many failed sign-ins for this username. Try again in {wait} minutes.")

    def failed(self, username: str) -> None:
        self._recent(username).append(now())

    def succeeded(self, username: str) -> None:
        self.failures.pop(username.lower(), None)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_sign_in(s: Session, user: User) -> str:
    cutoff = now() - timedelta(hours=SIGN_IN_HOURS)
    for stale in s.scalars(select(SignIn).where(SignIn.created_at < cutoff)):
        s.delete(stale)  # sign-ins nobody used again until they ran out
    token = secrets.token_urlsafe(32)
    s.add(SignIn(token_hash=token_hash(token), user_id=user.id))
    return token


def who_is_asking(store: Store, s: Session, request: Request) -> Who | None:
    if store.demo:
        visitor = request.scope.get(VISITOR_COOKIE)  # set by main.VisitorMiddleware on every demo request
        return Who(DEMO_VISITOR, "PowerUser", token_hash(visitor)) if visitor else None
    if store.mode(s) == "solo":
        return SOLO
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    found = s.get(SignIn, token_hash(header[7:].strip()))
    if found is None:
        return None
    created = found.created_at if found.created_at.tzinfo else found.created_at.replace(tzinfo=now().tzinfo)
    if now() - created > timedelta(hours=SIGN_IN_HOURS):
        s.delete(found)
        s.commit()
        return None
    user = s.get(User, found.user_id)
    if user is None or not user.active:
        return None
    return Who(user.username, user.role)


def require(who: Who | None, *, run: bool = False, configure: bool = False, manage: bool = False) -> Who:
    if who is None:
        raise HTTPException(401, "Sign in first.")
    if manage and not who.can_manage:
        raise HTTPException(403, "Only an Admin manages accounts and the mode.")
    if configure and not who.configurator:
        raise HTTPException(403, "Only a PowerUser or Admin changes settings.")
    if run and not who.can_run:
        raise HTTPException(403, "A Reader views results; a Creator or above runs the calculation.")
    return who


def strip_costs(value):
    """Every rate and cost removed, at any depth. Used for everyday users and for every hand-off file."""
    if isinstance(value, dict):
        return {k: strip_costs(v) for k, v in value.items() if k not in COST_KEYS}
    if isinstance(value, list):
        return [strip_costs(v) for v in value]
    return value


def settings_for(who: Who, settings: dict) -> dict:
    """Configurators see every setting; everyday users see the rest read-only, with cost settings left out.

    A note a configurator wrote is free text and may name a rate, so everyday users read the shipped note instead.
    """
    if who.configurator:
        return settings
    shipped = seed_settings()
    seen = {}
    for k, v in settings.items():
        if v.get("cost"):
            continue
        shown = strip_costs(v)
        shown["note"] = shipped.get(k, {}).get("note", "")
        seen[k] = shown
    return seen


def users(s: Session) -> list[User]:
    return list(s.scalars(select(User).order_by(User.username)))
