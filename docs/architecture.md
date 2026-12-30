# Architecture and verification status

## Processing path exercised
1. A CSV object is placed in the S3 `incoming/` prefix.
2. The Python Lambda handler receives an S3 event.
3. The function parses and validates each row.
4. Accepted rows are written to S3 under `processed/`.
5. Rejected rows are written under `rejected/` with a rejection reason.
6. Lambda logs and aggregate counts can be reviewed in CloudWatch.

## Queue design configured
An SQS processing queue and dead-letter queue were configured. A redrive policy and Lambda event source mapping were also configured; the mapping was disabled during troubleshooting.

The S3 notification was configured to publish object-created notifications to SQS, but successful delivery of a real object-created event to the queue has not been confirmed. Therefore, the full S3-to-SQS-to-Lambda flow remains pending validation.

## Event formats supported by the handler
- Direct S3 notifications in `Records`.
- SQS messages whose JSON `body` contains an S3 notification.

The handler ignores the S3 `s3:TestEvent` control message because it does not identify an object to process.

## Operational considerations
- Keep input and output prefixes separate to avoid recursive processing.
- Scope S3 and SQS IAM permissions to the resources needed by the function.
- Configure the SQS visibility timeout appropriately for the Lambda timeout.
- Inspect DLQ messages before redriving them.
- Avoid logging transaction payloads; log aggregate counts and object identifiers.
