# 3D models

Footprints in `../footprints` reference models here via
`${KIPRJMOD}/../../libraries/3dmodels/<file>`. KiCad's own models cover every other part.

## QBi_PHAT (V2)

| File | Part | Used by | Status |
|---|---|---|---|
| `AMASS_XT30PW-M.step` | Amass XT30PW-M | `QBi_footprints:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal` (J2) | in repo (LCSC model); aligned 2026-11-11: offset (-2.5, 10, -0.3), rotate (-90, 0, 0) |
| `Bourns_SRP7028A.step` | Bourns SRP7028A-3R3M | `QBi_footprints:L_Bourns_SRP7028A_7.3x6.6mm` (L1) | in repo (Bourns); aligned: offset (0, -0.3, 0.806), rotate (0, 0, 90) |
| `022035035.stp` | Molex 22-03-5035 (vertical Mini-SPOX) | `QBi_footprints:Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical` (J4–J8; a copy of KiCad's stock footprint, whose own model isn't installed) | in repo (Molex); aligned 2026-11-15: offset (0, 0, 9.1), rotate (180, 0, 0). The STEP is upside down (board face at z = 9.1, tail along +z); flipped, its outline and chamfer land exactly on the footprint's silkscreen |
| `3549-2.STEP` | Keystone 3549-2 holder | `QBi_footprints:Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal` (F1) | in repo (Keystone); aligned 2026-11-15: offset (3.88, 5.36, 6.75), rotate (-90, 0, 0). The STEP is Y-up. All four legs sit in the holes, the fuse entry faces +y (the board edge). Replaced the placeholder `Keystone_3549-2_simple.wrl` |
| `QBi_ELE_006_IMU_BNO085.STEP` | the owner's 10-pin BNO085 module | `QBi_footprints:BNO085_Module_10pin_P2.54mm` (U7) | in repo (owner's CAD export, 2026-11-14); aligned 2026-11-15: offset (0, 0, 2.6), rotate (0, 0, 90). Outline, header and holes match the footprint; **the BNO085 chip is at the footprint origin**, so U7 sits at y = 95 on the board |
| `022057035.step` | Molex 22-05-7035 (right-angle Mini-SPOX) | `QBi_footprints:CONN_22057035_MOL` (V1; V2 until 2026-11-13) | in repo (Molex); aligned: offset (0, 0, 0), rotate (-90, 0, 0) |

How the alignment was checked: `tools/qbi_phat_layout/model_check.py` puts one footprint on a scratch board with a given model, offset and rotation
and renders it with `kicad-cli pcb render --side top/front/right`; iterate until the pins sit in the pads, the body sits on the board and its outline
matches the silkscreen. The vertex levels of the STEP (VERTEX_POINT → CARTESIAN_POINT, per axis) show where the board face and the pins are.
`tools/qbi_phat_layout/models3d.py` writes the result into the footprints, the schematic (J4–J8 footprint field) and the board.
In the footprint editor: *Footprint Properties → 3D Models*.

## QBi_RPi5_Hat (V1, archival)

- `3557-2.STEP`: Keystone 3557-2 (`CONN_3557-2_KEY`)
- `D0014A.stp`: TI D0014A SOIC-14 (SN74ACHT126DR, SN74HCS126DR)
- `N0014A.stp`: TI N0014A PDIP-14 (SN74HC126N)
- `QBi_V0_A_IMU_BNO085.STEP`: `IMU_BNO085_ref` (not in the repo; `QBi_ELE_006_IMU_BNO085.STEP` is the same module and could replace it)
- `022057035.step`: Molex 22-05-7035 (shared with V2)
