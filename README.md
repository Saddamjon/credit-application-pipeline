# Credit Application Pipeline

[Русская версия](README.ru.md)

A small asynchronous service: FastAPI validates a loan application and publishes
it to RabbitMQ, and a separate worker calculates a transparent score and saves
the application together with the result in PostgreSQL.

**Stack:** Python, FastAPI, Pydantic, RabbitMQ, PostgreSQL, SQLAlchemy, Docker Compose.

## Architecture

The API returns `202 Accepted` as soon as the message is confirmed as published.
The worker validates the message again, makes a decision and acknowledges the
message only after a successful database commit. `client_id` is unique: a repeated
application does not create a second result and is safely acknowledged by the worker.

## Quick start

Requires Docker and Docker Compose.

```bash
docker compose up --build -d
docker compose ps
```

After startup:

- Swagger UI: <http://localhost:8000/docs>
- RabbitMQ Management: <http://localhost:15672> (`credit` / `credit`)
- API health check: <http://localhost:8000/health>

Stop the environment:

```bash
docker compose down
```

## Example request

```bash
curl -i -X POST http://localhost:8000/applications \
  -H 'Content-Type: application/json' \
  -d '{
    "client_id": 1086,
    "full_name": "Шариф Каримов",
    "birth_date": "1980-03-24",
    "national_id": "49CC7681090",
    "phone": "+992988942330",
    "email": "user359@gmail.com",
    "monthly_income": 9335.54,
    "employment_status": "self_employed",
    "employment_duration_months": 74,
    "requested_amount": 30487.01,
    "requested_term_months": 6,
    "existing_loans_count": 2,
    "region": "Истаравшан",
    "marital_status": "divorced",
    "dependents_count": 2,
    "application_date": "2026-04-22"
  }'
```

The response contains an identifier, for example:

```json
{"application_id":"f148afc3-e26d-4994-b926-bc46a20c0559","status":"queued"}
```

Get the result after processing:

```bash
curl http://localhost:8000/applications/f148afc3-e26d-4994-b926-bc46a20c0559
```

Until processing is finished, the endpoint may return `404` explaining that the
application is still being processed.

## Validation

All 16 fields are required. Unknown fields are rejected. Main rules:

- dates are ISO `YYYY-MM-DD`, the application date is not in the future, age is 18 to 100;
- phone is `+992` followed by 9 digits; spaces, hyphens and brackets are removed;
- email and national ID are checked by format;
- income and amount are positive, term is 1 to 120 months;
- counters and employment duration are non-negative and capped at reasonable maximums;
- categories are accepted only from the enumerations in the dataset description;
- letter case of categories and email, and surrounding spaces, are normalized;
- employment duration cannot exceed what is physically possible for the applicant's age.

Request body errors return the standard FastAPI `422` response with the exact
path to the invalid field. A RabbitMQ publishing error returns `503`.

## Decision rule

Scoring is deterministic and gives 0 to 100 points:

| Factor | Points |
|---|---:|
| Payment / income ≤ 35%; ≤ 50% | 40; 20 |
| Amount / monthly income ≤ 6; ≤ 12; ≤ 18 | 25; 15; 5 |
| Employed or self-employed; retired; student | 20; 10; 5 |
| Employment ≥ 24 months; ≥ 6 months | 10; 5 |
| No active loans; two or fewer | 5; 3 |

Approval requires at least 70 points. Regardless of the score, applications are
rejected for unemployed applicants, income below 1000 somoni, or four or more loans.
The calculation is illustrative and is intended only to demonstrate the architecture.

## Checking the CSV dataset

The script converts numeric columns and sends all rows to the API. Invalid values
are not masked: the API rejects them, and the script prints the row number and the response.

```bash
python scripts/submit_dataset.py ../upload/credit_applications_test_dataset.csv
```

The CSV contains repeated `client_id` values: the first processed application is
saved, and later duplicates are logged and ignored by the worker.

## Tests

Basic unit tests do not require running RabbitMQ or PostgreSQL:

```bash
python -m unittest discover -s tests -v
```

They check required fields, formats, ranges, categories, normalization, the
cross-field age/employment check, positive and negative decisions, and that
scoring is deterministic.

## Project structure

```text
app/main.py          REST API
app/schemas.py       Pydantic validation and DTOs
app/messaging.py     RabbitMQ publishing and queue declaration
app/worker.py        consumer and error handling
app/decision.py      pure scoring function
app/models.py        SQLAlchemy model
app/database.py      PostgreSQL connection and sessions
scripts/             test CSV uploader
tests/               unit tests
```
