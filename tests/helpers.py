from __future__ import annotations

from datetime import date


def valid_application_data() -> dict[str, object]:
    today = date.today()
    application_date = today.replace(day=max(1, today.day - 1))
    birth_date = date(application_date.year - 30, 1, 15)
    return {
        "client_id": 1001,
        "full_name": "Шариф Каримов",
        "birth_date": birth_date.isoformat(),
        "national_id": "49cc7681090",
        "phone": "+992 98 894 2330",
        "email": " USER359@GMAIL.COM ",
        "monthly_income": 10_000,
        "employment_status": " EMPLOYED ",
        "employment_duration_months": 36,
        "requested_amount": 30_000,
        "requested_term_months": 12,
        "existing_loans_count": 0,
        "region": "  Душанбе  ",
        "marital_status": " MARRIED ",
        "dependents_count": 2,
        "application_date": application_date.isoformat(),
    }
