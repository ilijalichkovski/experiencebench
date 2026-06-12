# Drift-4 interface & integration guide

_Reference for Drift-4. Effective 2024-09-22._

Integration and configuration reference for Drift-4.

## Interfaces

| Interface | Category | Rate | Use |
|---|---|---|---|
| RTSP | net | n/a | camera stream |
| EtherCAT | bus | 100 Mbps | high-rate telemetry |
| USB-C | io | 10 Gbps | service + logs |

## Operating Modes

| Mode | Description |
|---|---|
| patrol | Continuous loop of a defined waypoint set |
| escort | Follows a tagged operator at a fixed standoff |
| charge_seek | Autonomously returns to the nearest free dock |

## Configuration Parameters

| Parameter | Default | Range |
|---|---|---|
| heartbeat_s | 2 s | 1-10 |
| speed_cap_pct | 90 % | 10-100 |
| log_level | info | debug|info|warn|error |
| standoff_m | 1.3 m | 0.3-2.0 |

## Integration Steps
1. Mount and power the unit per the datasheet envelope.
2. Connect the primary bus interface and confirm link.
3. Set the configuration parameters above for your site.
4. Run a supervised commissioning cycle before autonomous operation.
