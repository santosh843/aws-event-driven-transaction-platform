# AWS Event-Driven Transaction Processing Platform

A Python/AWS portfolio project for ingesting transaction CSV files, validating records, and separating accepted and rejected rows.

> **Verification status:** The S3-to-Lambda CSV processing path was exercised and produced valid/rejected outputs. SQS, a dead-letter queue (DLQ), and a Lambda event source mapping were configured. End-to-end delivery of S3 object notifications to SQS is still being validated and is not claimed as complete.

## Architecture

```mermaid
flowchart LR
  A[CSV upload] --> B[S3 incoming/]
  B --> C[Python Lambda: validate CSV]
  C --> D[S3 processed/]
  C --> E[S3 rejected/]
  B -. notification under validation .-> F[SQS processing queue]
  F --> G[Lambda event source mapping]
  F -. retry limit exceeded .-> H[SQS dead-letter queue]
  C --> I[CloudWatch Logs]
```

## Features
- Parses CSV transaction records.
- Checks required columns, positive numeric amount, and ISO date format.
- Writes accepted records to `processed/`.
- Writes rejected records to `rejected/` with a rejection reason.
- Supports direct S3 notifications and SQS messages containing S3 notifications.
- Includes local unit tests for validation behavior.

## Technology
Amazon S3, AWS Lambda, Amazon SQS, SQS DLQ, AWS IAM, Amazon CloudWatch, Python.

## Repository structure
```text
src/lambda_function.py
tests/test_validation.py
sample-data/transactions.csv
infrastructure/README.md
infrastructure/sqs-queue-policy.example.json
docs/architecture.md
.github/workflows/tests.yml
requirements-dev.txt
```

## Run tests locally
Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

## Lambda configuration
Handler: `src.lambda_function.lambda_handler`

Optional environment variables:
- `OUTPUT_BUCKET`: output bucket; defaults to the source bucket.
- `PROCESSED_PREFIX`: defaults to `processed/`.
- `REJECTED_PREFIX`: defaults to `rejected/`.

The Lambda role must have narrowly scoped S3 read/write permissions and CloudWatch logging permissions. For SQS-triggered processing, grant the required SQS receive/delete permissions.

## Input CSV schema
`transaction_id,transaction_date,customer_id,amount,currency`

The included sample data is synthetic. Adapt field-level validation to the actual source system before production use.

## Security
- Never commit AWS credentials, tokens, account IDs, bucket names/ARNs, or private transaction data.
- Prefer IAM execution roles over embedded credentials.
- Keep deployment-specific values in environment/configuration.
- The SQS policy file contains placeholders and must be adapted locally.

## Known limitations / next steps
- [ ] Verify real S3 object-created notifications arrive in SQS.
- [ ] Re-enable and verify the SQS-to-Lambda event source mapping after delivery is confirmed.
- [ ] Demonstrate retry behavior and a message reaching the DLQ.
- [ ] Add infrastructure as code (Terraform).
- [ ] Expand tests for malformed files, duplicate records, and large inputs.
