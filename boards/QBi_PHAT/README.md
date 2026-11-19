# QBi_PHAT — Raspberry Pi 5 Power HAT (V2)

V2 of [QBi_RPi5_Hat](../QBi_RPi5_Hat). Standard 65 × 56 mm HAT outline since 2026-11-15 (the fan cutout is gone; V1 and the first V2 layout reached further over the SD-card end). J1 and the Pi 5 hole pattern as V1, 4× M2.5 holes.
All 40 GPIO pins, 5 servo connectors (one vertical bank) on a 5 V half-duplex bus, 5 V/5 A buck on board, illuminated runstop/power button, battery monitor,
RPLidar C1 on UART4, two eye displays on their own I²C buses. **The SD-card end (left in the PCB editor) is the robot's front.**

**Parts as bought (2026-11-18):** the Digi-Key order (packing list 136608912) substituted seven parts; schematic, PCB and BOM CSV follow it (see *Parts as bought* below).
The one that changes the circuit: **U4 is now an AP64500** (pin 4 = RT/CLK instead of SS), so C11 (100 nF soft-start) became **R13 = 174k** (575 kHz).

**Status (2026-11-16):** schematic done (2 sheets, ERC clean: 0 errors, 0 warnings; 79 parts, R30–R33 and C25/C26 not fitted, F2 is the BOM-only fuse). Every part is sourced from
Digi-Key with a checked footprint, except J2 (XT30PW-M) and U7 (owner's BNO085 module), both approved exceptions (see *Parts, footprints and 3D models*).
**PCB re-placed on 2026-11-15, not routed:** the owner removed the fan cutout, so the board shrank to 65 × 56 mm, J3 moved next to the fuse, the lidar and eye
connectors moved down the front edge, the IMU moved right, and the eye connectors became JST PH (the same part as J3). Placement DRC: no clearance, courtyard or hole
errors (see *PCB layout*). **Next step:** the owner routes it (*Routing plan* under *PCB layout*), then fab outputs (Gerbers, drill, BOM, positions) into `released/`.

## Files
| File | Contents |
|---|---|
| `QBi_PHAT.kicad_sch` | Root: summary, GPIO map, `config.txt` lines, sheet symbols |
| `power.kicad_sch` | Sheet "Power + 5V" (A2): battery input, 10 A fuse, LTC2955-2 button controller, runstop/power button connector + LED driver, main switch, INA226 monitor, UV backstop, TVS, AP64500 5 V/5 A buck (AP64501 until 2026-11-18) |
| `pi_servo.kicad_sch` | Sheet "Pi + Servo Bus" (A2): 40-pin GPIO socket, BNO085 module, NXU0101 TX/RX, bus protection, 5× vertical Mini-SPOX on VSYS, bulk caps, test points, RPLidar C1 connector (UART4), eye-display connectors J10/J11 (i2c0, i2c3) |
| `QBi_PHAT_digikey_bom.csv` | Digi-Key BOM Manager upload (one board; every line is a Digi-Key part; J2 and U7 are left out) |
| `QBi_PHAT.kicad_pcb` | 2 layers, 1.6 mm, 1 oz copper, 65 × 56 mm. Placed, not routed (2026-11-15); only the two GND zones are in (see *PCB layout*) |
| `../../libraries/symbols/QBi_symbols.kicad_sym` | New custom symbols: NXU0101, LTC2955-2, AP64501, AP64500 (2026-11-18: pin 4 = RT/CLK), AO4407A |
| `../../libraries/footprints/` | One flat footprint folder, nickname `QBi_footprints` (no `.pretty` sub-folders): XT30, SRP7028A, AP64501/AP64500 SO-8EP, ROHM PMR100 2512 shunt (2026-11-18), Keystone 3549-2 fuse holder, BNO085 module, Molex Mini-SPOX, V1 parts |

## Design audit (2026-11-14)
Every circuit was checked against its datasheet (AP64501 Rev. 5-2, LTC2955, INA226, TPS3808, NXU0101) and the PCB against the netlist.
The wiring was correct. What changed:

| Change | Why |
|---|---|
| **Ground under the buck cleared and 9 nets re-routed** | The autorouter had threaded PI_TXD, PI_RXD, PWR_OFF and BTN_LED across the bottom copper under U4 (BTN_LED between the pads of C10). U4's exposed pad, its heat path and main ground return, reached the rest of the ground through a neck under 1 mm wide. The bottom under U4, C8–C10 was made one ground area. That routing went with the 2026-11-15 re-placement; the rule is in its routing plan |
| **R13, R14 removed, EN tied to VIN** | The divider's UVLO (on 5.77 V, off 4.92 V, datasheet eq. 2/3) sat below U2's 5.67 V cut-off, so it never acted. The datasheet allows EN on VIN (42 V rated). Pins 2 and 3 are bridged on the top layer |
| **D5 and the BTN_SENSE net (GPIO25) removed** | The open question is answered by the LTC2955 datasheet (Operation, fig. 4): if the button is released while the timer runs, "the INT pin is forced high immediately". GPIO25 is free again |
| **TP6, TP7, TP8 removed** | PI_TXD, PI_RXD and BUS_DIR can be probed on J1 pins 8, 10 and 11 (their solder joints are on the top side). The detour to the three pads made those tracks 70–165 mm long |
| **R28, R29: 1k → 470 Ω** | Same part as R26, one BOM line less. The lidar's 3.5 V high level can't push current into a 3.3 V pin through either value |
| **U7 header pads 2.0 → 1.7 mm** | 2.0 mm pads on a 2.54 mm pitch left 0.54 mm gaps, so the IMU header was a 25 mm wall on both layers. 1.7 mm (the Pi header's pad size) lets one track pass between two pins |
| **Soft-start is ~19 ms, not ~40 ms** | Css[nF] = 5.3 × tss[ms] (datasheet eq. 7) with C11 = 100 nF. Still far inside the 304 ms KILL blanking |

BOM: 33 → 31 Digi-Key lines, 69 → 67 fitted parts. Checked and left alone: buck feedback (5.14 V), compensation (datasheet 5 V row), inductor (ripple ~1.1 A,
peak 5.5 A against Isat 12 A and a 6.8 A minimum current limit), LTC2955 pinout and KILL/INT levels (both ≤ 6 V pins), INA226 wiring and address, TPS3808 threshold and delay,
the servo-bus level shifting, the power-path copper widths.

**Applied on 2026-11-16** (owner, after comparing with Hello Robot's S4 Pimu, which does both):
- **INA226 input resistors R9/R10 (10 Ω):** in series with IN+ and IN−. TI's datasheet (§6.4.2) asks for them when there are no large electrolytics on either side
  of the shunt (VSYS is all ceramic): a hard short on VSYS otherwise drives a fast edge into the inputs' ESD diodes. VBUS stays straight on VSYS.
- **Q2 gate network R11 (10k series), R12 (100k gate–source), C18 (100 nF gate–source), formerly offered (3 parts, values already in the BOM):** 100k + 100 nF from gate to source and 10k in series with `~EN`. Today the gate is held off only by the
  LTC2955's internal 900k pull-up, which the datasheet intends, but: (1) 900k is easily beaten by flux residue on a hand-soldered board (1 MΩ of leakage to ground
  turns Q2 half on); (2) Q2 switches on in under a microsecond into ~130 µF of ceramics plus the servos, an inrush peak of roughly 75 A against the AO4407A's
  60 A pulsed rating; (3) plugging the battery in couples a ~2 V gate pulse through Q2's own capacitance. The network cuts the inrush to about 15–25 A.

**Offered, not applied:**
- **R2, R8 could go** (the Pi's internal pull-ups on GPIO22/24, `gpio=22,24=ip,pu`). Kept: hardware pull-ups don't depend on `config.txt`.

**For QBi_Core:** it enables `BNO_REPORT_ROTATION_VECTOR`, which fuses the magnetometer. The buck's supply current (up to ~4 A; since the 2026-11-15 re-placement the buck is ~25 mm from the IMU, but its VSYS feed runs just below the module)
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
- **All-ceramic, consolidated capacitors.** Every bulk cap is now 22 µF 25 V X5R 1206 (Yageo CC1206MKX5R8BB226; Taiyo Yuden TMK316BBJ226ML-T since 2026-11-18): 6 on VSYS, 4 on +5V_HAT.
  **C25/C26 (VSYS at the servo bank) are not fitted since 2026-11-16:** the buck's C6–C9 sit on the same VSYS copper, so only 4 are fitted on VSYS.
  The footprints stay; fit them if VSYS at the bank looks noisy on a scope with the servos running.
  The three 100 µF tantalums are gone. All 100 nF parts are 100 nF 50 V. C11 (soft-start) went from 10 nF to 100 nF, so soft-start is ~19 ms. (2026-11-18: the AP64500 has a fixed 4 ms soft-start and C11 became R13, the RT resistor.)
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
- Low battery: the Pi reads the INA226, shuts down and pulls `KILL` the same way. **Backstop (since 2026-11-16, replaces U2 TPS3808 + R3):** `KILL` is itself a
  0.80 V comparator (0.76–0.84 V; the LTC2955 datasheet says it "can be used as a voltage monitor input"). R5/R6 = 120k/20k from VSYS hold it at VSYS/7
  (1.2 V at 8.4 V); below VSYS ≈ 5.6 V (5.3–5.9 V with the threshold tolerance) the board turns off. C3 = 1 µF filters it (τ = 17 ms). Q3 still pulls it low.
- `KILL` is ignored for 304–720 ms after turn-on. The divider brings it above 0.8 V as soon as VSYS is up, independent of the buck and of the Pi's boot.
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
- **Connectors:** J10/J11 = **JST PH 4-pin right-angle, S4B-PH-K-S(LF)(SN)** (Digi-Key 455-1721-ND), stock footprint
  `Connector_JST:JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal`: the same part as the runstop connector J3 (owner, 2026-11-15: smaller, and one BOM line less;
  it was JST XH S4B-XH-A, 12.4 mm wide against PH's 9.9 mm). Pinout **1 = GND, 2 = 3V3, 3 = SCL, 4 = SDA**: the module's own pin order (GND VCC SCL SDA),
  so the cable is straight through (PHR-4 housing and SPH-002T crimps on the board end, 4-way 2.54 mm Dupont housing on the module end).
  **Check the module's silkscreen before crimping:** some batches are VCC GND SCL SDA, in which case swap wires 1 and 2 at the Dupont end.
- **R30–R33 (2.2k, not fitted):** extra pull-ups (SCL and SDA of each eye, to 3V3), on the bottom under J10/J11. The modules have their own; fit these only if a long
  cable or 10k module pull-ups make the edges too slow at 400 kHz (fast mode wants ≤300 ns rise; with ~60 pF of cable and pins, 4.7k gives ~240 ns, 10k ~500 ns).
- **Software (QBi_Core):** `luma.oled` + Pillow, `ssd1306(i2c(port=0, address=0x3C))` and `port=3` (check the bus numbers with `i2cdetect -l`). Run the eyes in their
  own process fed by the controller (expressions such as blink, look, sleepy, runstop), because each frame blocks ~20 ms. Use `luma`'s diff-to-previous framebuffer
  so blinks only send the changed area. OLEDs burn in: keep the eyes moving, dim them when idle, blank them at rest.
- **Placement:** on the left (front) edge below J9, plugs facing forward. **J11 (right eye) is the upper one, J10 (left eye) the lower one**: with the front at the
  SD-card end, the robot's right side is the board's top. R30–R33 sit on the bottom just east of their pins. (From 2026-11-12 to 11-13 they were on a tab at the
  bottom-left; since 2026-11-15 the whole front column sits lower, between H4 and the XT30.)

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

## Parts as bought (Digi-Key order 102996153, packing list 136608912, 2026-11-18)
The owner's order shipped complete (29 lines, nothing back-ordered). Seven parts differ from the 2026-11-17 BOM, and one part was added; the schematic fields,
the PCB and `QBi_PHAT_digikey_bom.csv` now follow the order. J1 (PRT-16764) and F2 (0297010.WXNV) weren't on this order and are unchanged.

| Ref | Was | Now (bought) | Effect on the design |
|---|---|---|---|
| U4 | AP64501(Q)SP-13 | **AP64500SP-13** (31-AP64500SP-13CT-ND) | Same die family, SO-8EP and pins 1–3, 5–9. **Pin 4 is RT/CLK** (frequency resistor to GND, must not float) instead of SS. New symbol `QBi_symbols:AP64500`. fsw = 100000 / RT[kΩ] kHz (datasheet eq. 7). Soft-start is internal, 4 ms (was ~19 ms with C11; still far inside the 304 ms KILL blanking; inrush into ~150 µF stays ≈ 0.2 A). Current limit (6.8 A min), PFM at light load and ±6 % spread spectrum are the same as the AP64501 |
| C11 → **R13** | 100 nF soft-start cap on U4 pin 4 | **174k 1 %** RC0805FR-07174KL (311-174KCRCT-ND), same 0805 spot | fsw = 100000 / 174 = **575 kHz**, the AP64501's fixed 570 kHz, so L1 (ripple 1.06 A at 8.4 V) and the compensation (R17 15k, C13 2.7 nF, C14 33 pF; datasheet's C6 = 1/(π·fsw·R5) = 37 pF) are unchanged. Net `Net-(U4-RT{slash}CLK)` |
| R7 | Vishay WSL25122L000FEA18 | **ROHM PMR100HZPFV2L00** (RHM.002AUCT-ND), 2 mΩ 1 %, 3 W at Tk 130 °C | Same 6.4 × 3.2 mm body, but the 2 mΩ part's bottom terminals are 1.60 × 2.65 mm (datasheet §4), so the stock 2512 pads covered only their outer 0.75 mm. New footprint `QBi_footprints:R_Rohm_PMR100_2512_HandSolder`: pads 2.30 × 3.35 mm at ±2.60 mm (inner edge 1.45 mm, outer edge unchanged at 3.75 mm) |
| U1 | LTC2955ITS8-2#TRMPBF | **LTC2955CTS8-2#TRMPBF** (505-…CT-ND) | C grade: 0–70 °C instead of −40–85 °C; same die, pinout and TSOT-23-8. Fine indoors; don't leave the robot in a hot car |
| C2, C3 | KEMET C0805C105K5RACTU | **Cal-Chip GMC21X7R105K50NT** (4713-…CT-ND) | Same 1 µF 50 V X7R 0805 (C2 sets the 5.3 s forced-off hold; X7R either way) |
| C6–C9, C15–C17, C19, C27 (C25/C26 DNP) | Yageo CC1206MKX5R8BB226 | **Taiyo Yuden TMK316BBJ226ML-T** (587-3246-1-ND) | Same 22 µF 25 V X5R 1206, 1.6 mm thick |
| D4 | Diodes BAT54S-7-F | **onsemi BAT54SLT1G** (BAT54SLT1GOSCT-ND) | Same SOT-23 series pair, same pinout (1 = A, 2 = K, 3 = common) |
| J4–J8, J9 | WM18887-ND, 455-2242-ND | 900-0022035035-ND, 455-S5B-XH-A-ND | Same parts, new Digi-Key numbers |

**Boards already made from the 2026-11-17 Gerbers** still take these parts: solder the 174k in the spot marked C11 (its 0805 pads are the same), and the ROHM shunt
on R7's narrower pads (it solders; more solder on the inner terminal edge helps). Outputs with the new pads: `released/QBi_PHAT_V0_11.17_oshpark/`.

## Parts, footprints and 3D models (Digi-Key, 2026-11-09, updated 2026-11-11)
Every part except two is chosen from Digi-Key with **In Stock + Normally Stocking**. Stock was read from Digi-Key's pages through web search
(Digi-Key blocks automated page loads), so **upload `QBi_PHAT_digikey_bom.csv` to Digi-Key's BOM Manager** to confirm live stock before ordering.

**Changed because the original part wasn't available:**

| Ref | Was | Now | Why |
|---|---|---|---|
| U3 | INA228AIDGSR | **INA226AIDGSR** | INA228 (and INA238) 0 in stock until 2027. INA226 is pin-for-pin the same in VSSOP-10 and keeps address 0x40; 16-bit, no hardware charge counter |
| U2 | TPS3808G01DBVR | **removed 2026-11-16** | Both versions had doubtful stock. Its job moved to the LTC2955's KILL comparator (R5/R6 divider) |
| L1 | XAL7030-332MEB | **Bourns SRP7028A-3R3M** | XAL7030 no longer at Digi-Key. 3.3 µH, Isat 12 A (2× the 5.5 A peak), 30 mΩ, 2.8 mm tall. Footprint changed to `L_Bourns_SRP7028A_7.3x6.6mm` |
| D4 | BAT54S,215 (Nexperia) | **BAT54S-7-F** (Diodes) | Nexperia part out of stock until 2027; same SOT-23 pinout |
| Q3, Q7 | 2N7002,215 | **2N7002LT1G** (onsemi) | Either works (SOT-23 G-S-D = 1-2-3); onsemi showed the steadier stock |
| C6–C9, C15–C17, C19, C25, C26 | GRM31CR61E226KE15L | **Yageo CC1206MKX5R8BB226** | Murata part obsolete; 22 µF 25 V X5R 1206, ±20 % |
| R7 | WSL2512R0020FEA (1 W) | **WSL25122L000FEA18** (2 W) | The 1 W 2 mΩ had 1 piece in stock (48-week lead time); same 2512 size |
| R5, R6 | 1.37M / 100k | **120k / 20k** (2026-11-16) | Divider onto KILL (0.80 V) instead of the TPS3808 (0.405 V): trip 0.8 × (1 + 120/20) = 5.6 V. R6 is Stackpole (Yageo 20k out of stock) |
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
- **Full cost, one board (Digi-Key snapshots, 2026-11-15):** **≈ $38.40** for the fitted Digi-Key parts (2026-11-16: +$0.50 for R9–R12 and C18, −$2.45 for U2, R3 and the 1.3M) (+ $0.40 for R30–R33 and $1.34 for C25/C26 if fitted), before shipping;
  plus the XT30PW-M (LCSC/Amazon) and the owner's BNO085 module. ICs $13.78 (LTC2955 $7.90, INA226 $3.19, AP64501 $2.15, 2× NXU0101 $0.54; the TPS3808-Q1 at $2.33 went on 2026-11-16),
  capacitors $9.69 (9× 22 µF $6.04, 2× KEMET 1 µF $2.76), power path $6.85 (R7 $2.54, L1 $1.16, Q2 $1.09, F1 holder $1.03–1.41, D1 $0.64, fuse $0.39),
  connectors $5.15 (J1 $3.25), resistors $1.82, small transistors/diodes $0.74. The KEMET 1 µF (C2, C3) at $1.38 each is the outlier: a $0.10-class
  0805 1 µF 50 V X7R would save ~$2.50 if one is in stock. TPS3808G01QDBVRQ1 stock disagreed between snapshots (1,901 vs 0, next stock Jan 2027).
- **Digi-Key part numbers** are filled in where confirmed; the BOM Manager matches the rest by MPN.
- **Fields:** every symbol has `Manufacturer`, `MPN` and `DigiKey` fields; test points are excluded from the BOM.

**Footprints:** all 72 checked by script (J9 uses stock `Connector_JST:JST_XH_S5B-XH-A_1x05_P2.50mm_Horizontal`, added 2026-11-11): each footprint exists, every symbol pin has a pad with the same number, and the XT30's "+" pad is J2 pin 2.
The 6 added on 2026-11-12 are stock too: J10/J11 (since 2026-11-15 `Connector_JST:JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal`, the same as J3, with KiCad's STEP model) and R30–R33 `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder`.
J4–J8 changed on 2026-11-13 from the right-angle Mini-SPOX 22-05-7035 (`QBi_footprints:CONN_22057035_MOL`) to the vertical 22-03-5035, stock footprint
`Connector_Molex:Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical` (same pinout; the servos' 5264 housings fit both). Since 2026-11-15 they use a copy of it,
`QBi_footprints:Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical`, that carries Molex's STEP.
- J1 now uses KiCad's stock `PinSocket_2x20_P2.54mm_Vertical` (pad-for-pad identical to V1's copy, and its 3D model resolves).
- U7 uses the new `QBi_footprints:BNO085_Module_10pin_P2.54mm`: V1's footprint had the header at **2.50 mm pitch**; it is now 2.54 mm. Check the module's
  mounting holes (21 mm apart) against the real board.
- J2 and L1 are copies of stock footprints with local 3D models. U4 has the hand-solder exposed-pad vias, and F1 (Keystone 3549-2) is drawn from Keystone's catalog.

**3D models (complete since 2026-11-15):** every part has one. The custom ones are in `libraries/3dmodels/` and aligned with renders (values in its README):
XT30, SRP7028A (2026-11-11), and on 2026-11-15 the BNO085 module (owner's CAD export), the Keystone 3549-2 (Keystone's STEP, replacing the placeholder boxes)
and the vertical Mini-SPOX 22-03-5035 (Molex's STEP; KiCad's own model for the stock footprint isn't installed, so J4–J8 use a local copy of the footprint).
The BNO085 STEP puts the chip at the footprint origin, so U7 was moved 3.46 mm to put the chip itself on the robot's centre line (y = 95).
Downloaded models usually need an offset/rotation tweak in the footprint editor.

## Fuse (changed 2026-11-11)
The Littelfuse 154 OMNI-BLOK was hard to hand-solder. F1 is now a **Keystone 3549-2**: a horizontal-entry, through-hole holder for MINI (ATM / Littelfuse 297) blade fuses,
20 A, 17.8 × 10 × 5.8 mm, 4 legs on a 7.5 × 10.2 mm grid. The fuse itself is **F2, Littelfuse 0297010.WXNV** (10 A MINI), a BOM-only symbol (not on the board).
- Footprint `QBi_footprints:Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal`, drawn from Keystone's catalog (M65 p.42); KiCad has no horizontal blade holder.
  All four holes are 2.0 mm so they take either leg width (the catalog shows 1.0 and 1.8 mm legs). **Check the footprint against a real 3549-2 before ordering boards.**
- The fuse enters from the board edge and its head sticks out about 5 mm past the edge (easy to pull; check the robot's frame doesn't block it).

## PCB layout (compact re-placement 2026-11-15, not routed)
**Board:** 65 × 56 mm (111.5–176.5 × 67–123 mm in the file), 2 layers, 1.6 mm, 1 oz copper. The SD-card end (x = 111.5) is the robot's front.
- **Why this size:** the owner removed the Ø18 mm fan cutout (tests showed the Pi 5's cooler doesn't need it) and asked for the smallest outline. The four Pi 5 holes
  with 3.5 mm margins set it: 65 × 56 is the official HAT size and the smallest board that keeps all four holes. The front edge is now flush with the Pi's SD-card end
  (the routed layout was 13.5 mm longer, 78.5 × 56).
- **Unchanged:** J1's pads (pin 1 at 119.87, 71.77), H1–H4 (115/173 × 70.5/119.5, tied to GND), the servo bank J4–J8 and the parts in its gaps (C25, C26, R5, R6, C3).
- **Routing: none, the owner routes it.** All tracks, vias and power pours were removed. The two GND zones (`GND_F`, `GND_B`: whole board, same settings as before)
  are kept on the new outline and left unfilled (press B).
- **DRC:** no clearance, courtyard or hole errors. 193 unconnected items (nothing is routed). 22 `silk_edge_clearance` warnings, all from the outlines of the edge
  connectors (J2, J3, J9, J10, J11), which sit flush with the edge on purpose. Schematic parity: the same 96 F8-syncable items as before (field differences, NC-pin names).
- The routed 78.5 × 56 layout of 2026-11-13/14 and the audit re-route are in git history (commit `115a723`).

**Placement** (top = component side)

| Where | What |
|---|---|
| Front edge, top to bottom | J9 lidar (pin 1 at 120.74, 76.70), J11 right eye, J10 left eye. Plugs face forward. They moved down below H4 so they fit between H4 and the XT30 |
| Bottom edge, left to right | J2 XT30, F1 fuse holder (fuse head ~5 mm past the edge), J3 runstop next to the fuse, D1 TVS standing in the corner by H3 |
| Just above the bottom edge | TP1 (VBAT), Q2 and R7 in a line: F1's VBAT legs → TP1 → Q2 pins 1–3; Q2 pins 5–8 → R7 pad 1 (2 mm). R7 pad 2 (VSYS) sits right under J8 pin 2, the bank's VSYS line |
| Buck: a vertical column right of J9 | C19 and TP3 at the top, L1 with C15–C17 east of it, U4 turned 90° (VIN pins down, SW/GND/COMP/FB up), C12 (BST) west of U4, R15/R16 at FB, C8/C9 lying under the VIN pins with their GND pads outboard, C6/C7 standing below. Bottom: C10 under C8/C9's VSYS pads, R17/C13/C14/C11 east of U4. U4's back pad stays clear |
| IMU | U7 moved right, header toward J1 (pins 1–4 at its right end). **The BNO085 chip is on y = 95** (U7 origin at 151.70, 95.00; the module's STEP puts the chip at the footprint origin), so the module body is 138.9–164.5 × 83.8–99.3. ~25 mm from L1 (was ~15 mm). Its mounting holes are at (141.2, 96.75) and (162.2, 96.75); the bottom parts stay > 2.5 mm from them |
| Bottom, under the IMU | The servo-bus cluster (U8, U9, R22–R24, C22–C24, D4), same arrangement as before, 22 mm further right and 2 mm up. R25 joined it (it was on top with a small +5V island) |
| Bottom, rear corner | U1 (with C1, C2, R2) under Q2; U3 (with R8, C5) under R7 for the Kelvin taps; Q3/R4 (KILL_N) between them and the IMU (U2/R3 removed 2026-11-16, KILL_N now runs to the R5/R6/C3 divider in the bank gaps); Q7, R26, R27 under J3's body |
| Bottom, front | R28/R29 on J9's pin 2/3 rows, C27 and C4 below them; R30–R33 (eye pull-ups, not fitted) east of J11's and J10's pins |
| Test points | TP1 VBAT, TP2 VSYS (in the band), TP3 +5V (in the output copper), TP4 GND, TP5 SERVO_DATA next to J4 |

**Routing plan** (what the placement was made for; the owner decides):
- **J1's signals leave on top.** Nothing sits on the top layer right under J1 (y 72.6–75.7), so SDA/SCL, TXD/RXD/DIR, PWR_OFF, PWR_BTN_N, BTN_LED and BATT_ALERT can run
  east on top and turn south into the free area above the IMU. The outer-row pins (8, 10, 16, 18) come out between inner-row pads (one 0.25 mm track per gap).
  This is the audit's lesson: last time a +5 V strip there forced every J1 signal onto the bottom and through the buck's ground.
- **+5V to the Pi:** L1 pad 2 → C19 → J9 pin 1 → up the 1.3 mm channel between H4 and J1 pin 1 → pins 2 and 4, poured on both layers in the channel (~2 mΩ).
  C15–C17 and TP3 sit on the same pour. A 0.4 mm track is enough for the small +5V loads (servo cluster, U2/R3, R26).
- **VSYS:** the bank pour on the pin-2 line from R7 pad 2, as before. The buck branch is a band (≥ 2.8 mm) along y ≈ 100.5–107 from R7 / J8 pin 2 (passing under
  J8 pin 3) to C6/C7 and C8/C9. It runs just below the IMU module, ~6–10 mm from the chip: one more reason for `GAME_ROTATION_VECTOR`.
- **VBAT / VSW:** pours F1 → TP1 → Q2 → R7, all within 10 mm.
- **Eyes and lidar** (6 signals from J1 pins 26–33, at the rear end of J1) **go west on the bottom** at y ≈ 74–77, just below the socket body. The lidar pair ends in R28/R29
  east of J9. The eye pairs pass above J9 pin 1 and run south on the bottom under J9's and J11's bodies (x 112–117, nothing else is there) into the eye connectors'
  pins from the west; R30–R33 hang on the same pins from the east.
- **Buck ground:** keep the bottom under U4, C8, C9 and C10 ground only (no signals), with vias at C8/C9's GND pads, the output caps' GND pads and around the back pad.
- **Rules (`QBi_PHAT.kicad_pro`, unchanged):** default 0.15 mm clearance and 0.25 mm tracks; net class *Power* (VBAT, VBAT_IN, VSW, VSYS) at 1.0 mm and *Power5V*
  (+5V_HAT, BUCK_SW) at 0.6 mm, assigned per net because patterns misbehave with `+5V_HAT`; minimum track 0.12 mm, minimum thermal spokes 1.
- **U4's exposed pad:** a 1.0 mm centre hole, 4 × 0.3 mm vias and an exposed back pad. Heat the back pad with the iron and feed solder into the hole, or use hot air.
- **Silkscreen:** references are 0.8 mm, clear of pads, the edge and footprint outlines (`silk3.py`). The servo-bank references sit inside each header's outline,
  below the pins. H1–H4 and J9 are hidden (J9's outline covers its whole body).
- **Scripts:** `tools/qbi_phat_layout/place3.py` (this placement), `silk3.py`, `render_place.py` (net-coloured placement picture with ratsnest). See its README.

## Layout notes
- **Height on top:** XT30PW-M is right-angle, the fuse holder is 5.8 mm and the SRP7028A inductor is 2.8 mm. The servo bank is vertical: 5.9 mm headers,
  but ~20 mm with plugs and the cable bend, so check the clearance above the HAT at the rear.
- **Bulk ceramics:** keep the 1206s away from the board edge, the mounting holes and the XT30, because flex cracking would short VSYS. Heat both pads evenly when hand soldering.
- **Hand soldering:** all passives use 0805/1206 `_HandSolder` footprints.

## Open items
- **PCB:** placed on the 65 × 56 outline (2026-11-15), **not routed**: the owner routes it (*Routing plan* under *PCB layout*). Then DRC, F8 if you like (it should only sync fields), and the fab outputs.
- **Eye displays:** check each module's pin order (GND VCC SCL SDA expected) before crimping the J10/J11 cables. QBi_Core: eyes process on i2c0/i2c3
  (`luma.oled`), add the two `i2c*-pi5` overlays to `config.txt`.
- **Fab outputs** (Gerbers, drill files, BOM, position files) into `released/` once DRC is clean.
- **J1 2×20 socket:** SparkFun PRT-16764 was chosen for 16 mm stacking. Check it on the real Pi 5 + cooler; use PRT-16763 if more clearance is needed.
- **Fuse holder:** check the Keystone 3549-2 footprint against a real part (it's drawn from the catalog). Check the fuse head (~5 mm past the edge) clears the frame.
- **Digi-Key:** upload `QBi_PHAT_digikey_bom.csv` to the BOM Manager and re-check stock. Buy the XT30PW-M from LCSC/Amazon.
- **QBi_Core:** point the lidar driver at `/dev/ttyAMA4` (460800) and add `dtoverlay=uart4-pi5`.
- **3D models:** complete (2026-11-15).
- **BNO085 module:** confirm the header pitch (2.54 mm) and the mounting-hole spacing (21 mm) against the real board.
- **Button harness:** wire it to the Marionette J4 pinout (1 = GND, 2 = LED−, 3 = LED+, 4 = switch) with **no resistor across the switch**. The ELE-E035 drawing doesn't
  match the Marionette board, and the owner says it is wrong.
- **Bring-up:** watch `~INT` (GPIO22) on a short press: low 32 ms after the press, high again on release (per the datasheet; D5 was removed).
- **Place the five parts added on 2026-11-16** after F8 (see `ROUTING.md` §6): R9/R10 next to U3 pins 10/9, R11/R12/C18 between U1 pin 7 and Q2 pin 4.
- **QBi_Core:** switch the IMU to `BNO_REPORT_GAME_ROTATION_VECTOR` unless absolute heading is needed.
- Confirm `gpio-poweroff` behaviour on the Pi 5 during bring-up. Fallback: drive GPIO27 from a systemd shutdown hook.
- QBi_Core: `BUS_DIRECTION_GPIO` changes from 4 to 17, try the kernel's RS-485 mode and lower `Return_Delay_Time`. Add an INA226 battery driver in place of the servo-voltage proxy (count charge in software).
  Add the button handler: time GPIO22, short = runstop toggle (broadcast torque-off, then blink GPIO23 at 1 Hz), hold 2 s = `systemctl poweroff`.
  Resume with sync-read → goal = present → torque on → `ramp_from_measured()`. It must own (or talk to the owner of) the servo serial port.

## Bill of materials
<details><summary>68 fitted parts on the board, R30–R33 and C25/C26 not fitted, F2 (fuse, BOM only), 5 test-point pads (generated 2026-11-11, eye displays added 2026-11-12, audit changes 2026-11-14, eye connectors = J3's part 2026-11-15, INA226 input resistors, Q2 gate network and the KILL-divider backstop 2026-11-16, parts as bought 2026-11-18)</summary>

| Qty | References | Value | Footprint | Manufacturer | MPN | Digi-Key |
|---:|---|---|---|---|---|---|
| 9 | C1, C4, C5, C10, C12, C18, C22, C23, C24 | 100n 50V | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | Samsung Electro-Mechanics | CL21B104KBCNNNC | 1276-1003-1-ND |
| 2 | C2, C3 | 1u 50V | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | Cal-Chip Electronics | GMC21X7R105K50NT | 4713-GMC21X7R105K50NTCT-ND |
| 9 | C6, C7, C8, C9, C15, C16, C17, C19, C27 | 22u 25V | `C_1206_3216Metric_Pad1.33x1.80mm_HandSolder` | Taiyo Yuden | TMK316BBJ226ML-T | 587-3246-1-ND |
| 1 | C13 | 2.7n C0G | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | YAGEO | CC0805JKNPO9BN272 | 311-4210-1-ND |
| 1 | C14 | 33p C0G | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | KEMET | C0805C330J5GACTU | 399-C0805C330J5GACTUCT-ND |
| 1 | D1 | SMBJ9.0CA | `D_SMB_Handsoldering` | Vishay General Semiconductor | SMBJ9.0CA-E3/5B | 112-SMBJ9.0CA-E3/5BCT-ND |
| 1 | D4 | BAT54S | `SOT-23` | onsemi | BAT54SLT1G | BAT54SLT1GOSCT-ND |
| 1 | F1 | 10A MINI holder | `Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal` | Keystone Electronics | 3549-2 | 36-3549-2-ND |
| 1 | F2 | 10A MINI fuse (BOM only, goes in F1) | (none) | Littelfuse | 0297010.WXNV | F991-ND |
| 1 | J1 | RPi5_GPIO | `PinSocket_2x20_P2.54mm_Vertical` | SparkFun Electronics | PRT-16764 | 1568-16764-ND |
| 1 | J2 | XT30PW-M (BATTERY) | `AMASS_XT30PW-M_1x02_P2.50mm_Horizontal` | AMASS | XT30PW-M | not at Digi-Key (LCSC / Amazon) |
| 3 | J3, J10, J11 | RUNSTOP_BTN, EYE_L, EYE_R | `JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal` | JST Sales America | S4B-PH-K-S(LF)(SN) | 455-1721-ND |
| 5 | J4, J5, J6, J7, J8 | SERVO1-5 | `QBi_footprints:Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical` | Molex | 0022035035 | 900-0022035035-ND |
| 1 | J9 | LIDAR | `JST_XH_S5B-XH-A_1x05_P2.50mm_Horizontal` | JST Sales America | S5B-XH-A | 455-S5B-XH-A-ND |
| 1 | L1 | 3.3u | `L_Bourns_SRP7028A_7.3x6.6mm` | Bourns | SRP7028A-3R3M | SRP7028A-3R3MCT-ND |
| 1 | Q2 | AO4407A | `SOIC-8_3.9x4.9mm_P1.27mm` | Alpha & Omega Semiconductor | AO4407A | 785-1022-1-ND |
| 2 | Q3, Q7 | 2N7002 | `SOT-23` | onsemi | 2N7002LT1G | 2N7002LT1GOSCT-ND |
| 6 | R2, R8, R11, R24, R25, R27 | 10k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0710KL | 311-10.0KCRCT-ND |
| 3 | R4, R12, R22 | 100k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-07100KL | 311-100KCRCT-ND |
| 1 | R6 | 20k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | Stackpole Electronics | RMCF0805FT20K0 | RMCF0805FT20K0CT-ND |
| 1 | R7 | 2m 2W | `QBi_footprints:R_Rohm_PMR100_2512_HandSolder` | Rohm Semiconductor | PMR100HZPFV2L00 | RHM.002AUCT-ND |
| 2 | R9, R10 | 10 | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0710RL | 311-10.0CRCT-ND |
| 1 | R13 | 174k (U4 RT, 575 kHz) | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-07174KL | 311-174KCRCT-ND |
| 2 | R5, R15 | 120k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-07120KL | 311-120KCRCT-ND |
| 1 | R16 | 22.1k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0722K1L | 311-22.1KCRCT-ND |
| 1 | R17 | 15k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0715KL | 311-15.0KCRCT-ND |
| 1 | R23 | 33 | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0733RL | 311-33.0CRCT-ND |
| 3 | R26, R28, R29 | 470 | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | Stackpole Electronics | RMCF0805FT470R | RMCF0805FT470RCT-ND |
| 4 | R30, R31, R32, R33 | 2.2k (not fitted) | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-072K2L | 311-2.20KCRCT-ND |
| 1 | U1 | LTC2955CTS8-2 | `TSOT-23-8` | Analog Devices | LTC2955CTS8-2#TRMPBF | 505-LTC2955CTS8-2#TRMPBFCT-ND |
| 1 | U3 | INA226 | `TSSOP-10_3x3mm_P0.5mm` | Texas Instruments | INA226AIDGSR | 296-29034-1-ND |
| 1 | U4 | AP64500SP-13 | `SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias` | Diodes Incorporated | AP64500SP-13 | 31-AP64500SP-13CT-ND |
| 1 | U7 | BNO085 module | `BNO085_Module_10pin_P2.54mm` | generic (owner-supplied, as V1) | GY-BNO08x 10-pin module | not at Digi-Key |
| 2 | U8, U9 | NXU0101GWH | `SOT-363_SC-70-6` | Nexperia | NXU0101GWH | 1727-NXU0101GWHCT-ND |
</details>
