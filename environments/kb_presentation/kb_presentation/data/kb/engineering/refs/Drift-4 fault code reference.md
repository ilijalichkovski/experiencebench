# Drift-4 fault code reference

_Reference for Drift-4. Effective 2024-09-22._

This document lists the diagnostic fault codes emitted by Drift-4, their meaning, severity, and the recommended operator action.

## Fault Codes

| Code | Severity | Meaning | Recommended action |
|---|---|---|---|
| E500 | warn | Fleet link lost > 5 s | Check AP coverage; agent holds position |
| E701 | critical | Emergency stop engaged | Clear obstruction, reset E-stop |
| E602 | warn | Firmware older than required | Apply pending OTA update |
| E203 | critical | LiDAR returns lost > 200 ms | Inspect lens, check CAN harness |
| E104 | critical | Drive motor over temperature | Reduce duty cycle, allow cooldown |
| E505 | warn | Primary sensor occluded | Clean sensor face, check mount |
| E506 | info | Sustained wheel slip detected | Inspect floor traction, tires |

## Recommended Actions
Operators should triage `critical` codes immediately (vehicle halts), address `warn` codes at the next safe stop, and log `info` codes for trend review.
