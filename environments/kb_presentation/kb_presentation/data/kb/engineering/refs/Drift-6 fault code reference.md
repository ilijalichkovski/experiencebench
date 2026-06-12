# Drift-6 fault code reference

_Reference for Drift-6. Effective 2025-03-22._

This document lists the diagnostic fault codes emitted by Drift-6, their meaning, severity, and the recommended operator action.

## Fault Codes

| Code | Severity | Meaning | Recommended action |
|---|---|---|---|
| E100 | warn | Fleet link lost > 5 s | Check AP coverage; agent holds position |
| E201 | info | Dock alignment out of tolerance | Re-seat on dock fiducial |
| E402 | critical | Emergency stop engaged | Clear obstruction, reset E-stop |
| E203 | warn | Firmware older than required | Apply pending OTA update |
| E104 | critical | Vehicle outside geofence | Vehicle stops; operator must clear |
| E305 | warn | IMU heading drift over threshold | Recalibrate IMU at a known landmark |
| E506 | warn | Battery below safe reserve | Return to dock and recharge |
| E107 | warn | Payload exceeds rated limit | Remove excess load |
| E108 | warn | Primary sensor occluded | Clean sensor face, check mount |

## Recommended Actions
Operators should triage `critical` codes immediately (vehicle halts), address `warn` codes at the next safe stop, and log `info` codes for trend review.
