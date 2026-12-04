# 0006: Validate and scan the Azure module, never apply it

Status: Accepted
Date: 2026-12

## Context
Showing the same controls in a second cloud is valuable, but there is no free Azure emulator, and a real subscription
needs a payment card and credentials in the pipeline.

## Decision
Write the Azure baseline (hardened storage, a customer-managed key in Key Vault, private endpoints, a network security
group) and check it with `terraform validate` and Checkov in CI. Use a placeholder subscription ID and disable provider
registration, so even a mistaken apply could not reach a real subscription.

## Alternatives considered
- **Apply to a real subscription:** strongest evidence, but needs a card and a credential in CI.
- **Scan only:** cannot catch errors Terraform itself finds. A dependency loop and removed arguments were found only by
  `validate`.

## Consequences
- Better: free, no credentials, and provider upgrades get a real syntax and schema check.
- Worse: weaker evidence than the AWS module. A change can pass both checks and still fail on real Azure, and the
  module is incomplete without private DNS zones and network flow logs.
- Mitigation: the control-equivalence document states the difference in evidence for each cloud.
