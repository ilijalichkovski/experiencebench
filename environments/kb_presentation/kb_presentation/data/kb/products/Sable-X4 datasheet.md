## Overview

The Sable-X4 is a mid-sized unmanned aerial vehicle designed for industrial inspection, surveying, and data acquisition in demanding environments. It supports a maximum payload of 3.6 kg, enabling integration of multispectral sensors, LiDAR, or dual-camera systems. With a flight time of 45 min and a control range of 6.2 km, the platform provides extended operational reach without requiring frequent battery swaps. The system is rated IP55, allowing reliable operation in dusty and wet conditions. It is equipped with a 24 MP camera for high-resolution imaging and operates at a maximum speed of 18.1 m/s. The Sable-X4 weighs 1400 g and is capable of sustained flight in wind speeds up to 12.5 m/s. It carries a 12-month warranty and is priced at 21800 USD.

## Specifications

| Attribute | Value | Unit |
|---------|-------|------|
| Flight time | 45 | min |
| Control range | 6.2 | km |
| Max speed | 18.1 | m/s |
| Max wind | 12.5 | m/s |
| Payload | 3.6 | kg |
| Camera resolution | 24 | MP |
| Weight | 1400 | g |
| Ingress protection | IP55 | — |
| List price | 21800 | USD |
| Warranty | 12 | months |

## Operating notes

The Sable-X4 achieves its rated flight time of 45 min under standard test conditions: hover at 25°C, no wind, and a minimal payload configuration. Real-world flight duration will vary based on mission profile, ambient temperature, and payload mass. At maximum payload (3.6 kg), flight time reduces to approximately 32 min due to increased power draw. Pilots should plan missions with a minimum of 15% battery reserve to ensure safe return and landing.

The control range of 6.2 km is line-of-sight and assumes unobstructed RF conditions. Performance degrades in urban canyons, dense forest, or near high-power RF sources. The system uses dual-band 2.4 GHz and 5.8 GHz transmission with adaptive frequency hopping to maintain link integrity. Signal loss recovery initiates at 78% packet loss over 10 seconds, triggering return-to-home if contact is not restored.

Maximum speed of 18.1 m/s is achievable in Sport mode with fully charged batteries and no payload. Acceleration and top speed decrease as battery state of charge drops below 30%. Wind resistance is tested to 12.5 m/s using sustained wind tunnel exposure; gusts above this threshold may trigger automatic landing or stability interventions. Flight in crosswinds exceeding 10 m/s is not recommended for precision imaging tasks.

The 24 MP camera captures stills at 6000 × 4000 pixels using a 1-inch CMOS sensor. Video output supports 4K at 60 fps and H.265 encoding. Image stabilization is mechanical (3-axis gimbal) with electronic roll stabilization in post-processing. Metadata includes GPS coordinates, altitude, and orientation from integrated RTK module (optional). Camera performance in low light (below 30 lux) is limited; exposure compensation must be manually adjusted.

IP55 rating indicates protection against dust ingress (limited ingress permitted, no harmful deposits) and water jets from any direction at pressure up to 30 kPa. The aircraft is not submersible. Pre-flight inspection of motor shrouds, battery seals, and gimbal housing is required after exposure to rain or particulates. Saltwater exposure requires immediate rinse with fresh water and 24-hour drying before reuse.

Battery cycle life is rated at 400 full charge-discharge cycles before capacity drops below 80% of nominal. Charging from 20% to 80% takes 42 minutes using the standard 100 W charger. Full charge (20% to 100%) requires 78 minutes. Batteries must be stored at 40–60% charge if inactive for over 14 days. Storage outside -10°C to 35°C for extended periods reduces long-term capacity.

## Deployment

The Sable-X4 is deployed in infrastructure inspection (cell towers, power lines, wind turbines), precision agriculture, and public safety operations. A typical mission begins with pre-flight calibration of IMU and compass, followed by geofence and return altitude setup. The aircraft supports automated flight plans via KML import or direct waypoint programming using Orveon Flight Manager software. Missions can include dynamic actions: camera trigger, gimbal reorientation, or payload release.

Payload integration uses a standardized M12 quick-connect interface with power (12 V DC, 5 A max) and data (RS-485, CAN bus). Third-party sensors must not exceed 3.6 kg or extend beyond the designated payload envelope (220 mm × 180 mm × 100 mm). Vibration damping is provided via silicone mounts; additional isolation may be required for sensitive optics.

Field deployment requires the aircraft, two batteries (minimum), controller with 7-inch display, and calibration tools. Transport case dimensions: 600 mm × 450 mm × 280 mm. Total system weight with two batteries and controller: 4.1 kg. Setup time from case to launch: 6 minutes average. Recovery and repack: 8 minutes.

Maintenance schedule: visual inspection after every 10 flight hours; motor bearing check at 50 hours; full system diagnostic at 100 hours. Firmware updates are delivered over encrypted OTA channel and require controller authentication. The 12-month warranty covers manufacturing defects and structural failure but excludes damage from crashes, liquid ingress beyond IP55 limits, or unauthorized modifications. Extended service plans are available for multi-year coverage and rapid replacement.