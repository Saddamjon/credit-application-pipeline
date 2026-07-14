#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

INTEGER_FIELDS = {
    "client_id",
    "employment_duration_months",
    "requested_term_months",
    "existing_loans_count",
    "dependents_count",
}
NUMBER_FIELDS = {"monthly_income", "requested_amount"}


def convert_row(row: dict[str, str]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, raw_value in row.items():
        value = raw_value.strip()
        try:
            if key in INTEGER_FIELDS and value:
                result[key] = int(value)
            elif key in NUMBER_FIELDS and value:
                result[key] = float(value)
            else:
                result[key] = value
        except ValueError:
            # Keep dirty data unchanged so the API returns a validation error.
            result[key] = value
    return result


def submit(url: str, payload: dict[str, object]) -> tuple[int, str]:
    request = Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            return response.status, response.read().decode("utf-8")
    except HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Submit CSV applications to the API")
    parser.add_argument("csv_file", type=Path)
    parser.add_argument(
        "--url",
        default="http://localhost:8000/applications",
        help="submission endpoint",
    )
    args = parser.parse_args()

    accepted = 0
    rejected = 0
    with args.csv_file.open(encoding="utf-8-sig", newline="") as source:
        for line_number, row in enumerate(csv.DictReader(source), start=2):
            try:
                status_code, response_body = submit(args.url, convert_row(row))
            except URLError as exc:
                raise SystemExit(f"API is unavailable: {exc}") from exc
            if status_code == 202:
                accepted += 1
            else:
                rejected += 1
                print(
                    f"line={line_number} client_id={row.get('client_id')} "
                    f"status={status_code} response={response_body}"
                )

    print(f"accepted={accepted} rejected={rejected} total={accepted + rejected}")


if __name__ == "__main__":
    main()
