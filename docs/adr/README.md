# Architecture decision records

Short write-ups of the main design decisions in this repository: what was decided, why, and what it costs.
Each record states the alternatives that were considered and the consequences, including the downsides.

Records are numbered in the order they were written. A record is not edited when circumstances change.
Instead a new record supersedes it and the old one's status is updated to say so.

| # | Decision | Status |
|---|---|---|
| [0001](0001-localstack-pinned-for-aws-testing.md) | Test the AWS baseline against a pinned LocalStack | Accepted |
| [0002](0002-pin-ci-dependencies-and-use-dependabot.md) | Pin CI dependencies to immutable versions and let Dependabot propose updates | Accepted |
| [0003](0003-fix-or-skip-with-a-written-reason.md) | Every scanner finding is fixed or skipped with a written reason | Accepted |
| [0004](0004-image-vulnerability-gate-and-pip-removal.md) | Gate on fixable image vulnerabilities and remove pip from the final image | Accepted |
| [0005](0005-keyless-signing-by-digest.md) | Sign images keylessly, by digest | Accepted |
| [0006](0006-azure-module-validated-and-scanned-only.md) | Validate and scan the Azure module, never apply it | Accepted |
| [0007](0007-posture-report-method.md) | Rank posture findings by category and count skips as not passed | Accepted |
| [0008](0008-branch-protection-without-required-review.md) | Protect `main` with required checks and no bypass, without required human review | Accepted |
| [0009](0009-local-kubernetes-cluster-for-hardening.md) | Use a local kind cluster with Calico for Kubernetes hardening | Accepted |

## Template

```
# NNNN: Title

Status: Proposed, Accepted, or Superseded by NNNN
Date: YYYY-MM

## Context
What problem or constraint forced a decision?

## Decision
What was decided, in one or two sentences.

## Alternatives considered
What else was possible, and why it was not chosen.

## Consequences
What gets better, what gets worse, and what must be watched.
```
