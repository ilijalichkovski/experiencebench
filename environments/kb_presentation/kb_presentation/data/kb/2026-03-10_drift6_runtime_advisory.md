# Service bulletin: Drift-6 runtime advisory  
**Date:** 2026-03-10  

## Runtime Specification Advisory

The Drift-6 mobile robot platform has a specified operational runtime of 8.0 h under standard load conditions (25°C ambient, flat terrain, 50 kg payload, 70% duty cycle). This value is measured from full charge to 10% state of charge (SoC) and includes all onboard compute, sensing, and communication systems.

Field telemetry indicates that runtime can vary significantly based on environmental and operational factors. Sites with high gradient terrain (>5%), elevated ambient temperatures (>35°C), or payloads exceeding 75 kg have reported average runtime reductions of 1.5–2.5 h. Duty cycles above 85% (e.g., continuous navigation with frequent stops/starts) further reduce runtime by up to 1.2 h.

Operators must plan shift coverage and charging schedules accordingly. Units operating beyond 7.0 h without recharge risk entering low-power states that may delay mission completion or require manual intervention.

## Dock Collision Trends (Q1 2026)

Per the "Fleet telemetry dump Q1 2026" (2026-04-02), there were 739 dock-collision events fleet-wide during the first quarter of 2026. These events occurred during automated docking sequences and resulted in an average downtime of 18 minutes per incident for inspection and realignment.

The leading cause of dock collisions was identified as *marker_occlusion*, accounting for 188 events. This condition occurs when the AprilTag fiducial on the charging dock is partially or fully obscured by debris, personnel, or adjacent equipment. Common contributing factors include inadequate dock zone housekeeping, improper storage of material handling tools near docking areas, and high pedestrian traffic during peak operational hours.

The site with the highest incidence of dock collisions was NB-WEST, which reported 343 events—nearly half of the total fleet occurrences. At NB-WEST, marker_occlusion accounted for 41% of local incidents (141 events). Additional contributing factors at this site included inconsistent lighting conditions in the docking corridor and delayed firmware updates on 12% of the active fleet.

## Recommended Actions

1. **Runtime Management**:  
   - Review shift schedules and charging infrastructure at sites where Drift-6 units operate beyond 7.0 h per shift.  
   - Implement runtime monitoring alerts in fleet management software to flag units approaching 7.5 h of continuous operation.  

2. **Dock Collision Mitigation**:  
   - Enforce a 1.5 m clear zone around all charging docks. Conduct weekly audits for compliance.  
   - Install physical barriers or signage to prevent equipment storage in dock approach paths.  
   - Verify that all units are running firmware v2.1.8 or later, which includes improved occlusion detection and approach velocity control.  

3. **Site-Specific Review at NB-WEST**:  
   - Coordinate with site operations to address lighting inconsistencies in docking zones.  
   - Schedule immediate firmware updates for non-compliant units.  
   - Deploy temporary visual spotters during high-traffic shifts until corrective actions are validated.

This advisory remains in effect until further notice. A follow-up review will be conducted after Q2 2026 telemetry is available.