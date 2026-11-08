# QBi_PHAT — Raspberry Pi 5 Power HAT (V2)

V2 of [QBi_RPi5_Hat](../QBi_RPi5_Hat). Same outline (66.5 × 56 mm, Ø18 mm cutout, 3× M2.5 holes), all 40 GPIO pins,
5 servo connectors on a 5 V half-duplex bus, 5 V/5 A buck on board, momentary power button, battery monitor.

**Status:** schematic complete. ERC is clean (0 errors, 0 warnings) and the netlist was checked net by net against the design table.
The PCB has the outline, mounting holes (H1–H3, board-only) and a `User.Drawings` marker for V1's J1 position only.
**Next step:** in the PCB editor, *Tools → Update PCB from Schematic* (F8), then place and route.

## Files
| File | Contents |
|---|---|
| `QBi_PHAT.kicad_sch` | Root: summary, GPIO map, `config.txt` lines, sheet symbols |
| `power.kicad_sch` | Battery input, 10 A fuse, reverse-polarity FET, LTC2955-2 button controller, main switch, INA228 monitor, UV backstop, TVS, servo power switch |
| `regulator_5v.kicad_sch` | AP64501 5 V/5 A buck, LTC4412 ideal diode to the Pi |
| `pi_interface.kicad_sch` | 40-pin GPIO socket, HAT+ ID EEPROM, BNO085 breakout |
| `servo_bus.kicad_sch` | NXU0101 TX/RX, bus protection, 5× Mini-SPOX, bulk caps, test points |
| `QBi_PHAT.kicad_pcb` | 2 layers, 1.6 mm, 1 oz copper; outline + holes only |
| `../../libraries/symbols/QBi_symbols.kicad_sym` | New custom symbols: NXU0101, LTC2955-2, AP64501, AO4407A |

## What changed from V1, and why
QBi_Core's notes (CLAUDE.md "Known issues") show where V1 fell short:
- **Servo replies never reached the Pi.** The 1k/2k RX divider loaded the servos' ~3 V replies down under the Pi 5's input threshold. V2 receives through an
  **NXU0101 powered at 3V3**. Its input tolerates 5.5 V on any supply and switches at ≤1.92 V (datasheet, VCCA = 3.0 V), so the ~3 V replies read with about 1 V of margin.
- **Bus direction was switched from Python** on GPIO4, which needed a 500 µs servo reply delay. V2's TX driver is an **NXU0101 (3V3 → 5 V push-pull, 3-state)**
  with OE on **GPIO17 = UART0 RTS**. The kernel's RS-485 mode can time the turnaround. Until then, the existing `GpioDirection` code works by setting
  `BUS_DIRECTION_GPIO = 17`. GPIO4 is left unconnected, so V1-era scripts that toggle it do nothing.
- **No battery sense line.** V2 adds an **INA228** (I²C1 @ 0x40, 2 mΩ shunt) that measures pack voltage, current and accumulated charge.
- **External UBEC** → on-board **AP64501** buck plus an **LTC4412** ideal diode, so the Pi's own USB-C can be plugged in at the same time (HAT back-powering rule).

## Power button (LTC2955-2)
- Battery plugged in → stays **off** (ON pin tied low).
- Press → `~EN` pulls the main P-FET gate low → board on.
- Press while on → `~INT` → GPIO22 (`gpio-shutdown`) → clean shutdown → GPIO27 (`gpio-poweroff`) pulls `KILL` low through Q3 → off.
- Low battery: the Pi reads the INA228, shuts down and pulls `KILL` the same way. **Backstop:** U2 (TPS3808) pulls `KILL` low if VSYS < ~5.95 V, filtered over about 0.1 s.
- Hold ~5 s → forced off (C2 on TMR).
- `KILL` is ignored for ~0.3–0.7 s after turn-on. R3 holds it high, because the Pi takes longer than that to boot.

## GPIO map
| GPIO | Pin | Use |
|---|---|---|
| 2 / 3 | 3 / 5 | I²C1: INA228 (0x40), BNO085 (0x4B) |
| 0 / 1 | 27 / 28 | HAT+ ID EEPROM |
| 14 / 15 | 8 / 10 | Servo bus TX / RX (UART0) |
| 17 | 11 | Servo bus direction (UART0 RTS) |
| 22 | 15 | Power-button interrupt (input, active low) |
| 27 | 13 | Power off (output, high = cut power) |
| 23 | 16 | Servo power enable (output, high = on; pulled low at boot) |
| 24 | 18 | INA228 alert (input, active low) |
| 4, 5, 16 | 7, 29, 36 | Unconnected (UART2 stays free for the RPLidar C1; GPIO16 = UART0 CTS) |

## `config.txt`
```
dtoverlay=uart0-pi5,ctsrts
dtoverlay=gpio-shutdown,gpio_pin=22,active_low=1,gpio_pull=up
dtoverlay=gpio-poweroff,gpiopin=27
usb_max_current_enable=1
```
`usb_max_current_enable=1` matters because a Pi 5 powered through the GPIO header limits USB to 600 mA in total (lidar + speaker + gamepad dongle).

## Placement and layout notes
- **Top:** connectors (XT30, 5× Mini-SPOX, JST-PH button), BNO085 breakout, fuse holder, buck IC + inductor, P-FETs, TVS, tantalums, button.
- **Bottom (as needed):** small passives and small ICs (NXU0101, LTC2955, LTC4412, TPS3808, INA228, EEPROM, 2N7002, BAT54S).
  The bottom faces the Pi: stay clear of the Pi 5 cooler and the Ø18 mm cutout zone, and keep parts ≤1.8 mm tall.
- Low height on top: XT30PW-M and Mini-SPOX are right-angle, the fuse block is 3.8 mm, XAL7030 is 3.1 mm, tantalums are 3.1 mm.
- **Two layers:** ground pour on the bottom. Keep the AP64501 loop (C8/C9 → U4 → L1 → C15–C17) tight with stitching vias. Pour the battery/servo path
  on both layers and size it for the 10 A fuse. Use Kelvin traces from R7 to U3. Run SERVO_DATA next to ground. Keep the IMU away from L1.
- **Hand soldering:** 0805/1206 `_HandSolder` footprints. U4's exposed pad uses the `_ThermalVias` footprint: solder it from the back with an iron, or use hot air.

## Open items
- 4th mounting hole at (115, 70.5)? V1 had three.
- Battery pack plug → XT30 (re-terminate or use an adapter if the pack has a different connector).
- Confirm `gpio-poweroff` behaviour on the Pi 5 during bring-up. Fallback: drive GPIO27 from a systemd shutdown hook.
- QBi_Core: `BUS_DIRECTION_GPIO` changes from 4 to 17, try the kernel's RS-485 mode and lower `Return_Delay_Time`. Add an INA228 battery driver in place of the servo-voltage proxy, and add the servo-power enable to the safety monitor.

## Bill of materials
<details><summary>90 parts (generated from the netlist)</summary>

| Qty | References | Value | Footprint | MPN |
|---:|---|---|---|---|
| 2 | C1, C10 | 100n 50V | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` |  |
| 2 | C2, C3 | 1u | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` |  |
| 8 | C4, C5, C12, C18, C20, C22, C23, C24 | 100n | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` |  |
| 3 | C6, C25, C26 | 100u 16V | `CP_EIA-7343-31_Kemet-D_HandSolder` | T520D107M016ATE070 |
| 3 | C7, C8, C9 | 10u 25V | `C_1206_3216Metric_Pad1.33x1.80mm_HandSolder` |  |
| 1 | C11 | 10n | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` |  |
| 1 | C13 | 2.7n | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` |  |
| 1 | C14 | 33p | `C_0805_2012Metric_Pad1.18x1.45mm_HandSolder` |  |
| 4 | C15, C16, C17, C19 | 22u 10V | `C_1206_3216Metric_Pad1.33x1.80mm_HandSolder` |  |
| 1 | C21 | 10u | `C_1206_3216Metric_Pad1.33x1.80mm_HandSolder` |  |
| 1 | D1 | SMBJ9.0CA | `D_SMB_Handsoldering` | SMBJ9.0CA |
| 1 | D2 | SERVO (green) | `LED_0805_2012Metric_Pad1.15x1.40mm_HandSolder` |  |
| 1 | D3 | 5V (green) | `LED_0805_2012Metric_Pad1.15x1.40mm_HandSolder` |  |
| 1 | D4 | BAT54S | `SOT-23` | BAT54S,215 |
| 1 | F1 | 10A | `Fuseholder_Littelfuse_Nano2_154x` | 0154010.DR |
| 1 | J1 | RPi5_GPIO | `PinSocket_2x20_P2.54mm_Vertical` |  |
| 1 | J2 | XT30PW-M (BATTERY) | `AMASS_XT30PW-M_1x02_P2.50mm_Horizontal` | XT30PW-M |
| 1 | J3 | EXT_PWR_BTN | `JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal` | S2B-PH-K-S |
| 1 | J4 | SERVO1 | `CONN_22057035_MOL` | 22-05-7035 |
| 1 | J5 | SERVO2 | `CONN_22057035_MOL` | 22-05-7035 |
| 1 | J6 | SERVO3 | `CONN_22057035_MOL` | 22-05-7035 |
| 1 | J7 | SERVO4 | `CONN_22057035_MOL` | 22-05-7035 |
| 1 | J8 | SERVO5 | `CONN_22057035_MOL` | 22-05-7035 |
| 1 | JP1 | WRITE_EN | `SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm` |  |
| 1 | L1 | 3.3u (XAL7030-332) | `L_Coilcraft_XAL7030-332` | XAL7030-332MEB |
| 4 | Q1, Q2, Q4, Q6 | AO4407A | `SOIC-8_3.9x4.9mm_P1.27mm` | AO4407A |
| 2 | Q3, Q5 | 2N7002 | `SOT-23` | 2N7002,215 |
| 8 | R1, R3, R4, R6, R9, R11, R13, R22 | 100k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` |  |
| 4 | R2, R8, R21, R25 | 10k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` |  |
| 1 | R5 | 1.37M | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` |  |
| 1 | R7 | 2m 1W | `R_2512_6332Metric_Pad1.40x3.35mm_HandSolder` | WSL2512R0020FEA |
| 3 | R10, R18, R24 | 1k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` |  |
| 1 | R12 | 3.3k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` |  |
| 1 | R14 | 24.9k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` |  |
| 1 | R15 | 120k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` |  |
| 1 | R16 | 22.1k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` |  |
| 1 | R17 | 15.8k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` |  |
| 2 | R19, R20 | 3.9k | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` |  |
| 1 | R23 | 33 | `R_0805_2012Metric_Pad1.20x1.40mm_HandSolder` |  |
| 1 | SW1 | PWR (TS-1187A) | `SW_Push_1P1T_XKB_TS-1187A` | TS-1187A-B-A-B |
| 1 | TP1 | VBAT | `TestPoint_Pad_D1.5mm` |  |
| 1 | TP2 | VSYS | `TestPoint_Pad_D1.5mm` |  |
| 1 | TP3 | +5V_HAT | `TestPoint_Pad_D1.5mm` |  |
| 1 | TP4 | GND | `TestPoint_Pad_D1.5mm` |  |
| 1 | TP5 | SERVO_DATA | `TestPoint_Pad_D1.5mm` |  |
| 1 | TP6 | PI_TXD | `TestPoint_Pad_D1.5mm` |  |
| 1 | TP7 | PI_RXD | `TestPoint_Pad_D1.5mm` |  |
| 1 | TP8 | BUS_DIR | `TestPoint_Pad_D1.5mm` |  |
| 1 | U1 | LTC2955ITS8-2 | `TSOT-23-8` | LTC2955ITS8-2#TRMPBF |
| 1 | U2 | TPS3808G01DBV | `SOT-23-6` | TPS3808G01DBVR |
| 1 | U3 | INA228 | `TSSOP-10_3x3mm_P0.5mm` | INA228AIDGSR |
| 1 | U4 | AP64501SP-13 | `SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias` | AP64501SP-13 |
| 1 | U5 | LTC4412ES6 | `TSOT-23-6` | LTC4412ES6#TRMPBF |
| 1 | U6 | 24LC32A | `SOIC-8_3.9x4.9mm_P1.27mm` | 24LC32A-I/SN |
| 1 | U7 | BNO085 breakout | `IMU_BNO085_ref` | Adafruit 4754 |
| 2 | U8, U9 | NXU0101GWH | `SOT-363_SC-70-6` | NXU0101GWH |

</details>
