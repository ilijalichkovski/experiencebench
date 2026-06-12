# Sable-X2 fault code reference

_Reference for Sable-X2. Effective 2024-12-30._

This document lists the diagnostic fault codes emitted by Sable-X2, their meaning, severity, and the recommended operator action.

## Fault Codes

| Code | Severity | Meaning | Recommended action |
|---|---|---|---|
| E400 | info | Dock alignment out of tolerance | Re-seat on dock fiducial |
| E601 | critical | Vehicle outside geofence | Vehicle stops; operator must clear |
| E302 | warn | Battery below safe reserve | Return to dock and recharge |
| E103 | critical | Drive motor over temperature | Reduce duty cycle, allow cooldown |
| E404 | warn | Payload exceeds rated limit | Remove excess load |
| E305 | info | Sustained wheel slip detected | Inspect floor traction, tires |

## Recommended Actions
Operators should triage `critical` codes immediately (vehicle halts), address `warn` codes at the next safe stop, and log `info` codes for trend review.
