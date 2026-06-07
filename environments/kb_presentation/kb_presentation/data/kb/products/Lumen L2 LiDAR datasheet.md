# Lumen L2 LiDAR Datasheet

## Overview
The Lumen L2 is a long-range, high-resolution LiDAR sensor designed for industrial automation, mobile robotics, and outdoor navigation applications. Engineered for reliability in dynamic environments, it delivers consistent performance under variable lighting and weather conditions.

## Key Specifications

- **Maximum Range**: 95 m  
- **Field of View (FoV)**: 360° horizontal, 30° vertical  
- **Angular Resolution**: 0.25° horizontal, 0.4° vertical  
- **Scan Rate**: 10 Hz  
- **Distance Accuracy**: ±3 cm at 95 m  
- **Beam Divergence**: 0.3 mrad  
- **Wavelength**: 905 nm  
- **Output Data Rate**: 120,000 points per second  
- **Minimum Object Reflectivity**: 10% at 95 m  
- **Operating Temperature**: -30°C to +60°C  
- **IP Rating**: IP67  
- **Power Supply**: 9–32 VDC  
- **Power Consumption**: 8 W typical, 12 W peak  
- **Communication Interface**: Gigabit Ethernet (IEEE 802.3), CAN 2.0B  
- **Protocol Support**: UDP, CANopen  
- **Dimensions**: 132 mm × 132 mm × 105 mm  
- **Weight**: 1.4 kg  
- **Mounting**: Standard M8 flange mount, three-point alignment  

## Performance
The Lumen L2 achieves a maximum detection range of 95 m on targets with 10% reflectivity under clear conditions. Range performance is maintained across the full 360° horizontal field of view and 30° vertical aperture. The sensor resolves objects with angular precision of 0.25° horizontally and 0.4° vertically, enabling accurate spatial mapping in cluttered environments.

Point cloud stability is ensured through time-synchronized scanning and internal temperature compensation. The system maintains ±3 cm distance accuracy at 95 m across the specified operating temperature range. Data is output at 120,000 points per second, supporting real-time localization and obstacle avoidance at vehicle speeds up to 15 km/h.

## Environmental Robustness
Rated IP67, the Lumen L2 is sealed against dust ingress and withstands temporary water immersion. The housing is constructed from die-cast aluminum with a corrosion-resistant coating. The optical window features anti-reflective coating and hydrophobic treatment to reduce fogging and contamination buildup.

The sensor operates reliably in ambient temperatures from -30°C to +60°C and withstands shock up to 25 g (IEC 60068-2-27) and vibration up to 5 g (IEC 60068-2-64). EMI compliance includes EN 61000-6-2 and EN 61000-6-4.

## Integration
The Lumen L2 outputs point cloud data via UDP over Gigabit Ethernet. CAN 2.0B provides auxiliary status and diagnostic signals, including temperature, voltage, and fault codes. Configuration is performed through a command-line interface or vendor-provided SDK (Linux, ROS 2 support included).

Synchronization is supported via PPS (pulse per second) input and hardware trigger. Multiple units can operate in proximity with configurable scan phase offsets to minimize interference.

## Compliance
The Lumen L2 complies with IEC 60825-1:2014 for Class 1 laser safety. CE, UKCA, and UN R155 certifications are pending as of 2025-03-01.