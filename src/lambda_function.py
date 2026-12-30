"""CSV transaction validation handler for AWS Lambda."""
from __future__ import annotations

import csv
import io
import json
import os
from datetime import date
from typing import Any

import boto3

s3 = boto3.client("s3")
REQUIRED_COLUMNS = ("transaction_id", "transaction_date", "customer_id", "amount", "currency")


def validate_transaction(row: dict[str, str]) -> tuple[bool, str]:
    """Validate one transaction row and return (is_valid, rejection_reason)."""
    missing = [name for name in REQUIRED_COLUMNS if not (row.get(name) or "").strip()]
    if missing:
        return False, f"Missing required field(s): {', '.join(missing)}"
    try:
        amount = float(row["amount"])
    except (TypeError, ValueError):
        return False, "Amount must be numeric"
    if amount <= 0:
        return False, "Amount must be greater than zero"
    try:
        date.fromisoformat(row["transaction_date"].strip())
    except (TypeError, ValueError):
        return False, "Transaction date must use YYYY-MM-DD format"
    return True, ""


def process_csv_text(csv_text: str) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Split CSV rows into valid and rejected records."""
    reader = csv.DictReader(io.StringIO(csv_text))
    if reader.fieldnames is None:
        raise ValueError("CSV file is empty or has no header row")
    missing = [name for name in REQUIRED_COLUMNS if name not in reader.fieldnames]
    if missing:
        raise ValueError(f"CSV is missing required column(s): {', '.join(missing)}")
    valid, rejected = [], []
    for raw_row in reader:
        row = {key: (value or "").strip() for key, value in raw_row.items() if key is not None}
        accepted, reason = validate_transaction(row)
        if accepted:
            valid.append(row)
        else:
            row["rejection_reason"] = reason
            rejected.append(row)
    return valid, rejected


def _event_s3_objects(event: dict[str, Any]) -> list[tuple[str, str]]:
    """Extract S3 bucket/key tuples from direct S3 or SQS-wrapped events."""
    found: list[tuple[str, str]] = []
    records = event.get("Records", [])
    if records and records[0].get("eventSource") == "aws:s3":
        for record in records:
            item = record.get("s3", {})
            bucket = item.get("bucket", {}).get("name")
            key = item.get("object", {}).get("key")
            if bucket and key:
                found.append((bucket, key))
        return found
    for message in records:
        try:
            payload = json.loads(message.get("body", ""))
        except (TypeError, json.JSONDecodeError):
            continue
        if payload.get("Event") == "s3:TestEvent":
            continue
        for record in payload.get("Records", []):
            item = record.get("s3", {})
            bucket = item.get("bucket", {}).get("name")
            key = item.get("object", {}).get("key")
            if bucket and key:
                found.append((bucket, key))
    return found


def _csv_output(rows: list[dict[str, str]], columns: tuple[str, ...] | list[str]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def process_s3_object(bucket: str, key: str) -> dict[str, int]:
    """Read, validate, and write valid/rejected CSV objects."""
    response = s3.get_object(Bucket=bucket, Key=key)
    content = response["Body"].read().decode("utf-8-sig")
    valid, rejected = process_csv_text(content)
    output_bucket = os.getenv("OUTPUT_BUCKET", bucket)
    base = key.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    if valid:
        s3.put_object(
            Bucket=output_bucket,
            Key=f"{os.getenv('PROCESSED_PREFIX', 'processed/')}{base}_valid.csv",
            Body=_csv_output(valid, REQUIRED_COLUMNS).encode("utf-8"),
            ContentType="text/csv",
        )
    if rejected:
        columns = list(REQUIRED_COLUMNS) + ["rejection_reason"]
        s3.put_object(
            Bucket=output_bucket,
            Key=f"{os.getenv('REJECTED_PREFIX', 'rejected/')}{base}_rejected.csv",
            Body=_csv_output(rejected, columns).encode("utf-8"),
            ContentType="text/csv",
        )
    return {"valid_count": len(valid), "rejected_count": len(rejected)}


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Handle either a direct S3 event or an SQS event wrapping S3 data."""
    objects = _event_s3_objects(event)
    if not objects:
        print("No S3 object records found; ignoring test or unsupported event.")
        return {"statusCode": 200, "body": json.dumps({"processed_objects": 0})}
    results = []
    for bucket, key in objects:
        counts = process_s3_object(bucket, key)
        results.append({"key": key, **counts})
        print(json.dumps(results[-1]))
    return {
        "statusCode": 200,
        "body": json.dumps({"processed_objects": len(results), "results": results}),
    }
