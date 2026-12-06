#!/usr/bin/env bash
# Synthesizes both CDK environments and asserts on the resulting CloudFormation
# templates. Does NOT need live AWS credentials — `cdk synth` resolves the
# account/region as CloudFormation pseudo-parameters, not real API calls.
#
# Usage: run from the repo root: bash .claude/skills/run-image-processor/smoke.sh
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
REPO_ROOT="$PWD"
CDK_DIR="$REPO_ROOT/cdk"

pass() { echo "PASS: $1"; }
fail() { echo "FAIL: $1"; exit 1; }

echo "== uv sync =="
uv sync --frozen --dev

for env in dev prod; do
  echo "== cdk synth --context environment=$env =="
  ( cd "$CDK_DIR" && rm -rf cdk.out && uv run --project .. cdk synth --context environment="$env" >/dev/null )

  template="$CDK_DIR/cdk.out/ImageProcessorInfra.template.json"
  [ -f "$template" ] || fail "$env: template not found at $template"

  # Resources present — matched by CloudFormation Type, not logical ID, so
  # renaming CDK construct IDs (e.g. "ImageBucket" -> something else) doesn't
  # break this check.
  bucket_key=$(jq -r '.Resources | to_entries[] | select(.value.Type == "AWS::S3::Bucket") | .key' "$template" | head -1)
  [ -n "$bucket_key" ] && pass "$env: S3 bucket resource present ($bucket_key)" || fail "$env: no S3 bucket resource"
  jq -e '.Resources | to_entries | any(.value.Type == "AWS::CloudFront::Distribution")' "$template" >/dev/null \
    && pass "$env: CloudFront distribution resource present" || fail "$env: no CloudFront distribution"

  # Outputs present — matched by the value they export, not their logical
  # name, so renaming CfnOutput ids doesn't break this check.
  jq -e --arg b "$bucket_key" '.Outputs | to_entries | any(.value.Value.Ref == $b)' "$template" >/dev/null \
    && pass "$env: output exporting bucket name present" || fail "$env: no output exports the bucket name"
  jq -e --arg b "$bucket_key" '.Outputs | to_entries | any(.value.Value["Fn::GetAtt"][0] == $b and .value.Value["Fn::GetAtt"][1] == "Arn")' "$template" >/dev/null \
    && pass "$env: output exporting bucket ARN present" || fail "$env: no output exports the bucket ARN"

  # Bucket removal policy differs by environment
  deletion_policy=$(jq -r ".Resources[\"$bucket_key\"].DeletionPolicy" "$template")
  if [ "$env" = "dev" ]; then
    [ "$deletion_policy" = "Delete" ] && pass "dev: bucket DeletionPolicy=Delete" || fail "dev: expected Delete, got $deletion_policy"
  else
    [ "$deletion_policy" = "Retain" ] && pass "prod: bucket DeletionPolicy=Retain" || fail "prod: expected Retain, got $deletion_policy"
  fi

  # CloudFront must not have public bucket access — block public access must be on
  block_public=$(jq -r ".Resources[\"$bucket_key\"].Properties.PublicAccessBlockConfiguration.BlockPublicAcls" "$template")
  [ "$block_public" = "true" ] && pass "$env: bucket blocks public access" || fail "$env: bucket does not block public access"
done

echo "== invalid environment context is rejected =="
if ( cd "$CDK_DIR" && uv run --project .. cdk synth --context environment=staging >/dev/null 2>&1 ); then
  fail "expected non-dev/prod environment to fail synth"
else
  pass "invalid environment context rejected"
fi

echo
echo "All smoke checks passed."
