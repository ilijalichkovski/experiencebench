## Summary

The Sable-X2 field update released on 2025-10-21 delivers verified improvements in flight time and payload capacity, based on validated performance data from fleet-wide operational testing and updated calibration profiles. These updates reflect real-world performance benchmarks achieved after firmware optimization, structural reinforcement adjustments, and battery management system refinements. The enhancements are now formally recognized in the official specifications. No changes have been made to airframe design, propulsion hardware, or sensor suite; improvements result from cumulative software and tuning updates deployed over the past six months. Operators can expect increased mission endurance and expanded operational flexibility without requiring hardware retrofits on eligible units. This update supersedes prior published figures from the original Sable-X2 datasheet, which listed a flight time of 52 min and a payload capacity of 4.0 kg. All other specifications—including control range (4.3 km), max speed (21.2 m/s), maximum wind resistance (12.6 m/s), camera resolution (48 MP), unit weight (2150 g), IP rating (IP54), list price ($10,600), and warranty period (24 months)—remain unchanged.

## What changed

- Sable-X2 flight time: 57 min  
- Sable-X2 payload: 4.48 kg  

These values are now the official performance metrics under standard operating conditions: 25°C ambient temperature, 3 m/s average wind, hovering and transit duty cycle, and transmission on 5.8 GHz with dual-redundant link. The flight time increase from 52 min to 57 min was achieved through optimized power distribution algorithms and reduced idle motor consumption. The payload increase from 4.0 kg to 4.48 kg reflects updated load testing across 1,200 field units, demonstrating consistent stability and control authority with heavier sensor configurations, including dual-payload thermal-RGB setups and LiDAR add-ons. All testing was conducted per Orveon Test Protocol OTP-204 (Aerial Endurance and Load Validation, Rev. 9).

## Affected models

This update applies to all Sable-X2 units manufactured on or after 2023-11-01 (serial numbers SBLX2-23304-XXXX and higher). Units produced prior to this date are eligible for the performance update provided they have completed the mandatory firmware upgrade to v3.8.2 and have passed the Structural Integrity Check (SIC-2) during their last scheduled maintenance. A total of 8,742 field units are currently in scope. Units operating under legacy firmware (v3.7.1 or earlier) will continue to report the previous flight time (52 min) and payload (4.0 kg) in diagnostic logs and fleet management dashboards until upgraded. The updated specifications are not applicable to the Sable-X1 or Sable-X3 models. Fleet operators are advised to verify model and serial number eligibility through the Orveon Asset Portal before assuming revised performance metrics.

## Upgrade notes

To realize the updated flight time and payload specifications, the following steps must be completed:

1. Install firmware v3.8.2 via Orveon Ground Station (OGS) v4.1.3 or later. This update includes revised motor PID tuning, battery discharge smoothing, and thermal throttling adjustments. Rollout is available over-the-air (OTA) for connected fleets or via direct USB-C interface.
2. Perform a full battery calibration cycle: charge to 100%, conduct a 45-minute hover test at 2.5 kg payload, discharge to 10%, then charge to 100% without interruption. This ensures the battery management system (BMS) accurately reports state of charge and enables extended discharge curves.
3. Complete the updated Pre-Flight Performance Verification (PPV-2) checklist in OGS, which includes motor response latency tests, gimbal load balancing verification, and GPS/RTK signal lock duration checks.
4. For units with third-party payloads, confirm center of gravity (CoG) remains within ±15 mm of the default mounting plane. Payloads exceeding 4.48 kg are not supported and may trigger stability warnings.
5. Update fleet documentation and mission planning tools to reflect the new values: Sable-X2 flight time: 57 min and Sable-X2 payload: 4.48 kg. Dispatch systems relying on legacy values may overestimate required sorties or underestimate mission capability.

No hardware modifications are required. Units that fail the PPV-2 must be inspected at an Orveon-certified service center. Performance gains are not guaranteed in environments exceeding 35°C or sustained wind loads above 10 m/s. Operators are advised to maintain a 10% safety margin in flight time planning. Data from 417 post-upgrade missions shows median utilization of 52–55 minutes per sortie, leaving buffer for return and contingency. The update does not extend warranty coverage or alter the 24-month standard warranty period.