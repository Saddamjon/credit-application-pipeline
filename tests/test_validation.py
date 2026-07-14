from __future__ import annotations

import unittest

from pydantic import ValidationError

from app.schemas import CreditApplication, EmploymentStatus, MaritalStatus
from tests.helpers import valid_application_data


class CreditApplicationValidationTests(unittest.TestCase):
    def test_valid_application_is_normalized(self) -> None:
        application = CreditApplication.model_validate(valid_application_data())

        self.assertEqual(application.phone, "+992988942330")
        self.assertEqual(application.email, "user359@gmail.com")
        self.assertEqual(application.national_id, "49CC7681090")
        self.assertEqual(application.region, "Душанбе")
        self.assertEqual(application.employment_status, EmploymentStatus.EMPLOYED)
        self.assertEqual(application.marital_status, MaritalStatus.MARRIED)

    def test_missing_required_field_is_rejected(self) -> None:
        data = valid_application_data()
        del data["monthly_income"]

        with self.assertRaises(ValidationError):
            CreditApplication.model_validate(data)

    def test_invalid_phone_email_and_amount_are_rejected(self) -> None:
        invalid_values = {
            "phone": "983590502",
            "email": "user@@gmail.com",
            "requested_amount": -1,
        }
        for field, value in invalid_values.items():
            with self.subTest(field=field):
                data = valid_application_data()
                data[field] = value
                with self.assertRaises(ValidationError):
                    CreditApplication.model_validate(data)

    def test_unknown_category_is_rejected(self) -> None:
        data = valid_application_data()
        data["employment_status"] = "informal"

        with self.assertRaises(ValidationError):
            CreditApplication.model_validate(data)

    def test_experience_inconsistent_with_age_is_rejected(self) -> None:
        data = valid_application_data()
        data["employment_duration_months"] = 300

        with self.assertRaises(ValidationError):
            CreditApplication.model_validate(data)

    def test_extra_fields_are_rejected(self) -> None:
        data = valid_application_data()
        data["unexpected"] = "value"

        with self.assertRaises(ValidationError):
            CreditApplication.model_validate(data)


if __name__ == "__main__":
    unittest.main()
