#!/usr/bin/env bash
set -euo pipefail
echo "[LocalStack Optional] Create S3 bucket and DynamoDB table for audit artifacts if LocalStack is running."
awslocal s3 mb s3://inversion-os-artifacts || true
awslocal dynamodb create-table \
  --table-name inversion-os-idempotency \
  --attribute-definitions AttributeName=id,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST || true
