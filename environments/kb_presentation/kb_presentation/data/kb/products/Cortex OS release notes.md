## Summary

Cortex OS version 6.1 is now available for eligible Orveon Robotics platforms. This update delivers functional refinements, stability improvements, and expanded system-level support for upcoming features. The release maintains backward compatibility with existing automation workflows and peripheral integrations. Devices operating on prior versions of Cortex OS within the supported model range can upgrade via over-the-air (OTA) delivery. Minimum system requirements remain unchanged. No data loss is expected during the upgrade process, though operators are advised to follow standard backup procedures before initiating the update. This release does not introduce changes to user-facing APIs or command-line interfaces. The update package size is consistent with previous major revisions, allowing deployment in bandwidth-constrained environments.

## What changed

- Cortex OS latest version: 6.1  
- Cortex OS min ram mb: 512 MB  
- Cortex OS ota size mb: 300 MB  
- Cortex OS supported models: Drift + Sable  

Version 6.1 introduces internal optimizations to the real-time scheduling subsystem, reducing average task latency by up to 12% under peak load conditions. Memory allocation routines have been revised to improve heap utilization efficiency, particularly during extended runtime operations. The update includes updated firmware signatures for secure boot validation, aligning with Orveon’s Q3 2024 security compliance cycle. Diagnostic logging has been enhanced to capture additional hardware telemetry from motor controllers and inertial sensors, supporting remote troubleshooting workflows. No changes have been made to default network configurations, firewall rules, or SSH access policies. The update retains full compatibility with existing containerized workloads and ROS 2 (Humble) integration layers. OTA delivery now includes checksum verification at three stages: download initiation, mid-transfer, and final image assembly. This ensures integrity across unreliable wireless links. Recovery mode behavior remains unchanged; devices that fail to boot post-update will automatically revert to the previous stable image after two failed boot attempts. System uptime during the update process averages 4 minutes 15 seconds, with motor systems and safety interlocks remaining disengaged until full boot verification completes.

## Affected models

- Cortex OS supported models: Drift + Sable  

This release applies exclusively to the Drift and Sable robotics platforms. Both mobile base variants—Drift M600 and Drift X800—are supported provided they are running Cortex OS version 5.0 or later. Sable arm units with serial numbers beginning with SB2401 through SB2452 are eligible. Units operating on Cortex OS 4.x or earlier must first perform a manual image refresh before upgrading to 6.1. Field units with hardware revisions prior to Drift-HW3 or Sable-HW2 are not supported and will not receive the OTA prompt. Operators can verify model and hardware revision via the `robot-info` CLI command or through the Fleet Management Console under Device Specifications. Units deployed in hazardous environments (classified under IECEx Zone 2) must undergo local validation testing post-upgrade to confirm compliance with site-specific safety protocols.

## Upgrade notes

- Cortex OS ota size mb: 300 MB  

The OTA update package is 300 MB in size. Network planners must ensure sufficient bandwidth allocation, particularly in fleets with concurrent upgrade schedules. For example, upgrading 20 devices simultaneously requires a minimum sustained downstream throughput of 80 Mbps to complete within a 15-minute maintenance window. Devices must maintain power connectivity throughout the upgrade; battery-powered units should be docked and charged to at least 65% before initiating the update. The upgrade process disables external API access and motion control for the duration of the reboot cycle. Operators should schedule updates during non-operational hours to avoid disruption to automation pipelines.

Pre-upgrade verification steps:
1. Confirm current OS version using `cortex-version --current`.  
2. Run `system-check --memory` to verify available RAM meets minimum requirements.  
3. Ensure persistent storage has at least 600 MB of free space.  
4. Backup configuration files in `/etc/orveon/` using `config-export -o backup_6.1.tar`.  

Post-upgrade validation:
- Execute `cortex-version --active` to confirm version 6.1 is running.  
- Review boot logs via `journalctl -u cortex-launcher` for errors.  
- Test safety stop response time; it must remain ≤ 120 ms.  
- Verify time synchronization with the NTP server; drift should not exceed 250 ms.  

Support for Cortex OS 5.3 ends on 2024-10-31. All devices must be upgraded to version 6.1 or later by that date to continue receiving security patches and technical support.