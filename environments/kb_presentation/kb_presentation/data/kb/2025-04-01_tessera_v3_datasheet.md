# Tessera V3 Camera Datasheet

## Overview
The Tessera V3 is a high-performance machine vision camera designed for integration into automated inspection, robotic guidance, and industrial imaging systems. Engineered for reliability in demanding environments, the camera supports real-time data acquisition with consistent timing and low latency.

## Imaging Performance
- **Frame rate**: 60 fps  
  The camera captures and outputs full-resolution images at a sustained rate of 60 fps. This frame rate is maintained under standard operating conditions with default configuration settings and without external triggering delays. Frame timing is synchronized via an internal programmable clock or external trigger input, enabling precise coordination with motion stages or lighting systems.

- **Sensor**: 1.3 megapixel CMOS  
  The imaging sensor has an active area of 12.0 mm × 12.0 mm, with a pixel size of 4.8 µm × 4.8 µm. The sensor operates in rolling shutter mode by default, with global reset capability for reduced motion artifacts.

- **Resolution**: 1280 × 1024 pixels  
  Native output resolution is fixed at 1280 horizontal by 1024 vertical pixels. Binning and region-of-interest (ROI) modes are supported to increase effective frame rate or reduce bandwidth usage.

- **Dynamic range**: 64 dB  
  Measured at full well capacity and noise floor under standard illumination (800 lux, 5600 K), the sensor achieves a dynamic range of 64 dB. This enables reliable contrast discrimination in scenes with mixed lighting conditions.

## Interface and Connectivity
- **Interface**: GigE Vision over 1000BASE-T  
  The camera connects via standard Gigabit Ethernet, supporting cable lengths up to 100 meters using CAT5e or higher cabling. Data transmission adheres to the GigE Vision 2.0 standard, ensuring compatibility with third-party software and frame grabbers.

- **Power**: 24 VDC ±10%, 2.5 A maximum  
  Power is delivered over a separate 4-pin M12 connector. Power over Ethernet (PoE) is not supported.

- **Synchronization**: 2× opto-isolated GPIO, 3.3 V and 24 V tolerant  
  General-purpose digital I/O lines support hardware triggering, exposure control, and status signaling. Input debounce and output pulse timing are configurable in 1 ms increments.

## Environmental and Mechanical
- **Operating temperature**: 0°C to 50°C  
  Performance specifications are guaranteed within this range. Thermal shutdown activates at 65°C.

- **Storage temperature**: -20°C to 70°C

- **Enclosure**: IP67-rated aluminum housing  
  Dimensions: 60 mm × 60 mm × 95 mm. Weight: 680 g. Mounting is via a single M36 × 1.5 threaded barrel and a rear flange with four M3 clearance holes on a 40 mm square pattern.

- **Lens mount**: C-mount  
  Compatible with standard C-mount lenses. Back focal distance: 17.526 mm ± 0.005 mm.

## Compliance
FCC Part 15 Class A, CE (EN 61326-1), RoHS3 compliant. Tested for ESD immunity (±8 kV contact, ±15 kV air) per IEC 61000-4-2.