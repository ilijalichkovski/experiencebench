## Summary

Cortex 6 Edge version 6.4 is now available for supported Orveon Robotics platforms. This update delivers stability enhancements, improved runtime efficiency, and updated communication protocols for edge-to-cloud synchronization. The release maintains backward compatibility with existing user configurations and does not require manual intervention for most deployment profiles. All changes are validated under standard operational conditions for the supported models. System uptime, memory utilization, and boot reliability have been optimized based on field telemetry from prior versions. This release is distributed over-the-air (OTA) and requires no physical access to the unit.

## What changed

- Cortex 6 Edge latest version: 6.4  
- Cortex 6 Edge min ram mb: 1024 MB  
- Cortex 6 Edge ota size mb: 320 MB  

The update includes the following technical improvements:

- Kernel subsystem updated to version 5.10.120-lts, improving I/O scheduling under high sensor load. This change reduces latency in motor control loops by up to 12% in sustained operation.
- Memory management optimized to reduce heap fragmentation. Systems operating at 85% RAM utilization or higher in prior versions now show an average 18% reduction in garbage collection cycles.
- Wi-Fi 6E handoff logic revised for environments with dynamic channel congestion. Roaming response time improved from 420 ms to 190 ms in multi-access point zones.
- Secure boot verification time reduced by 210 ms through optimized certificate chain checking. Boot sequence now completes in 2.3 seconds on Drift models and 2.6 seconds on Sable units.
- OTA patching algorithm updated to support delta-binary application, reducing effective download payload by 38% compared to full-image transfer. The total OTA size remains 320 MB to accommodate rollback image storage.
- CAN bus error recovery threshold adjusted from 128 errors/second to 96 errors/second before initiating interface reset. This change reduces false-positive fault triggers in electrically noisy environments.
- Diagnostic logging verbosity reduced at default level, decreasing SD card write cycles by approximately 27%. Log retention remains at 14 days for critical events and 7 days for debug entries.
- Time synchronization protocol upgraded from NTP to PTP (Precision Time Protocol) over UDP multicast. Clock skew across robot fleets reduced from ±8 ms to ±1.4 ms in LAN environments.
- API endpoint /v2/sensors/stream now supports configurable frame batching (1–10 frames per packet), improving compatibility with low-bandwidth external clients.
- Security patch level updated to address CVE-2025-3044 (elevation of privilege via crafted IPC message) and CVE-2025-4191 (denial-of-service in UDP listener). Both vulnerabilities were rated medium severity and not actively exploited in the field.

## Affected models

- Cortex 6 Edge supported models: Drift + Sable  

This release applies exclusively to the Drift and Sable series of mobile robotics platforms. Units must be running Cortex 6 Edge version 6.0 or later to receive the OTA update directly. Units on versions prior to 6.0 must first be upgraded via wired connection using the Orveon Deployment Console.

The Drift series includes models Drift-210, Drift-225, and Drift-240. All variants are compatible provided they have at least 1024 MB of system RAM and are within active support lifecycle (manufacture date on or after 2022-01-01).

The Sable series includes Sable-310 and Sable-320 configurations. Compatibility requires the Cortex 6 Edge firmware variant labeled “Sable-Industrial” or “Sable-Medical.” Units deployed in sterile or high-vibration environments must verify enclosure integrity before initiating update.

Units not listed in the supported models are not eligible for this release. Attempts to force installation on unsupported hardware may result in boot failure or sensor initialization errors.

## Upgrade notes

The OTA update package is 320 MB in size and will be downloaded in the background when the robot is connected to a trusted Wi-Fi network and operating on battery charge above 40%. Download progress is visible via the Orveon Fleet Dashboard or locally through the /status/firmware endpoint.

Installation occurs during the next scheduled maintenance window, defined as a period of inactivity exceeding 15 minutes. The system reboots once during the update process. Total downtime is approximately 90 seconds. Real-time tasks are suspended during this interval.

Post-update verification is automatic. The system runs a lightweight self-test on critical subsystems (IMU, motor drivers, comms module) before resuming normal operation. Failure in any test triggers safe mode and alerts the fleet manager.

Manual rollback to version 6.3 is supported within 24 hours of update completion, provided the rollback partition has not been overwritten. Rollback is initiated via the Fleet Dashboard or local CLI command: `firmware-rollback --version 6.3`.

No user data is modified or erased during the update. Configuration files, calibration profiles, and mission logs are preserved. Third-party modules integrated via the Edge Extension API must be verified for compatibility with kernel 5.10.120-lts. Orveon recommends testing extensions in staging mode before fleet-wide deployment.

For units in remote or low-connectivity locations, the update can be staged via USB using the Orveon Offline Update Tool (v2.7.1 or later). The tool requires a FAT32-formatted drive with at least 1 GB of free space.