# CLAUDE.md — QBi_ecad

KiCad 10 hardware for **QBi**, a 12-DOF quadruped on a Raspberry Pi 5 with 12× Feetech STS3215 servos.
The software lives in `~/repos/QBi_Core`; read its CLAUDE.md, especially "Known issues". That's where V1's
hardware problems were diagnosed. This file keeps the design context and lessons per board, so a new session can
pick up where the last one stopped. **Record requirement changes here.** V2's scope changed several times.

## Layout
```
boards/<Board>/        one KiCad project per board (+ project fp-lib-table / sym-lib-table)
libraries/symbols/     shared symbol libraries
libraries/footprints/  shared .pretty footprint libraries
libraries/3dmodels/    STEP models; currently EMPTY (see its README for the expected file names)
released/              fab outputs for released revisions (none yet)
```
- Project lib tables use `${KIPRJMOD}/../../libraries/...`, so boards must sit exactly two levels deep.
- `*.kicad_prl`, `*-backups`, `.history`, `fp-info-cache` are gitignored.

| Library nickname | Contents |
|---|---|
| `rpi5_board_footprint` | V1 custom footprints: 2×20 Pi socket, BNO085 breakout (`IMU_BNO085_ref`), UBEC, SN74xx126, battery pads, Keystone 3557-2 |
| `ul_22057035` | Molex 22-05-7035 Mini-SPOX right-angle header (mates with the STS3215 cables, often called "JST" or "5264") |
| `rpi5_hat_power_board_symbols` | V1 symbols, rebuilt from V1's schematic cache (Mini-SPOX, BNO085, SN74AHCT126, UBEC, battery input, 3557-2) |
| `QBi_symbols` | Symbols added for V2: NXU0101, LTC2955-2, AP64501, AO4407A |

New parts: use KiCad stock footprints where possible, and put new symbols in `QBi_symbols`.

## Owner's constraints (every board)
- **Hand soldered.** SMD passives 0805 by default (0603 minimum), 1206 for power. ICs in leaded packages only (SOIC/SOT/TSOT/TSSOP/VSSOP).
  No QFN, DFN or LGA. One SO-8EP soldered through back-side thermal vias is acceptable. Through-hole connectors are fine.
- **Minimise height above the board:** horizontal / right-angle connectors, low-profile caps, inductors and buttons.
- **2 layers, 1.6 mm, 1 oz copper** unless there's a reason otherwise.
- **Battery:** 2S 3000 mAh hobby LiPo (6.0–8.4 V), **charged off the robot**. Servo current measured at ≤1 A each and ≤2 A total in use.
- STS3215 bus: half-duplex TTL at 1 Mbaud (QBi_Core currently runs 250 k). The servos' internal pull-ups only reach **~3 V**.

## Tooling (macOS, KiCad 10.0.x)
- CLI: `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`.
  - `sch erc --severity-all -o out.rpt <root>.kicad_sch`
  - `sch export netlist --format kicadsexpr -o out.net <root>.kicad_sch` (can't write to `/dev/stdout`)
  - `sch export svg -o <dir> ...` and `pcb drc -o out.rpt <board>.kicad_pcb`
  - `sym upgrade` / `sym export svg` to validate a symbol library
- KiCad's Python (`pcbnew`): `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9`.
  Snapshot `GetTracks()` / `GetDrawings()` / `GetFootprints()` / `Zones()` into lists before removing anything; the SWIG lists go stale.
  There's no schematic Python API. Schematics are plain S-expressions.
- Schematic gotcha: symbol **field angles are relative to the symbol's rotation**. A part rotated 90° needs field angle 270 (or 90) to show horizontal text.
- Reviewing a render: `qlmanage -t` crops to a square. For a full page, rasterise the SVG with NSImage via `osascript -l JavaScript`.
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

## QBi_PHAT (V2, "Power HAT"): schematic done, PCB not placed yet
**Status (2026-11-07):**
- **Schematic:** 4 sheets (power, regulator_5v, pi_interface, servo_bus). ERC: 0 errors, 0 warnings. The netlist was checked net by net against the design table: 43 nets, 90 parts, 26 pins left unconnected on purpose.
- **PCB:** V1's outline (66.5 × 56 mm, Ø18 mm cutout), H1–H3 marked board-only, and V1's J1 position marked on `User.Drawings`.
- **Next:** F8 (Update PCB from Schematic), then placement.

`boards/QBi_PHAT/README.md` has the full block description, GPIO map, `config.txt` lines and BOM.

**Decisions (owner-approved) and why:**
- **No MCU.** V1's bus failure was electrical. The Pi's 50 Hz Python loop already misses 0 deadlines, and an MCU would break QBi's pure-Python approach.
- **No charging, no Qwiic.** On-board charging was explored and dropped:
  - BQ25887: no power path, so it can't charge while the robot runs.
  - BQ2579x + USB-PD: would have worked.
  - Owner's call: keep the same LiPo and charge it off the robot.
- **Momentary button, LTC2955-2** (chosen over the LTC2954):
  - Plugging the battery in leaves the board **off**. A press turns it on.
  - A press while on → `~INT` → GPIO22 (`gpio-shutdown`). The Pi shuts down, then GPIO27 (`gpio-poweroff`) pulls `KILL` low through Q3.
  - Holding ~5 s forces it off.
  - `KILL` is **ignored for 304–720 ms** after turn-on, and the Pi boots more slowly than that. So `KILL` is pulled up to `+5V_HAT` and the Pi only ever pulls it low.
  - A TPS3808 also pulls `KILL` low if VSYS drops below ~5.95 V (filtered by R5/R6 + C3), in case the Pi hangs.
- **Servo bus at 5 V** (owner: "the servos need 5 V"):
  - **TX:** NXU0101 at VCCA = 3V3 → VCCB = 5 V, push-pull with a 3-state output. OE is on GPIO17 (UART0 RTS) so the kernel's RS-485 mode can time the turnaround. Until then, `GpioDirection` works by setting `BUS_DIRECTION_GPIO` to 17.
  - **RX:** a second NXU0101 with VCCA = VCCB = 3V3. Its A input tolerates 5.5 V on any supply and switches at ≤1.92 V (VCC = 3.0 V), so ~3 V replies read with about 1 V of margin.
  - **Never reference the RX threshold to 5 V.** At 5.5 V the switching threshold reaches 3.33 V, which would recreate V1's failure.
- **INA228 + 2 mΩ shunt** (I²C1, 0x40) replaces the servo-reported battery voltage.
- **5 V supply:** AP64501 buck (120k/22.1k feedback → 5.14 V, compensation from the datasheet), then an LTC4412 + AO4407A ideal diode into the Pi's 5 V pins, as the HAT back-powering rule requires.
- **Fuse and battery connector:** 10 A fuse in a **Littelfuse 154 OMNI-BLOK** (horizontal, 3.8 mm tall; 10 A is the holder's maximum). **XT30PW-M** for the battery.
- **IMU:** the BNO085 breakout stays on top (owner's choice). Estimated top-side courtyard area is ~66% without it and ~77% with it, so small passives and ICs go on the **bottom**. Keep them clear of the Pi 5 cooler and the Ø18 mm cutout zone, and ≤1.8 mm tall.
- **GPIO:** GPIO4 is deliberately unconnected, because old V1 scripts toggle it. GPIO4/5 stay free for UART2 (the RPLidar C1 is on USB for now). The RS-485 overlay claims GPIO16 as CTS.

**Open items:**
- Check that `gpio-poweroff` works on the Pi 5. Fallback: drive GPIO27 from a shutdown hook.
- Does the battery pack have an XT30 plug?
- 4th mounting hole at (115, 70.5)?
- Part numbers for the generic passives.
- STEP models.
- QBi_Core updates: `BUS_DIRECTION_GPIO` 4 → 17, try kernel RS-485 mode and lower `Return_Delay_Time`, add an INA228 battery driver, and put servo-enable (GPIO23) into the safety monitor.

**How the schematic was made:** a one-off Python generator (not kept) wrote it from a parts/net table.
- Every pin has a short wire stub with a net label: local labels within a sheet, global labels across sheets, power symbols for GND and +3V3.
- The schematic is now the source of truth. Edit it in KiCad.

## Reflections and lessons
- **Read the software repo before designing hardware.** QBi_Core had the measured failure analysis and a draft V2 plan, so the root cause didn't have to be guessed.
- **Check receiver thresholds against what the weakest talker actually drives** (STS3215 replies at ~3 V), not the nominal bus voltage. A dual-supply translator's input threshold follows the input-side VCC.
- **Datasheet tables beat assumptions.** The NXU0101's inputs tolerate more than VCC, which is what made it usable as a 3V3 Schmitt receiver on a 5 V bus.
- **Watch for KILL blanking on pushbutton controllers** (LTC2954/2955). If the host boots slower than the blanking window, hold KILL high in hardware and let the host pull it low.
- **Do a fit check before agreeing to a feature.** Add up courtyard areas and compare against the board area minus cutouts and holes. Above about 65% on one side of a 2-layer board, plan for parts on both sides.
- **Owner preferences come up as constraints mid-design** (hand soldering, height above the board, a horizontal fuse holder, no Qwiic). Ask early about assembly method and mechanical envelope.
