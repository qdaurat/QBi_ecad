# QBi_PHAT — Raspberry Pi 5 Power HAT (V2)

V2 of [QBi_RPi5_Hat](../QBi_RPi5_Hat). Same outline (66.5 × 56 mm, Ø18 mm cutout, 3× M2.5 holes), all 40 GPIO pins,
5 servo connectors on a 5 V half-duplex bus, 5 V/5 A buck on board, illuminated runstop/power button, battery monitor.

**Status (2026-11-09):** schematic revised after two owner reviews, merged into two sheets, and every part sourced from Digi-Key with a checked footprint
(see *Parts, footprints and 3D models*). ERC is clean (0 errors, 0 warnings). 72 parts (D5 not fitted), 34 nets, 27 pins left unconnected on purpose.
The PCB has the outline, mounting holes (H1–H3, board-only) and a `User.Drawings` marker for V1's J1 position only.
**Next step:** in the PCB editor, *Tools → Update PCB from Schematic* (F8), then place and route.

## Files
| File | Contents |
|---|---|
| `QBi_PHAT.kicad_sch` | Root: summary, GPIO map, `config.txt` lines, sheet symbols |
| `power.kicad_sch` | Sheet "Power + 5V" (A2): battery input, 10 A fuse, LTC2955-2 button controller, runstop/power button connector + LED driver, main switch, INA226 monitor, UV backstop, TVS, AP64501 5 V/5 A buck |
| `pi_servo.kicad_sch` | Sheet "Pi + Servo Bus" (A2): 40-pin GPIO socket, BNO085 module, NXU0101 TX/RX, bus protection, 5× Mini-SPOX on VSYS, bulk caps, test points |
| `QBi_PHAT_digikey_bom.csv` | Digi-Key BOM Manager upload (one board, Digi-Key parts only) |
| `QBi_PHAT.kicad_pcb` | 2 layers, 1.6 mm, 1 oz copper; outline + holes only |
| `../../libraries/symbols/QBi_symbols.kicad_sym` | New custom symbols: NXU0101, LTC2955-2, AP64501, AO4407A |
| `../../libraries/footprints/QBi_footprints.pretty` | Project footprints: stock copies pointing at local 3D models (fuse block, XT30, SRP7028A, AP64501 SO-8EP) and the BNO085 module |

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
| 0, 1, 4, 5, 16 | 27, 28, 7, 29, 36 | Unconnected (no ID EEPROM; UART2 stays free for the RPLidar C1; GPIO16 = UART0 CTS) |

## `config.txt`
```
dtoverlay=uart0-pi5,ctsrts
dtoverlay=gpio-poweroff,gpiopin=27
gpio=23=op,dh
usb_max_current_enable=1
```
No `gpio-shutdown` overlay: QBi software reads GPIO22 and decides between runstop and shutdown. `gpio=23=op,dh` drives the button LED on early in boot.
`usb_max_current_enable=1` matters because a Pi 5 powered through the GPIO header limits USB to 600 mA in total (lidar + speaker + gamepad dongle).

## Parts, footprints and 3D models (Digi-Key, 2026-11-09)
Every part except three is chosen from Digi-Key with **In Stock + Normally Stocking**. Stock was read from Digi-Key's pages through web search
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
- **Not from Digi-Key:** J2 XT30PW-M (Amass; buy from LCSC or Amazon), U7 BNO085 module (owner already has it), J1 2×20 socket (part not chosen yet, see open items).
- **Fields:** every symbol has `Manufacturer`, `MPN` and `DigiKey` fields; test points are excluded from the BOM.

**Footprints:** all 72 checked by script: each footprint exists, every symbol pin has a pad with the same number, and the XT30's "+" pad is J2 pin 2.
- J1 now uses KiCad's stock `PinSocket_2x20_P2.54mm_Vertical` (pad-for-pad identical to V1's copy, and its 3D model resolves).
- U7 uses the new `QBi_footprints:BNO085_Module_10pin_P2.54mm`: V1's footprint had the header at **2.50 mm pitch**; it is now 2.54 mm. Check the module's
  mounting holes (21 mm apart) against the real board.
- F1, J2, L1, U4 use copies in `QBi_footprints` whose only change is the 3D model path.

**3D models:** stock models resolve for everything except the files below, which go in `libraries/3dmodels/` under these names
(see that folder's README): `Littelfuse_0154_OMNI-BLOK.step`, `AMASS_XT30PW-M.step`, `Bourns_SRP7028A.step`, `022057035.stp` (Molex),
`QBi_V0_A_IMU_BNO085.STEP` (V1's model, on the T7 drive). Downloaded models usually need an offset/rotation tweak in the footprint editor.

## Placement and layout notes
- **Top:** connectors (XT30, 5× Mini-SPOX, JST-PH 4-pin runstop button), BNO085 breakout, fuse holder, buck IC + inductor, main P-FET, TVS.
- **Bottom (as needed):** small passives and small ICs (NXU0101, LTC2955, TPS3808, INA226, 2N7002 ×2, BAT54S, D5's footprint). The 22 µF 1206 caps are ~1.6 mm tall, so they fit either side.
  The bottom faces the Pi: stay clear of the Pi 5 cooler and the Ø18 mm cutout zone, and keep parts ≤1.8 mm tall.
- Low height on top: XT30PW-M and Mini-SPOX are right-angle, the fuse block is 3.8 mm, the SRP7028A inductor is 2.8 mm.
- **Bulk ceramics:** spread C25/C26 along the servo connectors and C6/C7 near Q2/R7. Keep the 1206s away from the board edge, mounting holes and the XT30
  (flex cracking shorts VSYS), and heat both pads evenly when hand soldering. Put C19 near the Pi header.
- **Two layers:** ground pour on the bottom. Keep the AP64501 loop (C8/C9 → U4 → L1 → C15–C17) tight with stitching vias. Pour the battery/servo path
  on both layers and size it for the 10 A fuse. Use Kelvin traces from R7 to U3. Run SERVO_DATA next to ground. Keep the IMU away from L1.
- **Hand soldering:** 0805/1206 `_HandSolder` footprints. U4's exposed pad uses the `_ThermalVias` footprint: solder it from the back with an iron, or use hot air.

## Open items
- 4th mounting hole at (115, 70.5)? V1 had three.
- **J1 2×20 socket:** pick the part to match V1's stack height over the Pi 5 + cooler (V1 doesn't record it).
- **Digi-Key:** upload `QBi_PHAT_digikey_bom.csv` to the BOM Manager and re-check stock; buy the XT30PW-M from LCSC/Amazon.
- **3D models:** add the five STEP files listed above.
- **BNO085 module:** confirm the header pitch (2.54 mm) and the mounting-hole spacing (21 mm) against the real board.
- **Button harness:** wire it to the Marionette J4 pinout (1 = GND, 2 = LED−, 3 = LED+, 4 = switch) with **no resistor across the switch**. The ELE-E035 drawing doesn't
  match the Marionette board, and the owner says it is wrong.
- **Bring-up:** confirm that `~INT` (GPIO22) goes back high when the button is released after a short press. If it stays low, fit D5 and use GPIO25.
- Confirm `gpio-poweroff` behaviour on the Pi 5 during bring-up. Fallback: drive GPIO27 from a systemd shutdown hook.
- QBi_Core: `BUS_DIRECTION_GPIO` changes from 4 to 17, try the kernel's RS-485 mode and lower `Return_Delay_Time`. Add an INA226 battery driver in place of the servo-voltage proxy (count charge in software).
  Add the button handler: time GPIO22, short = runstop toggle (broadcast torque-off, then blink GPIO23 at 1 Hz), hold 2 s = `systemctl poweroff`.
  Resume with sync-read → goal = present → torque on → `ramp_from_measured()`. It must own (or talk to the owner of) the servo serial port.

## Bill of materials
<details><summary>72 parts: 63 fitted, D5 not fitted, 8 test-point pads (generated from the schematic)</summary>

| Qty | References | Value | Footprint | Manufacturer | MPN | Digi-Key |
|---:|---|---|---|---|---|---|
| 9 | C1, C4, C5, C10, C11, C12, C22, C23, C24 | 100n 50V | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | Samsung Electro-Mechanics | CL21B104KBCNNNC |  |
| 2 | C2, C3 | 1u 50V | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | KEMET | C0805C105K5RACTU |  |
| 10 | C6, C7, C8, C9, C15, C16, C17, C19, C25, C26 | 22u 25V | `C_1206_3216Metric_Pad1.33x1.80mm_HandSolder` | YAGEO | CC1206MKX5R8BB226 |  |
| 1 | C13 | 2.7n C0G | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | YAGEO | CC0805JKNPO9BN272 |  |
| 1 | C14 | 33p C0G | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` | KEMET | C0805C330J5GACTU |  |
| 1 | D1 | SMBJ9.0CA | `D_SMB_Handsoldering` | Vishay General Semiconductor | SMBJ9.0CA-E3/5B |  |
| 2 | D4, D5 | BAT54S | `SOT-23` | Diodes Incorporated | BAT54S-7-F | BAT54S-FDICT-ND |
| 1 | F1 | 10A | `Fuseholder_Littelfuse_Nano2_154x` | Littelfuse | 0154010.DR | F1251CT-ND |
| 1 | J1 | RPi5_GPIO | `PinSocket_2x20_P2.54mm_Vertical` |  |  |  |
| 1 | J2 | XT30PW-M (BATTERY) | `AMASS_XT30PW-M_1x02_P2.50mm_Horizontal` | AMASS | XT30PW-M | not at Digi-Key (LCSC / Amazon) |
| 1 | J3 | RUNSTOP_BTN | `JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal` | JST Sales America | S4B-PH-K-S(LF)(SN) | 455-1721-ND |
| 5 | J4, J5, J6, J7, J8 | SERVO1–5 | `CONN_22057035_MOL` | Molex | 0022057035 | WM18901-ND |
| 1 | L1 | 3.3u (SRP7028A-3R3M) | `L_Bourns_SRP7028A_7.3x6.6mm` | Bourns | SRP7028A-3R3M |  |
| 1 | Q2 | AO4407A | `SOIC-8_3.9x4.9mm_P1.27mm` | Alpha & Omega Semiconductor | AO4407A | 785-1022-1-ND |
| 2 | Q3, Q7 | 2N7002 | `SOT-23` | onsemi | 2N7002LT1G |  |
| 5 | R2, R8, R24, R25, R27 | 10k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0710KL |  |
| 5 | R3, R4, R6, R13, R22 | 100k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-07100KL |  |
| 1 | R5 | 1.3M | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | Panasonic | ERJ-6ENF1304V |  |
| 1 | R7 | 2m 2W | `R_2512_6332Metric_Pad1.40x3.35mm_HandSolder` | Vishay Dale | WSL25122L000FEA18 |  |
| 1 | R14 | 24.9k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0724K9L |  |
| 1 | R15 | 120k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-07120KL | 311-120KCRCT-ND |
| 1 | R16 | 22.1k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0722K1L | 311-22.1KCRCT-ND |
| 1 | R17 | 15k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0715KL | 311-15.0KCRCT-ND |
| 1 | R23 | 33 | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | YAGEO | RC0805FR-0733RL |  |
| 1 | R26 | 470 | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` | Stackpole Electronics | RMCF0805FT470R |  |
| 1 | U1 | LTC2955ITS8-2 | `TSOT-23-8` | Analog Devices | LTC2955ITS8-2#TRMPBF |  |
| 1 | U2 | TPS3808G01-Q1 | `SOT-23-6` | Texas Instruments | TPS3808G01QDBVRQ1 | 296-24775-1-ND |
| 1 | U3 | INA226 | `TSSOP-10_3x3mm_P0.5mm` | Texas Instruments | INA226AIDGSR | 296-29034-1-ND |
| 1 | U4 | AP64501SP-13 | `SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias` | Diodes Incorporated | AP64501SP-13 |  |
| 1 | U7 | BNO085 module | `BNO085_Module_10pin_P2.54mm` | generic (owner-supplied, as V1) | GY-BNO08x 10-pin module | not at Digi-Key |
| 2 | U8, U9 | NXU0101GWH | `SOT-363_SC-70-6` | Nexperia | NXU0101GWH |  |
</details>
