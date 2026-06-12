## Summary

This field update addresses operational performance and pricing adjustments for the Drift-8 AMR based on real-world deployment data collected over the past 12 months. The update revises the officially measured runtime under standard load conditions and adjusts the list price to reflect current manufacturing costs and supply chain conditions. These changes apply to all units produced after 2026-01-01 and impact warranty fulfillment, service planning, and fleet procurement strategies. The physical specifications, navigation performance, and environmental resilience of the Drift-8 remain unchanged, including its 44 payload capacity, 1.7 top speed, 1.31 turning radius, 215 weight, 3.4 battery kwh, 2.5 charge time, 15 max grade, 38 nav accuracy mm, and IP66 rating. The standard 12-month warranty remains in effect.

## What changed

- Drift-8 AMR runtime: 6.03 h  
- Drift-8 AMR list price: 37710 USD

## Affected models

This update applies to all Drift-8 AMR units with serial numbers beginning with DR8-26A and higher. Units manufactured prior to 2026-01-01 retain the previously published runtime of 6.7 h and list price of 41900 USD as defined in the original Drift-8 AMR datasheet. No hardware revisions have been made to the drivetrain, battery module, control system, or sensor suite. The change in reported runtime reflects updated testing methodology aligned with ISO 8206:2023 standards for industrial mobile robots, which include variable payload cycling, obstacle avoidance maneuvers, and surface transition protocols not captured in controlled static tests. The price adjustment is permanent and applies to all new purchase orders placed after 2026-02-01, regardless of delivery date. Refurbished and demo units are not included in this update and continue to follow pre-2026 pricing and specifications unless otherwise noted in individual sales agreements.

## Upgrade notes

No field upgrades are required to implement these changes. The runtime adjustment does not necessitate software updates, battery replacements, or recalibration of onboard systems. Fleet operators should update their shift planning and charging station utilization models to reflect the revised 6.03 h runtime when scheduling continuous operations. For missions requiring more than 6.03 h of uninterrupted service, integration of automated docking cycles or deployment of additional units is recommended. Runtime performance may vary depending on payload distribution, floor surface type, ambient temperature, and traffic density; actual field results may differ from the stated 6.03 h by up to ±0.4 h under extreme conditions.

The price reduction from 41900 USD to 37710 USD applies only to new purchases and does not constitute retroactive billing adjustments. Customers who purchased affected models between 2025-10-01 and 2026-01-31 are eligible for a price protection credit equal to the difference, capped at one unit per customer, under Orveon’s Price Stability Program. Credit requests must be submitted by 2026-03-31 using form PSP-0926.

Service teams must use the updated runtime value (6.03 h) when conducting performance validation tests during preventive maintenance visits. Diagnostic tools will continue to report actual runtime per cycle based on historical usage data; the 6.03 h figure serves as the new baseline for compliance verification. Parts ordering, battery replacement procedures, and charging infrastructure requirements remain unchanged. The 3.4 battery kwh capacity and 2.5 charge time are unaffected, and no modifications to charging stations or power delivery systems are needed.

For integration partners, API responses from the /fleet/status endpoint will now return “runtime_hours”: 6.03 for units in the affected serial range. This value is read-only and cannot be overridden by user configuration. Third-party fleet management systems should ensure sufficient buffer space in display fields to accommodate three-digit decimal values. Documentation hosted on developer.orveon.com has been updated to reflect the change.

No safety notices, operational advisories, or firmware patches are associated with this update. The Drift-8 AMR continues to meet all CE, UL, and ISO safety certifications under its current configuration.