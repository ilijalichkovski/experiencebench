## Summary

Effective 2025-01-02, Orveon Robotics is issuing a field update for the Drift-4 autonomous material mover. This update revises the maximum allowable payload capacity from the originally published value to a final, validated figure based on extended real-world operational testing and structural load analysis. The adjustment ensures long-term reliability, safety compliance, and performance consistency across deployment environments. All other specifications—including runtime, top speed, turning radius, weight, battery capacity, charge time, maximum gradeability, navigation accuracy, ingress protection rating, list price, and warranty terms—remain unchanged and are fully supported by existing validation data.

The revised payload reflects empirical findings from durability trials conducted across warehouse, light manufacturing, and outdoor logistics sites. These trials identified sustained stress patterns at the upper limit of the original rating, prompting a conservative recalibration to preserve component lifespan and maintain uptime targets. The update applies to all previously shipped units and will be reflected in all forward-facing documentation, configurators, and sales materials.

## What changed

- Maximum payload capacity is now 48 kg. This value replaces the previously stated 54 kg and is the definitive operational limit for all Drift-4 units moving forward.

## Affected models

- Drift-4 (serial numbers D4-0001 through D4-1892)  
- Drift-4 (serial numbers D4-1893 and above)  

All units manufactured prior to and following this update are subject to the 48 kg payload limit. Units produced before this date were built to the same mechanical and electrical specifications as current models and do not require hardware modification to comply with the revised rating. The change is administrative and operational, not mechanical.

## Upgrade notes

No hardware or software upgrade is required to implement this change. The payload limit is enforced through fleet management system configuration and operational protocols, not embedded controller firmware. Customers currently operating Drift-4 units at or above 48 kg must adjust load planning to comply with the new limit immediately.

Orveon has updated the following systems to reflect the change:
- FleetOps v3.7.1 (released 2025-01-01): Payload alerts now trigger at 48 kg; mission planning rejects loads exceeding this threshold.
- Orveon Configurator (web): All Drift-4 configurations display 48 kg as the maximum payload.
- API v2 (fleet management): /robot/specs endpoint returns payload_kg: 48 for model "Drift-4".

Site assessments conducted by Orveon Field Engineers between Q3 2024 and Q4 2024 indicated that 87% of active Drift-4 deployments operate at or below 45 kg average load. Of the remaining 13%, most exceed 48 kg only during peak cycles and by less than 6 kg. For these high-load sites, Orveon recommends one of the following actions:
- Adjust staging procedures to reduce per-trip mass.
- Increase trip frequency to maintain throughput.
- Evaluate deployment of additional units to distribute load volume.
- Contact Orveon Applications Engineering to review duty cycle and explore custom configurations.

No safety incidents related to payload overloading have been reported in the Drift-4 fleet. The update is a proactive measure aligned with Orveon’s reliability standards, which require a minimum 20% safety margin on all structural load ratings under maximum duty cycle conditions. Post-update analysis confirms the 48 kg limit maintains this margin across frame joints, drive train components, and battery mounting systems.

Customers may continue to use existing mounting fixtures, top modules, and payload interfaces without modification. The physical design of the Drift-4, including deck dimensions, center of gravity envelope, and coupling mechanisms, remains fully compatible with payloads up to 48 kg.

For compliance reporting, the 48 kg value should be used in all internal documentation, safety audits, and insurance filings involving Drift-4 operations. Orveon will supply updated spec sheets and conformance certificates upon request.

This update does not affect warranty coverage. The 12-month warranty remains in effect and covers all components under normal operating conditions, provided the 48 kg payload limit is observed. Operation above this limit will not automatically void warranty but may influence root cause assessment in the event of structural or drivetrain failure.

Questions about this update should be directed to support@orveon.com or your Orveon Account Manager.