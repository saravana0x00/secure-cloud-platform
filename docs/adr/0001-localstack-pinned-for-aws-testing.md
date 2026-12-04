# 0001: Test the AWS baseline against a pinned LocalStack

Status: Accepted
Date: 2026-11

## Context
The project must cost nothing and need no cloud account. The AWS baseline (S3, KMS, VPC, logging) still needs to be
applied and destroyed by Terraform to prove it works. LocalStack emulates AWS locally, but its free Community edition
was archived in March 2026, and newer images require an account and an auth token.

## Decision
Run LocalStack 4.14, which was reported as the last release that needs no authentication, and pin the image by
digest in the Compose file and in CI.

## Alternatives considered
- **Current LocalStack with a free account token:** works, but needs an account and a secret in CI.
- **A real AWS account on the free tier:** needs a card, risks charges, and puts credentials in the pipeline.
- **No deployment, only scanning:** cheaper, but then provider upgrades cannot be tested (see the AWS provider v6 update).

## Consequences
- Better: free, offline, repeatable, and no credentials anywhere.
- Worse: the emulator is frozen at an old version and will not get fixes. Some behaviour differs from real AWS, for
  example VPC flow log delivery reports `FAILED`, and encryption defaults follow current AWS behaviour.
- Watch: results show the code and provider are compatible, not that AWS itself behaves the same way. This is stated
  in the README and the threat model.
