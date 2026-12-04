# 0009: Use a local kind cluster with Calico for Kubernetes hardening

Status: Accepted
Date: 2026-11

## Context
Kubernetes controls need a real cluster to be demonstrated. Managed clusters cost money. Network policies are enforced by
the network plugin, and kind's default plugin does not reliably enforce them.

## Decision
Run a two-node kind cluster with the default networking disabled and Calico installed. Demonstrate Pod Security Standards
at the `restricted` level and a default-deny network policy with narrow allow rules, with before-and-after tests.
Delete the cluster when it is not needed, because it competes with Docker and LocalStack for memory on a 16 GB laptop.

## Alternatives considered
- **A managed cloud cluster:** costs money and needs credentials.
- **kind with the default networking:** policies would look applied but might not be enforced.
- **A single-node cluster:** lighter, but a two-node layout is closer to a real cluster.

## Consequences
- Better: free, repeatable from files in the repository, and the policy enforcement was proven by tests.
- Worse: the cluster is not permanently deployed, so the CI pipeline does not exercise it. Rebuilding takes a few minutes.
- Workaround: the WSL2 kernel has no `/sys/kernel/security`, so a patch removes that mount from Calico on this laptop.
  What Calico loses without it has not been verified, and the README says so.
