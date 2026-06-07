# Tessera V3 Camera Datasheet

## Overview
The Tessera V3 is a compact, high-performance machine vision camera designed for integration into automated inspection, robotics guidance, and industrial monitoring systems. Built for reliability in demanding environments, the camera delivers consistent image quality with deterministic timing and low-latency output.

## Imaging Performance
- **Frame Rate**: 60 fps  
  The Tessera V3 captures and transmits full-resolution images at a sustained rate of 60 fps under standard operating conditions. This frame rate is maintained during continuous operation with default exposure settings and adequate lighting (≥ 500 lux, 6500 K). Frame timing jitter is ≤ 1.2 ms RMS over 10-minute intervals.

- **Sensor**: 1/1.8-inch CMOS, global shutter  
  Resolution: 1920 × 1200 pixels (2.3 MP)  
  Pixel size: 3.45 µm  
  Dynamic range: 68 dB (typical)  
  Signal-to-noise ratio: 40.2 dB (maximum)

- **Spectral Response**:  
  Quantum efficiency peak: 62% at 540 nm  
  Usable range: 400–1000 nm  
  IR cut filter: removable (actuated via GPIO command)

## Interface and Connectivity
- **Data Interface**: 1000BASE-T Ethernet (IEEE 802.3)  
  Maximum cable length: 100 m (with Cat 5e or higher)  
  Protocol: GigE Vision 2.1 compliant  
  Power over Ethernet (PoE): IEEE 802.3af compliant (Class 3)

- **Control Interface**:  
  4-channel GPIO (2 inputs, 2 outputs)  
  Trigger input latency: ≤ 2.1 µs  
  Programmable I/O response jitter: ≤ 0.8 µs

- **Streaming**:  
  Supports unicast and multicast transmission  
  Packet size: adjustable up to 9000 bytes (jumbo frames)  
  Bandwidth utilization at 60 fps: 232 Mbps (uncompressed 12-bit)

## Optical and Mechanical
- **Lens Mount**: C-mount  
  Flange focal distance: 17.526 mm  
  Back focus adjustment: ±0.1 mm via precision spacer kit (optional)

- **Housing**:  
  Dimensions: 44 mm × 44 mm × 58 mm (L × W × H)  
  Weight: 240 g  
  Material: machined aluminum, anodized (Type II, clear)  
  Ingress protection: IP40 (board level), IP65 with optional lens cap and gland kit

- **Environmental Ratings**:  
  Operating temperature: -10°C to +55°C  
  Storage temperature: -20°C to +70°C  
  Vibration tolerance: 10–500 Hz, 2 g RMS (per MIL-STD-810H)

## Power
- Input: 48 V DC ±5% (via PoE or auxiliary 4-pin M8)  
- Typical power consumption: 4.8 W at 60 fps, 25°C  
- Inrush current: ≤ 0.5 A peak for 50 ms

## Compliance
- CE, UKCA, FCC Part 15 Class A  
- RoHS 3 and REACH compliant  
- GigE Vision and GenICam 2.0 certified

## Warranty and Support
- Standard warranty: 24 months  
- MTBF: 75,000 hours (Telcordia SR-332, 40°C operating)  
- Firmware updates: field-upgradable via Ethernet

*Document revision: 1.0*  
*Date: 2025-04-01*  
*Orveon Robotics Proprietary*