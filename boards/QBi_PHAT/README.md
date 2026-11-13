# QBi_PHAT — Raspberry Pi 5 Power HAT (V2)

V2 of [QBi_RPi5_Hat](../QBi_RPi5_Hat). V1's outline extended 12 mm over the Pi's SD-card end (78.5 × 56 mm; J1, the Ø18 mm cutout and the Pi 5 hole pattern unchanged; now 4× M2.5 holes), all 40 GPIO pins,
5 servo connectors on a 5 V half-duplex bus, 5 V/5 A buck on board, illuminated runstop/power button, battery monitor, RPLidar C1 on UART4.

**Status (2026-11-12):** schematic done (2 sheets, ERC clean: 0 errors, 0 warnings; 76 parts, D5 not fitted, F2 is the BOM-only fuse). Every part is sourced from
Digi-Key with a checked footprint, except J2 (XT30PW-M) and U7 (owner's BNO085 module), both approved exceptions (see *Parts, footprints and 3D models*).
**PCB routed on 2 layers:** every signal is routed, the power pours and both ground pours are in, and there are 168 ground vias. DRC finds no clearance, courtyard or
hole errors. **Left to do by hand: 10 ground islands** that aren't joined to the main ground (see *To fix in the GUI*), 1 dangling via, and the silkscreen
(reference text isn't tidied yet).
**Next step:** the owner fixes the ground islands and the silkscreen in KiCad, runs *Update PCB from Schematic* (F8) once, then DRC. After that come the fab outputs.

## Files
| File | Contents |
|---|---|
| `QBi_PHAT.kicad_sch` | Root: summary, GPIO map, `config.txt` lines, sheet symbols |
| `power.kicad_sch` | Sheet "Power + 5V" (A2): battery input, 10 A fuse, LTC2955-2 button controller, runstop/power button connector + LED driver, main switch, INA226 monitor, UV backstop, TVS, AP64501 5 V/5 A buck |
| `pi_servo.kicad_sch` | Sheet "Pi + Servo Bus" (A2): 40-pin GPIO socket, BNO085 module, NXU0101 TX/RX, bus protection, 5× Mini-SPOX on VSYS, bulk caps, test points, RPLidar C1 connector (UART4) |
| `QBi_PHAT_digikey_bom.csv` | Digi-Key BOM Manager upload (one board; every line is a Digi-Key part; J2 and U7 are left out) |
| `QBi_PHAT.kicad_pcb` | 2 layers, 1.6 mm, 1 oz copper. Placed and routed: signals by Freerouting, power and ground pours by script. Ground islands still to fix by hand |
| `../../libraries/symbols/QBi_symbols.kicad_sym` | New custom symbols: NXU0101, LTC2955-2, AP64501, AO4407A |
| `../../libraries/footprints/` | One flat footprint folder, nickname `QBi_footprints` (no `.pretty` sub-folders): XT30, SRP7028A, AP64501 SO-8EP, Keystone 3549-2 fuse holder, BNO085 module, Molex Mini-SPOX, V1 parts |

## What changed from V1, and why
QBi_Core's notes (CLAUDE.md "Known issues") show where V1 fell short:
- **Servo replies never reached the Pi.** The 1k/2k RX divider loaded the servos' ~3 V replies down under the Pi 5's input threshold. V2 receives through an
  **NXU0101 powered at 3V3**. Its input tolerates 5.5 V on any supply and switches at ≤1.92 V (datasheet, VCCA = 3.0 V), so the ~3 V replies read with about 1 V of margin.
- **Bus direction was switched from Python** on GPIO4, which needed a 500 µs servo reply delay. V2's TX driver is an **NXU0101 (3V3 → 5 V push-pull, 3-state)**
  with OE on **GPIO17 = UART0 RTS**. The kernel's RS-485 mode can time the turnaround. Until then, the existing `GpioDirection` code works by setting
  `BUS_DIRECTION_GPIO = 17`. GPIO4 is left unconnected, so V1-era scripts that toggle it do nothing.
- **No battery sense line.** V2 adds an **INA226** (I²C1 @ 0x40, 2 mΩ shunt) that measures pack voltage and current; software counts the charge.
- **External UBEC** → on-board **AP64501** buck, wired straight to the Pi's 5V pins.

## Changes after the first review (owner, 2026-11-09)
- **No reverse-polarity FET.** The pack comes with pre-crimped, keyed XT30 terminals.
- **No servo power switch.** The servos sit on VSYS and power up with the board. GPIO23 is free. A hardware motor on/off may come back in a later robot version.
- **No ideal diode.** +5V_HAT feeds the Pi's 5V pins directly. **Never plug the Pi's own USB-C in while the HAT is fitted.** With the battery unplugged, USB-C would
  back-feed VSYS and the servos through the buck's high-side body diode. With both connected, two supplies would fight on the 5 V rail.
- **Illuminated button.** The on-board button and the 2-pin header are replaced by J3, a JST PH 4-pin for the owner's runstop/power button.
  The second review turned it into a runstop as well (next section).
- **No HAT+ ID EEPROM** (GPIO0/1 unconnected), and no extra IMU cap (the breakout has its own).
- **All-ceramic, consolidated capacitors.** Every bulk cap is now 22 µF 25 V X5R 1206 (Yageo CC1206MKX5R8BB226): 6 on VSYS, 4 on +5V_HAT.
  The three 100 µF tantalums are gone. All 100 nF parts are 100 nF 50 V. C11 (soft-start) went from 10 nF to 100 nF, so soft-start is ~40 ms.
  R24 went from 1k to 10k. The 5 V LED (D3/R18) was dropped, because the button LED shows the same thing.

## Power / runstop button (LTC2955-2 + Pi), second review 2026-11-09
One illuminated momentary button (the one used on the Marionette encoder board) does power and runstop:

| State / action | What happens | LED |
|---|---|---|
| Battery plugged in | Board stays **off** (ON pin tied low) | off |
| Press | LTC2955 pulls `~EN` low → Q2 on → board on | solid as soon as +5V_HAT is up (R27 holds Q7 on), before Linux boots |
| Short press (< 1 s) | **Runstop:** the Pi broadcasts `Torque_Enable = 0`, so all 12 servos go limp. The Pi stays on | blinks 1 Hz (only once the torque-off has been sent) |
| Short press again | **Resume:** sync-read positions → goal = present → torque on → ramp to the task (`ramp_from_measured()`) | solid |
| Hold ~2 s | Clean shutdown: the Pi powers off, then `gpio-poweroff` (GPIO27) pulls `KILL` low through Q3 | fast blink = let go |
| Hold ~5.3 s | **Forced off in hardware** (64 ms + 5.2 s/µF × C2), whatever the software is doing | off |

- **This is a software pause with a hardware kill behind it, not a hardware e-stop.** If the Pi software hangs, a short press does nothing and the LED stays solid
  (no blink = the stop did not happen). Holding ~5.3 s always cuts power.
- **Button timing:** while on, every press pulls `~INT` (GPIO22) low 32 ms after the press, until release. The LTC2955's front-page timing shows a short press giving an
  interrupt pulse while power stays on. QBi software times the low pulse. There is **no** `gpio-shutdown` overlay any more, because it would shut down on every press.
- **D5 (BAT54S, not fitted):** if `~INT` turns out to stay latched after a short press (datasheet text isn't explicit), fit D5 (anode on GPIO25, cathode on `PB_N`)
  and read the button directly on GPIO25 with its pull-up (`gpio=25=ip,pu`).
- **LED:** R26 (470 Ω) from +5V_HAT to LED+, Q7 (2N7002) switches LED−. R27 (10k) pulls Q7's gate to 3V3, so the LED is on by default; GPIO23 low = LED off.
  About 4–6 mA, depending on the LED colour.
- Low battery: the Pi reads the INA226, shuts down and pulls `KILL` the same way. **Backstop:** U2 (TPS3808) pulls `KILL` low if VSYS < ~5.67 V (R5/R6 = 1.3M/100k), filtered over about 0.1 s.
- `KILL` is ignored for ~0.3–0.7 s after turn-on. R3 holds it high, because the Pi takes longer than that to boot.
- **J3 pinout = Marionette J4 (JST PH 4-pin, S4B-PH-K-S):** 1 = GND, 2 = LED−, 3 = LED+, 4 = switch → `PB_N`.
  **The harness must not have a resistor across the switch.** The LTC2955's PB input only has a 900k pull-up, so even 470 Ω would hold it "pressed".
  The LED resistor is on the board. A resistor in series with the LED in the harness would just dim it.

## RPLidar C1 (added 2026-11-11)
The lidar was on its USB adapter. It now plugs into **J9**, a JST XH 5-pin right-angle header (S5B-XH-A). Sellers call it "XH2.54", but XH is really 2.50 mm pitch.
- **Pinout** (C1 datasheet p.12; the cable has only 4 wires crimped): 1 = VCC (red), 2 = TX, lidar out (yellow), 3 = RX, lidar in (green), 4 = GND (black), 5 = not used.
- **Why on the HAT:** at start-up the lidar draws 800 mA, more than the 600 mA total USB budget of a Pi 5 powered through the header. +5V_HAT (5.14 V from a 5 A buck)
  sits inside its 4.8–5.2 V window. It also removes the adapter dongle and frees a USB port.
- **Signals:** 3.3 V TTL at 460800 8N1, so it wires straight to the Pi with no level shifter. R28/R29 (1k in series) limit current, because the lidar can drive
  up to 3.5 V into the Pi's 3.3 V input. The RC with the pin capacitance is ~10 ns, which is nothing at 460800 baud.
- **Power:** 230–260 mA running, 800 mA at start-up, ripple <150 mV. C27 (22 µF) goes right at J9. No power switch (owner's call): the motor only spins while a
  scan command is active.
- **Servos vs lidar:** they never share wires. The RP1 has five independent UARTs. Servos are on UART0 (`/dev/ttyAMA0`, half-duplex, addressed by ID); the lidar is on
  UART4 (`/dev/ttyAMA4`, full-duplex, streams continuously). Software just opens the other port (the Slamtec SDK and the Python rplidar libraries take any serial device).
- UART4 rather than UART2 (GPIO4/5): GPIO4 stays unconnected so V1-era scripts that toggle it can't upset anything.

## GPIO map
| GPIO | Pin | Use |
|---|---|---|
| 2 / 3 | 3 / 5 | I²C1: INA226 (0x40), BNO085 (0x4B) |
| 14 / 15 | 8 / 10 | Servo bus TX / RX (UART0) |
| 17 | 11 | Servo bus direction (UART0 RTS) |
| 22 | 15 | Button interrupt (LTC2955 `~INT`, input, active low; timed by QBi software) |
| 23 | 16 | Button LED (output; low = off, R27 holds it on by default) |
| 25 | 22 | Direct button sense (input with pull-up; only if D5 is fitted) |
| 27 | 13 | Power off (output, high = cut power) |
| 24 | 18 | INA226 alert (input, active low) |
| 12 / 13 | 32 / 33 | RPLidar C1 TX / RX (UART4, `/dev/ttyAMA4`, 460800 8N1), through R28/R29 (1k) |
| 0, 1, 4, 5, 16 | 27, 28, 7, 29, 36 | Unconnected (no ID EEPROM; GPIO4 stays unconnected so V1 scripts that toggle it do nothing; GPIO16 = UART0 CTS) |

## `config.txt`
```
dtoverlay=uart0-pi5,ctsrts
dtoverlay=uart4-pi5
dtoverlay=gpio-poweroff,gpiopin=27
gpio=23=op,dh
usb_max_current_enable=1
```
No `gpio-shutdown` overlay: QBi software reads GPIO22 and decides between runstop and shutdown. `gpio=23=op,dh` drives the button LED on early in boot.
`dtoverlay=uart4-pi5` puts UART4 on GPIO12/13 for the lidar (`/dev/ttyAMA4`). `usb_max_current_enable=1` matters because a Pi 5 powered through the GPIO header
limits USB to 600 mA in total (speaker + gamepad dongle). The lidar no longer uses USB.

## Parts, footprints and 3D models (Digi-Key, 2026-11-09, updated 2026-11-11)
Every part except two is chosen from Digi-Key with **In Stock + Normally Stocking**. Stock was read from Digi-Key's pages through web search
(Digi-Key blocks automated page loads), so **upload `QBi_PHAT_digikey_bom.csv` to Digi-Key's BOM Manager** to confirm live stock before ordering.

**Changed because the original part wasn't available:**

| Ref | Was | Now | Why |
|---|---|---|---|
| U3 | INA228AIDGSR | **INA226AIDGSR** | INA228 (and INA238) 0 in stock until 2027. INA226 is pin-for-pin the same in VSSOP-10 and keeps address 0x40; 16-bit, no hardware charge counter |
| U2 | TPS3808G01DBVR | **TPS3808G01QDBVRQ1** | Standard part out of stock until Jan 2027; the automotive version is the same die, package and pinout |
| L1 | XAL7030-332MEB | **Bourns SRP7028A-3R3M** | XAL7030 no longer at Digi-Key. 3.3 µH, Isat 12 A (2× the 5.5 A peak), 30 mΩ, 2.8 mm tall. Footprint changed to `L_Bourns_SRP7028A_7.3x6.6mm` |
| D4, D5 | BAT54S,215 (Nexperia) | **BAT54S-7-F** (Diodes) | Nexperia part out of stock until 2027; same SOT-23 pinout |
| Q3, Q7 | 2N7002,215 | **2N7002LT1G** (onsemi) | Either works (SOT-23 G-S-D = 1-2-3); onsemi showed the steadier stock |
| C6–C9, C15–C17, C19, C25, C26 | GRM31CR61E226KE15L | **Yageo CC1206MKX5R8BB226** | Murata part obsolete; 22 µF 25 V X5R 1206, ±20 % |
| R7 | WSL2512R0020FEA (1 W) | **WSL25122L000FEA18** (2 W) | The 1 W 2 mΩ had 1 piece in stock (48-week lead time); same 2512 size |
| R5 | 1.37M | **1.3M** (ERJ-6ENF1304V) | 1.37M not confirmed in stock. The TPS3808 backstop now trips at ~5.67 V instead of ~5.95 V (still above the buck's ~5.3 V dropout) |
| R17 | 15.8k | **15k** (RC0805FR-0715KL) | 15.8k not confirmed in stock; the buck's compensation zero moves 5 % (negligible) |
| C2/C3, C14 | Samsung parts | KEMET C0805C105K5RACTU, C0805C330J5GACTU | Samsung 1 µF out of stock, 33 pF obsolete |
| U7 | "Adafruit 4754" | **the owner's 10-pin BNO085 module** | Earlier BOM entry was wrong: the V1 footprint is a 10-pin single-row module, not the Adafruit board (2×6 pins) |

- **AO4407A (Q2)** is in stock (~45k) but Digi-Key marks it *Not For New Designs*. Drop-in alternate: Vishay SI4483ADY-T1-GE3 (SO-8, same pinout).
- **Not from Digi-Key (owner-approved exceptions, 2026-11-11):** J2 XT30PW-M (Amass; Digi-Key has no horizontal PCB XT30, only KaiFeng's vertical
  DFT-XT30UPB-M30.G.Y, which is too tall; buy from LCSC or Amazon) and U7 BNO085 module (owner already has it; the only Digi-Key BNO085 board, Adafruit 4754, needs a new footprint).
- **J1 = SparkFun PRT-16764** (Digi-Key; extended 2×20 female socket, 13.5 mm body, 9.8 mm tails, about $3.25). Seated on the Pi's header (2.5 mm plastic), it gives
  **16.0 mm** between the boards, matching V1's 16 mm standoffs (~6 mm above the Active Cooler). For ~8 mm of clearance, PRT-16763 (16 mm body) gives 18.5 mm
  with 18.5 mm standoffs. **Trim the tails flush** on the top side after soldering: they stick up ~8 mm.
- **Price check (Digi-Key snapshots, 2026-11-11, qty 1):** LTC2955 ~$8 (the priciest part, kept: it is the button/runstop core), WSL2512 2 mΩ ~$2.50,
  AP64501 ~$2.15, SRP7028A ~$1, NXU0101 ~$0.27, passives $0.10–1.00. Contradictory snapshots: SRP7028A (140 vs 4,481 in stock) and C13 Yageo 2.7 nF (~3,000,
  20-week lead). If the BOM Manager flags C13, KEMET C0805C272J5GACTU (~9k in stock) is the drop-in.
- **Digi-Key part numbers** are filled in where confirmed; the BOM Manager matches the rest by MPN.
- **Fields:** every symbol has `Manufacturer`, `MPN` and `DigiKey` fields; test points are excluded from the BOM.

**Footprints:** all 72 checked by script (J9 uses stock `Connector_JST:JST_XH_S5B-XH-A_1x05_P2.50mm_Horizontal`, added 2026-11-11): each footprint exists, every symbol pin has a pad with the same number, and the XT30's "+" pad is J2 pin 2.
- J1 now uses KiCad's stock `PinSocket_2x20_P2.54mm_Vertical` (pad-for-pad identical to V1's copy, and its 3D model resolves).
- U7 uses the new `QBi_footprints:BNO085_Module_10pin_P2.54mm`: V1's footprint had the header at **2.50 mm pitch**; it is now 2.54 mm. Check the module's
  mounting holes (21 mm apart) against the real board.
- J2 and L1 are copies of stock footprints with local 3D models. U4 has the hand-solder exposed-pad vias, and F1 (Keystone 3549-2) is drawn from Keystone's catalog.

**3D models (2026-11-11):** XT30, SRP7028A and Molex STEP files are in `libraries/3dmodels/` and aligned (checked with renders). F1 has a placeholder box model.
Still missing: `QBi_V0_A_IMU_BNO085.STEP` (the owner will export it from the CAD). See `libraries/3dmodels/README.md`.
Downloaded models usually need an offset/rotation tweak in the footprint editor.

## Fuse (changed 2026-11-11)
The Littelfuse 154 OMNI-BLOK was hard to hand-solder. F1 is now a **Keystone 3549-2**: a horizontal-entry, through-hole holder for MINI (ATM / Littelfuse 297) blade fuses,
20 A, 17.8 × 10 × 5.8 mm, 4 legs on a 7.5 × 10.2 mm grid. The fuse itself is **F2, Littelfuse 0297010.WXNV** (10 A MINI), a BOM-only symbol (not on the board).
- Footprint `QBi_footprints:Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal`, drawn from Keystone's catalog (M65 p.42); KiCad has no horizontal blade holder.
  All four holes are 2.0 mm so they take either leg width (the catalog shows 1.0 and 1.8 mm legs). **Check the footprint against a real 3549-2 before ordering boards.**
- The fuse enters from the board edge and its head sticks out about 5 mm past the edge (easy to pull; check the robot's frame doesn't block it).

## PCB layout (2026-11-12)
**Board:** 78.5 × 56 mm (98–176.5 × 67–123 mm in the file), 2 layers, 1.6 mm, 1 oz copper.
- **Outline:** compared with V1, the extra 12 mm is on the SD-card end. The USB/Ethernet end is left alone: the USB stacks are ~16 mm tall, the same as the HAT gap.
- **Kept from V1:** J1's pads (pin 1 at 119.87, 71.77), the Ø18 mm cutout and the Pi 5 hole pattern (115/173 × 70.5/119.5). H4 is new.
- **H1–H4 are tied to GND.** They are board-only footprints, not in the schematic.

**Placement**
- **Edges:**
  - Left (SD-card end): J9 lidar, J4, J5.
  - Right: J6–J8.
  - Bottom long edge: J3 runstop, J2 XT30, F1 fuse. The fuse head overhangs the edge by ~5 mm.
- **IMU:** U7 is centred on the board's long centre line (y = 95). Check where the BNO085 chip itself lands once the module's STEP file arrives.
- **Top:**
  - The buck sits between J1 and the IMU: U4, input caps C8/C9 at VIN, C12 at BST, L1, output caps C15–C17, and C19 at the Pi's 5 V pins.
  - The feedback divider R15/R16 is at U4's FB pin.
  - The power path runs along the bottom right (F1 → Q2 → R7), with C6/C7 and TP1/TP2.
  - C25 and C26 sit on the servo VSYS columns.
  - D1 (TVS) is at the foot of the left VSYS column, with its GND pad in the bottom-left ground.
  - R25 (bus pull-up) is next to a small separate +5V pad area. TP3–TP8 are below J1.
- **Bottom** (≤ 1.8 mm tall; the gap to the Pi's cooler is ~6 mm):
  - The servo-bus cluster (U8, U9, C22–C24, R22–R24, D4) is under the IMU.
  - The button logic (U1, C1, C2, R2) is under the VSYS band.
  - The INA226 (U3, with R8 and C5) is under the shunt R7, with Kelvin connections from R7's pads. Q3/R4 are next to it.
  - U2 + R3 are below J1.
  - The undervoltage divider R5/R6/C3 is next to J7: R5 taps J7's VSYS pin and R6 returns to J7's GND pin.
  - The buck's input, enable and compensation parts are under U4: C10 under VIN, plus C11, C13, C14, R13, R14, R17.
  - R28/R29, C27, C4 and R26 are near J9/H4. Q7, R27 and D5 are near J3.

**Power copper** (top layer, pads connected solid)

| Net | Copper |
|---|---|
| VSYS (servos) | At least 4.3 mm wide everywhere (~10 A at 1 oz): a right column past J6–J8, a band below the IMU, and a left column to J4/J5 and the buck input. It stays ≥ 10 mm from the BNO085 to spare its magnetometer |
| VBAT_IN / VBAT / VSW | XT30+ → F1, F1 → Q2 (plus TP1), Q2 → R7. Pours at least 3.5 mm wide |
| +5V_HAT | Buck output → strip under J1 → the Pi's pins 2/4 (doubled on the bottom where it necks past H4) and J9. A separate small zone (+5V_MINI) feeds R25/R3/U2. 0.4 mm tracks run R15 → C17 → the servo cluster's feed via |
| BUCK_SW | Small pour from U4 pin 8 to L1 |

The fuse limits the battery path to 10 A. The pours carry that continuously (about a 20 °C rise) and 15 A briefly. For 15 A continuous, use 2 oz copper.

**Ground**
- **Pours:** a bottom pour over the whole board, and a top fill wherever there's no power copper. Both use 0.2 mm clearance and 0.2 mm minimum width.
  Thermal reliefs (0.4 mm spokes, one spoke accepted) keep the pads hand-solderable.
- **168 ground vias:**
  - a ~3 mm stitching grid wherever both layers are ground;
  - a via next to every top-side ground pad of a decoupling cap;
  - extra vias where an island or a pad needed one.
- **Reserved during routing:** three top areas were kept free of signal traces: the bottom-left corner, around the XT30's GND pin, and a corridor south of the cutout.
- **Top-edge strip:** a thin ground strip along the top edge links J1's outer-row ground pins to H2 and H4.

**Routing**
- **Signals:** routed headless by Freerouting 2.5.0. The power and ground nets were left out and the pours turned into keepouts. The result was imported and
  the hand-placed power copper re-added.
- **Tracks and vias:** tracks are 0.25 mm, with some neck-downs to 0.12 mm in tight spots. Vias are 0.6/0.3 mm.
- **U4's exposed pad:** a 1.0 mm centre hole, 4 × 0.3 mm vias and an exposed back pad. Heat the back pad with the iron and feed solder into the hole, or use hot air.
- **Rules (`QBi_PHAT.kicad_pro`):**
  - default 0.15 mm clearance and 0.25 mm tracks;
  - net class *Power* (VBAT, VBAT_IN, VSW, VSYS) at 1.0 mm and *Power5V* (+5V_HAT, BUCK_SW) at 0.6 mm, assigned per net because patterns misbehave with `+5V_HAT`;
  - minimum track 0.12 mm, minimum thermal spokes 1.

### To fix in the GUI
With the autorouted signals, these ground pads sit in small islands that aren't joined to the main ground (DRC reports 10 unconnected items). Each one needs
a short trace and/or a via to the main ground, usually after nudging a signal trace aside. The "nearest main ground" column is the closest ground via or pad
that is connected.

| Ground pad | Side | At (mm) | Nearest main ground |
|---|---|---|---|
| U7-2 (IMU GND) | through-hole | (139.4, 88.6) | via at (144.5, 92.8), 6.6 mm |
| U8-2 | bottom | (135.7, 92.2) | via at (129.0, 97.8), 8.7 mm |
| C22-2 | bottom | (133.6, 91.2) | via at (129.6, 85.4), 7.0 mm |
| C23-2 | bottom | (139.4, 92.2) | via at (144.5, 92.8), 5.1 mm |
| R22-2 | bottom | (137.2, 95.6) | via at (144.5, 92.8), 7.8 mm |
| C1-2 | bottom | (134.5, 103.0) | via at (130.5, 101.3), 4.3 mm |
| C2-2 | bottom | (137.6, 99.0) | via at (144.1, 101.9), 7.2 mm |
| U1-1, U1-4 | bottom | (140.9, 103.0–105.0) | via at (144.1, 101.9), 3.9 mm |
| U2-2 | bottom | (155.2, 77.3) | via at (161.4, 75.1), 6.6 mm |
| TP4-1 (GND test point) | top | (150.0, 76.4) | via at (150.3, 71.8), 4.6 mm |

Also:
- Remove the 1 dangling via.
- Tidy the silkscreen (~90 warnings: reference text over pads or other text). The connectors' silkscreen crossing the board edge is expected, since they sit flush with or over the edge.
- Refill zones (B), then run DRC.
- Run F8 once. The footprints were placed by script with their symbol paths, so it should only sync fields.

## Layout notes
- **Low height on top:** XT30PW-M and Mini-SPOX are right-angle, the fuse holder is 5.8 mm and the SRP7028A inductor is 2.8 mm.
- **Bulk ceramics:** keep the 1206s away from the board edge, the mounting holes and the XT30, because flex cracking would short VSYS. Heat both pads evenly when hand soldering.
- **Hand soldering:** all passives use 0805/1206 `_HandSolder` footprints.

## Open items
- **Ground islands, silkscreen, F8:** see *To fix in the GUI*.
- **Fab outputs** (Gerbers, drill files, BOM, position files) into `released/` once DRC is clean.
- **J1 2×20 socket:** SparkFun PRT-16764 was chosen for 16 mm stacking. Check it on the real Pi 5 + cooler; use PRT-16763 if more clearance is needed.
- **Fuse holder:** check the Keystone 3549-2 footprint against a real part (it's drawn from the catalog). Check the fuse head (~5 mm past the edge) clears the frame.
- **Digi-Key:** upload `QBi_PHAT_digikey_bom.csv` to the BOM Manager and re-check stock. Buy the XT30PW-M from LCSC/Amazon.
- **QBi_Core:** point the lidar driver at `/dev/ttyAMA4` (460800) and add `dtoverlay=uart4-pi5`.
- **3D models:** only the BNO085 module's STEP is missing.
- **BNO085 module:** confirm the header pitch (2.54 mm) and the mounting-hole spacing (21 mm) against the real board.
- **Button harness:** wire it to the Marionette J4 pinout (1 = GND, 2 = LED−, 3 = LED+, 4 = switch) with **no resistor across the switch**. The ELE-E035 drawing doesn't
  match the Marionette board, and the owner says it is wrong.
- **Bring-up:** confirm that `~INT` (GPIO22) goes back high when the button is released after a short press. If it stays low, fit D5 and use GPIO25.
- Confirm `gpio-poweroff` behaviour on the Pi 5 during bring-up. Fallback: drive GPIO27 from a systemd shutdown hook.
- QBi_Core: `BUS_DIRECTION_GPIO` changes from 4 to 17, try the kernel's RS-485 mode and lower `Return_Delay_Time`. Add an INA226 battery driver in place of the servo-voltage proxy (count charge in software).
  Add the button handler: time GPIO22, short = runstop toggle (broadcast torque-off, then blink GPIO23 at 1 Hz), hold 2 s = `systemctl poweroff`.
  Resume with sync-read → goal = present → torque on → `ramp_from_measured()`. It must own (or talk to the owner of) the servo serial port.

## Bill of materials
<details><summary>77 BOM lines: 67 fitted parts on the board, D5 not fitted, F2 (fuse, BOM only), 8 test-point pads (generated 2026-11-11)</summary>

| Qty | References | Value | Footprint | Manufacturer | MPN | Digi-Key |
|---:|---|---|---|---|---|---|
| 9 | C1, C4, C5, C10, C11, C12, C22, C23, C24 | 100n 50V | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | Samsung Electro-Mechanics | CL21B104KBCNNNC | 1276-1003-1-ND |
| 2 | C2, C3 | 1u 50V | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | KEMET | C0805C105K5RACTU | 399-7409-1-ND |
| 11 | C6, C7, C8, C9, C15, C16, C17, C19, C25, C26, C27 | 22u 25V | `C_1206_3216Metric_Pad1.33x1.80mm_HandSolder` | YAGEO | CC1206MKX5R8BB226 |  |
| 1 | C13 | 2.7n C0G | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | YAGEO | CC0805JKNPO9BN272 |  |
| 1 | C14 | 33p C0G | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | KEMET | C0805C330J5GACTU |  |
| 1 | D1 | SMBJ9.0CA | `D_SMB_Handsoldering` | Vishay General Semiconductor | SMBJ9.0CA-E3/5B |  |
| 1 | D4 | BAT54S | `SOT-23` | Diodes Incorporated | BAT54S-7-F | BAT54S-FDICT-ND |
| 1 | D5 | BAT54S (not fitted) | `SOT-23` | Diodes Incorporated | BAT54S-7-F | BAT54S-FDICT-ND |
| 1 | F1 | 10A MINI | `Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal` | Keystone Electronics | 3549-2 | 36-3549-2-ND |
| 1 | F2 | 10A MINI fuse (BOM only, goes in F1) | (none) | Littelfuse | 0297010.WXNV |  |
| 1 | J1 | RPi5_GPIO | `PinSocket_2x20_P2.54mm_Vertical` | SparkFun Electronics | PRT-16764 |  |
| 1 | J2 | XT30PW-M (BATTERY) | `AMASS_XT30PW-M_1x02_P2.50mm_Horizontal` | AMASS | XT30PW-M | not at Digi-Key (LCSC / Amazon) |
| 1 | J3 | RUNSTOP_BTN | `JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal` | JST Sales America | S4B-PH-K-S(LF)(SN) | 455-1721-ND |
| 5 | J4, J5, J6, J7, J8 | SERVO1-5 | `CONN_22057035_MOL` | Molex | 0022057035 | WM18901-ND |
| 1 | J9 | LIDAR | `JST_XH_S5B-XH-A_1x05_P2.50mm_Horizontal` | JST Sales America | S5B-XH-A(LF)(SN) | 455-2242-ND |
| 1 | L1 | 3.3u (SRP7028A-3R3M) | `L_Bourns_SRP7028A_7.3x6.6mm` | Bourns | SRP7028A-3R3M |  |
| 1 | Q2 | AO4407A | `SOIC-8_3.9x4.9mm_P1.27mm` | Alpha & Omega Semiconductor | AO4407A | 785-1022-1-ND |
| 2 | Q3, Q7 | 2N7002 | `SOT-23` | onsemi | 2N7002LT1G | 2N7002LT1GOSCT-ND |
| 5 | R2, R8, R24, R25, R27 | 10k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0710KL | 311-10.0KCRCT-ND |
| 5 | R3, R4, R6, R13, R22 | 100k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-07100KL | 311-100KCRCT-ND |
| 1 | R5 | 1.3M | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | Panasonic | ERJ-6ENF1304V | P1.30MCCT-ND |
| 1 | R7 | 2m 2W | `R_2512_6332Metric_Pad1.40x3.35mm_HandSolder` | Vishay Dale | WSL25122L000FEA18 |  |
| 1 | R14 | 24.9k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0724K9L | 311-24.9KCRCT-ND |
| 1 | R15 | 120k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-07120KL | 311-120KCRCT-ND |
| 1 | R16 | 22.1k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0722K1L | 311-22.1KCRCT-ND |
| 1 | R17 | 15k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0715KL | 311-15.0KCRCT-ND |
| 1 | R23 | 33 | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0733RL | 311-33.0CRCT-ND |
| 1 | R26 | 470 | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | Stackpole Electronics | RMCF0805FT470R | RMCF0805FT470RCT-ND |
| 2 | R28, R29 | 1k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-071KL | 311-1.00KCRCT-ND |
| 1 | U1 | LTC2955ITS8-2 | `TSOT-23-8` | Analog Devices | LTC2955ITS8-2#TRMPBF |  |
| 1 | U2 | TPS3808G01-Q1 | `SOT-23-6` | Texas Instruments | TPS3808G01QDBVRQ1 | 296-24775-1-ND |
| 1 | U3 | INA226 | `TSSOP-10_3x3mm_P0.5mm` | Texas Instruments | INA226AIDGSR | 296-29034-1-ND |
| 1 | U4 | AP64501SP-13 | `SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias` | Diodes Incorporated | AP64501SP-13 |  |
| 1 | U7 | BNO085 module | `BNO085_Module_10pin_P2.54mm` | generic (owner-supplied, as V1) | GY-BNO08x 10-pin module | not at Digi-Key |
| 2 | U8, U9 | NXU0101GWH | `SOT-363_SC-70-6` | Nexperia | NXU0101GWH |  |
</details>
