from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import Date, DateTime, Integer, JSON, Numeric, String, Uuid, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.schemas import ApplicationEnvelope, DecisionOutcome


class Base(DeclarativeBase):
    pass


class CreditApplicationRecord(Base):
    __tablename__ = "credit_applications"

    application_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    client_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    birth_date: Mapped[date] = mapped_column(Date, nullable=False)
    national_id: Mapped[str] = mapped_column(String(32), nullable=False)
    phone: Mapped[str] = mapped_column(String(13), nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    monthly_income: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    employment_status: Mapped[str] = mapped_column(String(32), nullable=False)
    employment_duration_months: Mapped[int] = mapped_column(Integer, nullable=False)
    requested_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    requested_term_months: Mapped[int] = mapped_column(Integer, nullable=False)
    existing_loans_count: Mapped[int] = mapped_column(Integer, nullable=False)
    region: Mapped[str] = mapped_column(String(100), nullable=False)
    marital_status: Mapped[str] = mapped_column(String(16), nullable=False)
    dependents_count: Mapped[int] = mapped_column(Integer, nullable=False)
    application_date: Mapped[date] = mapped_column(Date, nullable=False)

    decision: Mapped[str] = mapped_column(String(16), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_monthly_payment: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False
    )
    payment_to_income_ratio: Mapped[Decimal] = mapped_column(
        Numeric(10, 4), nullable=False
    )
    reasons: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    @classmethod
    def from_result(
        cls,
        envelope: ApplicationEnvelope,
        outcome: DecisionOutcome,
    ) -> "CreditApplicationRecord":
        application = envelope.application
        values: dict[str, Any] = application.model_dump(mode="python")
        values["employment_status"] = application.employment_status.value
        values["marital_status"] = application.marital_status.value
        return cls(
            application_id=envelope.application_id,
            **values,
            decision=outcome.decision.value,
            score=outcome.score,
            estimated_monthly_payment=outcome.estimated_monthly_payment,
            payment_to_income_ratio=outcome.payment_to_income_ratio,
            reasons=outcome.reasons,
        )
