from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EmploymentStatus(str, Enum):
    EMPLOYED = "employed"
    SELF_EMPLOYED = "self_employed"
    UNEMPLOYED = "unemployed"
    RETIRED = "retired"
    STUDENT = "student"


class MaritalStatus(str, Enum):
    SINGLE = "single"
    MARRIED = "married"
    DIVORCED = "divorced"
    WIDOWED = "widowed"


class DecisionType(str, Enum):
    APPROVED = "approved"
    REJECTED = "rejected"


class CreditApplication(BaseModel):
    """Validated and normalized credit application received by the API."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        allow_inf_nan=False,
    )

    client_id: int = Field(gt=0, le=2_147_483_647)
    full_name: str = Field(min_length=3, max_length=200)
    birth_date: date
    national_id: str = Field(min_length=5, max_length=32)
    phone: str
    email: str = Field(max_length=254)
    monthly_income: Decimal = Field(gt=0, le=10_000_000)
    employment_status: EmploymentStatus
    employment_duration_months: int = Field(ge=0, le=720)
    requested_amount: Decimal = Field(gt=0, le=5_000_000)
    requested_term_months: int = Field(ge=1, le=120)
    existing_loans_count: int = Field(ge=0, le=20)
    region: str = Field(min_length=2, max_length=100)
    marital_status: MaritalStatus
    dependents_count: int = Field(ge=0, le=20)
    application_date: date

    @field_validator("full_name", "region", mode="before")
    @classmethod
    def normalize_human_text(cls, value: object) -> object:
        if isinstance(value, str):
            return " ".join(value.split())
        return value

    @field_validator("national_id", mode="before")
    @classmethod
    def normalize_national_id(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        normalized = value.strip().upper()
        if not re.fullmatch(r"[A-Z0-9-]{5,32}", normalized):
            raise ValueError(
                "national_id must contain 5-32 Latin letters, digits or hyphens"
            )
        return normalized

    @field_validator("phone", mode="before")
    @classmethod
    def normalize_phone(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        normalized = re.sub(r"[\s()\-]+", "", value)
        if not re.fullmatch(r"\+992\d{9}", normalized):
            raise ValueError("phone must have format +992XXXXXXXXX")
        return normalized

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        normalized = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,63}", normalized):
            raise ValueError("invalid email format")
        return normalized

    @field_validator("employment_status", "marital_status", mode="before")
    @classmethod
    def normalize_category(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @model_validator(mode="after")
    def validate_related_fields(self) -> Self:
        if self.application_date > date.today():
            raise ValueError("application_date cannot be in the future")
        if self.birth_date >= self.application_date:
            raise ValueError("birth_date must be before application_date")

        age = self.application_date.year - self.birth_date.year
        if (self.application_date.month, self.application_date.day) < (
            self.birth_date.month,
            self.birth_date.day,
        ):
            age -= 1
        if not 18 <= age <= 100:
            raise ValueError("applicant age must be between 18 and 100")

        maximum_possible_experience = max(0, age - 14) * 12
        if self.employment_duration_months > maximum_possible_experience:
            raise ValueError("employment duration is inconsistent with applicant age")
        return self


class ApplicationEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    application_id: UUID
    application: CreditApplication


class ApplicationAccepted(BaseModel):
    application_id: UUID
    status: Literal["queued"] = "queued"


class DecisionOutcome(BaseModel):
    model_config = ConfigDict(frozen=True)

    decision: DecisionType
    score: int = Field(ge=0, le=100)
    estimated_monthly_payment: Decimal
    payment_to_income_ratio: Decimal
    reasons: list[str]


class ProcessedApplication(BaseModel):
    application_id: UUID
    client_id: int
    decision: DecisionType
    score: int
    estimated_monthly_payment: Decimal
    payment_to_income_ratio: Decimal
    reasons: list[str]
    processed_at: datetime


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
