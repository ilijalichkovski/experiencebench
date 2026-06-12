# Sable-X4 fault code reference

_Reference for Sable-X4. Effective 2026-07-31._

This document lists the diagnostic fault codes emitted by Sable-X4, their meaning, severity, and the recommended operator action.

## Fault Codes

| Code | Severity | Meaning | Recommended action |
|---|---|---|---|
| E700 | info | Dock alignment out of tolerance | Re-seat on dock fiducial |
| E401 | critical | Emergency stop engaged | Clear obstruction, reset E-stop |
| E202 | warn | Firmware older than required | Apply pending OTA update |
| E403 | critical | Vehicle outside geofence | Vehicle stops; operator must clear |
| E104 | warn | IMU heading drift over threshold | Recalibrate IMU at a known landmark |
| E405 | critical | LiDAR returns lost > 200 ms | Inspect lens, check CAN harness |
| E406 | critical | Drive motor over temperature | Reduce duty cycle, allow cooldown |
| E307 | warn | Payload exceeds rated limit | Remove excess load |
| E108 | warn | Primary sensor occluded | Clean sensor face, check mount |

## Recommended Actions
Operators should triage `critical` codes immediately (vehicle halts), address `warn` codes at the next safe stop, and log `info` codes for trend review.
