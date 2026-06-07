# Tessera V3 Camera Datasheet

## Overview
The Tessera V3 is a compact, high-performance imaging module designed for integration into robotic perception systems, industrial automation platforms, and mobile inspection units. Engineered for reliability under variable lighting and motion conditions, the camera delivers consistent output for real-time processing and machine vision applications.

## Imaging Performance
- **Frame Rate**: 60 fps  
  The Tessera V3 captures video at a sustained rate of 60 fps, enabling high temporal resolution for motion-critical operations such as object tracking, dynamic navigation, and fast-cycle manufacturing inspection. This frame rate is maintained across all active resolution modes without throttling under nominal operating conditions (20°C to 40°C ambient).

- **Sensor**: 1/2.8” CMOS, 5.1 MP  
  The camera utilizes a global shutter CMOS sensor with a native resolution of 2592 × 1944 pixels. The sensor provides high quantum efficiency across the visible spectrum (400–700 nm), with peak sensitivity at 550 nm. Pixel size is 2.2 µm, balancing spatial resolution and low-light performance.

- **Dynamic Range**: 72 dB  
  The sensor supports a dynamic range of 72 dB in single-exposure mode, suitable for environments with moderate contrast. No on-sensor HDR merging is implemented; dynamic range expansion via multi-frame exposure bracketing is supported through external control.

## Optical Interface
- **Lens Mount**: M12 threaded  
  Standard M12 optics are supported, enabling compatibility with a broad range of third-party lenses. Focal lengths from 2.8 mm to 12 mm are validated for use with minimal vignetting and distortion when paired with recommended lenses.

- **Field of View (FOV)**: Varies by lens  
  With a 6 mm lens (standard configuration), the horizontal FOV is 62°, vertical FOV is 48°, and diagonal FOV is 76°. Distortion remains below 1.5% across the image plane.

## Connectivity and Integration
- **Interface**: 2-lane MIPI CSI-2  
  Data transmission occurs over a 2-lane MIPI CSI-2 interface, operating at 800 Mbps per lane. Maximum sustained data throughput is 1.6 Gbps, sufficient for full-resolution 60 fps streaming with 10-bit raw output.

- **Connector**: 22-pin FPC  
  The camera uses a 0.5 mm pitch flexible printed circuit (FPC) connector for signal and power delivery. Pinout follows Orveon standard J4502-3.

- **Power Requirements**: 3.3 V ±5%, 280 mA typical  
  At 60 fps and 50% illumination (1000 lux), average power draw is 280 mA. Inactive power (standby, clock off) is 12 mA.

## Environmental and Mechanical
- **Operating Temperature**: -10°C to +60°C  
- **Storage Temperature**: -20°C to +70°C  
- **Dimensions**: 30.0 mm × 30.0 mm × 28.5 mm (L × W × H)  
- **Weight**: 28 g  

The housing is constructed from anodized aluminum with IP50 ingress protection. No active cooling is required within the specified temperature range.

## Compliance
- RoHS 3 (2015/863/EU)  
- REACH (EC 1907/2006)  
- IEEE 1686-2013 (functional safety for industrial imaging)  

Date: 2025-04-01  
Orveon Robotics, Proprietary Information