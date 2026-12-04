# 0003: Every scanner finding is fixed or skipped with a written reason

Status: Accepted
Date: 2026-11

## Context
Scanners report findings that are real gaps, findings that do not suit a demo, and findings the scanner gets wrong.
Hiding them all or fixing all of them are both bad: the first buries risk, the second wastes effort and can harm the design.

## Decision
Triage each finding. Fix it, or skip it with a `checkov:skip` comment that states the reason next to the resource.
The posture report lists every skip with its reason.

## Alternatives considered
- **Global suppression file:** hides the reasoning away from the code.
- **Fix everything:** for example, cross-region replication would double cost for a demo bucket.
- **Ignore failing checks:** makes the gate meaningless.

## Consequences
- Better: accepted risk is visible in code review and in the report, and a skip with no reason is flagged.
- Worse: some skips exist only because the scanner is wrong. Two Azure skips are of this kind, because Checkov 3.4.8
  does not recognise a separate logging resource or the newer public network access argument. Each skip says so and
  should be removed when the scanner catches up.
