"""Integration test: run the remediation tool as a program against LocalStack.

Skipped unless RUN_INTEGRATION=1, because it needs LocalStack running.
"""
import os
import subprocess
import sys
import uuid
from pathlib import Path

import boto3
import pytest

TOOL = Path(__file__).parent / "s3_remediate.py"
ENDPOINT = os.environ.get("AWS_ENDPOINT_URL", "http://localhost:4566")

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_INTEGRATION") != "1",
    reason="integration test: needs LocalStack, set RUN_INTEGRATION=1 to run it",
)


def run_tool(*args):
    return subprocess.run(
        [sys.executable, str(TOOL), *args],
        capture_output=True,
        text=True,
    )


@pytest.fixture
def drifted_bucket():
    s3 = boto3.client(
        "s3",
        endpoint_url=ENDPOINT,
        region_name="us-east-1",
        aws_access_key_id="test",
        aws_secret_access_key="test",
    )
    name = f"it-drift-{uuid.uuid4().hex[:8]}"
    s3.create_bucket(Bucket=name)
    # Simulate someone switching the protections off by hand
    s3.delete_public_access_block(Bucket=name)
    s3.delete_bucket_encryption(Bucket=name)
    yield name
    s3.delete_bucket(Bucket=name)


def test_detect_fix_and_verify(drifted_bucket):
    bucket = drifted_bucket

    # 1. Report mode finds both problems and exits non-zero
    report = run_tool()
    assert report.returncode == 1
    assert f"[FINDING] {bucket}: public access is not fully blocked" in report.stdout
    assert f"[FINDING] {bucket}: no default encryption" in report.stdout

    # 2. Fix mode repairs both
    fix = run_tool("--fix")
    assert fix.returncode == 0
    assert f"[FIXED]   {bucket}: public access block applied" in fix.stdout
    assert f"[FIXED]   {bucket}: default encryption (SSE-S3) applied" in fix.stdout

    # 3. A second report finds nothing fixable on this bucket
    after = run_tool()
    assert f"[FINDING] {bucket}" not in after.stdout