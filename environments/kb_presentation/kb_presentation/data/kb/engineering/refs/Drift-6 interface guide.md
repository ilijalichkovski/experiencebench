# Drift-6 interface & integration guide

_Reference for Drift-6. Effective 2025-03-22._

Integration and configuration reference for Drift-6.

## Interfaces

| Interface | Category | Rate | Use |
|---|---|---|---|
| RTSP | net | n/a | camera stream |
| CAN-2 | bus | 1 Mbps | drive + safety |
| MQTT | net | n/a | fleet events |
| USB-C | io | 10 Gbps | service + logs |

## Operating Modes

| Mode | Description |
|---|---|
| charge_seek | Autonomously returns to the nearest free dock |
| pick_path | Executes a stored pick-and-place route |
| escort | Follows a tagged operator at a fixed standoff |

## Configuration Parameters

| Parameter | Default | Range |
|---|---|---|
| standoff_m | 1.0 m | 0.3-2.0 |
| heartbeat_s | 1 s | 1-10 |
| log_level | warn | debug|info|warn|error |
| speed_cap_pct | 100 % | 10-100 |

## Integration Steps
1. Mount and power the unit per the datasheet envelope.
2. Connect the primary bus interface and confirm link.
3. Set the configuration parameters above for your site.
4. Run a supervised commissioning cycle before autonomous operation.
