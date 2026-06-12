## Overview

The Orveon Dock D1 is a stationary charging and storage solution designed for fleets of small to mid-sized service robots. With a footprint of 0.83 m², it supports up to four robots simultaneously through dedicated charging bays. Each bay delivers 6.7 kW of peak charging power, enabling rapid energy replenishment during operational downtime. The unit is engineered for indoor deployment in controlled environments such as logistics centers, light manufacturing facilities, and hospital campuses. It features standardized power interfaces, passive thermal management, and mechanical guides to support autonomous docking. The list price is 9350 USD, making it a cost-effective option for scaling robotic operations without requiring extensive infrastructure modifications.

## Specifications

| Attribute | Value | Unit |
|---------|-------|------|
| Charge power per bay | 6.7 | kW |
| Number of bays | 4 | bays |
| Footprint | 0.83 | m² |
| Input voltage | 208–240 | VAC |
| Input frequency | 50–60 | Hz |
| Maximum input current | 32 | A |
| Phase configuration | Single-phase | — |
| Output voltage range | 48–58 | VDC |
| Communication interface | Ethernet (10/100 Mbps), Modbus TCP | — |
| Environmental rating | IP20 | — |
| Operating temperature range | 5 to 40 | °C |
| Storage temperature range | -20 to 60 | °C |
| Relative humidity (non-condensing) | 10 to 90 | % |
| Enclosure material | Powder-coated steel | — |
| Mounting type | Floor-standing, fixed | — |
| Weight (net) | 86 | kg |
| Dimensions (H × W × D) | 1400 × 950 × 880 | mm |
| Cable length (standard) | 3.0 | m |
| Safety certifications | UL 62368-1, CE, UKCA | — |
| List price | 9350 | USD |

## Operating notes

The Orveon Dock D1 is designed for continuous operation in indoor environments with stable ambient conditions. It requires a dedicated electrical circuit rated for 32 A at 240 VAC to support full-load operation across all four bays. Simultaneous charging at peak power (6.7 kW per bay) results in a total system draw of approximately 26.8 kW, though actual energy consumption depends on robot battery state and charge cycle duration. The dock does not include active cooling; thermal dissipation is managed through convection and internal airflow channels. Surface temperatures may rise during sustained use, particularly in environments near the upper end of the operating temperature range (40°C). Adequate clearance of at least 300 mm on all sides is required for ventilation and service access.

Each bay uses a keyed mechanical guide to ensure proper robot alignment, reducing wear on connectors and improving docking success rates. The electrical interface employs latched DC couplers rated for 5,000 mating cycles. Communication with connected robots occurs via Modbus TCP over Ethernet, allowing integration with fleet management systems for charge status monitoring and error reporting. The dock does not perform battery health diagnostics beyond basic voltage and current telemetry. It is compatible with robots using 48–58 VDC battery systems and must be paired with vehicles that support autonomous docking at the specified mechanical and electrical interface.

Units ship with a standard 3.0 m power cable terminated in a NEMA L6-30P plug. Extension cords or adapters are not supported. The dock must be connected directly to a hardwired outlet or a properly rated junction box. Grounding is required; the unit includes a dedicated earth terminal. Operation outside the specified voltage, temperature, or humidity ranges may result in reduced performance, intermittent faults, or permanent damage not covered under warranty.

## Deployment

The Orveon Dock D1 is intended for fixed installation in controlled-access areas. Site preparation must include verification of electrical service capacity, floor load rating (minimum 500 kg/m²), and clear access for robot navigation. The unit’s floor-standing design requires anchoring to a concrete or structural subfloor using the provided mounting points to prevent tipping during robot engagement. Deployment in environments with high foot traffic or mobile equipment requires physical barriers or safety zoning to prevent impact damage.

Installation typically requires two technicians and takes approximately 90 minutes, including mechanical securing, electrical connection, and initial system check. Commissioning includes verifying network connectivity, confirming charge initiation across all bays, and validating communication with the host fleet controller. The dock does not require calibration but must be level within ±2° in both axes to ensure reliable docking.

Units are shipped fully assembled; no field assembly beyond mounting and cabling is required. Spare parts, including connector inserts and guide rails, are available through Orveon’s spare parts catalog. The standard warranty covers 24 months from date of commissioning, excluding wear items such as connector latches and surface coatings. Planned maintenance intervals are not required, though quarterly visual inspection of connectors and ventilation paths is recommended. The dock is not designed for outdoor use and must be protected from moisture, dust, and chemical exposure. Ingress of foreign material may void the IP20 rating and compromise safety.