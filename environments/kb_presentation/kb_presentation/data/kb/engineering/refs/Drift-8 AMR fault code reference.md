# Drift-8 AMR fault code reference

_Reference for Drift-8 AMR. Effective 2025-09-27._

This document lists the diagnostic fault codes emitted by Drift-8 AMR, their meaning, severity, and the recommended operator action.

## Fault Codes

| Code | Severity | Meaning | Recommended action |
|---|---|---|---|
| E300 | warn | Fleet link lost > 5 s | Check AP coverage; agent holds position |
| E201 | warn | Firmware older than required | Apply pending OTA update |
| E302 | warn | IMU heading drift over threshold | Recalibrate IMU at a known landmark |
| E503 | critical | LiDAR returns lost > 200 ms | Inspect lens, check CAN harness |
| E204 | warn | Battery below safe reserve | Return to dock and recharge |
| E705 | warn | Primary sensor occluded | Clean sensor face, check mount |

## Recommended Actions
Operators should triage `critical` codes immediately (vehicle halts), address `warn` codes at the next safe stop, and log `info` codes for trend review.
