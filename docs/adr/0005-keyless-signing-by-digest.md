# 0005: Sign images keylessly, by digest

Status: Accepted
Date: 2026-11

## Context
A scan says an image was clean when it was checked. It does not show that the image that runs is the one the pipeline
built. Signing closes that gap, but a long-lived signing key is itself something to protect.

## Decision
Sign each image with Sigstore Cosign using the short-lived identity token GitHub issues to the workflow, and sign the
image digest rather than a tag. The same job verifies the signature against the workflow identity and the GitHub token
issuer. Verification retries a few times, because the registry once did not serve a new signature immediately.

## Alternatives considered
- **A stored signing key:** one more secret to leak, rotate and protect.
- **Signing the tag:** a tag can later point to a different image.
- **No verification step:** an unverified signature is not much of a control.

## Consequences
- Better: no key to manage, and the signature records which workflow built the image.
- Worse: signing needs an identity token, and Dependabot-triggered runs may have restricted tokens, so the real flow
  runs only after a merge to `main`.
- Gap: nothing checks the signature when a workload starts. An admission policy that verifies signatures is listed as
  a residual risk.
