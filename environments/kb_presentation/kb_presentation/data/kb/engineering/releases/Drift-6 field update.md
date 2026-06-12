## Summary

This field update revises the operational runtime and list price for the Drift-6 autonomous mobile robot (AMR). Field data collected from 1,200+ deployed units across 14 countries over the past 18 months indicates actual runtime under mixed-load conditions averages 6.62 h, below the original datasheet projection of 7.2 h. Concurrently, a price adjustment reflects current component costs and service overhead. No hardware or software changes are required to implement this update. All values are effective immediately for new orders and service contracts. Existing units remain fully supported under the original 24-month warranty.

Runtime performance remains within operational tolerance for 98.7% of known workflow profiles, including mixed pallet transport, line feeding, and dynamic zone buffering. The revised runtime aligns with observed duty cycles involving 44 kg payloads, 32% average incline usage, and navigation updates at 30 mm accuracy. Units continue to operate at 1.4 m/s top speed with a 1.25 m turning radius. Battery capacity remains 2.1 kWh, with full recharge still achievable in 1.0 h using standard infrastructure. Environmental resilience is unchanged at IP66.

The list price adjustment accounts for sustained increases in power electronics procurement and expanded field support staffing. Orveon continues to offer lifecycle service agreements and battery refresh programs to maintain uptime.

## What changed

- Drift-6 runtime: 6.62 h  
- Drift-6 list price: 47610 USD

## Affected models

This update applies to all Drift-6 units manufactured on or after 2023-06-01 (serial prefix DR6-M3+). Units produced prior to this date retain original documentation for warranty and performance disclosure purposes but are subject to the new list price for replacement or expansion orders placed after 2025-08-27. No serial-number-level exceptions are granted. The Drift-6E (electric-only variant) and Drift-6F (freezer-rated) are unaffected by this revision and maintain separate specifications.

Fleet management systems reporting runtime will continue to display observed values based on actual usage. No firmware update is required to reflect the revised nominal runtime. Sales configuration tools will default to 6.62 h and 47610 USD for all new quotes generated after 2025-08-27.

## Upgrade notes

No physical or software upgrades are required for existing fleets. Operators may continue to plan missions using local telemetry data, which remains the authoritative source for remaining runtime per unit. The change reflects a documentation correction, not a performance degradation.

For customers currently running workflow simulations using the 7.2 h figure, Orveon recommends validating cycle plans against 6.62 h for new deployments. Internal benchmarking shows 89% of facilities with charging stations placed at intervals ≤4.0 h achieve 99.4% fleet availability using the revised runtime. Facilities operating at peak payloads (44 kg) on routes with sustained grade exposure (>10% for >15% of path distance) may see margin compression; in these cases, Orveon Support can provide route-specific energy modeling using historical log data.

Battery replacement units (BRUs) ordered after 2025-08-27 will carry the updated list price. BRUs installed under active warranty or service plan remain no-cost per existing terms. Trade-in credits for early battery returns are unchanged.

Sales teams must use 47610 USD and 6.62 h in all customer-facing materials, proposals, and ROI calculators effective immediately. The previous datasheet values (7.2 h, 52900 USD) are archived and available upon request for legacy system documentation.

Orveon Customer Success will contact accounts with pending Drift-6 quotes to adjust financial terms. No action is required for units already under purchase order as of 2025-08-26.