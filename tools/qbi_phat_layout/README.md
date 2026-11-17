# QBi_PHAT layout pipeline

The scripts that produced `boards/QBi_PHAT/QBi_PHAT.kicad_pcb` (2026-11-13/14). They are **board-specific**: coordinates, pour rectangles and part
positions are hard-coded for QBi_PHAT. Python scripts run with KiCad's Python
(`/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9`), except `prep2.py` (plain `python3`).

## Work folder (`QBI_LAYOUT_WORK`)
```
$QBI_LAYOUT_WORK/
  r2/start.kicad_pcb               board to start from (placed footprints; copper is stripped by place2.py)
  w/boards/QBi_PHAT/               copy of the project (.kicad_pro with the net classes, lib tables, schematics)
  w/libraries -> <repo>/libraries  so ${KIPRJMOD}/../../libraries resolves
  fr/freerouting-2.5.0.jar         Freerouting (GitHub releases; needs `brew install openjdk`)
  fhome0/Library/Application Support/freerouting/freerouting.json   with "router": {"fanout": {"enabled": false}}
  QBi_PHAT.kicad_pro.good          known-good project file (pcbnew's Save() can rewrite the .kicad_pro next to a board)
```

## Flow
1. `sch_servo.py`, `add_eyes_sch.py`: one-off schematic edits (vertical servo headers, eye connectors). Already applied.
2. `run2.sh <tag>` or `variants.sh <prefix> <n>`: one full pass.
   - `place2.py`: placement changes; strips all tracks, vias and zones.
   - `power2.py`: power pours, fixed power tracks, fan-out vias, GND pours (writes `powered.kicad_pcb.manual.json`).
   - DSN export from the project copy, so the net classes come along. Then `prep2.py`: GND and pour nets out, pours become keepouts, boundary inset 0.5 mm.
   - Freerouting headless, with `-Duser.home=$QBI_LAYOUT_WORK/fhome0` so fan-out is off.
   - `post2.sh`: SES import (replaces all copper) → `readd.py` (power copper back) → `stitch2.py` (GND stitching) → DRC.
3. `gnd_maze.py IN OUT`: joins GND pockets with new GND copper only (0.1 mm grid, two layers, vias).
4. `gnd_rip.py IN OUT`: for pockets with no free path, crosses signal tracks at a cost, rips up only those track chains, re-routes them,
   and keeps the change only if the refilled board shows the pocket joined and no new one.
5. `finish.py` (dangling vias from a DRC report), then `dangle.py` in a DRC loop (trims T-junction stubs, removes dead chains), then `silk2.py` (references).
6. `analyze.py` (track length per layer, vias) and `islands2.py BOARD [NET]` (copper islands of a net) for checking.

## Compact board (65 x 56, 2026-11-17)
`run3.sh <tag>` with `QBI_LAYOUT_WORK` set: `power3.py` (pours from ROUTING.md, hand-placed Kelvin/gate/buck copper, anchors) → DSN → `prep3.py`
→ Freerouting (analytics off and a profile id in `freerouting.json`, see the header of run3.sh) → import → `readd.py` → `stitch2.py` → DRC.
Then `gnd_maze.py` and `gnd_rip.py` (both read the outline from the board now) and `silk3.py`. `render_copper.py BOARD OUT.svg --fill [--win x0 y0 x1 y1]`
draws the net-coloured copper. `sync_1116.py` brought the PCB in line with the 2026-11-16 schematic.

## Design-audit scripts (2026-11-14, run on Windows with `C:\Program Files\KiCad\10.0\bin\python.exe`)
No Freerouting here: `audit_route.py` has its own router. Both scripts are one-off and already applied.
1. `audit_sch.py <boards/QBi_PHAT>`: schematic edits (R13, R14, D5, TP6–TP8 out; EN to VSYS; R28/R29 = 470 Ω; notes). Text-level, so the rest of the files is untouched.
   Check with ERC and a netlist diff.
2. `audit_route.py strip IN OUT`: removes those footprints, rips PI_TXD, PI_RXD, BUS_DIR, PWR_OFF, BTN_LED, PWR_BTN_N, UART4_RXD, the J1 → U7 legs of I2C_SDA/SCL and the
   loose GND stitching vias in the corridor. Removals only, then save (SWIG).
3. `audit_route.py route IN OUT`: bridges U4 pin 3 to pin 2, shrinks U7's header pads to 1.7 mm, then routes the nine nets **together**:
   - every net is routed with the others' paths as soft obstacles; cells where two paths clash get more expensive each round, until nothing clashes (6 rounds, ~30 s);
   - `RESERVED` keeps both layers under U4 and the top under L1 free of signals;
   - 0.2 mm tracks, 0.2 mm spacing, 0.6/0.3 vias.
   - `audit_route.py probe IN x NET,NET` prints each net's cheapest path alone and which signal tracks it would have to cross (to find what fences a corridor).
4. `gnd_maze.py IN OUT`: joined the one ground pocket the re-route left (C23-2).
5. `audit_route.py tidy IN OUT`: J1 pin 22 to no net, R28/R29 values, and the stubs left where R13 and D5 were.
6. `audit_route.py vias IN OUT x,y ...`: GND vias at the given points (C8/C9 ground pads, south of U4), then a 2.4 mm stitching grid over the buck area and the corridor
   wherever both layers are ground and a via fits.
7. `islands2.py` and `kicad-cli pcb drc` to check. Save to a scratch folder and copy only the `.kicad_pcb` back.

## Compact re-placement (2026-11-15, Windows, KiCad's Python): placement only, no routing
The owner removed the fan cutout and asked for the smallest board; the owner routes it. These supersede the 78.5 × 56 layout above (in git history, `115a723`).
1. `eyes_ph_sch.py <boards/QBi_PHAT>`: J10/J11 symbol fields from JST XH to JST PH 4-pin (the same part as J3). Text-level, already applied. Check with ERC.
2. `place3.py IN OUT`: 65 × 56 outline (111.5–176.5 × 67–123), new J10/J11 footprints (fields and nets copied), every other move, all tracks/vias/power zones
   removed, `GND_F`/`GND_B` re-shaped to the outline and unfilled. J1, H1–H4 and the servo bank stay put. Positions are commented in the script.
3. `silk3.py IN OUT`: `silk2.py` without the cutout (outline read from the board); servo-bank references inside each header's outline.
4. `render_place.py BOARD OUT.svg [--gnd]`: placement picture (courtyards per side, pads coloured per net, MST ratsnest), then
   `msedge --headless=new --screenshot=out.png --window-size=W,H file:///OUT.svg` (it prints W H).
5. `models3d.py <repo>` (text-level, run on the repo after `place3.py`/`silk3.py`): the BNO085, Keystone 3549-2 and Molex 22-03-5035 STEPs into the
   footprints, the schematic (J4–J8 → `QBi_footprints:Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical`) and the board. Values found with
   `model_check.py FP_DIR FP_NAME MODEL "ox,oy,oz" "rx,ry,rz" OUTDIR` (scratch board, top/front/right renders).
Run them on a project copy (`w/boards/QBi_PHAT` + `w/libraries` junction), put the known-good `.kicad_pro` back before `kicad-cli pcb drc` (pcbnew's `Save()`
rewrote it again and DRC then reported false clearance errors on U1's 0.65 mm pitch), and copy only the `.kicad_pcb` back.

## Freerouting 2.5.0 notes
- An `(autoroute_settings ...)` block in the DSN aborts its parser: everything after it is lost, so it reports "outline missing" or routes nothing.
- A `.rules` file (`-dr`) must be named after the DSN's base name, as in `(rules PCB r_prep ...)`.
- Per-layer trace costs in `freerouting.json` (`router.layers`) made no difference to the result. `router.fanout.enabled` works.
- `-is random` gave the same result as the default.
- pcbnew SWIG: after `BOARD.Remove()`, later calls in the same process can return broken wrappers. Do all edits first and removals last,
  or "park" items (net 0, moved off the board) and delete them just before saving.
