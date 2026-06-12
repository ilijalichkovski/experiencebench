# Drift-8 AMR interface & integration guide

_Reference for Drift-8 AMR. Effective 2025-09-27._

Integration and configuration reference for Drift-8 AMR.

## Interfaces

| Interface | Category | Rate | Use |
|---|---|---|---|
| MQTT | net | n/a | fleet events |
| GPIO-8 | io | n/a | aux peripherals |
| USB-C | io | 10 Gbps | service + logs |

## Operating Modes

| Mode | Description |
|---|---|
| patrol | Continuous loop of a defined waypoint set |
| charge_seek | Autonomously returns to the nearest free dock |
| manual | Direct teleoperation via the Halo console |
| escort | Follows a tagged operator at a fixed standoff |

## Configuration Parameters

| Parameter | Default | Range |
|---|---|---|
| log_level | debug | debug|info|warn|error |
| standoff_m | 1.0 m | 0.3-2.0 |
| heartbeat_s | 2 s | 1-10 |
| max_tilt_deg | 8 deg | 0-20 |

## Integration Steps
1. Mount and power the unit per the datasheet envelope.
2. Connect the primary bus interface and confirm link.
3. Set the configuration parameters above for your site.
4. Run a supervised commissioning cycle before autonomous operation.
