import os
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

load_dotenv()
ROOT = Path(os.getenv("STORAGE_DIR", "storage")).resolve()
engine = create_engine(
    os.getenv("DATABASE_URL", "sqlite:///coach.db"), pool_pre_ping=True
)
Session = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Video(Base):
    __tablename__ = "videos"
    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    width: Mapped[int]
    height: Mapped[int]
    fps: Mapped[float]
    duration_s: Mapped[float]
    codec: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    status: Mapped[str] = mapped_column(default="uploaded")


class Account(Base):
    __tablename__ = "accounts"
    id: Mapped[str] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    password_hash: Mapped[str]


class Preference(Base):
    __tablename__ = "preferences"
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), primary_key=True)
    hand: Mapped[str]


class SessionName(Base):
    __tablename__ = "session_names"
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), primary_key=True)
    title: Mapped[str]


class Login(Base):
    __tablename__ = "logins"
    digest: Mapped[str] = mapped_column(primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"))
    expires: Mapped[float]


class Ownership(Base):
    """A separate relation keeps pre-account videos private and unassigned."""

    __tablename__ = "ownership"
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)


class Analysis(Base):
    __tablename__ = "match_analysis"
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id"), primary_key=True)
    token: Mapped[str]
    status: Mapped[str]
    progress: Mapped[int]
    modified: Mapped[float]
    settings: Mapped[dict] = mapped_column(JSON)
    summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    active: Mapped[str | None]


class TrainingSession(Base):
    """Immutable analysis revisions. Large per-frame artifacts live under their token."""

    __tablename__ = "training_sessions"
    token: Mapped[str] = mapped_column(primary_key=True)
    video_id: Mapped[str] = mapped_column(
        ForeignKey("videos.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    settings: Mapped[dict] = mapped_column(JSON)
    summary: Mapped[dict] = mapped_column(JSON)
    evidence: Mapped[list] = mapped_column(JSON)


def revision(key, token, report):
    return TrainingSession(
        video_id=key,
        token=token,
        settings=report["config"],
        summary=report["summary"],
        evidence=report["evidence"],
    )
