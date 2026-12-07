# CLAUDE.md — QBi_ecad

KiCad 10 hardware for **QBi**, a 12-DOF quadruped on a Raspberry Pi 5 with 12× Feetech STS3215 servos.
The software lives in `~/repos/QBi_Core`; read its CLAUDE.md, especially "Known issues". That's where V1's
hardware problems were diagnosed. This file keeps the design context and lessons per board, so a new session can
pick up where the last one stopped. **Record requirement changes here.** V2's scope changed several times.

## ▶ Resume here (last session: 2026-12-03, bring-up guide; release V0 11.17)
**Bring-up guide (2026-12-03, owner: board fully soldered, untested; has a multimeter and a bench supply, no scope):**
`boards/QBi_PHAT/QBi_PHAT_bringup_guide.pdf`, source in `tools/qbi_phat_bringup/` (`board_map.py` with KiCad's Python draws the
net-coloured maps with 28 numbered probe points; `build.py` draws the J1 diagram from the netlist and prints the PDF). Stages: A visual, B unpowered
(rail shorts, Q2/U4/D4 diode tests, fine-pitch neighbour pins, in-circuit divider checks, harness), C first power at 50/150 mA without the Pi
(+5V_HAT, buck pins, a J1 socket voltage scan), D hardware off paths (5.3 s hold, Q3 via 1 kΩ from 5 V, UV cut-off 5.3–5.9 V), E Pi (pinctrl/i2cget
checks, static servo-bus test), F servos/lidar/eyes, G battery. Not committed yet. Notes for QBi_Core: `BUS_DIRECTION_GPIO` is still 4 (must be 17),
and `uart0-pi5,ctsrts` would take GPIO17 from the software direction control. Results from the owner's bring-up go here when they come back.

### Previous session (2026-11-18, parts as bought)
**Parts as bought (2026-11-18, owner: "update the kicad projects with the components that have changed", from Digi-Key packing list 136608912, order complete):**
schematic fields, PCB and BOM CSV now follow the order. README "Parts as bought" has the table.
- **U4 AP64501 → AP64500SP-13**: pin 4 is **RT/CLK** (not SS), internal 4 ms soft-start. New symbol `QBi_symbols:AP64500` (AP64501 kept in the library).
  **C11 (100 nF SS) → R13 = 174k** (owner bought it): fsw = 100000/174 = 575 kHz ≈ the AP64501's 570 kHz, so L1 and R17/C13/C14 stay. Same 0805 spot, net `Net-(U4-RT{slash}CLK)`.
  Device:C → Device:R in place (same pin endpoints), symbol UUID kept so the footprint link holds.
- **R7 → ROHM PMR100HZPFV2L00** (2 mΩ, 3 W at Tk 130 °C). Its 2 mΩ terminals are 1.60 × 2.65 mm, so new footprint `QBi_footprints:R_Rohm_PMR100_2512_HandSolder`
  (pads 2.30 × 3.35 at ±2.60; outer edge unchanged). **U1 → LTC2955CTS8-2** (0–70 °C). C2/C3 → Cal-Chip GMC21X7R105K50NT, 22 µF → Taiyo Yuden TMK316BBJ226ML-T,
  D4 → onsemi BAT54SLT1G; new Digi-Key numbers for J4–J8 (900-0022035035-ND) and J9 (455-S5B-XH-A-ND). J1/F2 weren't on the order (unchanged).
- PCB edited by script (`pcbnew`, on a scratch copy): R7/C11 footprints replaced in place, net renamed, and **all footprint fields synced from the netlist**:
  DRC with parity now 0 errors, 0 unconnected, **0 footprint/parity errors** (was 71), 22 edge-silk + 1 silk-over-pad warnings. ERC 0/0; netlist diff vs `d885c00`: only C11 → R13.
  Gotcha: `FOOTPRINT.Flip()` segfaults on a footprint not yet added to the board (add first); KiCad 10 field API is `HasField/GetFieldText/SetField`.
- Outputs: `released/QBi_PHAT_V0_11.17_oshpark/` (+ `.zip`), `_schematic.pdf`, `_digikey_bom.csv`, `_package.zip`. The 2026-11-17 set is kept: boards made from it
  take the new parts too (174k in the C11 spot; the ROHM shunt solders on the narrower old pads). Design guide rebuilt; its `img/buck.png` still shows C11 (caption says so).

**OSH Park Super Swift prep (2026-11-17, owner asked):** board re-routed for OSH Park's 6/6 mil rules and **fully connected**: DRC 0 errors, 0 unconnected
(22 edge-silk + 1 silk-over-pad warnings, 71 F8 field mismatches). Changes: net-class clearance 0.15 → **0.16 mm**; new `boards/QBi_PHAT/QBi_PHAT.kicad_dru`
(OSH Park: 0.1524 clearance/track, 0.127 annular, 0.254 drill, 0.127 hole-to-hole, 0.381 edge; documented exception: U1's own TSOT pads are 0.150 apart);
solder-mask expansion 0.0508 → **0.02 mm** with min web 0.1016 (keeps the mask dams on U1/U3 at OSH Park's 4 mil); stackup finish ENIG;
**C1/C2 swapped** (C1 at 162.9/111.3 next to U1.6 VIN, C2 at 156.5/111.3 next to U1.3 TMR) — the fix for the U1 cluster; U1's GND pins routed as a small
GND net with the VBAT-notch via, J3-1 and H3-1 as anchors (prep3.py). Outputs: `released/QBi_PHAT_2026-11-17_oshpark/` + `.zip` (9 Gerbers + 1 drill),
made by `tools/qbi_phat_layout/oshpark_export.sh` (refuses to export unless DRC is clean). 65.0 × 56.0 mm = 5.64 in² → Super Swift ≈ $56.43 for 3 boards
(standard 2-layer ≈ $28.21). Upload the **Gerber zip**, not the .kicad_pcb: OSH Park's own KiCad was 9.x per their docs and this file is KiCad 10.

**Routing by Claude (2026-11-17; owner chose "Claude routes all of it"):** `tools/qbi_phat_layout/run3.sh` (power3 → prep3 → Freerouting 2.5.0 → import →
readd → stitch2) then gnd_maze/gnd_rip/silk3. Board in the repo is routed (superseded the same night by the OSH Park re-route above, fully connected). First result: DRC no errors, 1 unconnected = U1 pin 1, 22 edge-silk
warnings, 71 F8 field mismatches. Signals 857 mm top / 468 mm bottom, 58 signal vias, 161 GND vias; bottom under U4/C8–C10 is GND/VSYS only.
- Four routing passes (c–f) all left the U1 cluster boxed in: U1 sits under Q2 (no top escape), C2 (TMR) is east of U1 while TMR is a west pin,
  R11/C1/R2 close the other sides. Pass c connected everything but with a 37 mm VBAT detour and a long bottom +5V track; d (kept) has the clean
  hand-routed VBAT/+5V feeds, and a VBAT-pour notch + GND via fixed the C1.2/U1.4 pocket. **Options for U1.1:** a hand tweak in KiCad, or rotate U1 180°
  (VBAT pin faces C1, TMR faces C2) and move R11 south-east, then re-run run3.sh.
- Freerouting 2.5.0 CLI needs `profile.id` (any UUID) in `freerouting.json` or it crashes; it sends analytics to api.freerouting.app unless
  `usage_and_diagnostic_data.disable_analytics` and `profile.allow_telemetry: false` are set (both set in the work folder).

**Owner's schematic redraw (2026-11-16):** the owner redrew both sheets in their own style (wires between parts, few labels) and set **C25/C26 DNP**
(R30–R33 were already DNP; the owner's eye test with the final cable length worked on the modules' own pull-ups).
- Checked by netlist diff against `204a4cc`: same 76 parts, every pin on the same net. Claude then fixed what the redraw had moved: `#FLG01` was on VBAT_IN
  (J2–F1) instead of VBAT (ERC error on U1 VIN); R7 and R17 were pin-swapped (harmless electrically, but F8 would have swapped R7's placed pads), so both were turned 180°;
  TP4's GND snapped to the grid; labels VBAT_IN and BUCK_SW put back. ERC 0/0, netlist identical to `204a4cc` apart from 12 net names (ROUTING.md has the mapping).
- **Net classes had been empty since `115a723`** (lost on the Windows PC during the audit), so DRC checked power nets at 0.25 mm. The six `netclass_assignments` are restored.
- BOM CSV: 9× 22 µF (C25/C26 out). README updated (≈ $40.36 fitted).
- **Later the same day, after a review against Hello Robot's S4 Pimu schematic** (owner's PDF; its INA228/INA310 and FET gates): added **R9/R10 = 10 Ω** in series with
  the INA226 IN+/IN− (TI §6.4.2: needed with no electrolytics on either side of the shunt; RC0805FR-0710RL, 311-10.0CRCT-ND) and the **Q2 gate network**
  (R11 10k series from EN_N, R12 100k + C18 100 nF gate–source). U3 and its parts moved 7.62 mm right on the sheet to make room. 81 parts, 65 nets, ERC 0/0, 31 BOM lines.
  **Not in the PCB yet:** the owner runs F8 and places the five 0805s (ROUTING.md §6). The AP64501 values were checked against the datasheet's Fig. 1 and
  its loop equations (PM 51–78° for 45–150 µF out); no change. BNO085 INT/RST: owner says the module handles it, nothing added.
- `boards/QBi_PHAT/QBi_PHAT_design_guide.pdf` (owner asked, "still learning EE"): every part, what it does and the math. Source HTML in `tools/qbi_phat_doc/`.
- **U2 (TPS3808) and R3 removed, same day** (owner: TPS3808 stock doubtful; both TPS3808 versions had contradictory snapshots). Its job moved to the LTC2955's own
  KILL comparator (0.80 V, 0.76–0.84 V; datasheet: "can be used as a voltage monitor input"): R5/R6 = 120k/20k from VSYS onto KILL_N, C3 1 µF (τ 17 ms).
  Trip 5.6 V (5.3–5.9 V). The divider also replaces R3 as KILL's pull-up (KILL is up ~50 ms after VSYS, inside the 304 ms blanking). R6 = Stackpole RMCF0805FT20K0
  (Yageo 20k out of stock). 79 parts, 30 BOM lines, ERC 0/0. Both datasheets (LTC2955, TPS3808) were checked first: the old circuits were correct.
  **LTC2955:** if the ITS8 (I-grade) is out of stock, LTC2955CTS8-2#TRMPBF (0–70 °C, same die/pinout) showed ~359 in stock. Not swapped yet.
  **PCB synced and placed 2026-11-17** (`tools/qbi_phat_layout/sync_1116.py` + `silk3.py`, run on a project copy): U2/R3 out, R5/R6 values, R9/R10 right of U3,
  R11/C18 under U1, R12 left of C1, C25/C26 DNP, all pad nets from the netlist. DRC: no clearance/courtyard errors, 195 unconnected, 22 edge-silk warnings,
  71 field mismatches (F8 syncs them). U1's reference is hidden (no room at 0.8 mm), like J9's.
  **The six net-class assignments were gone again** (`.kicad_pro` rewritten at 23:04 on 2026-11-16; no kicad-cli or pcbnew command reproduces it, so most likely a
  KiCad window that was open from before the restore, saving on close). Restored 2026-11-17. Check them before routing.

**Compact re-placement (2026-11-15; owner: "rework the layout, don't do the routing, I can do it", "outline as small as possible"):**
- The owner removed the Ø18 mm fan cutout after thermal tests (the Pi 5 doesn't need it). **The board is now 65 × 56 mm** (111.5–176.5 × 67–123): the HAT size,
  and the smallest board that keeps the four Pi holes with 3.5 mm margins. **Placed, NOT routed. The owner routes it.** Only the two GND zones are in, unfilled.
- **Moves:** J3 runstop to the bottom edge next to the fuse (J2 | F1 | J3 | D1). The front column (J9 lidar, J11, J10) moved down between H4 and the XT30. The IMU moved right
  (still centred on y = 95, header toward J1). The buck is a vertical column right of J9 with its output at the top beside the Pi's 5 V pins. Q2/R7/TP1 sit in a line above J3.
  J1, H1–H4 and the servo bank did not move. README "PCB layout" has the table and a **routing plan**.
- **J10/J11 → JST PH 4-pin right-angle S4B-PH-K-S (455-1721-ND), the same part as J3** (owner's suggestion), pinout unchanged. Now 30 Digi-Key BOM lines.
- Placement DRC: no clearance/courtyard/hole errors; 193 unconnected; 22 `silk_edge_clearance` (edge-connector outlines). ERC 0/0. Parity: the usual 96 F8-syncable items.
- **Branch `phat-compact-layout`:** commit `115a723` = the audit + the owner's cutout removal (was uncommitted); the re-placement is committed on top. Not pushed, no PR yet.
- Scripts: `tools/qbi_phat_layout/place3.py`, `silk3.py`, `render_place.py`, `eyes_ph_sch.py`.

**Design audit (2026-11-14, second session that day; README "Design audit" has the table; its routing is gone with the re-placement, its rules stay):**
- Every circuit was checked against its datasheet and the PCB against the netlist. The wiring was correct.
- **Buck ground:** four signals crossed the bottom copper under U4 and left its exposed pad on a <1 mm ground neck. Nine nets were re-routed
  (`tools/qbi_phat_layout/audit_route.py`); the bottom under U4/C8–C10 is ground only now.
- **Removed:** R13/R14 (EN tied to VIN), D5 + BTN_SENSE (GPIO25 free), TP6–TP8. **Changed:** R28/R29 1k → 470 Ω, U7 header pads 2.0 → 1.7 mm (footprint library too).
- Now 76 parts, 40 nets, 31 Digi-Key BOM lines. ERC 0/0. DRC: 0 unconnected, no errors, the same 14 edge-silkscreen warnings.
- Committed on 2026-11-15 as `115a723` (branch `phat-compact-layout`).
- **Waiting on the owner:** the Q2 gate network (3 parts, offered, not applied) and the two schematic notes (answers are in the README's audit section / last chat).

**State:**
- **Schematic:** QBi_PHAT (V2) is finished (2 sheets, ERC clean). RPLidar C1 is on J9 (UART4) and the eye displays on J10/J11 (i2c0/i2c3).
  Servo headers J4–J8 are vertical Molex Mini-SPOX 22-03-5035 since 2026-11-13.
- **Parts:** every part is sourced from Digi-Key with `Manufacturer`/`MPN`/`DigiKey` fields. Approved exceptions: J2 XT30PW-M and U7, the owner's BNO085 module.
- **PCB: re-placed 2026-11-15 on 65 × 56, not routed** (see above). The routed 78.5 × 56 layout of 2026-11-13/14 is in git history (`115a723`).
  - Servo headers in one vertical bank at the rear (right) end; lidar and eye connectors on the front (left) edge; XT30, fuse, runstop on the bottom edge.
- **Layout scripts:** `tools/qbi_phat_layout/` (README there): placement, power copper, Freerouting pipeline, GND maze router with verified local rip-up,
  dangling-copper cleanup, silkscreen placement.
- **Branch:** work happens on `add-qbi-boards` and goes into `main` by GitHub pull request (PR #1 on 2026-11-08; the eye displays and the re-layout on 2026-11-14).

**Owner's to-do list (manual; tick off as they come back):**
- [ ] **Route the 65 × 56 board** (step-by-step guide with pad coordinates and pour widths: `boards/QBi_PHAT/ROUTING.md`; J1 signals east on top under J1, +5V up the H4 channel, eye/lidar lanes west on the bottom,
  no signals on the bottom under U4/C8–C10). Fill the GND zones (B). Then Claude can review it (net-coloured picture, buck ground, DRC).
- [ ] **Check the room above the HAT at the rear:** the vertical servo plugs need ~20 mm with the cable bend (the owner's "minimise height" rule; accepted for the bank).
- [ ] Optional: run F8 once (footprints carry the symbol paths, so it should only sync fields).
- [ ] Upload `boards/QBi_PHAT/QBi_PHAT_digikey_bom.csv` to Digi-Key's BOM Manager and report any line that isn't in stock (stock was read from search snapshots).
- [ ] Buy the **XT30PW-M** (Amass) from LCSC or Amazon. Digi-Key doesn't sell it.
- [ ] Check **J1 = SparkFun PRT-16764** (13.5 mm body → 16.0 mm board gap, matching V1's 16 mm standoffs, ~6 mm above the cooler). Use PRT-16763 with 18.5 mm standoffs if more room is needed.
- [x] ~~Export the BNO085 module STEP~~: done (`QBi_ELE_006_IMU_BNO085.STEP`), aligned 2026-11-15 with the Keystone 3549-2 and Molex 22-03-5035 STEPs.
- [ ] Check the **Keystone 3549-2** fuse holder footprint against a real part (it's drawn from the catalog), and that the fuse head (~5 mm past the board edge) clears the frame.
  (2026-11-15: Keystone's own STEP puts all four legs in the footprint's holes, so footprint and model agree.)
- [ ] **Measure the BNO085 module:** header pitch (expected 2.54 mm; V1's footprint said 2.50) and mounting-hole spacing (expected 21 mm).
  (2026-11-15: the owner's CAD export agrees with both, pins and holes land on the footprint; a caliper check on the real module is still worth it.)
- [ ] Wire/crimp the **runstop button harness** to the Marionette J4 pinout (1 GND, 2 LED−, 3 LED+, 4 switch) with **no resistor across the switch**.
- [ ] **Eye cables:** check each OLED module's pin order on its silkscreen (expected GND VCC SCL SDA = J10/J11 pins 1–4, straight through), then crimp XHP-4 ↔ 4-way Dupont.
  If a module says VCC GND SCL SDA, swap wires 1 and 2 at the Dupont end. **J11 (upper) = right eye, J10 (lower) = left eye.**
  Since 2026-11-15 the board end is **JST PH** (PHR-4 housing, SPH-002T crimps), the same as the runstop harness, no longer XHP-4.
- [ ] Delete the notes on the servo-bus part of `pi_servo.kicad_sch` once read. Answers (audit, 2026-11-14): **R23, keep** (33 Ω limits the current when U8 and a servo
  both drive the bus during turnaround, and damps the edge on the cable). **D4, optional** (it clamps cable ringing and ESD to the rails; U8/U9 have their own ESD
  diodes, so the bus works without it. It does not protect against a VSYS-to-DATA short on a servo plug.) The "A to 5V0" one was answered earlier: keep VCCA at 3V3.
- [x] ~~Decide on the Q2 gate network~~: added 2026-11-16 (R11/R12/C18), with R9/R10 on the INA226 inputs. **Run F8 and place the five new 0805s** (ROUTING.md §6).
- [ ] QBi_Core: switch the IMU from `BNO_REPORT_ROTATION_VECTOR` to `BNO_REPORT_GAME_ROTATION_VECTOR` (the magnetometer sits ~10 mm from the buck's supply loop).
- [ ] **Net classes are assigned by net name** in `QBi_PHAT.kicad_pro`: keep the labels VBAT, VBAT_IN, VSW, VSYS, +5V_HAT, BUCK_SW in the schematic, or the class silently drops off.
- [ ] **Close KiCad before Claude edits project files.** An open session saving later overwrites scripted edits. On 2026-11-13, KiCad closing
  rewrote `QBi_PHAT.kicad_pro` and dropped the six per-net class assignments. They were restored by hand.

**Claude's next steps, in order:**
0. When the owner has routed the board: review it (net-coloured SVG of zone fills/tracks, ground under U4/C8–C10, the +5V channel past H4, GND islands, DRC),
   then push `phat-compact-layout` and open the PR (ask first).
1. Generate fab outputs into `released/` (Gerbers, drill, BOM, positions) with `kicad-cli` once the owner confirms the rear clearance and the BOM stock.
2. ~~Align the BNO085 STEP, chip on y = 95~~: done 2026-11-15 (the chip is at the footprint origin; U7 moved to y = 95).
3. Apply whatever the Digi-Key upload turns up: swap parts, keeping the symbol fields, the README BOM and the CSV in sync.
4. QBi_Core (separate repo, only when asked): INA226 driver (not INA228), the runstop/power button handler, lidar on `/dev/ttyAMA4`, the eyes process (i2c0/i2c3, `luma.oled`),
   and `config.txt` changes (see "Open items" below).

## Layout
```
boards/<Board>/        one KiCad project per board (+ project fp-lib-table / sym-lib-table)
libraries/symbols/     shared symbol libraries
libraries/footprints/  ONE flat footprint folder (owner: no sub-folders), nickname QBi_footprints
libraries/3dmodels/    STEP models (README lists them and their alignment values)
released/              fab outputs for released revisions (none yet)
```
- Project lib tables use `${KIPRJMOD}/../../libraries/...`, so boards must sit exactly two levels deep.
- `*.kicad_prl`, `*-backups`, `.history`, `fp-info-cache` are gitignored.

| Library nickname | Contents |
|---|---|
| `QBi_footprints` (footprints) | **One flat folder** `libraries/footprints/` (KiCad loads a plain folder of `.kicad_mod` files; no `.pretty` needed). Holds V1's footprints (2×20 socket, `IMU_BNO085_ref`, UBEC, SN74xx126, battery pads, Keystone 3557-2), Molex 22-05-7035 Mini-SPOX, and V2's: XT30PW-M, SRP7028A, AP64501 SO-8EP (hand-solder vias), Keystone 3549-2 fuse holder, `BNO085_Module_10pin_P2.54mm`, and (2026-11-15) a copy of the stock `Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical` that carries Molex's STEP (J4–J8). V1's project keeps its old nicknames `rpi5_board_footprint` / `ul_22057035` as aliases of the same folder |
| `rpi5_hat_power_board_symbols` | V1 symbols, rebuilt from V1's schematic cache (Mini-SPOX, BNO085, SN74AHCT126, UBEC, battery input, 3557-2) |
| `QBi_symbols` | Symbols added for V2: NXU0101, LTC2955-2, AP64501, AO4407A |

New parts: use KiCad stock footprints where possible, and put new symbols in `QBi_symbols` and new footprints directly in `libraries/footprints/` (no sub-folders).
Every V2 symbol carries `Manufacturer`, `MPN` and `DigiKey` fields.

**Sourcing (owner's rule, restated 2026-11-11): Digi-Key only, In Stock + Normally Stocking, reasonable price.** The only approved exceptions are J2 (XT30PW-M: Digi-Key has
no horizontal PCB XT30) and U7 (owner's own BNO085 module). Ask before adding any other non-Digi-Key part. Digi-Key returns 403 to automated fetches; don't spoof a browser.
`WebSearch` with `allowed_domains: ["digikey.com"]` returns the product page plus a stock snapshot, which can be stale or contradictory.
Treat it as a filter, then have the owner upload the BOM CSV to Digi-Key's BOM Manager for live stock.

## Owner's constraints (every board)
- **Hand soldered.** SMD passives 0805 by default (0603 minimum), 1206 for power. ICs in leaded packages only (SOIC/SOT/TSOT/TSSOP/VSSOP).
  No QFN, DFN or LGA. One SO-8EP soldered through back-side thermal vias is acceptable. Through-hole connectors are fine.
- **Minimise height above the board:** horizontal / right-angle connectors, low-profile caps, inductors and buttons.
- **2 layers, 1.6 mm, 1 oz copper** unless there's a reason otherwise.
- **Battery:** 2S 3000 mAh hobby LiPo (6.0–8.4 V), **charged off the robot**. Servo current measured at ≤1 A each and ≤2 A total in use.
- STS3215 bus: half-duplex TTL at 1 Mbaud (QBi_Core currently runs 250 k). The servos' internal pull-ups only reach **~3 V**.

## Tooling (Windows PC, KiCad 10.0.6; used for the 2026-11-14 audit)
- CLI `C:\Program Files\KiCad\10.0\bin\kicad-cli.exe`, KiCad's Python `C:\Program Files\KiCad\10.0\bin\python.exe` (`pcbnew` works; `pip install --target <scratch>` works).
- `git` is not on the PATH: use GitHub Desktop's, `%LOCALAPPDATA%\GitHubDesktop\app-*\resources\app\git\cmd\git.exe`. The checkout has CRLF line endings (`core.autocrlf=true`):
  scripted text edits must match `\r\n`.
- No Java (so no Freerouting) and no poppler. PDF text: `pypdf` installed into a scratch folder. analog.com timed out; a datasheet mirror worked.
- Board pictures: write an SVG from `pcbnew` data (zone fills, tracks, pads coloured per net), then
  `msedge --headless=new --screenshot=out.png --window-size=W,H file:///...svg`. `kicad-cli pcb export svg` is one colour per layer, so nets can't be told apart.
- PowerShell 5.1: `Get-Content`/`Set-Content` re-encode UTF-8 files (µ, Ω, → turn into mojibake). Edit text with `[IO.File]::ReadAllText/WriteAllText` or Python.
  Filter pcbnew's `swig/python detected a memory leak` lines (hundreds after a `Remove()`).
- `kicad-cli pcb drc --schematic-parity` reports ~96 "footprint errors" on this board: field differences and NC-pin net names that F8 would sync. They were there before the audit (104).
- A project copy for scripted work: copy `boards/QBi_PHAT` to `<scratch>\w\boards\QBi_PHAT` and make a junction `<scratch>\w\libraries` → the repo's `libraries`
  (`cmd /c mklink /J`). Keep a known-good `.kicad_pro` beside it, and copy only the `.kicad_pcb` back.
  **Restore that `.kicad_pro` before every `kicad-cli pcb drc`** (2026-11-15): a `Save()` in the copy rewrote it and DRC reported false 0.2 mm clearance errors on U1's pins.
- Stock footprints on Windows: `C:\Program Files\KiCad\10.0\share\kicad\footprints\<lib>.pretty` (`pcbnew.FootprintLoad`).
- 3D alignment: `tools/qbi_phat_layout/model_check.py` (one footprint + model on a scratch board, top/front/right renders). `FOOTPRINT.Models()` is a
  copy in SWIG, so editing it does nothing: write the `(model …)` block as text. Manufacturer STEPs come in any orientation (Molex's 22-03-5035 is upside
  down, Keystone's 3549-2 is Y-up): read the per-axis vertex levels to find the board face before guessing offsets.
- Datasheet pages as images: `pip install --target <scratch>\pylib pypdfium2` with KiCad's Python, then `pdf[i].render(scale=2).to_pil().save(...)`.
- Placement review picture: `tools/qbi_phat_layout/render_place.py` (courtyards per side, net-coloured pads, ratsnest) and `kicad-cli pcb render --side top/bottom`.

## Tooling (macOS, KiCad 10.0.x)
- CLI: `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`.
  - `sch erc --severity-all -o out.rpt <root>.kicad_sch`
  - `sch export netlist --format kicadsexpr -o out.net <root>.kicad_sch` (can't write to `/dev/stdout`)
  - `sch export svg -o <dir> ...` and `pcb drc -o out.rpt <board>.kicad_pcb`
  - `sym upgrade` / `sym export svg` to validate a symbol library
- KiCad's Python (`pcbnew`): `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9`.
  Snapshot `GetTracks()` / `GetDrawings()` / `GetFootprints()` / `Zones()` into lists before removing anything; the SWIG lists go stale.
  There's no schematic Python API. Schematics are plain S-expressions.
  **`board.Save()` rewrites the `.kicad_pro` next to the board** (it dropped net classes, ERC settings and the sheet list once). Save to the scratchpad and copy only the `.kicad_pcb`.
  After `Footprint.Remove(pad)` the SWIG type registry can break (`FootprintSave` fails): edit `.kicad_mod` text instead.
- Net-class patterns are matched as wildcards/regex, so `+5V_HAT` misbehaved: use `netclass_assignments` (exact net names) in the `.kicad_pro`.
- 3D model alignment: put the footprint on a scratch board, sed the `${KIPRJMOD}` model path to absolute, `kicad-cli pcb render --side top/front/right`, iterate.
  STEP vertex coordinates (`VERTEX_POINT` → `CARTESIAN_POINT`) give the real bounding box; raw `CARTESIAN_POINT`s include stray placement points.
- Schematic gotcha: symbol **field angles are relative to the symbol's rotation**. A part rotated 90° needs field angle 270 (or 90) to show horizontal text.
- Reviewing a render: `qlmanage -t` crops to a square. For a full page, rasterise the SVG with NSImage via `osascript -l JavaScript`.
- Shell heredocs that contain Markdown backticks or `$`: quote the delimiter (`<<'EOF'`), or the shell runs/expands them.
- PDF pages as images: `PDFPage.thumbnailOfSizeForBox` via `osascript -l JavaScript` (NSImage `lockFocus` isn't available from JXA).
- **Autorouting (2026-11-12):** Freerouting 2.5.0 (`freerouting-2.5.0.jar` from GitHub releases; needs Java: `brew install openjdk`, binary at `/opt/homebrew/opt/openjdk/bin/java`).
  Headless: `java -jar freerouting-2.5.0.jar -de in.dsn -do out.ses -mp <passes> --gui.enabled=false`. **The pipeline is now kept in `tools/qbi_phat_layout/`** (2026-11-14). What it does:
  - Export the DSN with `pcbnew.ExportSpecctraDSN(board, path)` from the board in the project folder, so the net classes come along.
  - Post-process the DSN:
    - drop the GND net and planes;
    - turn every power pour's `plane` into a `keepout`;
    - remove the power nets;
    - strip `(net …)` from fixed copper of removed nets (Freerouting accepts net-less fixed wires as obstacles);
    - set all existing wiring to `(type fix)`;
    - inset the boundary by 0.5 mm and grow the cutout keepout by 0.5 mm (Freerouting doesn't know the copper-to-edge rule).
  - Import with `pcbnew.ImportSpecctraSES(board, path)`. **This replaces all copper**, so re-add the hand-placed power tracks and vias afterwards. Then fill zones, add stitching, run DRC.
- **Freerouting gotchas:**
  - A DSN `plane` is a conduction area, not an obstacle: other nets route straight across it. Use `keepout` to protect a pour.
  - `keepout` blocks vias too. Only `keepout`, `via_keepout` and `place_keepout` exist; there is no wire-only keepout.
  - KiCad's DSN export writes only the first outline of a multi-outline zone. Give each separate pour its own zone.
  - Routing GND as a net, even into reserved ground areas, cost 40+ unrouted signals on this board.
  - (2026-11-14) An `(autoroute_settings …)` block in the DSN aborts the parser (everything after it is lost). A `.rules` file (`-dr`) must be named
    after the DSN's base name. Per-layer costs (`router.layers` in `freerouting.json`) changed nothing, and `-is random` gave identical results.
  - (2026-11-14) 2.5.0 runs a **fan-out stage by default**, which drops an escape via next to every SMD pin. Turn it off with `"router": {"fanout": {"enabled": false}}`
    in a `freerouting.json` under `$HOME/Library/Application Support/freerouting/`. Point Java at a scratch home (`-Duser.home=…`) rather than editing the user's file.
  - Reserving the top under the IMU for ground pushed signals into the buck area and isolated its grounds (worse). Don't reserve large areas.
- **GND repair (2026-11-14):** `tools/qbi_phat_layout/gnd_maze.py` and `gnd_rip.py`.
  - Obstacles are every non-GND item as KiCad's own polygon (`TransformShapeToPolygon` / zone fill `Inflate`), inflated by clearance, then scan-filled into a 0.1 mm grid.
  - Dijkstra runs on two layers with via moves, from the pocket's pads to main-GND copper. Paths are smoothed by line of sight.
  - The rip-up mode crosses signal tracks at a cost, then re-routes only the crossed chains. It keeps a change only if the refilled board shows the pocket joined and no new pocket.
  - Clear dangling copper afterwards with DRC in the loop: a mid-segment T-junction means trim the segment, never delete it.
- Datasheets: poppler isn't installed. Extract PDF text with PDFKit:
  `osascript -l JavaScript -e 'ObjC.import("PDFKit"); $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath("<pdf>")).string.js'`.
  Nexperia, TI and Littelfuse often refuse automated fetches (403). Ask the owner to drop the PDF in `~/Downloads`.

---

## QBi_RPi5_Hat (V1): imported for reference, superseded by QBi_PHAT
- **Source:** T7 Shield SSD, `QBi V1/QBi_Electrical_Engineering/QBi_RPi5_Hat`. It was designed on Windows, so its library paths pointed to `C:/Users/qdaur/...`.
- **How it was imported:**
  - Project files were copied and the lib tables repointed to the shared libraries.
  - The Molex footprint was extracted from the board file, and the symbol library rebuilt from the schematic's embedded cache. Both originals only existed on the Windows PC.
  - 3D model paths now point to `libraries/3dmodels/`, but **the STEP files are still missing**.
- **Design:**
  - Servos on UART0 (GPIO14/15) through an SN74AHCT126 at 5 V, with **OE on GPIO4**. The RX side uses a **1k/2k divider**.
  - External 5 V/5 A UBEC into the Pi's 5 V pins, and a BNO085 breakout on I²C1 (0x4B).
  - Keystone 3557-2 blade fuse (25 A), 2 layers, 2 oz copper, 0.87 mm board.
- **What went wrong** (QBi_Core CLAUDE.md):
  - **The Pi never read servo replies.** The ~3 V replies (about 0.5 kΩ of combined pull-ups with 12 servos) were loaded and divided by 2/3, which put them under the RP1's input threshold.
  - **Python handled the direction switch on GPIO4.** `tcdrain` returns about 3 ms late, so the servos needed `Return_Delay_Time = 250` (500 µs).
  - **What did work:** transmitting at 5 V. The servos heard every command.
  - **Missing protection and sensing:** no battery sense, no power switch, no reverse-battery protection.
- **Known leftovers:** 3 mounting holes all named `REF**`, and the `Raspberry_Pi_4` symbol differs from the current library. Left as-is, because V1 is archival.

## QBi_PHAT (V2, "Power HAT"): schematic done, PCB re-placed on 65 × 56 (2026-11-15), routing by the owner
**Requirement changes (owner, 2026-11-15):**
- **Fan cutout removed** (thermal tests: the Pi 5 doesn't need it) → **smallest outline**: 65 × 56, set by the four Pi holes. Supersedes the 2026-11-11 outline rule
  ("extend only along the long axis, on the SD-card end") and the "keep clear of the Ø18 mm cutout" rule for bottom parts.
- **J3 next to the fuse** on the bottom edge; **lidar and eye connectors lower** on the front edge; **IMU to the right** (rotation was offered; kept header-up, toward J1).
- **Eye connectors J10/J11 = JST PH 4-pin, the same part as J3** (smaller than XH, one BOM line less). Same pinout.
- **No routing by Claude** this time: the owner routes. Placement only, with a routing plan in the README.
- Why the front column fits only in this order and height: H4's courtyard ends at y 73.5 and the XT30 reaches 16 mm into the board (to y 107.6), so J9 + J11 + J10
  (38 mm of courtyard) fill 73.7–111.9 and J2 had to move 1.6 mm right to clear J10. With J9 at the bottom of the column it would have needed 5.5 mm and pushed J3 against H3.


**Design audit (2026-11-14), what was found and done:**
- **Datasheet checks that passed:** AP64501 pinout, 5.14 V feedback, 5 V-row compensation, inductor (ripple ~1.1 A, peak 5.5 A, Isat 12 A); LTC2955 TSOT pinout,
  `~EN` has an internal 900k pull-up to VIN (no external gate resistor is required), KILL and INT are 6 V pins (5.14 V and 3.3 V on them); INA226, TPS3808, NXU0101 wiring.
- **`~INT` is confirmed** (LTC2955 datasheet, Operation, fig. 4): released during the timer, "the INT pin is forced high immediately". So D5/GPIO25 went.
- **AP64501 EN divider was redundant:** with 100k/24.9k the datasheet formulas give on 5.77 V / off 4.92 V, below U2's 5.67 V cut-off. EN is tied to VIN now.
- **Soft-start is ~19 ms** (Css[nF] = 5.3 × tss[ms]); the earlier "~40 ms" was wrong. Still far inside the KILL blanking.
- **Layout fault:** PI_TXD, PI_RXD, PWR_OFF and BTN_LED ran on the bottom under U4. The exposed pad's bottom copper was fenced in, with a ~0.7 mm neck to the rest of the ground.
  - **Cause:** the +5 V strip covers the top layer right below J1, so every J1 signal leaves on the bottom; the I²C tracks ran diagonally across that exit and left one
    single-track channel for the pins east of them. The IMU header (2.0 mm pads, 0.54 mm gaps) was a second wall.
  - **Fix:** nine nets ripped and routed together (negotiated routing, 0.2 mm tracks, 0.2 mm spacing), a reserved ground area under U4 (x 116.6–128.3, y 75.9–84.3,
    both layers) and no signals on top under L1. U7 pads are 1.7 mm. PI_TXD went from 164 mm / 9 vias to 25 mm / 0.
- **Owner's rule applied:** the Q2 gate network adds parts, so it is offered, not built in.

**Status (2026-11-14, before the audit):**
- **PCB re-layout (owner, 2026-11-13: "go for a high quality pcb design before anything else"):**
  - **Servo headers:** J4–J8 became **vertical Mini-SPOX 22-03-5035** (WM18887-ND) in **one stacked column at the rear (right) edge**.
    Pin 1 is at x = 173.25, rows are 7 mm apart, and each header is turned 180°, so GND, VSYS and DATA each line up: DATA is one straight top track,
    VSYS a short pour fed directly by the shunt R7. The owner had asked for "3+2 if it makes the routing easier and more compact"; one aligned column was simpler still.
  - **Eye connectors:** J10/J11 moved to the **left edge below J9**. Facing the front: the **SD-card end is the robot's front**, so J11 (upper) = right eye.
    The tab is gone, back to 78.5 × 56.
  - **Parts around the bank:** D1 stands next to R7. C6/C7 stand with the GND pad above the VSYS band.
    C25/C26 and the undervoltage divider (R5, R6, C3) are on the bottom between the bank rows.
  - **VSYS:** the old U-shaped VSYS pour (right column, band, left column) became the bank pour plus a 2.8 mm band and column that only feed the buck.
  - **Result:** all signals routed, ground fully connected, DRC 0 unconnected / no errors (14 expected edge-silkscreen warnings). README "PCB layout" has the details.
- **PCB (2026-11-12, superseded by the re-layout):** routed on 2 layers. Every signal routed, the power and ground pours are in, and there are 168 ground vias. DRC: no clearance, courtyard
- **PCB (2026-11-12):** routed on 2 layers. Every signal routed, the power and ground pours are in, and there are 168 ground vias. DRC: no clearance, courtyard
  or hole errors; 10 unconnected items, all ground islands; 1 dangling via; silkscreen warnings only. The owner chose to stay 2-layer and fix the islands
  in KiCad (the README has the list). Details are under "PCB layout" in the README.
- **Eye displays (owner, 2026-11-12):** 2× 0.96" SSD1306 I²C OLEDs (Hosyond, Amazon B09T6SJBV5, 0x3C) as the robot's eyes, "worst case I won't use them".
  J10 (left) on i2c0 = GPIO0 SDA / GPIO1 SCL (J1 pins 27/28), J11 (right) on i2c3 = GPIO6 SDA / GPIO7 SCL (pins 31/26); JST XH 4-pin right-angle S4B-XH-A
  (455-2243-ND; **JST PH S4B-PH-K-S since 2026-11-15**), pinout 1 GND, 2 3V3, 3 SCL, 4 SDA (the module's order). R30–R33 2.2k pull-ups, DNP. Now 82 parts, 42 nets, 22 pins left unconnected.
  - **Why separate buses** (owner chose "both buses"): a 1 KB frame takes ~23 ms at 400 kHz, so on I2C1 it would stall the IMU/INA226 reads; two buses keep both
    modules identical at 0x3C and give each eye the full frame rate. **Why 3V3:** some modules pull SDA/SCL up to VCC, so 5 V would reach the Pi's pins.
  - **PCB (2026-11-12, replaced on 11-13 by the left-edge placement above):** every edge was full (left J9/J4/J5, right J6–J8, bottom J3/XT30/F1/Q2/R7, top J1), so the outline grew a **tab at the bottom-left under J5**
    (x 71–98, y 110.5–123; owner: "if you need to make the board bigger, up to you"). Both eyes face the bottom edge next to J3, so the two cables leave as one bundle.
    Nothing existing moved, and the GND pours were extended over the tab. The eye nets are **unrouted** (owner: "no need to re-do the routing").
    A board area under a horizontal connector's plug is fine; only top-side parts there would block it. Moving J9 to fit everything in a ~14 mm extension was rejected,
    because it would mean re-routing J9, BTN_LED_A and the stitching vias.
  - `config.txt`: `dtoverlay=i2c0-pi5,baudrate=400000` and `dtoverlay=i2c3-pi5,baudrate=400000` (the default is 100 kHz).
- **Lidar (2026-11-11):** RPLidar C1 on J9 (JST XH S5B-XH-A, pin 1 VCC, 2 TX, 3 RX, 4 GND, 5 NC) on UART4 (GPIO12 TX / GPIO13 RX) through R28/R29 1k,
  C27 22 µF at the connector, powered from +5V_HAT, no switch. Now 76 parts, 38 nets, 26 pins left unconnected.
- **Schematic:** 2 A2 sheets (owner's request, 2026-11-09): `power.kicad_sch` = "Power + 5V" (old power + regulator_5v) and `pi_servo.kicad_sch` = "Pi + Servo Bus"
  (old pi_interface + servo_bus; the second sheet's content sits 228.6 / 101.6 mm lower). The merge was checked as connectivity-identical (61 nets).
  ERC: 0 errors, 0 warnings. 72 parts (D5 not fitted), 34 nets, 27 pins left unconnected on purpose.
- **Parts:** sourced from Digi-Key (In Stock + Normally Stocking), with `Manufacturer` / `MPN` / `DigiKey` fields on every symbol. `QBi_PHAT_digikey_bom.csv` is the upload file.
  Several originals weren't available; the README has the substitution table (below, the design-relevant ones).
- **Footprints:** all assigned and checked by script (footprint exists, every pin has a pad); 3D models resolve except 5 to download (`libraries/3dmodels/README.md`).
- The owner left questions as text notes on the servo-bus part of `pi_servo` ("do we need R23?", "do we need D4?", "why not A to 5V0?"). They stay until the owner removes them.
- **Placement (2026-11-11, revised during routing on 2026-11-12):** 78.5 × 56 mm, 4 holes, all footprints placed by script and linked by symbol path.
- **Next:** the owner's GUI pass (ground islands, silkscreen, F8), then fab outputs.

`boards/QBi_PHAT/README.md` has the full block description, GPIO map, `config.txt` lines and BOM.

**Decisions (owner-approved) and why:**
- **No MCU.** V1's bus failure was electrical. The Pi's 50 Hz Python loop already misses 0 deadlines, and an MCU would break QBi's pure-Python approach.
- **No charging, no Qwiic.** On-board charging was explored and dropped:
  - BQ25887: no power path, so it can't charge while the robot runs.
  - BQ2579x + USB-PD: would have worked.
  - Owner's call: keep the same LiPo and charge it off the robot.
- **Runstop/power button, LTC2955-2 + Pi** (LTC2955 chosen over the LTC2954; runstop added in the second review, 2026-11-09):
  - Behaviour (owner's spec): off = LED off. Press = on, LED solid. **Short press = runstop**: the Pi stays on, servos go limp via a broadcast `Torque_Enable = 0`
    (owner left torque-off vs power-off to me; torque-off keeps feedback and avoids re-power inrush), and the LED blinks 1 Hz. Short press again = resume
    (hold position or carry on with the task). **Long press = turn the robot off.**
  - How: every press while on pulls `~INT` (GPIO22) low 32 ms after the press, until release. QBi software times the press: < 1 s = runstop toggle,
    ≥ 2 s = clean shutdown, then GPIO27 (`gpio-poweroff`) pulls `KILL` low through Q3. The `gpio-shutdown` overlay is gone, because it would shut down on every press.
  - **Hold ~5.3 s (64 ms + 5.2 s/µF × C2 = 1 µF) = forced off in hardware.** This is the only stop that doesn't depend on software, so the runstop is a
    software pause with a hardware kill behind it. Blink only after the torque-off has been sent, so "solid after a press" means the stop didn't happen.
  - **Confirmed from the datasheet (2026-11-14):** `~INT` stays low at least 32 ms, and if the button is released while the turn-off timer runs "the INT pin is
    forced high immediately" (Operation, fig. 4). D5 (BAT54S, GPIO25 → PB_N, a direct button sense in case it latched) was removed.
  - `KILL` is **ignored for 304–720 ms** after turn-on, and the Pi boots more slowly than that. So `KILL` is held high in hardware and the Pi only ever pulls it low.
  - **Low-battery backstop = a divider on KILL itself** (since 2026-11-16; KILL is a 0.80 V comparator): R5/R6 = 120k/20k from VSYS, C3 1 µF. Trip 5.6 V (5.3–5.9 V),
    in case the Pi hangs. It replaced a TPS3808 + R3 (pull-up to +5V_HAT): stock doubtful, two parts fewer. Don't add a pull-up on KILL_N: it would shift the trip.
  - **J3 = Marionette encoder board J4 pinout** (Hello Robot, `Stretch 4/ECAD/Marionette_Encoder_Board`, same button): 1 = GND, 2 = LED−, 3 = LED+, 4 = switch → PB_N.
    LED: R26 470 Ω from +5V_HAT, Q7 2N7002 switches LED−, R27 10k pulls Q7's gate to 3V3, so the LED is on before Linux boots. GPIO23 low = off
    (`gpio=23=op,dh` in config.txt).
  - **The ELE-E035 harness drawing is wrong** (owner): it shows a 470 Ω across the Red/White (switch) terminals. Any resistor across the switch holds PB_N "pressed",
    because the LTC2955 PB pull-up is only 900k. The harness must have no resistor across the switch. The LED resistor is on the board.
- **Servo bus at 5 V** (owner: "the servos need 5 V"):
  - **TX:** NXU0101 at VCCA = 3V3 → VCCB = 5 V, push-pull with a 3-state output. OE is on GPIO17 (UART0 RTS) so the kernel's RS-485 mode can time the turnaround. Until then, `GpioDirection` works by setting `BUS_DIRECTION_GPIO` to 17.
  - **RX:** a second NXU0101 with VCCA = VCCB = 3V3. Its A input tolerates 5.5 V on any supply and switches at ≤1.92 V (VCC = 3.0 V), so ~3 V replies read with about 1 V of margin.
  - **Never reference the RX threshold to 5 V.** At 5.5 V the switching threshold reaches 3.33 V, which would recreate V1's failure.
- **INA226 + 2 mΩ shunt** (I²C1, 0x40) replaces the servo-reported battery voltage. It was an INA228; INA228 and INA238 had 0 stock at Digi-Key until 2027.
  INA226 is pin-for-pin the same (KiCad's INA228 symbol even `extends` INA226), 16-bit, ±81.92 mV → ±40 A with 2 mΩ, no hardware charge counter (count it in software).
  R7 is now WSL25122L000FEA18 (2 mΩ, 2 W; the 1 W part had 1 piece in stock).
- **5 V supply:** AP64501 buck, **AP64500 since 2026-11-18** (RT = R13 174k → 575 kHz; same loop) (120k/22.1k feedback → 5.14 V, compensation from the datasheet, R17 now 15k instead of 15.8k for stock) wired straight into the Pi's 5 V pins.
  No ideal diode (owner's call, see below). L1 = Bourns SRP7028A-3R3M (3.3 µH, Isat 12 A, 30 mΩ, 2.8 mm); Coilcraft XAL7030/XAL6030/XGL6030 are gone from Digi-Key,
  and the in-stock IHLP2525CZ 3.3 µH parts saturate at only 6–6.5 A.
- **Fuse and battery connector:** 10 A MINI blade fuse (F2, Littelfuse 0297010.WXNV, BOM-only symbol) in a **Keystone 3549-2** horizontal through-hole holder (F1; owner 2026-11-11: the Littelfuse 154 OMNI-BLOK was hard to hand-solder; 5.8 mm tall; fuse head overhangs the bottom edge ~5 mm). **XT30PW-M** for the battery.
- **RPLidar C1 on the HAT** (owner, 2026-11-11), not on its USB adapter: its 800 mA start-up exceeds the 600 mA USB budget of a header-powered Pi 5.
  3.3 V TTL at 460800 (no level shifter; 1k series resistors because the lidar's TX reaches 3.5 V). UART4 = `/dev/ttyAMA4`, `dtoverlay=uart4-pi5`.
  Servos (UART0) and lidar (UART4) are separate UART blocks and never share wires. No lidar power switch (owner): the motor only spins during a scan.
- **J1 = SparkFun PRT-16764** (Digi-Key): 13.5 mm socket body + the Pi header's 2.5 mm plastic = 16.0 mm, V1's standoff length. Trim its 9.8 mm tails flush on top.
- **IMU module:** the owner's own **10-pin single-row BNO085 module** (GY-BNO08x style: VCC GND SCL SDA ADO CS INT RST PS1 PS0), not sold by Digi-Key.
  It is **not** the Adafruit 4754, which has 2×6 pins and 4 corner holes; an earlier BOM wrongly said Adafruit 4754. V1's footprint drew the header at 2.50 mm pitch.
  `QBi_footprints:BNO085_Module_10pin_P2.54mm` fixes that to 2.54 mm. Holes 21 mm apart: verify on the module.
- **PCB outline and placement (owner, 2026-11-11):** extend only along the long axis, on the SD-card end (78.5 × 56; the USB end is under ~16 mm USB stacks). J1 and the 4 Pi 5 holes
  stay at V1's positions (H4 added). Servo + lidar connectors on the short edges (left: J9 lidar, J4, J5; right: J6–J8); XT30 + fuse (and J3) on the long bottom edge.
  IMU on the long centre line (y = 95), the robot's front-to-back centre line.
- **IMU placement:** the BNO085 breakout stays on top (owner's choice). Estimated top-side courtyard area was ~66% without it and ~77% with it (before the 2026-11-09 removals), so small passives and ICs go on the **bottom**. Keep them clear of the Pi 5 cooler and the Ø18 mm cutout zone, and ≤1.8 mm tall.
- **GPIO:** GPIO4 is deliberately unconnected, because old V1 scripts toggle it; that's why the lidar is on UART4 (GPIO12/13), not UART2 (GPIO4/5). The RS-485 overlay claims GPIO16 as CTS. GPIO0/1 (no EEPROM) and GPIO6/7 = eye displays (i2c0, i2c3). GPIO23 = button LED.
  Still free: GPIO5, 8–11, 18–21, 25, 26 (GPIO4 kept unconnected on purpose).
- **Stackup: stay 2-layer** (owner, 2026-11-12). On 2 layers with this placement, the autorouter can't give both 100% routed signals and a fully connected ground pour.
  A 4-layer stackup (solid inner GND) was offered and declined; the owner fixes the last ground islands by hand. Don't re-propose it unless asked.
- **Routing decisions (2026-11-12):**
  - **VSYS:** a top pour at least 4.3 mm wide (10 A fuse; 15 A only briefly), kept away from the IMU's magnetometer.
  - **5 V:** a strip to the Pi's 5 V pins, doubled on the bottom at the neck past H4.
  - **Mounting holes:** H1–H4 tied to GND.
  - **Pads:** power pours connect solid. Ground uses thermal reliefs with a single spoke allowed (`min_resolved_spokes = 1`).
  - **Moved for ground or routing:**
    - D1 to the foot of the left VSYS column;
    - the servo-bus cluster to the bottom under the IMU;
    - the UV divider R5/R6/C3 next to J7 (tapping J7's VSYS and GND pins);
    - R25 to the top beside a separate small +5V zone;
    - C2 next to U1 pin 3.
  - **Ground ties:** U1's GND pins are tied under the body, and U3's pins 1/2 to pin 7 under the body.

**Requirement changes from the owner's first review (2026-11-09):**
- **Reverse-polarity P-FET removed** (Q1/R1). The pack has pre-crimped, keyed XT30 terminals. VBAT = battery after the fuse (always live, feeds only U1 and Q2). VSYS = after Q2 + shunt R7.
- **Servo power switch removed** (Q4/Q5, GPIO23 SERVO_EN). Servos sit on VSYS and power up with the board. A hardware motor on/off "maybe in a later version of the robot".
- **Ideal diode removed** (LTC4412 + AO4407A). Consequence: **never plug the Pi's USB-C in with the HAT fitted.** With the battery out, it back-feeds VSYS and the servos through the buck's high-side body diode.
- **On-board button + 2-pin header replaced** by the illuminated button on J3. The second review made it the runstop too (see the button bullet above). The 5 V LED D3/R18 was dropped as redundant.
- **HAT+ ID EEPROM removed** ("useless"), and the **IMU decoupling cap removed** (the breakout has its own).
- **Polarized caps → ceramic, BOM consolidated:** all bulk caps are now 22 µF 25 V X5R 1206 (Yageo CC1206MKX5R8BB226; the Murata GRM31CR61E226KE15L went obsolete): 6 on VSYS, 4 on +5V_HAT.
  All 100 nF parts are 100 nF 50 V. C11 went from 10 nF to 100 nF (soft-start ~4 → ~40 ms, still well inside the KILL blanking window). R24 went from 1k to 10k.
  Unique passive values went from 22 to 14 (15 after the runstop added R26 = 470 Ω).
- **D1 (SMBJ9.0CA) kept** after explaining it: it clamps VSYS spikes from servo back-EMF (legs back-driven with the battery unplugged) and from wiring inductance when current is cut.
- PWR_FLAGs: VBAT and VSYS each need one, because ERC can't see through Q2. +5V_HAT needs none, because the Pi header's 5V pins are power outputs in the symbol (a flag there is an ERC error).

**Open items:**
- PCB: placed on 65 × 56 (2026-11-15); the owner routes it. Check the rear clearance for the vertical servo plugs (~20 mm), optionally run F8, then fab outputs.
- Eye displays: check each module's pin order before crimping; QBi_Core needs an eyes process (i2c0/i2c3, `luma.oled`, own process because a frame blocks ~20 ms;
  keep the eyes moving and dim them when idle, because OLEDs burn in) and the two `i2c*-pi5` overlays in `config.txt`.
- Check that `gpio-poweroff` works on the Pi 5. Fallback: drive GPIO27 from a shutdown hook.
- Button harness: wire it to the Marionette J4 pinout with no resistor across the switch.
- Bring-up: watch `~INT` (GPIO22) on a short press (low 32 ms after the press, high again on release, per the datasheet). D5 was removed.
- Owner: decide on the Q2 gate network (see "Resume here").
- J1 = PRT-16764: confirm the fit over the Pi 5 + Active Cooler (owner: ~6 mm of room with 16 mm standoffs, ~8 mm possible with taller ones).
- Owner: upload `QBi_PHAT_digikey_bom.csv` to Digi-Key's BOM Manager for live stock. Buy the XT30PW-M from LCSC/Amazon (not at Digi-Key).
- STEP models: complete since 2026-11-15 (`libraries/3dmodels/README.md` has the alignment values).
- BNO085 module: confirm the 2.54 mm pitch and the 21 mm hole spacing on the real board.
- QBi_Core updates: lidar driver → `/dev/ttyAMA4` at 460800 + `dtoverlay=uart4-pi5`. `BUS_DIRECTION_GPIO` 4 → 17, try kernel RS-485 mode and lower `Return_Delay_Time`, add an **INA226** battery driver (not INA228). (The GPIO23 servo enable no longer exists.)
  Add the button handler: time GPIO22, short press = runstop toggle (broadcast torque-off, then blink GPIO23 at 1 Hz), hold 2 s = `systemctl poweroff` (fast-blink first).
  Resume = sync-read → goal = present → torque on → `ramp_from_measured()`. Only one process can own the servo port and a GPIO line, so put it in the controller or a daemon the controller listens to.
  Drop `gpio-shutdown` from config.txt and add `gpio=23=op,dh`.

**How the schematic was made:** a one-off Python generator (not kept) wrote it from a parts/net table.
- **2026-11-16: the owner redrew it by hand** (wires between parts, labels only where needed) and prefers reading it that way. Keep that style for any edit: draw wires, don't add per-pin stubs/labels.
- Originally every pin had a short wire stub with a net label (gone since the owner's redraw).
- The schematic is now the source of truth. Edit it in KiCad.
- Scripted edits (2026-11-09) used a small S-expression parser that round-trips the files byte-for-byte. Pin positions are lib pin (x, −y), mirrored, then rotated
  by −angle in screen coordinates, plus the symbol position. Because each pin has its own stub and label, deleting a part means deleting its stubs and any label
  or power symbol that nothing else touches. Check the result with ERC and a netlist diff.

## Reflections and lessons
- **Read the software repo before designing hardware.** QBi_Core had the measured failure analysis and a draft V2 plan, so the root cause didn't have to be guessed.
- **Check receiver thresholds against what the weakest talker actually drives** (STS3215 replies at ~3 V), not the nominal bus voltage. A dual-supply translator's input threshold follows the input-side VCC.
- **Datasheet tables beat assumptions.** The NXU0101's inputs tolerate more than VCC, which is what made it usable as a 3V3 Schmitt receiver on a 5 V bus.
- **Watch for KILL blanking on pushbutton controllers** (LTC2954/2955). If the host boots slower than the blanking window, hold KILL high in hardware and let the host pull it low.
- **Do a fit check before agreeing to a feature.** Add up courtyard areas and compare against the board area minus cutouts and holes. Above about 65% on one side of a 2-layer board, plan for parts on both sides.
- **Make the ground a design input, not a leftover.** On this 2-layer board, power pours that wrapped around the board and long
  bottom runs fragmented the ground; stitching alone left 10 islands. What got it to zero:
  - one compact power region per load (the servo bank next to its shunt);
  - parts whose ground pads face solid copper (the divider moved into the bank gaps, caps standing with GND above the band);
  - a maze router that only adds copper, or rips up just the crossed track chains and verifies on the refilled board.
- **Connectors need edge length, not area.** Before agreeing to a cable connector, list what already sits on each edge. On QBi_PHAT every edge was full, so two small
  4-pin headers cost a 27 mm tab. Say so when proposing the feature, not after.
- **Offer protections and conveniences as options with their cost; don't bake them in.** The owner's first review removed four blocks I had added by default
  (reverse-polarity FET, servo power switch, ideal diode, ID EEPROM) and asked for a smaller BOM. Show the BOM cost per block early (the owner asked for exactly that).
- **For an off-board part, trust a working board's schematic over a cable drawing.** The ELE-E035 harness drawing put the 470 Ω across the switch, and I wired J3
  from it. The Marionette board that actually uses the button showed the real pinout. Ask for an existing board that uses the part before wiring a connector.
- **Check a connector's pull-up against what's in the cable.** A 900k pull-up (LTC2955 PB) is held low by any resistor across the switch. A 10k one is too, at 470 Ω.
- **Check stock before the schematic is "done".** In Nov 2026, INA228, TPS3808G01DBVR, BAT54S,215, Coilcraft XAL7030 and the Murata 22 µF were all unavailable at
  Digi-Key. Pin-compatible swaps existed for every one, but choosing in-stock parts from the start saves a pass.
- **Verify inherited footprints against the real part.** V1's BNO085 footprint had a 2.50 mm pitch, and the BOM named a board (Adafruit 4754) that doesn't
  match the footprint at all. A script that compares symbol pins with footprint pads catches numbering errors, but not geometry; a STEP model or a datasheet does.
- **"Digi-Key only" means every line.** Parts from elsewhere crept in (XT30, IMU module, an unchosen J1). List exceptions explicitly and get them approved.
- **Derive a stacking socket from the stack height:** board gap = socket body + the Pi header's 2.5 mm plastic. Ask for the standoff length.
- **Owner preferences come up as constraints mid-design** (hand soldering, height above the board, a horizontal fuse holder, no Qwiic). Ask early about assembly method and mechanical envelope.
- **On a dense 2-layer board, plan the ground before placement, and raise the stackup question early.** Wide power pours on top plus a Pi header fan-out and
  board-crossing signals on the bottom left ground pockets that no amount of stitching could reach. The pockets moved around rather than disappearing.
  Each pocket is sealed by traces on both layers, so a via can't help; only re-placement or re-routing can.
  Things that helped:
  - a top area kept free of signals above each crowded bottom cluster;
  - parts placed so their ground pad faces a ground region (D1 into the corner ground, R6 onto J7's GND pin);
  - short ground ties under IC bodies.
- **Audit what the autorouter did around a switching regulator.** DRC said "ground connected" while the buck's exposed pad hung on a 0.7 mm neck. Before routing,
  reserve the copper under the regulator, its input caps and the path between them (a keepout on both layers), and look at a net-coloured picture afterwards.
- **A power strip on the top layer right under a connector forces every pin out on the other layer.** Then two tracks that run diagonally across that exit box in all
  the pins behind them. Plan the pin escape before placing the strip.
- **Check pad size against pitch on every header.** 2.0 mm pads at 2.54 mm leave 0.54 mm; 1.7 mm pads leave 0.84 mm, which is one track.
- **Maze routing one net at a time fails where routing them together works.** Each net alone had a clean 20–50 mm path; in sequence they blocked each other in any order.
  Negotiated routing (route all, raise the cost of clashing cells, repeat) converged in 6 rounds. A "local link" routed without vias fenced the whole corridor: don't.
- **Test points on signals that are already on a through-hole header are free to delete,** and they can cost a lot of routing (the three nets got ~300 mm shorter once the pads and the detour around the buck were gone).
- **When a board must shrink, find what sets the minimum first.** Here the four Pi holes with their margins fix 65 × 56; after that it's only a question of
  fitting each edge. List each edge's connectors with their courtyard length *and depth*: the XT30's 16 mm depth, not the front edge's length, decided the front column.
- **Place the regulator output beside the load's pins, not under the header.** The buck output now meets the Pi's 5 V pins through the channel past H4, and the
  band right under J1 stays free on top for its signals (the audit's fault, avoided at placement time instead of fixed by re-routing).
- **Time-box autorouter iterations and report early.** After about three rounds that only move the problem, stop and give the owner the trade-off
  (4 layers, a manual touch-up, or more time) instead of iterating silently.
