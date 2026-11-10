# 3D models

Footprints in `../footprints` reference models here via
`${KIPRJMOD}/../../libraries/3dmodels/<file>`. KiCad's own models cover every other part.
None of these files are in the repo yet. Download them and save them under exactly these names.

## QBi_PHAT (V2)

| File | Part | Used by | Where to get it |
|---|---|---|---|
| `Littelfuse_0154_OMNI-BLOK.step` | Littelfuse 0154010.DR (154 OMNI-BLOK + NANO2 fuse) | `QBi_footprints:Fuseholder_Littelfuse_Nano2_154x` (F1) | Littelfuse product page, CAD models |
| `AMASS_XT30PW-M.step` | Amass XT30PW-M | `QBi_footprints:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal` (J2) | Amass site, or SnapEDA / GrabCAD |
| `Bourns_SRP7028A.step` | Bourns SRP7028A-3R3M | `QBi_footprints:L_Bourns_SRP7028A_7.3x6.6mm` (L1) | Bourns product page, 3D model |
| `022057035.stp` | Molex 22-05-7035 | `ul_22057035:CONN_22057035_MOL` (J4–J8) | Molex product page (may need a free account), or V1's copy on the T7 drive |
| `QBi_V0_A_IMU_BNO085.STEP` | the 10-pin BNO085 module | `QBi_footprints:BNO085_Module_10pin_P2.54mm` (U7) and V1's `IMU_BNO085_ref` | V1's own model, on the T7 drive (`QBi V1/QBi_Electrical_Engineering`) |

A downloaded model rarely lines up with the KiCad origin. Open the footprint editor, then *Footprint Properties → 3D Models*,
and adjust offset/rotation until the pins sit in the pads.

## QBi_RPi5_Hat (V1, archival)

- `3557-2.STEP`: Keystone 3557-2 (`CONN_3557-2_KEY`)
- `D0014A.stp`: TI D0014A SOIC-14 (SN74ACHT126DR, SN74HCS126DR)
- `N0014A.stp`: TI N0014A PDIP-14 (SN74HC126N)
- `QBi_V0_A_IMU_BNO085.STEP`: `IMU_BNO085_ref`
- `022057035.stp`: Molex 22-05-7035
