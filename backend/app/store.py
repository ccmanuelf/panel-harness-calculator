"""The app's own store: one database file holding accounts, settings versions, saved results and last inputs.

Written with SQLAlchemy and plain column types only, so moving to PostgreSQL later is a change of connection string.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, create_engine, delete, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from .settings_store import seed_settings

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "calculator.db"


def database_url() -> str:
    """CALCULATOR_DATABASE_URL wins; else one SQLite file under backend/data/, which git ignores."""
    url = os.environ.get("CALCULATOR_DATABASE_URL")
    if url:
        return url
    DEFAULT_DB.parent.mkdir(mode=0o700, parents=True, exist_ok=True)  # saved results stay this user's
    return f"sqlite:///{DEFAULT_DB}"


def now() -> datetime:
    return datetime.now(UTC)


def stamp(when: datetime) -> str:
    """ISO 8601 with its UTC offset. SQLite hands back times without one; they were stored in UTC."""
    return (when if when.tzinfo else when.replace(tzinfo=UTC)).isoformat()


class Base(DeclarativeBase):
    pass


class Meta(Base):
    __tablename__ = "meta"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(256))


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    role: Mapped[str] = mapped_column(String(16))
    password_hash: Mapped[str] = mapped_column(String(256))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class SignIn(Base):
    __tablename__ = "sign_ins"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class SettingsVersion(Base):
    __tablename__ = "settings_versions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    created_by: Mapped[str] = mapped_column(String(64))
    note: Mapped[str] = mapped_column(String(500), default="")
    settings: Mapped[dict] = mapped_column(JSON)


class SavedResult(Base):
    """Add-only: nothing in the app updates a row here, and only the public demo deletes one (keep_newest). A rerun
    makes a new one."""
    __tablename__ = "results"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    created_by: Mapped[str] = mapped_column(String(64))
    name: Mapped[str] = mapped_column(String(200))
    settings_version: Mapped[int] = mapped_column(ForeignKey("settings_versions.id"))
    inputs: Mapped[dict] = mapped_column(JSON)
    overrides: Mapped[dict] = mapped_column(JSON)
    differs_from_default: Mapped[list] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(JSON)


class VisitorResult(Base):
    """On the public demo (CALCULATOR_DEMO=1), the visitor a saved result belongs to: a hash of the browser's
    anonymous visitor cookie, so each browser sees only its own results. Empty when the demo is off."""
    __tablename__ = "visitor_results"
    result_id: Mapped[int] = mapped_column(ForeignKey("results.id"), primary_key=True)
    visitor: Mapped[str] = mapped_column(String(64), index=True)


class LastInputs(Base):
    __tablename__ = "last_inputs"
    who: Mapped[str] = mapped_column(String(64), primary_key=True)
    inputs: Mapped[dict] = mapped_column(JSON)


class Store:
    def __init__(self, url: str | None = None, demo: bool = False) -> None:
        self.demo = demo  # the public demo: always solo, each browser its own visitor, shared settings read-only
        url = url or database_url()
        args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        self.engine = create_engine(url, connect_args=args)
        Base.metadata.create_all(self.engine)
        if url == f"sqlite:///{DEFAULT_DB}" and DEFAULT_DB.exists():
            os.chmod(DEFAULT_DB, 0o600)  # only this user reads the saved results
        self.session = sessionmaker(self.engine, expire_on_commit=False)
        with self.session() as s:
            if s.scalar(select(SettingsVersion.id).limit(1)) is None:
                s.add(SettingsVersion(created_by="seed file", note="Shipped defaults", settings=seed_settings()))
            if s.get(Meta, "mode") is None:
                s.add(Meta(key="mode", value="solo"))
            s.commit()

    def mode(self, s: Session) -> str:
        """The stored mode; the public demo is always solo, whatever is stored."""
        return "solo" if self.demo else s.get(Meta, "mode").value

    def current_settings(self, s: Session) -> SettingsVersion:
        return s.scalars(select(SettingsVersion).order_by(SettingsVersion.id.desc()).limit(1)).one()


def keep_newest(s: Session, visitor: str, per_visitor: int, total: int) -> None:
    """The public demo only: keeps the newest ``per_visitor`` saved results of this visitor and the newest ``total``
    on the demo, deleting the older ones, and the last inputs of visitors who still hold a saved result. Every saved
    result on the demo belongs to a visitor (VisitorResult), so the last inputs never outnumber ``total`` either."""
    older = list(s.scalars(select(VisitorResult.result_id).where(VisitorResult.visitor == visitor)
                           .order_by(VisitorResult.result_id.desc()).offset(per_visitor)))
    older += s.scalars(select(SavedResult.id).order_by(SavedResult.id.desc()).offset(total))
    if older:
        s.execute(delete(VisitorResult).where(VisitorResult.result_id.in_(older)))
        s.execute(delete(SavedResult).where(SavedResult.id.in_(older)))
    s.execute(delete(LastInputs).where(LastInputs.who.not_in(select(VisitorResult.visitor))))
