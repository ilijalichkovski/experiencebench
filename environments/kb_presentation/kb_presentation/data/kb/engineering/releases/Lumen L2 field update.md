## Summary

The Lumen L2 field update, released on 2025-06-10, delivers a measurable improvement in maximum detection range. This update applies to all deployed Lumen L2 units and is delivered via firmware version 2.1.0. The core functionality, field of view, point output rate, power consumption, and mechanical specifications remain unchanged. The primary enhancement targets performance in low-reflectivity scenarios at distance, increasing operational effectiveness in real-world mapping and navigation tasks. Units updated to firmware 2.1.0 now achieve a maximum range of 148 m, up from the previously specified 135 m under identical test conditions (90% reflectivity, 100 klux ambient light, ISO 19115-1 compliant test protocol). This improvement results from optimized signal processing algorithms and refined time-of-flight calibration routines. No hardware modifications are required. The update is backward compatible with existing integration frameworks and maintains compliance with all previously certified environmental and EMI standards. Customers are advised to apply the update to ensure consistent performance metrics across fleets.

## What changed

- Maximum detection range increased to 148 m  
- Firmware version updated to 2.1.0  
- Signal processing algorithm version updated to v3.2 (internal)  
- Time-of-flight calibration interval reduced by 18% (from 120 sec to 98 sec during startup)  
- Thermal stabilization routine updated to improve cold-start consistency (applies below 5°C ambient)  

## Affected models

This update applies to all units of the Lumen L2 series manufactured on or before 2025-05-31. Serial number ranges include:
- LML2-200000 to LML2-248765  
- Units with hardware revision A through C  
- Units currently running firmware versions 1.0.0 to 2.0.5  

Units manufactured on or after 2025-06-01 ship with firmware 2.1.0 preinstalled and are not required to perform the update but should be verified during routine diagnostics. The update does not apply to the Lumen L1 or Lumen L3 series. Dual-sensor configurations using Lumen L2 as a primary or secondary unit must update all L2 sensors to maintain synchronized timing and data coherence. Units operating in locked firmware mode (e.g., in safety-certified applications) require manual unlock before update application, following internal procedure ORV-SYS-014.

## Upgrade notes

The update is distributed via the Orveon Device Manager (ODM) platform, version 4.3.2 or later. Direct USB and OTA (over Wi-Fi 5.8 GHz) methods are supported. Ethernet-based updates are not available. Estimated update duration is 6 minutes 12 seconds per unit, including verification and reboot. Power must be maintained during the entire process; interruption may require factory recovery.

Pre-update diagnostics are required. Run ODM diagnostic suite D-2.1 before initiating the update. Units reporting thermal sensor errors, IMU calibration failure, or flash memory errors (error codes E104, E207, E301) must be serviced before update application. Post-update, run verification test V-2.1.0-RNG to confirm range performance. This test requires a 148 m clear corridor with 90% reflectivity target and must be conducted in ambient light below 100 klux.

No configuration changes are needed. Existing scan angles, output formats (UDP, ROS2), and synchronization settings are preserved. The update increases temporary CPU load during startup by 22% for 98 seconds; systems with marginal thermal design should monitor CPU temperature during this phase. Maximum sustained power draw remains 8 W.

Field logs indicate a 0.4% failure rate during beta rollout (n=1,250 units). Primary failure mode was incomplete flash write due to voltage sag below 10.8 V. Ensure power supply delivers stable 12 V ±5% during update. Units failing the update may be restored using recovery image R2.1.0-RC1 via USB recovery mode.

Orveon Support will track adoption via ODM telemetry. Customers managing fleets of 50+ units should contact support to schedule batch updates and receive staging guidance. Update compliance will be required for warranty service on units manufactured before 2025-06-01 starting 2025-09-01.