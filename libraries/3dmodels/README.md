# 3D models

Footprints in `../footprints` reference models here via
`${KIPRJMOD}/../../libraries/3dmodels/<file>`. KiCad's own models cover every other part.

## QBi_PHAT (V2)

| File | Part | Used by | Status |
|---|---|---|---|
| `AMASS_XT30PW-M.step` | Amass XT30PW-M | `QBi_footprints:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal` (J2) | in repo (LCSC model); aligned 2026-11-11: offset (-2.5, 10, -0.3), rotate (-90, 0, 0) |
| `Bourns_SRP7028A.step` | Bourns SRP7028A-3R3M | `QBi_footprints:L_Bourns_SRP7028A_7.3x6.6mm` (L1) | in repo (Bourns); aligned: offset (0, -0.3, 0.806), rotate (0, 0, 90) |
| `022057035.step` | Molex 22-05-7035 | `QBi_footprints:CONN_22057035_MOL` (J4–J8; also V1) | in repo (Molex); aligned: offset (0, 0, 0), rotate (-90, 0, 0) |
| `Keystone_3549-2_simple.wrl` | Keystone 3549-2 holder + MINI fuse | `QBi_footprints:Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal` (F1) | placeholder boxes made from the catalog dimensions. Replace with Keystone's STEP if you can download it (keyelco.com blocks scripts) |
| `QBi_V0_A_IMU_BNO085.STEP` | the 10-pin BNO085 module | `QBi_footprints:BNO085_Module_10pin_P2.54mm` (U7) and V1's `IMU_BNO085_ref` | **missing**: owner will export it from the CAD (V1's model). It will need aligning |

How the alignment was checked: a scratch board with the footprint, rendered with `kicad-cli pcb render --side top/front/right`,
adjusting offset/rotation until the pins sit in the pads and the body sits on the board.
In the footprint editor: *Footprint Properties → 3D Models*.

## QBi_RPi5_Hat (V1, archival)

- `3557-2.STEP`: Keystone 3557-2 (`CONN_3557-2_KEY`)
- `D0014A.stp`: TI D0014A SOIC-14 (SN74ACHT126DR, SN74HCS126DR)
- `N0014A.stp`: TI N0014A PDIP-14 (SN74HC126N)
- `QBi_V0_A_IMU_BNO085.STEP`: `IMU_BNO085_ref`
- `022057035.step`: Molex 22-05-7035 (shared with V2)
