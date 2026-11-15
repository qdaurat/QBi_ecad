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

## Freerouting 2.5.0 notes
- An `(autoroute_settings ...)` block in the DSN aborts its parser: everything after it is lost, so it reports "outline missing" or routes nothing.
- A `.rules` file (`-dr`) must be named after the DSN's base name, as in `(rules PCB r_prep ...)`.
- Per-layer trace costs in `freerouting.json` (`router.layers`) made no difference to the result. `router.fanout.enabled` works.
- `-is random` gave the same result as the default.
- pcbnew SWIG: after `BOARD.Remove()`, later calls in the same process can return broken wrappers. Do all edits first and removals last,
  or "park" items (net 0, moved off the board) and delete them just before saving.
