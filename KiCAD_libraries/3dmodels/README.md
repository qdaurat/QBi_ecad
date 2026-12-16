# 3D models

The footprints in `../footprints` load these models through
`${KIPRJMOD}/../KiCAD_libraries/3dmodels/<file>`, so the KiCad project must sit one
folder below the repo root (as `KiCAD_design_files/` does). Every other part uses
KiCad's own models.

| File | Part | Used by | Placement in the footprint |
|---|---|---|---|
| `AMASS_XT30PW-M.step` | Amass XT30PW-M battery connector (J2) | `QBi_footprints:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal` | offset (-2.5, 10, -0.3), rotate (-90, 0, 0) |
| `Bourns_SRP7028A.step` | Bourns SRP7028A-3R3M inductor (L1) | `QBi_footprints:L_Bourns_SRP7028A_7.3x6.6mm` | offset (0, -0.3, 0.806), rotate (0, 0, 90) |
| `022035035.stp` | Molex 22-03-5035 vertical Mini-SPOX (J4–J8) | `QBi_footprints:Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical` | offset (0, 0, 9.1), rotate (180, 0, 0): Molex's file is upside down |
| `3549-2.STEP` | Keystone 3549-2 MINI blade fuse holder (F1) | `QBi_footprints:Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal` | offset (3.88, 5.36, 6.75), rotate (-90, 0, 0): Keystone's file is Y-up |
| `QBi_ELE_006_IMU_BNO085.STEP` | 10-pin BNO085 IMU module (U7) | `QBi_footprints:BNO085_Module_10pin_P2.54mm` | offset (0, 0, 2.6), rotate (0, 0, 90); the BNO085 chip sits at the footprint origin |

Manufacturers' STEP files come in any orientation. To align a new one, open the
footprint in the footprint editor (*Footprint Properties → 3D Models*) and adjust
the offset and rotation until the pins sit in the pads and the body matches the
silkscreen outline.
