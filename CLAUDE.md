# CLAUDE.md — QBi_ecad

KiCad 10 hardware for **QBi**, a 12-DOF quadruped on a Raspberry Pi 5 with 12× Feetech
STS3215 servos. One board lives here: **QBi_PHAT V0, board rev 11.17**, the Pi 5 power HAT.
It is built and working (every bring-up stage passed). `README.md` is the public
description; the software is in the QBi_Core repo (its CLAUDE.md "Hardware" section).

## Layout
```
KiCAD_design_files/   QBi_PHAT.kicad_pro/.kicad_sch (+ power, pi_servo sheets)/.kicad_pcb/.kicad_dru, lib tables, QBi_PHAT.step
KiCAD_libraries/      symbols/QBi_symbols.kicad_sym, footprints/ (ONE flat folder, nickname QBi_footprints), 3dmodels/
Datasheets/           vendor PDFs
BOM/                  QBi_PHAT_V0_BOM.xlsx (priced) + QBi_PHAT_digikey_bom.csv (Digi-Key BOM Manager upload)
Released/<board>_<ver>/   fab outputs per release (Gerbers for OSH Park + zip, drill, schematic/layout PDF, positions, STEP)
Guides/               design + bring-up guide PDFs; Guides/source/* builds them (kicad-cli + headless Chrome)
```
- Lib tables and footprint model paths use `${KIPRJMOD}/../KiCAD_libraries/...`: the project
  must stay one folder below the repo root.
- `*.kicad_prl`, `.history`, `*-backups`, `fp-info-cache` are gitignored.

## Owner's constraints (any new board or revision)
- **Hand soldered**: passives 0805 (0603 minimum), 1206 for power; leaded ICs only
  (SOIC/SOT/TSOT/TSSOP/VSSOP), no QFN/DFN/LGA; one SO-8EP through back-side vias is fine.
- Minimise height above the board (right-angle connectors, low-profile parts).
- 2 layers, 1.6 mm, 1 oz unless there's a reason. Stay 2-layer unless asked.
- Battery: 2S LiPo 6.0–8.4 V, charged off the robot. Servo bus: half-duplex TTL at 5 V,
  servo replies only reach ~3 V (check receiver thresholds against that).
- **Sourcing: Digi-Key only** (In Stock + Normally Stocking). Approved exceptions: J2
  XT30PW-M and U7 BNO085 module. Ask before adding any other. Every symbol carries
  `Manufacturer`, `MPN`, `DigiKey` fields.
- Offer protections and extras as options with their cost; don't add them by default.
- The owner redrew the schematic by hand: keep that style (wires between parts, labels only
  where needed), edit it in KiCad.

## Design facts that bite
- Net classes are assigned by exact net name in `QBi_PHAT.kicad_pro` (`netclass_assignments`):
  keep the labels VBAT, VBAT_IN, VSW, VSYS, +5V_HAT, BUCK_SW, or the class silently drops.
- **No `,ctsrts` on `uart0-pi5`**: software drives BUS_DIR on GPIO17.
- KILL is a 0.80 V comparator fed by R5/R6 from VSYS (low-battery cut-off ≈ 5.6 V): don't add
  a pull-up on KILL_N. J3's harness must have no resistor across the switch (PB pull-up is 900k).
- Never power U9 (RX translator) from 5 V: its threshold would exceed the servos' 3 V replies.
- DRC with `--schematic-parity`: 0 errors, 0 unconnected; the 22 `silk_edge_clearance` and
  1 `silk_over_copper` warnings are expected (edge connectors). ERC: 0.
- INA226 current on the built board #1 reads ~56 % high (R7 solder joint); scale in software.

## Tooling (macOS, KiCad 10)
- CLI `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`; KiCad's Python (`pcbnew`)
  `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9`.
- **Close KiCad before scripted edits**, and never `board.Save()` in place: it rewrites the
  `.kicad_pro` (it has dropped the net classes before). Work on a scratch copy, copy back only
  the `.kicad_pcb`.
- Schematics are plain S-expressions (no Python API). After any scripted edit: ERC and a
  netlist diff (`sch export netlist --format kicadsexpr`).
- Symbol field angles are relative to the symbol's rotation.
- `kicad-cli pcb render` skips most 3D models on this board (the STEP export has them all).
- PDF text: `osascript -l JavaScript` + PDFKit (no poppler). Digi-Key blocks automated page
  loads: get prices from web-search snapshots, flag them, and let the owner confirm in the
  BOM Manager.
