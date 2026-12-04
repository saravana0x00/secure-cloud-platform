# 0007: Rank posture findings by category and count skips as not passed

Status: Accepted
Date: 2026-12

## Context
Open-source Checkov often leaves the `severity` field empty, so findings cannot be ranked by severity. A pass rate that
counts accepted risks as passes would look better than the reality.

## Decision
The report ranks open findings by category, using keywords in the check name, in this order: public exposure,
encryption, identity and access, logging, network isolation, recovery. The pass rate counts skipped checks as not
passed, and accepted risks are listed with their written reasons.

## Alternatives considered
- **Invent severities:** looks precise, but is not backed by data.
- **Rank by check ID:** meaningless for risk.
- **Count skips as passes:** flatters the result.

## Consequences
- Better: a readable, reproducible report that shows accepted risk instead of hiding it.
- Worse: the keyword ranking is a heuristic and can file a check under the wrong category.
- Limit: the report reads Terraform code, not deployed resources, so it cannot see drift. The threat model says so.
