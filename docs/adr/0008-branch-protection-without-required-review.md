# 0008: Protect `main` with required checks and no bypass, without required human review

Status: Accepted
Date: 2026-11

## Context
A control that its owner can switch off is only advice. A required human reviewer is the usual second control, but this
repository has one maintainer, and GitHub does not let an author approve their own pull request.

## Decision
Require nine status checks before merging, and disable administrator bypass. Do not require a human review for now.

## Alternatives considered
- **Required review:** would block all merges in a one-person repository.
- **Leave bypass on:** one click removes every control.
- **Remove the checks to get past a stuck pull request:** hides the problem the check exists to catch.

## Consequences
- Better: no change can merge with a failing check, including by the owner.
- Worse: a single person can still change a check and merge it. This is the top residual risk in the threat model.
- Watch: adding a required check while pull requests are open can leave a check pending on them. Merging `main` into
  the branch is the reliable fix. Closing and reopening was not.
- Revisit: add required review and CODEOWNERS for the workflow folder once a second person has access.
