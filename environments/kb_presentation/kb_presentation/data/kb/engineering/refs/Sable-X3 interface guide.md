# Sable-X3 interface & integration guide

_Reference for Sable-X3. Effective 2025-07-01._

Integration and configuration reference for Sable-X3.

## Interfaces

| Interface | Category | Rate | Use |
|---|---|---|---|
| USB-C | io | 10 Gbps | service + logs |
| EtherCAT | bus | 100 Mbps | high-rate telemetry |
| GPIO-8 | io | n/a | aux peripherals |

## Operating Modes

| Mode | Description |
|---|---|
| patrol | Continuous loop of a defined waypoint set |
| escort | Follows a tagged operator at a fixed standoff |
| pick_path | Executes a stored pick-and-place route |
| charge_seek | Autonomously returns to the nearest free dock |

## Configuration Parameters

| Parameter | Default | Range |
|---|---|---|
| speed_cap_pct | 90 % | 10-100 |
| max_tilt_deg | 16 deg | 0-20 |
| standoff_m | 0.6 m | 0.3-2.0 |

## Integration Steps
1. Mount and power the unit per the datasheet envelope.
2. Connect the primary bus interface and confirm link.
3. Set the configuration parameters above for your site.
4. Run a supervised commissioning cycle before autonomous operation.
