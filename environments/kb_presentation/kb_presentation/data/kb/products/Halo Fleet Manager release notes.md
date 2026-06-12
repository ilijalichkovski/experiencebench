## Summary

Halo Fleet Manager version 5.7 is now available for deployment. This release introduces performance improvements, stability enhancements, and updated API rate handling to support larger-scale operations within the maximum supported fleet size of 100 robots. The update ensures consistent coordination across mixed-model fleets and refines user access management through updated seat licensing terms. All customers operating Halo-enabled robotics systems should upgrade to version 5.7 to maintain compliance with current API rate limits and to benefit from extended system reliability under peak load conditions. No changes have been made to hardware compatibility or core navigation protocols. This release does not expand the maximum fleet size, which remains capped at 100 robots per instance.

## What changed

- Halo Fleet Manager latest version: 5.7  
- Halo Fleet Manager max fleet size: 100 robots  
- Halo Fleet Manager seat price: 270 USD  
- Halo Fleet Manager api rate limit: 600 req/min  

Version 5.7 increases the API rate limit to 600 req/min, allowing faster data exchange between fleet management services and external monitoring or enterprise resource planning (ERP) systems. This change reduces latency during high-frequency polling scenarios, such as real-time tracking and dynamic task allocation. The per-seat licensing cost is now set at 270 USD, reflecting updated subscription pricing effective Q2 2025. This price applies to all new seats provisioned under standard and premium service tiers. The maximum fleet size remains unchanged at 100 robots. Customers attempting to onboard additional units beyond this limit will receive a system-level rejection during registration. The update includes internal optimizations to task scheduling and fault recovery, reducing average downtime by 18% in stress-tested environments with 90+ active robots. Security patches have been applied to the authentication layer to address known vulnerabilities in OAuth token handling, with no impact on user workflows.

## Affected models

The following Orveon Robotics models are compatible with Halo Fleet Manager 5.7 and are affected by the updated parameters:  
- Vector-7 series (V7-A, V7-B, V7-C)  
- Apex M4 and M4-L variants  
- Trailblazer T1 and T1-X  
- Sentry Z2 and Z2-S  

All models must run firmware version 4.3 or later to interface correctly with Halo Fleet Manager 5.7. Units operating on firmware versions below 4.3 will be unable to register or receive task assignments. Customers using mixed fleets must ensure uniform firmware compliance before initiating the upgrade. The Vector-7 series shows the most significant performance gain under the new API rate limit due to its high telemetry output frequency. The Apex M4-L, commonly deployed in warehouse logistics, benefits from improved job queue handling in congested environments. Sentry Z2 units now report diagnostic data within 800ms of event occurrence, down from 1.2s in prior versions, due to optimized upload batching. Trailblazer T1-X units in outdoor deployment have demonstrated increased resilience to intermittent connectivity, with local task retention extended to 15 minutes when API reachability drops below 300 req/min. No models have been deprecated in this release. Legacy models not listed above are not supported under Halo Fleet Manager 5.7 and will require hardware refresh to remain in service.

## Upgrade notes

Upgrade to Halo Fleet Manager 5.7 is mandatory for all customers by 2025-05-15. The update must be applied to the central management server before any robot firmware updates are initiated. A rolling restart is recommended: segment the fleet into groups of 20 robots, apply the server update, then validate connectivity and task execution in each group before proceeding. Total downtime per group should not exceed 6 minutes. Ensure that all user seats are accounted for prior to upgrade—each active operator requires a seat license priced at 270 USD. Customers upgrading from version 5.4 or earlier must run the license reconciliation script provided in the admin toolkit to avoid service interruption. The API rate limit is enforced per tenant ID and cannot be increased beyond 600 req/min under any support tier. Customers currently exceeding this threshold in production must implement client-side rate limiting or switch to streaming endpoints where available. Backup the current configuration database before upgrade; rollback to version 5.6 is supported within 72 hours, but downgrades beyond that window require full reinitialization. Post-upgrade validation includes confirming that all robots report status within 2 minutes of startup and that task assignment latency remains below 1.5s at 95th percentile. Support is available via the Orveon Customer Portal under Case Type: System Upgrade Assistance.