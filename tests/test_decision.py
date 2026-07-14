from __future__ import annotations

import unittest
from decimal import Decimal

from app.decision import make_decision
from app.schemas import CreditApplication, DecisionType
from tests.helpers import valid_application_data


class DecisionTests(unittest.TestCase):
    def test_strong_application_is_approved(self) -> None:
        application = CreditApplication.model_validate(valid_application_data())

        outcome = make_decision(application)

        self.assertEqual(outcome.decision, DecisionType.APPROVED)
        self.assertEqual(outcome.score, 100)
        self.assertEqual(outcome.estimated_monthly_payment, Decimal("2500.00"))
        self.assertEqual(outcome.payment_to_income_ratio, Decimal("0.2500"))

    def test_high_payment_ratio_is_rejected(self) -> None:
        data = valid_application_data()
        data.update(monthly_income=3_000, requested_amount=100_000)
        application = CreditApplication.model_validate(data)

        outcome = make_decision(application)

        self.assertEqual(outcome.decision, DecisionType.REJECTED)
        self.assertLess(outcome.score, 70)
        self.assertIn(
            "monthly payment exceeds 50% of income",
            outcome.reasons,
        )

    def test_hard_rule_rejects_unemployed_applicant(self) -> None:
        data = valid_application_data()
        data["employment_status"] = "unemployed"
        application = CreditApplication.model_validate(data)

        outcome = make_decision(application)

        self.assertEqual(outcome.decision, DecisionType.REJECTED)
        self.assertIn("unemployed applicants are not eligible", outcome.reasons)

    def test_decision_is_deterministic(self) -> None:
        application = CreditApplication.model_validate(valid_application_data())
        self.assertEqual(make_decision(application), make_decision(application))


if __name__ == "__main__":
    unittest.main()
