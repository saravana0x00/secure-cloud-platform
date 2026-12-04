# 0002: Pin CI dependencies to immutable versions and let Dependabot propose updates

Status: Accepted
Date: 2026-11

## Context
Pipelines run third-party code with repository write access and, for the signing workflow, a signing identity. A version
tag such as `v4` can be moved by the owner at any time, so a compromised upstream account would run in this pipeline on
the next build.

## Decision
Reference GitHub Actions by full commit ID with the version in a comment, pin tool and service images by digest, and
keep the Checkov version in one shared requirements file. Dependabot proposes weekly updates for actions, Python,
Docker, Terraform (both modules) and the Checkov file. Each update passes the required checks before it can merge.

## Alternatives considered
- **Version tags:** simple, but movable.
- **Pinning and never updating:** safe today, but the pins go stale and become vulnerabilities.
- **Auto-merging updates:** faster, but removes the human check until the tests have proved themselves.

## Consequences
- Better: the code that runs is the code that was reviewed, and updates are visible pull requests.
- Worse: update pull requests need review, and some break things (the Azure provider v5 update did, and the
  validation job caught it).
- Gap: Dependabot cannot update image digests that sit inside `run:` commands, so the three scanner digests are
  refreshed by hand. This is recorded in the threat model.
