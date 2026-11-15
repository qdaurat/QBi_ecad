# QBi_PHAT — Raspberry Pi 5 Power HAT (V2)

V2 of [QBi_RPi5_Hat](../QBi_RPi5_Hat). V1's outline extended 12 mm over the Pi's SD-card end (78.5 × 56 mm; J1, the Ø18 mm cutout and the Pi 5 hole pattern unchanged; now 4× M2.5 holes).
All 40 GPIO pins, 5 servo connectors (one vertical bank) on a 5 V half-duplex bus, 5 V/5 A buck on board, illuminated runstop/power button, battery monitor,
RPLidar C1 on UART4, two eye displays on their own I²C buses. **The SD-card end (left in the PCB editor) is the robot's front.**

**Status (2026-11-14, after the design audit below):** schematic done (2 sheets, ERC clean: 0 errors, 0 warnings; 76 parts, R30–R33 not fitted, F2 is the BOM-only fuse). Every part is sourced from
Digi-Key with a checked footprint, except J2 (XT30PW-M) and U7 (owner's BNO085 module), both approved exceptions (see *Parts, footprints and 3D models*).
**PCB done on 2 layers (re-laid out 2026-11-13/14):** every signal routed and **the ground fully connected** (DRC: 0 unconnected items, no clearance, short,
courtyard or hole errors). The only DRC warnings left are 14 `silk_edge_clearance`: the front outlines of the edge connectors (J2, J3, J9, J10, J11) sit on the board edge, as expected.
**Next step:** fab outputs (Gerbers, drill, BOM, positions) into `released/`. Running *Update PCB from Schematic* (F8) once is optional: the footprints carry their symbol paths.

## Files
| File | Contents |
|---|---|
| `QBi_PHAT.kicad_sch` | Root: summary, GPIO map, `config.txt` lines, sheet symbols |
| `power.kicad_sch` | Sheet "Power + 5V" (A2): battery input, 10 A fuse, LTC2955-2 button controller, runstop/power button connector + LED driver, main switch, INA226 monitor, UV backstop, TVS, AP64501 5 V/5 A buck |
| `pi_servo.kicad_sch` | Sheet "Pi + Servo Bus" (A2): 40-pin GPIO socket, BNO085 module, NXU0101 TX/RX, bus protection, 5× vertical Mini-SPOX on VSYS, bulk caps, test points, RPLidar C1 connector (UART4), eye-display connectors J10/J11 (i2c0, i2c3) |
| `QBi_PHAT_digikey_bom.csv` | Digi-Key BOM Manager upload (one board; every line is a Digi-Key part; J2 and U7 are left out) |
| `QBi_PHAT.kicad_pcb` | 2 layers, 1.6 mm, 1 oz copper. Fully routed: signals by Freerouting, power and ground pours by script, the last ground pockets joined by a maze router with local rip-up (see *PCB layout*) |
| `../../libraries/symbols/QBi_symbols.kicad_sym` | New custom symbols: NXU0101, LTC2955-2, AP64501, AO4407A |
| `../../libraries/footprints/` | One flat footprint folder, nickname `QBi_footprints` (no `.pretty` sub-folders): XT30, SRP7028A, AP64501 SO-8EP, Keystone 3549-2 fuse holder, BNO085 module, Molex Mini-SPOX, V1 parts |

## Design audit (2026-11-14)
Every circuit was checked against its datasheet (AP64501 Rev. 5-2, LTC2955, INA226, TPS3808, NXU0101) and the PCB against the netlist.
The wiring was correct. What changed:

| Change | Why |
|---|---|
| **Ground under the buck cleared and 9 nets re-routed** | The autorouter had threaded PI_TXD, PI_RXD, PWR_OFF and BTN_LED across the bottom copper under U4 (BTN_LED between the pads of C10). U4's exposed pad, its heat path and main ground return, reached the rest of the ground through a neck under 1 mm wide. The bottom under U4, C8–C10 is now one ground area. See *PCB layout* |
| **R13, R14 removed, EN tied to VIN** | The divider's UVLO (on 5.77 V, off 4.92 V, datasheet eq. 2/3) sat below U2's 5.67 V cut-off, so it never acted. The datasheet allows EN on VIN (42 V rated). Pins 2 and 3 are bridged on the top layer |
| **D5 and the BTN_SENSE net (GPIO25) removed** | The open question is answered by the LTC2955 datasheet (Operation, fig. 4): if the button is released while the timer runs, "the INT pin is forced high immediately". GPIO25 is free again |
| **TP6, TP7, TP8 removed** | PI_TXD, PI_RXD and BUS_DIR can be probed on J1 pins 8, 10 and 11 (their solder joints are on the top side). The detour to the three pads made those tracks 70–165 mm long |
| **R28, R29: 1k → 470 Ω** | Same part as R26, one BOM line less. The lidar's 3.5 V high level can't push current into a 3.3 V pin through either value |
| **U7 header pads 2.0 → 1.7 mm** | 2.0 mm pads on a 2.54 mm pitch left 0.54 mm gaps, so the IMU header was a 25 mm wall on both layers. 1.7 mm (the Pi header's pad size) lets one track pass between two pins |
| **Soft-start is ~19 ms, not ~40 ms** | Css[nF] = 5.3 × tss[ms] (datasheet eq. 7) with C11 = 100 nF. Still far inside the 304 ms KILL blanking |

BOM: 33 → 31 Digi-Key lines, 69 → 67 fitted parts. Checked and left alone: buck feedback (5.14 V), compensation (datasheet 5 V row), inductor (ripple ~1.1 A,
peak 5.5 A against Isat 12 A and a 6.8 A minimum current limit), LTC2955 pinout and KILL/INT levels (both ≤ 6 V pins), INA226 wiring and address, TPS3808 threshold and delay,
the servo-bus level shifting, the power-path copper widths.

**Offered, not applied** (they add parts; say the word):
- **Q2 gate network (3 parts, values already in the BOM):** 100k + 100 nF from gate to source and 10k in series with `~EN`. Today the gate is held off only by the
  LTC2955's internal 900k pull-up, which the datasheet intends, but: (1) 900k is easily beaten by flux residue on a hand-soldered board (1 MΩ of leakage to ground
  turns Q2 half on); (2) Q2 switches on in under a microsecond into ~130 µF of ceramics plus the servos, an inrush peak of roughly 75 A against the AO4407A's
  60 A pulsed rating; (3) plugging the battery in couples a ~2 V gate pulse through Q2's own capacitance. The network cuts the inrush to about 15–25 A.
- **R2, R8 could go** (the Pi's internal pull-ups on GPIO22/24, `gpio=22,24=ip,pu`). Kept: hardware pull-ups don't depend on `config.txt`.

**For QBi_Core:** it enables `BNO_REPORT_ROTATION_VECTOR`, which fuses the magnetometer. The buck's supply current (up to ~4 A in a loop that passes ~10 mm from the IMU)
and 12 servo motors will bend that field as the load changes. Use `BNO_REPORT_GAME_ROTATION_VECTOR` (gyro + accelerometer) unless absolute heading is needed.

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
  The three 100 µF tantalums are gone. All 100 nF parts are 100 nF 50 V. C11 (soft-start) went from 10 nF to 100 nF, so soft-start is ~19 ms.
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
- **`~INT` follows the button** (LTC2955 datasheet, Operation, fig. 4): it goes low 32 ms after the press, stays low at least 32 ms, and is "forced high immediately"
  when the button is released before the turn-off timer ends. D5 and GPIO25 (a direct button sense, in case `~INT` latched) were removed on 2026-11-14.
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
- **Signals:** 3.3 V TTL at 460800 8N1, so it wires straight to the Pi with no level shifter. R28/R29 (470 Ω in series, the same part as R26) limit current, because the lidar can drive
  up to 3.5 V into the Pi's 3.3 V input. The RC with the pin capacitance is ~5 ns, which is nothing at 460800 baud.
- **Power:** 230–260 mA running, 800 mA at start-up, ripple <150 mV. C27 (22 µF) goes right at J9. No power switch (owner's call): the motor only spins while a
  scan command is active.
- **Servos vs lidar:** they never share wires. The RP1 has five independent UARTs. Servos are on UART0 (`/dev/ttyAMA0`, half-duplex, addressed by ID); the lidar is on
  UART4 (`/dev/ttyAMA4`, full-duplex, streams continuously). Software just opens the other port (the Slamtec SDK and the Python rplidar libraries take any serial device).
- UART4 rather than UART2 (GPIO4/5): GPIO4 stays unconnected so V1-era scripts that toggle it can't upset anything.

## Eye displays (added 2026-11-12)
Two 0.96" 128×64 white OLED modules (Hosyond 5-pack, Amazon B09T6SJBV5: SSD1306, I²C, 4 pins, address 0x3C, solder jumper for 0x3D) for the robot's eyes.
The owner may not fit them ("worst case I won't use them"); the connectors cost little.
- **One I²C bus per eye:** J10 (left eye) on **i2c0 = GPIO0 SDA / GPIO1 SCL**, J11 (right eye) on **i2c3 = GPIO6 SDA / GPIO7 SCL**.
  - Not on I2C1: a full frame is 1 KB, ~23 ms at 400 kHz, which would block the BNO085/INA226 reads for longer than a 50 Hz control tick.
  - Two buses rather than one bus with 0x3C/0x3D: the modules stay identical and interchangeable (no jumper to move), each eye gets the full ~40 fps,
    and both eyes can update at the same moment (blinks stay in sync).
  - GPIO0/1 are the HAT ID-EEPROM pins; there's no EEPROM on this HAT. The firmware probes 0x50 there at boot, which the displays ignore.
- **Power: 3V3** from the Pi (~10–30 mA per display, depending on how many pixels are lit). Not 5 V: on some module batches the SDA/SCL pull-ups go to VCC,
  which would put 5 V on the Pi's pins.
- **Connectors:** J10/J11 = **JST XH 4-pin right-angle, S4B-XH-A(LF)(SN)** (Digi-Key 455-2243-ND), stock footprint
  `Connector_JST:JST_XH_S4B-XH-A_1x04_P2.50mm_Horizontal`. Pinout **1 = GND, 2 = 3V3, 3 = SCL, 4 = SDA**: the module's own pin order (GND VCC SCL SDA),
  so the cable is straight through (XHP-4 housing on the board end, 4-way 2.54 mm Dupont housing on the module end).
  **Check the module's silkscreen before crimping:** some batches are VCC GND SCL SDA, in which case swap wires 1 and 2 at the Dupont end.
- **R30–R33 (2.2k, not fitted):** extra pull-ups (SCL and SDA of each eye, to 3V3), on the bottom under J10/J11. The modules have their own; fit these only if a long
  cable or 10k module pull-ups make the edges too slow at 400 kHz (fast mode wants ≤300 ns rise; with ~60 pF of cable and pins, 4.7k gives ~240 ns, 10k ~500 ns).
- **Software (QBi_Core):** `luma.oled` + Pillow, `ssd1306(i2c(port=0, address=0x3C))` and `port=3` (check the bus numbers with `i2cdetect -l`). Run the eyes in their
  own process fed by the controller (expressions such as blink, look, sleepy, runstop), because each frame blocks ~20 ms. Use `luma`'s diff-to-previous framebuffer
  so blinks only send the changed area. OLEDs burn in: keep the eyes moving, dim them when idle, blank them at rest.
- **Placement:** on the left (front) edge below J9, plugs facing forward. **J11 (right eye) is the upper one, J10 (left eye) the lower one**: with the front at the
  SD-card end, the robot's right side is the board's top. R30–R33 sit under them on the bottom. (From 2026-11-12 to 11-13 they were on a tab at the bottom-left;
  the tab went when the servo headers became a vertical bank and freed the left edge.)

## GPIO map
| GPIO | Pin | Use |
|---|---|---|
| 2 / 3 | 3 / 5 | I²C1: INA226 (0x40), BNO085 (0x4B) |
| 14 / 15 | 8 / 10 | Servo bus TX / RX (UART0) |
| 17 | 11 | Servo bus direction (UART0 RTS) |
| 22 | 15 | Button interrupt (LTC2955 `~INT`, input, active low; timed by QBi software) |
| 23 | 16 | Button LED (output; low = off, R27 holds it on by default) |
| 27 | 13 | Power off (output, high = cut power) |
| 24 | 18 | INA226 alert (input, active low) |
| 12 / 13 | 32 / 33 | RPLidar C1 TX / RX (UART4, `/dev/ttyAMA4`, 460800 8N1), through R28/R29 (470 Ω) |
| 0 / 1 | 27 / 28 | Left eye display, J10 (i2c0 SDA / SCL, `dtoverlay=i2c0-pi5`) |
| 6 / 7 | 31 / 26 | Right eye display, J11 (i2c3 SDA / SCL, `dtoverlay=i2c3-pi5`) |
| 4, 5, 16, 25 | 7, 29, 36, 22 | Unconnected (GPIO4 stays unconnected so V1 scripts that toggle it do nothing; GPIO16 = UART0 CTS) |

## `config.txt`
```
dtoverlay=uart0-pi5,ctsrts
dtoverlay=uart4-pi5
dtoverlay=gpio-poweroff,gpiopin=27
gpio=23=op,dh
usb_max_current_enable=1
dtoverlay=i2c0-pi5,baudrate=400000
dtoverlay=i2c3-pi5,baudrate=400000
```
No `gpio-shutdown` overlay: QBi software reads GPIO22 and decides between runstop and shutdown. `gpio=23=op,dh` drives the button LED on early in boot.
The two I²C overlays are for the eye displays (i2c0 on GPIO0/1 and i2c3 on GPIO6/7 are the defaults; confirm with `dtoverlay -h i2c0-pi5` and `dtoverlay -h i2c3-pi5`).
They default to 100 kHz, which would cut the frame rate to a quarter, hence `baudrate=400000`.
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
| D4 | BAT54S,215 (Nexperia) | **BAT54S-7-F** (Diodes) | Nexperia part out of stock until 2027; same SOT-23 pinout |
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
The 6 added on 2026-11-12 are stock too: J10/J11 `Connector_JST:JST_XH_S4B-XH-A_1x04_P2.50mm_Horizontal` (with KiCad's STEP model) and R30–R33 `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder`.
J4–J8 changed on 2026-11-13 from the right-angle Mini-SPOX 22-05-7035 (`QBi_footprints:CONN_22057035_MOL`) to the vertical 22-03-5035, stock footprint
`Connector_Molex:Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical` (same pinout; the servos' 5264 housings fit both).
- J1 now uses KiCad's stock `PinSocket_2x20_P2.54mm_Vertical` (pad-for-pad identical to V1's copy, and its 3D model resolves).
- U7 uses the new `QBi_footprints:BNO085_Module_10pin_P2.54mm`: V1's footprint had the header at **2.50 mm pitch**; it is now 2.54 mm. Check the module's
  mounting holes (21 mm apart) against the real board.
- J2 and L1 are copies of stock footprints with local 3D models. U4 has the hand-solder exposed-pad vias, and F1 (Keystone 3549-2) is drawn from Keystone's catalog.

**3D models (2026-11-11):** XT30, SRP7028A and Molex STEP files are in `libraries/3dmodels/` and aligned (checked with renders). F1 has a placeholder box model.
Still missing: `QBi_V0_A_IMU_BNO085.STEP` (the owner will export it from the CAD), and the vertical Mini-SPOX (J4–J8): its stock footprint points at
`Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical.step`, which this KiCad install doesn't have (download it from Molex if the 3D view matters). See `libraries/3dmodels/README.md`.
Downloaded models usually need an offset/rotation tweak in the footprint editor.

## Fuse (changed 2026-11-11)
The Littelfuse 154 OMNI-BLOK was hard to hand-solder. F1 is now a **Keystone 3549-2**: a horizontal-entry, through-hole holder for MINI (ATM / Littelfuse 297) blade fuses,
20 A, 17.8 × 10 × 5.8 mm, 4 legs on a 7.5 × 10.2 mm grid. The fuse itself is **F2, Littelfuse 0297010.WXNV** (10 A MINI), a BOM-only symbol (not on the board).
- Footprint `QBi_footprints:Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal`, drawn from Keystone's catalog (M65 p.42); KiCad has no horizontal blade holder.
  All four holes are 2.0 mm so they take either leg width (the catalog shows 1.0 and 1.8 mm legs). **Check the footprint against a real 3549-2 before ordering boards.**
- The fuse enters from the board edge and its head sticks out about 5 mm past the edge (easy to pull; check the robot's frame doesn't block it).

## PCB layout (re-done 2026-11-13/14)
**Board:** 78.5 × 56 mm (98–176.5 × 67–123 mm in the file), 2 layers, 1.6 mm, 1 oz copper. The SD-card end (x = 98) is the robot's front.
- **Outline:** compared with V1, the extra 12 mm is on the SD-card end. The USB/Ethernet end is left alone: the USB stacks are ~16 mm tall, the same as the HAT gap.
- **Kept from V1:** J1's pads (pin 1 at 119.87, 71.77), the Ø18 mm cutout and the Pi 5 hole pattern (115/173 × 70.5/119.5). H4 is new.
- **H1–H4 are tied to GND.** They are board-only footprints, not in the schematic.

**Placement**
- **Edges:**
  - Left (front): J9 lidar, J11 right eye, J10 left eye.
  - Bottom long edge: J3 runstop, J2 XT30, F1 fuse. The fuse head overhangs the edge by ~5 mm.
- **Servo bank (rear, right end):** J4–J8 are vertical Mini-SPOX headers (22-03-5035) in one stacked column at x 165.3–176.2, rows at y = 75.9 + 7·k
  (J4 at the top). They are turned 180° so pin 1 (GND) is on the outer side, pin 2 (VSYS) in the middle and pin 3 (DATA) on the inner side, and all pins line up:
  - DATA: one straight 0.4 mm top track through the five pin-3 pads (x = 168.25);
  - VSYS: a top pour along the pin-2 line, fed straight from the shunt R7 below the bank;
  - GND: the outer pins, on both ground pours;
  - on the bottom, between the rows: C25 and C26 (22 µF bulk, VSYS to GND right at the pins) and the undervoltage divider R5, R6, C3 (R5 taps a pin-2 pad).
  - The 7 mm pitch leaves ~2 mm between header bodies for fingers and plug housings.
- **D1 (TVS)** stands vertically just left of the bank: its VSYS pad is on the feed from R7, its GND pad above it.
- **IMU:** U7 is centred on the board's long centre line (y = 95). Check where the BNO085 chip itself lands once the module's STEP file arrives.
- **Top:**
  - The buck sits between J1 and the IMU: U4, input caps C8/C9 at VIN, C12 at BST, L1, output caps C15–C17, and C19 at the Pi's 5 V pins.
  - The feedback divider R15/R16 is at U4's FB pin.
  - The power path runs along the bottom right (F1 → Q2 → R7), with TP1/TP2 and C6/C7 (standing, VSYS pad in the band, GND pad above it).
  - R25 (bus pull-up) is next to a small separate +5V pad area. TP3–TP5 are below J1 (probe PI_TXD, PI_RXD and BUS_DIR on J1 pins 8, 10, 11).
- **Bottom** (≤ 1.8 mm tall; the gap to the Pi's cooler is ~6 mm):
  - The servo-bus cluster (U8, U9, C22–C24, R22–R24, D4) is under the IMU.
  - The button logic (U1, C1, C2, R2) is under the VSYS band.
  - The INA226 (U3, with R8 and C5) is under the shunt R7, with Kelvin connections from R7's pads. Q3/R4 are next to it.
  - U2 + R3 are below J1.
  - The buck's decoupling, soft-start and compensation parts are under U4: C10 under VIN, plus C11, C13, C14, R17. EN (pin 3) is bridged to VIN (pin 2) on top.
  - R28/R29, C27, C4 and R26 are near J9/H4. Q7 and R27 are near J3. R30–R33 (eye pull-ups, not fitted) are under J10/J11.

**Power copper** (top layer, pads connected solid)

| Net | Copper |
|---|---|
| VSYS, servos | Short: R7's VSYS pad → a feed pour → the bank's pin-2 line (2.7 mm between the DATA and GND pads, wider between rows). Servo current never crosses the board and stays far from the IMU's magnetometer |
| VSYS, buck | A 2.8 mm band under the IMU and a 2.8 mm left column to the buck input caps C8/C9 (the buck draws at most ~5 A, at the lowest battery voltage) |
| VBAT_IN / VBAT / VSW | XT30+ → F1, F1 → Q2 (plus TP1), Q2 → R7. Pours at least 3.5 mm wide |
| +5V_HAT | Buck output → strip under J1 → the Pi's pins 2/4 (doubled on the bottom where it necks past H4) and J9. A separate small zone (+5V_MINI) feeds R25/R3/U2. 0.4 mm tracks run R15 → C17 → the servo cluster's feed via |
| BUCK_SW | Small pour from U4 pin 8 to L1 |

The fuse limits the battery path to 10 A. The pours carry that continuously (about a 20 °C rise) and 15 A briefly. For 15 A continuous, use 2 oz copper.

**Ground**
- **Pours:** a ground pour on both layers over the whole board (on top, wherever there's no power copper), 0.2 mm clearance and 0.2 mm minimum width.
  Thermal reliefs (0.4 mm spokes, one spoke accepted) keep the pads hand-solderable.
- **~140 ground vias:** a ~3 mm stitching grid wherever both layers are ground, a via next to every top-side ground pad, and the repair links below.
- **Fixed links placed before routing:** J1 pin 9 → the top-edge ground strip, and C27 (lidar cap) → J9 pin 4.
- **Every ground pad is on the main ground** (DRC: 0 unconnected items). The last two pockets were joined after routing:
  - U7-2 and C23-2 by a new 0.2 mm ground link with 3 vias, threaded through existing gaps;
  - R14-2 by a ground link that needed BUCK_EN re-routed around it (local rip-up). R14 and that link's reason are gone since the audit.
  - C23-2 again after the audit re-route (one 0.2 mm link with a via).
- **Top-edge strip:** a thin ground strip along the top edge links J1's outer-row ground pins to H2 and H4.

**Routing**
- **Signals:** routed headless by Freerouting 2.5.0 (fan-out stage off). The power and ground nets were left out and the pours turned into keepouts.
  The result was imported and the scripted power copper re-added. Ground was stitched, then the remaining pockets were joined by a 0.1 mm-grid maze router
  (two layers, vias allowed) that either only adds copper, or rips up and re-routes just the signal track chains in the way. A rip-up is kept only if the
  refilled board shows the pocket joined and no new one.
- **Audit re-route (2026-11-14):** `tools/qbi_phat_layout/audit_route.py`.
  - **Why:** see *Design audit*. The cause was structural: the +5 V strip covers the top layer right below J1, so every signal leaves J1 on the bottom, and the two I²C
    tracks ran diagonally across that exit. The pins east of them (TXD, RXD, DIR, PWR_OFF) had one single-track channel left, and the autorouter went through the buck instead.
  - **What:** PI_TXD, PI_RXD, BUS_DIR, PWR_OFF, BTN_LED, PWR_BTN_N, UART4_RXD and the J1 → U7 legs of I2C_SDA/SCL were ripped up and routed together as one bundle that
    drops from J1 past the east side of U4, under L1 on the bottom, and through the IMU header gaps. Nothing but ground is left on the bottom under U4, C8–C10
    (reserved: x 116.6–128.3, y 75.9–84.3), and no signal runs on top under L1.
  - **How:** negotiated routing on a 0.1 mm grid: all nets are routed, clashing cells get more expensive, repeat until no two paths clash (6 rounds).
  - **Result:** PI_TXD 164 → 25 mm (9 → 0 vias), PI_RXD 160 → 26 mm (11 → 2), BUS_DIR 72 → 41 mm, PWR_OFF 92 → 63 mm, BTN_LED 75 → 57 mm, PWR_BTN_N 53 → 45 mm,
    UART4_RXD 86 → 56 mm. C8/C9's ground pads are tied together with three vias to the cleared bottom ground; the corridor was re-stitched.
- **Tracks and vias:** tracks are 0.25 mm (0.2 mm with 0.2 mm spacing for repair links and the audit re-route), with some neck-downs to 0.12 mm in tight spots. Vias are 0.6/0.3 mm.
- **U4's exposed pad:** a 1.0 mm centre hole, 4 × 0.3 mm vias and an exposed back pad. Heat the back pad with the iron and feed solder into the hole, or use hot air.
- **Rules (`QBi_PHAT.kicad_pro`):**
  - default 0.15 mm clearance and 0.25 mm tracks;
  - net class *Power* (VBAT, VBAT_IN, VSW, VSYS) at 1.0 mm and *Power5V* (+5V_HAT, BUCK_SW) at 0.6 mm, assigned per net because patterns misbehave with `+5V_HAT`;
  - minimum track 0.12 mm, minimum thermal spokes 1.
- **Silkscreen:** references are 0.8 mm, placed clear of pads, vias, other text, footprint outlines, the edge and the cutout. Eight are hidden on the silkscreen
  (kept on the Fab layer): H1–H4, plus C11, U8, U9 and R23, which have no free spot in the clusters under U4 and the IMU.
- **Scripts:** the layout pipeline is kept in `tools/qbi_phat_layout/` (see its README).

## Layout notes
- **Height on top:** XT30PW-M is right-angle, the fuse holder is 5.8 mm and the SRP7028A inductor is 2.8 mm. The servo bank is vertical: 5.9 mm headers,
  but ~20 mm with plugs and the cable bend, so check the clearance above the HAT at the rear.
- **Bulk ceramics:** keep the 1206s away from the board edge, the mounting holes and the XT30, because flex cracking would short VSYS. Heat both pads evenly when hand soldering.
- **Hand soldering:** all passives use 0805/1206 `_HandSolder` footprints.

## Open items
- **PCB:** done (DRC clean apart from the expected edge-silkscreen warnings). Run F8 once if you like (it should only sync fields), then generate the fab outputs.
- **Eye displays:** check each module's pin order (GND VCC SCL SDA expected) before crimping the J10/J11 cables. QBi_Core: eyes process on i2c0/i2c3
  (`luma.oled`), add the two `i2c*-pi5` overlays to `config.txt`.
- **Fab outputs** (Gerbers, drill files, BOM, position files) into `released/` once DRC is clean.
- **J1 2×20 socket:** SparkFun PRT-16764 was chosen for 16 mm stacking. Check it on the real Pi 5 + cooler; use PRT-16763 if more clearance is needed.
- **Fuse holder:** check the Keystone 3549-2 footprint against a real part (it's drawn from the catalog). Check the fuse head (~5 mm past the edge) clears the frame.
- **Digi-Key:** upload `QBi_PHAT_digikey_bom.csv` to the BOM Manager and re-check stock. Buy the XT30PW-M from LCSC/Amazon.
- **QBi_Core:** point the lidar driver at `/dev/ttyAMA4` (460800) and add `dtoverlay=uart4-pi5`.
- **3D models:** only the BNO085 module's STEP is missing.
- **BNO085 module:** confirm the header pitch (2.54 mm) and the mounting-hole spacing (21 mm) against the real board.
- **Button harness:** wire it to the Marionette J4 pinout (1 = GND, 2 = LED−, 3 = LED+, 4 = switch) with **no resistor across the switch**. The ELE-E035 drawing doesn't
  match the Marionette board, and the owner says it is wrong.
- **Bring-up:** watch `~INT` (GPIO22) on a short press: low 32 ms after the press, high again on release (per the datasheet; D5 was removed).
- **Decide on the Q2 gate network** (3 parts, see *Design audit*). There is free room on the bottom under Q2.
- **QBi_Core:** switch the IMU to `BNO_REPORT_GAME_ROTATION_VECTOR` unless absolute heading is needed.
- Confirm `gpio-poweroff` behaviour on the Pi 5 during bring-up. Fallback: drive GPIO27 from a systemd shutdown hook.
- QBi_Core: `BUS_DIRECTION_GPIO` changes from 4 to 17, try the kernel's RS-485 mode and lower `Return_Delay_Time`. Add an INA226 battery driver in place of the servo-voltage proxy (count charge in software).
  Add the button handler: time GPIO22, short = runstop toggle (broadcast torque-off, then blink GPIO23 at 1 Hz), hold 2 s = `systemctl poweroff`.
  Resume with sync-read → goal = present → torque on → `ramp_from_measured()`. It must own (or talk to the owner of) the servo serial port.

## Bill of materials
<details><summary>67 fitted parts on the board, R30–R33 not fitted, F2 (fuse, BOM only), 5 test-point pads (generated 2026-11-11, eye displays added 2026-11-12, audit changes 2026-11-14)</summary>

| Qty | References | Value | Footprint | Manufacturer | MPN | Digi-Key |
|---:|---|---|---|---|---|---|
| 9 | C1, C4, C5, C10, C11, C12, C22, C23, C24 | 100n 50V | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | Samsung Electro-Mechanics | CL21B104KBCNNNC | 1276-1003-1-ND |
| 2 | C2, C3 | 1u 50V | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | KEMET | C0805C105K5RACTU | 399-7409-1-ND |
| 11 | C6, C7, C8, C9, C15, C16, C17, C19, C25, C26, C27 | 22u 25V | `C_1206_3216Metric_Pad1.33x1.80mm_HandSolder` | YAGEO | CC1206MKX5R8BB226 |  |
| 1 | C13 | 2.7n C0G | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | YAGEO | CC0805JKNPO9BN272 |  |
| 1 | C14 | 33p C0G | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | KEMET | C0805C330J5GACTU |  |
| 1 | D1 | SMBJ9.0CA | `D_SMB_Handsoldering` | Vishay General Semiconductor | SMBJ9.0CA-E3/5B |  |
| 1 | D4 | BAT54S | `SOT-23` | Diodes Incorporated | BAT54S-7-F | BAT54S-FDICT-ND |
| 1 | F1 | 10A MINI | `Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal` | Keystone Electronics | 3549-2 | 36-3549-2-ND |
| 1 | F2 | 10A MINI fuse (BOM only, goes in F1) | (none) | Littelfuse | 0297010.WXNV |  |
| 1 | J1 | RPi5_GPIO | `PinSocket_2x20_P2.54mm_Vertical` | SparkFun Electronics | PRT-16764 |  |
| 1 | J2 | XT30PW-M (BATTERY) | `AMASS_XT30PW-M_1x02_P2.50mm_Horizontal` | AMASS | XT30PW-M | not at Digi-Key (LCSC / Amazon) |
| 1 | J3 | RUNSTOP_BTN | `JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal` | JST Sales America | S4B-PH-K-S(LF)(SN) | 455-1721-ND |
| 5 | J4, J5, J6, J7, J8 | SERVO1-5 | `Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical` | Molex | 0022035035 | WM18887-ND |
| 1 | J9 | LIDAR | `JST_XH_S5B-XH-A_1x05_P2.50mm_Horizontal` | JST Sales America | S5B-XH-A(LF)(SN) | 455-2242-ND |
| 2 | J10, J11 | EYE_L, EYE_R | `JST_XH_S4B-XH-A_1x04_P2.50mm_Horizontal` | JST Sales America | S4B-XH-A(LF)(SN) | 455-2243-ND |
| 1 | L1 | 3.3u (SRP7028A-3R3M) | `L_Bourns_SRP7028A_7.3x6.6mm` | Bourns | SRP7028A-3R3M |  |
| 1 | Q2 | AO4407A | `SOIC-8_3.9x4.9mm_P1.27mm` | Alpha & Omega Semiconductor | AO4407A | 785-1022-1-ND |
| 2 | Q3, Q7 | 2N7002 | `SOT-23` | onsemi | 2N7002LT1G | 2N7002LT1GOSCT-ND |
| 5 | R2, R8, R24, R25, R27 | 10k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0710KL | 311-10.0KCRCT-ND |
| 4 | R3, R4, R6, R22 | 100k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-07100KL | 311-100KCRCT-ND |
| 1 | R5 | 1.3M | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | Panasonic | ERJ-6ENF1304V | P1.30MCCT-ND |
| 1 | R7 | 2m 2W | `R_2512_6332Metric_Pad1.40x3.35mm_HandSolder` | Vishay Dale | WSL25122L000FEA18 |  |
| 1 | R15 | 120k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-07120KL | 311-120KCRCT-ND |
| 1 | R16 | 22.1k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0722K1L | 311-22.1KCRCT-ND |
| 1 | R17 | 15k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0715KL | 311-15.0KCRCT-ND |
| 1 | R23 | 33 | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0733RL | 311-33.0CRCT-ND |
| 3 | R26, R28, R29 | 470 | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | Stackpole Electronics | RMCF0805FT470R | RMCF0805FT470RCT-ND |
| 4 | R30, R31, R32, R33 | 2.2k (not fitted) | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-072K2L | 311-2.20KCRCT-ND |
| 1 | U1 | LTC2955ITS8-2 | `TSOT-23-8` | Analog Devices | LTC2955ITS8-2#TRMPBF |  |
| 1 | U2 | TPS3808G01-Q1 | `SOT-23-6` | Texas Instruments | TPS3808G01QDBVRQ1 | 296-24775-1-ND |
| 1 | U3 | INA226 | `TSSOP-10_3x3mm_P0.5mm` | Texas Instruments | INA226AIDGSR | 296-29034-1-ND |
| 1 | U4 | AP64501SP-13 | `SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias` | Diodes Incorporated | AP64501SP-13 |  |
| 1 | U7 | BNO085 module | `BNO085_Module_10pin_P2.54mm` | generic (owner-supplied, as V1) | GY-BNO08x 10-pin module | not at Digi-Key |
| 2 | U8, U9 | NXU0101GWH | `SOT-363_SC-70-6` | Nexperia | NXU0101GWH |  |
</details>
