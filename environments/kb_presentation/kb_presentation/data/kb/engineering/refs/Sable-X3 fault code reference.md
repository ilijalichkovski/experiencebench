# Sable-X3 fault code reference

_Reference for Sable-X3. Effective 2025-07-01._

This document lists the diagnostic fault codes emitted by Sable-X3, their meaning, severity, and the recommended operator action.

## Fault Codes

| Code | Severity | Meaning | Recommended action |
|---|---|---|---|
| E400 | warn | Fleet link lost > 5 s | Check AP coverage; agent holds position |
| E301 | info | Dock alignment out of tolerance | Re-seat on dock fiducial |
| E202 | warn | Firmware older than required | Apply pending OTA update |
| E603 | critical | LiDAR returns lost > 200 ms | Inspect lens, check CAN harness |
| E504 | warn | Battery below safe reserve | Return to dock and recharge |
| E305 | warn | Payload exceeds rated limit | Remove excess load |
| E406 | warn | Primary sensor occluded | Clean sensor face, check mount |

## Recommended Actions
Operators should triage `critical` codes immediately (vehicle halts), address `warn` codes at the next safe stop, and log `info` codes for trend review.
