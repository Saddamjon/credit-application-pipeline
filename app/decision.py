from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from app.schemas import (
    CreditApplication,
    DecisionOutcome,
    DecisionType,
    EmploymentStatus,
)


def make_decision(application: CreditApplication) -> DecisionOutcome:
    """Apply a deterministic, explainable score in the range 0..100."""

    payment = (
        application.requested_amount / application.requested_term_months
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    payment_ratio = (payment / application.monthly_income).quantize(
        Decimal("0.0001"), rounding=ROUND_HALF_UP
    )
    amount_to_income = application.requested_amount / application.monthly_income

    score = 0
    reasons: list[str] = []
    hard_rejection_reasons: list[str] = []

    if payment_ratio <= Decimal("0.35"):
        score += 40
    elif payment_ratio <= Decimal("0.50"):
        score += 20
        reasons.append("monthly payment is between 35% and 50% of income")
    else:
        reasons.append("monthly payment exceeds 50% of income")

    if amount_to_income <= Decimal("6"):
        score += 25
    elif amount_to_income <= Decimal("12"):
        score += 15
    elif amount_to_income <= Decimal("18"):
        score += 5
    else:
        reasons.append("requested amount is too high relative to monthly income")

    employment_points = {
        EmploymentStatus.EMPLOYED: 20,
        EmploymentStatus.SELF_EMPLOYED: 20,
        EmploymentStatus.RETIRED: 10,
        EmploymentStatus.STUDENT: 5,
        EmploymentStatus.UNEMPLOYED: 0,
    }
    score += employment_points[application.employment_status]

    if application.employment_duration_months >= 24:
        score += 10
    elif application.employment_duration_months >= 6:
        score += 5
    else:
        reasons.append("employment history is shorter than 6 months")

    if application.existing_loans_count == 0:
        score += 5
    elif application.existing_loans_count <= 2:
        score += 3
    else:
        reasons.append("client already has more than two loans")

    if application.employment_status is EmploymentStatus.UNEMPLOYED:
        hard_rejection_reasons.append("unemployed applicants are not eligible")
    if application.monthly_income < Decimal("1000"):
        hard_rejection_reasons.append("monthly income is below the minimum")
    if application.existing_loans_count >= 4:
        hard_rejection_reasons.append("too many existing loans")

    approved = score >= 70 and not hard_rejection_reasons
    if approved:
        reasons.append("score meets the approval threshold")
    else:
        reasons.extend(hard_rejection_reasons)
        if score < 70:
            reasons.append("score is below the approval threshold of 70")

    return DecisionOutcome(
        decision=DecisionType.APPROVED if approved else DecisionType.REJECTED,
        score=score,
        estimated_monthly_payment=payment,
        payment_to_income_ratio=payment_ratio,
        reasons=reasons,
    )
