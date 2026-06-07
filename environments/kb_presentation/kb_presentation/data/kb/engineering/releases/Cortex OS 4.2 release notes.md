# Cortex OS 4.2 Release Notes  
**Release Date:** 2026-02-15  

Cortex OS 4.2 is now available for all supported Orveon Robotics platforms. This update delivers stability improvements, enhanced telemetry handling, and expanded support for new payload configurations. All units in the Drift and Sable series are compatible with this release.

## Key Features and Enhancements

### Drift-6 Payload Support
Cortex OS 4.2 introduces optimized control calibration for the Drift-6 platform when operating at its maximum rated payload of 48 kg. The update includes refined torque response curves and dynamic load compensation, improving flight stability during payload deployment and retrieval. Payload integration routines now support automated weight validation at startup, reducing operator setup time by up to 18% in field testing. Operators must ensure mechanical payload interfaces are within specification before enabling full-load operations.

### Sable-X2 Flight Time Optimization
The Sable-X2 platform now achieves a verified flight time of 44 min under standard operating conditions (25°C ambient, no wind, nominal payload of 5 kg). This improvement results from updated power management logic in Cortex OS 4.2, which dynamically adjusts motor RPM based on real-time energy consumption and flight phase. Battery utilization efficiency has increased by 6.3% compared to Cortex OS 4.1, with no changes to battery hardware. Flight time is measured using dual 12,800 mAh Li-ion packs (model BR-850D), fully charged to 52.8 V before takeoff.

### Telemetry and Diagnostics
A new telemetry compression algorithm reduces downlink bandwidth by 22% without loss of critical data. This enables more reliable long-range operations in low-signal environments. Diagnostic logging now captures high-frequency IMU samples during abrupt attitude changes, aiding post-mission analysis. Logs are stored in binary format (`.orblog`) and can be converted using the Orveon Log Toolkit v3.1.

### Bug Fixes
- Resolved intermittent I/O timeout during auxiliary sensor initialization on cold starts.
- Fixed incorrect altitude hold behavior when barometric and GPS data diverged by more than 1.2 m.
- Corrected timestamp drift in RTK positioning data after 30+ minutes of continuous operation.

### Known Issues
- When using third-party payload adapters, the system may report a false low-weight warning during rapid descent. Workaround: disable payload weight check in non-standard configurations.
- Firmware rollback to versions prior to 4.0 may result in loss of updated calibration tables. Full recalibration is required after rollback.

## Update Instructions
Perform the update via the Orveon Ground Station (OGS) software v2.7.2 or later. Ensure the vehicle battery is charged to at least 50% before initiating the update. The process takes approximately 6 minutes and requires a stable USB-C connection. Do not power-cycle the unit during update.

## Compatibility
Cortex OS 4.2 supports:
- Drift-4, Drift-5, Drift-6
- Sable-X1, Sable-X2
- All Orveon-branded payloads manufactured after 2023

Legacy platforms (Drift-3, Sable-X0) are not supported.