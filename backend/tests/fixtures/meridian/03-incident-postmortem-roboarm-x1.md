# Incident Postmortem — RoboArm X1 Firmware Recall (June)

Author: Tom Baxter (QA Team). Reviewed by Elena Cho.

## Summary

In late May, three RoboArm X1 units deployed at Globex Manufacturing's
Ohio warehouse experienced uncommanded arm movement during idle state.
Investigation traced the defect to a race condition in the motion-control
firmware's idle-state handler, introduced in firmware build 4.2.1.

Meridian issued a voluntary recall and firmware patch (build 4.2.3) for
all RoboArm X1 units on June 3. No injuries were reported.

## Root cause

The race condition was introduced when the Firmware Team refactored the
idle-state handler to support the upcoming RoboArm X2 motion-control
stack. The change was reviewed but the specific interleaving that caused
uncommanded movement was not caught by existing QA Team test coverage,
which did not include concurrent idle-state transition tests.

## Impact

- Globex Manufacturing: 3 units affected, full production line paused for
  6 days at their Ohio warehouse. Nadia Fischer's Customer Success Team
  managed the escalation directly with Globex's operations lead.
- Sarah Kim personally engaged Globex Manufacturing's leadership to retain
  the account; Globex has since expanded their contract, contingent on
  early access to RoboArm X2.
- All Firmware Team engineers were reassigned from RoboArm X2 firmware
  work to the recall fix for approximately three weeks in June, which is
  the primary driver of RoboArm X2's current firmware schedule slip (see
  Q3 project status).

## Corrective actions (owned by Tom Baxter / QA Team)

1. Add concurrent idle-state transition tests to the firmware QA suite —
   done, shipped with build 4.2.3 validation.
2. Require a QA sign-off gate on any firmware change touching idle-state
   handling before merge — in progress, owned by Tom Baxter, target
   complete end of Q3.
3. Elena Cho has requested Diego Ramirez's Data Team add real-time
   anomaly detection on arm telemetry (via FleetSync) to catch similar
   issues earlier in future.
