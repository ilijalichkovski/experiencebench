# Sable-X4 interface & integration guide

_Reference for Sable-X4. Effective 2026-07-31._

Integration and configuration reference for Sable-X4.

## Interfaces

| Interface | Category | Rate | Use |
|---|---|---|---|
| CAN-2 | bus | 1 Mbps | drive + safety |
| EtherCAT | bus | 100 Mbps | high-rate telemetry |
| GPIO-8 | io | n/a | aux peripherals |
| MQTT | net | n/a | fleet events |

## Operating Modes

| Mode | Description |
|---|---|
| manual | Direct teleoperation via the Halo console |
| escort | Follows a tagged operator at a fixed standoff |
| pick_path | Executes a stored pick-and-place route |

## Configuration Parameters

| Parameter | Default | Range |
|---|---|---|
| standoff_m | 0.9 m | 0.3-2.0 |
| speed_cap_pct | 100 % | 10-100 |
| max_tilt_deg | 8 deg | 0-20 |
| heartbeat_s | 5 s | 1-10 |

## Integration Steps
1. Mount and power the unit per the datasheet envelope.
2. Connect the primary bus interface and confirm link.
3. Set the configuration parameters above for your site.
4. Run a supervised commissioning cycle before autonomous operation.
