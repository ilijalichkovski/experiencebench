# Lumen L2 LiDAR Datasheet

## Overview
The Lumen L2 is a compact, solid-state LiDAR sensor designed for integration into mobile robotics platforms operating in dynamic indoor and outdoor environments. Engineered for reliability and consistent performance, the Lumen L2 delivers real-time 3D point cloud data with a maximum effective range of 95 m under standard reflectivity conditions (10% reflectivity, 0.1 klx ambient light).

## Performance Specifications
- **Maximum Range**: 95 m (measured at 10% reflectivity, 905 nm wavelength)
- **Field of View**: 120° horizontal × 25° vertical
- **Angular Resolution**: 0.25° horizontal, 0.5° vertical
- **Frame Rate**: 10 Hz at full field of view
- **Point Rate**: 120,000 points per second
- **Range Accuracy**: ±3 cm at 50 m
- **Minimum Object Detectability**: 10 cm at 50 m distance (with 50% reflectivity)

The sensor maintains stable range performance across temperatures from -20°C to +60°C. Performance degradation beyond 95 m is significant under low-reflectivity conditions, and detection at distances exceeding this value is not guaranteed. At 95 m, the minimum detectable object size is approximately 25 cm in width for surfaces with 10% reflectivity.

## Optical System
The Lumen L2 uses a 905 nm pulsed laser diode with Class 1 eye safety certification. Peak laser power is 75 W with a pulse width of 5 ns. The receiver employs a 32-channel SPAD (Single-Photon Avalanche Diode) array coupled with time-of-flight (ToF) processing. Optical beam steering is achieved via MEMS mirror technology, enabling solid-state scanning without rotating assemblies.

## Mechanical and Environmental
- **Dimensions**: 138 mm × 76 mm × 62 mm
- **Weight**: 680 g
- **Housing Material**: Die-cast aluminum with IP67-rated sealing
- **Mounting**: Four M3 threaded inserts on base plate (standard 40 mm × 40 mm pattern)
- **Operating Temperature**: -20°C to +60°C
- **Storage Temperature**: -40°C to +85°C
- **Vibration Tolerance**: 5 g RMS, 10–2000 Hz
- **Shock Resistance**: 50 g, 11 ms half-sine pulse

## Electrical and Interface
- **Supply Voltage**: 10–30 V DC
- **Typical Power Consumption**: 8.5 W (idle), 12 W (full operation)
- **Inrush Current**: <3 A peak
- **Communication Interface**: 100BASE-TX Ethernet (RJ45), CAN 2.0B (optional)
- **Data Output**: UDP packets with standardized point cloud format (Orveon PCL v2.1)
- **Synchronization**: PPS input/output for time alignment with other sensors

## Integration and Software
The Lumen L2 is compatible with ROS 2 (Galactic and later) via the `orveon_lumen_driver` package. Factory calibration data is stored onboard and applied automatically. SDKs are available for C++, Python, and MATLAB. Firmware updates are performed over Ethernet.

## Compliance
- CE, FCC Part 15 Class A
- IEC 60825-1:2014 (Laser Safety)
- ISO 16750-3 (Environmental Conditions for Automotive)

## Warranty and Support
Orveon Robotics provides a 24-month limited warranty covering defects in materials and workmanship. Technical support is available via support.orveon.com.