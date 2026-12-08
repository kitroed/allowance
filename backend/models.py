from __future__ import annotations

from datetime import UTC, date, datetime

from flask import current_app
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


def utcnow() -> datetime:
    """Current UTC time as a naive datetime (matches our DateTime columns)."""
    return datetime.now(UTC).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    monthly_allowance: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    starting_balance: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    allowance_start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, nullable=False
    )

    transactions: Mapped[list[Transaction]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    withdrawal_requests: Mapped[list[WithdrawalRequest]] = relationship(
        "WithdrawalRequest",
        back_populates="user",
        foreign_keys="WithdrawalRequest.user_id",
    )

    resolved_requests: Mapped[list[WithdrawalRequest]] = relationship(
        "WithdrawalRequest",
        back_populates="resolver",
        foreign_keys="WithdrawalRequest.resolved_by",
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "display_name": self.display_name,
            "is_admin": self.is_admin,
            "monthly_allowance": self.monthly_allowance,
            "starting_balance": self.starting_balance,
            "allowance_start_date": self.allowance_start_date.isoformat()
            if self.allowance_start_date
            else None,
        }


class Transaction(db.Model):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    description: Mapped[str] = mapped_column(String(256), default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, nullable=False
    )

    user: Mapped[User] = relationship("User", back_populates="transactions")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "type": self.type,
            "amount": self.amount,
            "description": self.description,
            "created_at": self.created_at.isoformat(),
        }


class WithdrawalRequest(db.Model):
    __tablename__ = "withdrawal_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    reason: Mapped[str] = mapped_column(String(256), default="")
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    resolved_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )

    user: Mapped[User] = relationship(
        "User", back_populates="withdrawal_requests", foreign_keys=[user_id]
    )

    resolver: Mapped[User | None] = relationship(
        "User", back_populates="resolved_requests", foreign_keys=[resolved_by]
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "amount": self.amount,
            "reason": self.reason,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "resolved_by": self.resolved_by,
        }


class AllowanceChange(db.Model):
    """A parent's change to a child's monthly allowance, shown to the child
    on their dashboard until they dismiss it."""

    __tablename__ = "allowance_changes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    old_amount: Mapped[float] = mapped_column(Float, nullable=False)
    new_amount: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, nullable=False
    )
    seen_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Settings(db.Model):
    """App-wide settings editable by a parent. A single row (id 1)."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Annualized rates as fractions (0.05 = 5%).
    savings_interest_rate: Mapped[float] = mapped_column(Float, nullable=False)
    credit_interest_rate: Mapped[float] = mapped_column(Float, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    def to_dict(self):
        return {
            "savings_interest_rate": self.savings_interest_rate,
            "credit_interest_rate": self.credit_interest_rate,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


def get_settings() -> Settings:
    """The settings row, created on first use from the env-configured defaults."""
    settings = db.session.get(Settings, 1)
    if settings is None:
        settings = Settings(
            id=1,
            savings_interest_rate=current_app.config["SAVINGS_INTEREST_RATE"],
            credit_interest_rate=current_app.config["CREDIT_INTEREST_RATE"],
        )
        db.session.add(settings)
        db.session.flush()
    return settings
