# Sable-X2 interface & integration guide

_Reference for Sable-X2. Effective 2024-12-30._

Integration and configuration reference for Sable-X2.

## Interfaces

| Interface | Category | Rate | Use |
|---|---|---|---|
| EtherCAT | bus | 100 Mbps | high-rate telemetry |
| GPIO-8 | io | n/a | aux peripherals |
| MQTT | net | n/a | fleet events |

## Operating Modes

| Mode | Description |
|---|---|
| charge_seek | Autonomously returns to the nearest free dock |
| escort | Follows a tagged operator at a fixed standoff |
| manual | Direct teleoperation via the Halo console |

## Configuration Parameters

| Parameter | Default | Range |
|---|---|---|
| speed_cap_pct | 60 % | 10-100 |
| log_level | info | debug|info|warn|error |
| standoff_m | 0.9 m | 0.3-2.0 |

## Integration Steps
1. Mount and power the unit per the datasheet envelope.
2. Connect the primary bus interface and confirm link.
3. Set the configuration parameters above for your site.
4. Run a supervised commissioning cycle before autonomous operation.
