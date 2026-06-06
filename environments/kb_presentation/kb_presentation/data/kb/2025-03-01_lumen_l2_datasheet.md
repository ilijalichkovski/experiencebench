# Lumen L2 LiDAR Datasheet

## Overview
The Lumen L2 is a compact, solid-state LiDAR sensor designed for integration into mobile robotics platforms operating in indoor and outdoor environments. Engineered for reliability and consistent performance, the L2 delivers real-time 3D point cloud data with a fixed field of view and stable range performance under typical operating conditions.

## Key Specifications

- **Maximum Range**: 95 m  
  The sensor reliably detects objects with 50% reflectivity at a distance of 95 m under ambient lighting conditions. Performance may vary with target reflectivity, surface angle, and environmental factors such as fog or precipitation.

- **Field of View**: 120° horizontal × 25° vertical  
  The sensor provides a wide horizontal coverage suitable for navigation and obstacle detection in dynamic environments. Vertical resolution supports multi-level feature detection, including curbs, steps, and overhead obstacles.

- **Angular Resolution**: 0.25° horizontal, 0.5° vertical  
  Delivers sufficient point density for accurate object delineation at operational speeds up to 2 m/s for ground-based platforms.

- **Update Rate**: 10 Hz  
  Outputs synchronized 3D point clouds at 10 frames per second, enabling integration with real-time localization and planning stacks.

- **Point Rate**: 30,000 points per second  
  Balances data throughput with processing efficiency for edge-compatible operation.

- **Beam Technology**: 905 nm pulsed laser diodes  
  Eye-safe design compliant with IEC 60825-1:2014 under normal operating conditions. No moving parts; uses electronic beam steering.

- **Operating Temperature**: -20°C to +55°C  
  Designed for deployment in uncontrolled environments, including warehouse floors, urban sidewalks, and outdoor industrial sites.

- **IP Rating**: IP65  
  Dust-tight and protected against low-pressure water jets from any direction. Suitable for outdoor use with routine exposure to rain and dust.

- **Dimensions**: 110 mm × 75 mm × 60 mm  
- **Weight**: 420 g  
  Compact form factor enables mounting on small UGVs, AMRs, and service robots without significant payload impact.

- **Power Requirements**: 12–24 V DC, typical draw 8 W  
  Includes reverse polarity and overvoltage protection. Power-over-Ethernet (PoE++) support via optional external injector.

- **Data Interface**: 100BASE-TX Ethernet (RJ45), protocol support for UDP and ROS2 via standard drivers  
  Compatible with common robotics middleware frameworks. Timestamps aligned to UTC via PPS input or NTP synchronization.

- **Mounting**: Standard M3 threaded inserts on three faces for flexible orientation.

## Environmental Performance
Performance degrades predictably in adverse conditions. At 90% relative humidity or light fog, maximum effective range reduces to approximately 70 m. Direct exposure to intense sunlight (e.g., low solar angle into FoV) may cause transient dropouts. Sensor housing includes thermal management to maintain internal temperature within operational bounds during extended use.

## Compliance
Meets FCC Part 15, CE EMC Directive 2014/30/EU, and RoHS 2011/65/EU. Laser safety certification: IEC 60825-1:2014 Class 1.

## Warranty and Support
Three-year limited hardware warranty. Firmware updates and driver support provided via Orveon Robotics developer portal.