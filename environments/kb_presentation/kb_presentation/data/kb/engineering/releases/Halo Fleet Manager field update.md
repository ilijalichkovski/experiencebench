## Summary

Halo Fleet Manager version 5.8 is now available for deployment across supported fleets. This update introduces critical stability improvements, enhanced telemetry handling, and a downward price adjustment for new and renewing seats. The release supersedes version 5.7, which has been in field use since Q2 2025. The update is mandatory for all fleets operating more than 50 active units and is strongly recommended for all others. No changes have been made to the maximum supported fleet size, which remains capped at 100 units per instance. The API rate limit remains unchanged at 600 requests per minute per authenticated client. Customers are advised to review the upgrade notes for downtime expectations and compatibility checks.

## What changed

- Halo Fleet Manager latest version: 5.8  
- Halo Fleet Manager seat price: 243 USD  

## Affected models

The update applies to all fleet configurations running Halo Fleet Manager on physical or virtual appliances with model identifiers HFM-A100, HFM-A100P, HFM-A200, and HFM-V5. Units designated as primary controllers in distributed fleet topologies (models HFM-A200 and HFM-V5) must be upgraded first to ensure backward compatibility with version 5.7 clients during transitional periods. Remote edge nodes operating HFM-A100 and HFM-A100P may remain on 5.7 temporarily but will be unable to report telemetry or receive commands after 2025-10-01. Cloud-hosted instances provisioned through Orveon Cloud Services (OCS) have been automatically upgraded as of 2025-08-15 and are not subject to manual intervention. On-premises installations require manual approval and scheduling via the local admin console.

## Upgrade notes

The upgrade process from version 5.7 to 5.8 requires a system downtime window of 18 minutes for appliances with fewer than 75 connected units and 32 minutes for fleets exceeding 75 units. During this window, telemetry ingestion halts, command queuing is suspended, and remote access is unavailable. No data loss occurs; all queued commands and incoming telemetry are buffered at the edge and synchronized upon controller restoration. The upgrade package is 1.8 GB in size and must be downloaded prior to initiation. Network bandwidth of at least 20 Mbps is required to complete download within 15 minutes. Appliances with less than 100 Mbps connectivity should schedule upgrades during off-peak hours to avoid congestion.

Post-upgrade validation includes automated checksum verification, service restart checks, and a 5-minute health probe cycle. Administrators will receive a completion alert via the configured notification channel (email, webhook, or SMS). In cases where validation fails, the system reverts to version 5.7 automatically after two consecutive health check failures. Manual intervention is then required to diagnose root cause before retrying.

Licensing is enforced per-seat at the stated rate of 243 USD per seat. Customers upgrading from version 5.7 under active support agreements will see the revised rate applied at next renewal; no retroactive billing changes occur. New seat purchases after 2025-08-20 are billed at 243 USD. Customers with enterprise agreements should consult their account manager for volume pricing adjustments.

API integrations remain compatible with version 5.7 clients. No changes have been made to endpoint structure, response schema, or authentication protocols. The rate limit remains at 600 requests per minute per client. Customers utilizing custom middleware should confirm timestamp formatting in telemetry logs, as version 5.8 introduces nanosecond precision in event tagging—a non-breaking but observable change in log output.

Orveon Support will decommission version 5.7 hosting endpoints on 2025-12-01. All fleets must be on version 5.8 or later by that date to maintain remote access and security patch eligibility. Security patches issued after 2025-09-01 will not be backported to 5.7. Customers delaying upgrade past 2025-10-01 risk non-compliance with Orveon’s managed service SLA.