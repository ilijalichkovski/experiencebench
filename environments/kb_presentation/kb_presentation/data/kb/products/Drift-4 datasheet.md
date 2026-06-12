## Overview

The Drift-4 is a mid-sized autonomous mobile robot (AMR) designed for indoor logistics and material transport in structured industrial environments. It supports payloads up to 54 kg and operates for 6.3 hours on a single charge, powered by a 1.4 kWh onboard battery. Engineered for reliability and precision, the Drift-4 achieves navigation accuracy within 10 mm using fused sensor localization and operates in conditions requiring an IP66 rating for dust and water resistance. With a top speed of 1.5 m/s and a turning radius of 0.58 m, it balances maneuverability and throughput in narrow aisles and dynamic workspaces. The unit weighs 155 kg fully configured and supports gradients up to 9 %. It recharges in 2.4 hours from depleted to full and carries a 12-month standard warranty. The Drift-4 is priced at 53,900 USD on the standard configuration.

## Specifications

| Attribute | Value | Unit |
|----------|-------|------|
| Payload | 54 | kg |
| Runtime | 6.3 | h |
| Top speed | 1.5 | m/s |
| Turning radius | 0.58 | m |
| Weight | 155 | kg |
| Battery capacity | 1.4 | kWh |
| Charge time | 2.4 | h |
| Maximum grade | 9 | % |
| Navigation accuracy | 10 | mm |
| Ingress protection rating | IP66 | |
| List price | 53900 | USD |
| Warranty | 12 | months |

## Operating notes

The Drift-4 performs optimally in indoor environments with stable lighting and defined floor markings or feature-rich navigation corridors. Its 10 mm navigation accuracy is achieved under typical factory conditions using a combination of LiDAR, odometry, and visual fiducial tracking; accuracy may degrade in areas with reflective surfaces, dynamic obstacles, or frequent layout changes unless maps are updated. The robot is rated IP66, meaning it is fully protected against dust ingress and resistant to water jets from any direction—suitable for washdown zones or damp environments, though submersion is not permitted. The 9 % maximum grade limit corresponds to approximately 5.1 degrees of incline; operation on slopes exceeding this may trigger traction control or motion shutdown. The 1.5 m/s top speed is maintained only on flat, level surfaces with adequate traction; speed reduces automatically on inclines or in high-traffic zones. The 0.58 m turning radius allows pivot turns within confined spaces but requires a minimum clearance of 1.2 m in aisle width for bidirectional traffic with safety margins. The 1.4 kWh battery supports 6.3 hours of active operation under average load (40 kg) and moderate stop-start cycling. Charge time of 2.4 hours assumes connection to a standard 208–240 V AC, 20 A circuit using the supplied charging dock. Battery longevity is rated for 1,500 full charge cycles before capacity drops below 80 % of initial performance. The 155 kg base weight includes all sensors, control systems, and battery; payload capacity is reduced if additional accessories (e.g., lifts, conveyors) are mounted. Firmware updates and remote diagnostics are supported via Ethernet or Wi-Fi 5 (802.11ac), with optional 4G LTE fallback. The robot stops within 0.3 m when obstructed, per ISO 3691-4:2020 standards, using redundant LiDAR and bumper sensors. Ambient operating temperature range is 0 °C to 45 °C; storage temperature is -10 °C to 60 °C. Relative humidity tolerance is 15–90 %, non-condensing.

## Deployment

Deploying the Drift-4 requires site assessment for floor flatness, traffic patterns, and charging station placement. A minimum of one dedicated charging dock is recommended per three units to maintain continuous operation in 24/7 facilities. Docking is automatic via guided alignment; the 2.4 h charge time allows for mid-shift recharging during operator breaks. The robot integrates with existing warehouse management systems (WMS) and fleet controllers via REST API and MQTT protocols. Standard interfaces include digital I/O for light towers, relay triggers, and conveyor start/stop signals. Mapping is performed through a teach-and-repeat procedure requiring 2–4 hours for a 10,000 sq ft facility, depending on complexity. Maps must be re-surveyed if major structural changes occur. The Drift-4 supports up to 200 waypoints per map and dynamic path recalculation around transient obstacles. It is not designed for outdoor use or environments with loose debris, standing water, or electromagnetic interference exceeding 3 V/m (10 kHz–6 GHz). Maintenance intervals are set at 1,000 operating hours or quarterly, whichever comes first, including wheel inspection, sensor cleaning, and software validation. Spare parts including drive modules, battery packs, and LiDAR covers are available through Orveon distribution centers with 72-hour shipping in North America and Europe. Training for operators and supervisors takes approximately 4 hours and covers emergency stops, manual override, and fault diagnostics. The 12-month warranty covers defects in materials and workmanship under normal use and does not include damage from misuse, unauthorized modifications, or wear items (wheels, battery after 1,200 cycles). Extended warranties and service contracts are available for purchase. The Drift-4 complies with CE, UL 3100, and EN 1525 safety standards for industrial robots.