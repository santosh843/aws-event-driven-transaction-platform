# Infrastructure notes

The AWS resources were configured through the AWS Console. Account-specific identifiers are intentionally omitted.

## Configured resources
- S3 bucket with `incoming/`, `processed/`, and `rejected/` prefixes.
- Python Lambda function for CSV validation.
- SQS processing queue.
- SQS dead-letter queue and redrive policy.
- Lambda event source mapping from SQS.
- IAM execution role and CloudWatch logging permissions.

## Permissions
The Lambda role needs narrowly scoped permissions to read incoming objects, write output objects, and publish logs. For SQS-triggered processing, grant the required SQS receive, delete, and queue-attribute permissions.

S3 needs permission to send notifications to the intended SQS queue, constrained by source bucket and source account.

**Important:** the S3-to-SQS object notification path is still under validation. A configured policy alone does not prove successful delivery.

Do not add credentials, account IDs, bucket ARNs, or private records to this repository.
