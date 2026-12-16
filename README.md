# QBi_PHAT — Raspberry Pi 5 power HAT for the QBi robot

QBi_PHAT is the power and interface board of **QBi**, a 12-servo quadruped robot
that walks around, finds people with its camera, follows them and barks. The board
plugs onto a **Raspberry Pi 5** like any HAT. It takes power from the robot's
battery and feeds the Pi, the servos and the sensors, and it holds every connector the robot needs.

QBi is split into four repositories, all linked from
[QBi-the-barking-quadruped-robot](https://github.com/qdaurat/QBi-the-barking-quadruped-robot):
this board, the mechanics ([QBi_cad](https://github.com/qdaurat/QBi_cad)), the
software ([QBi_Core](https://github.com/qdaurat/QBi_Core)) and the app
([QBi_app](https://github.com/qdaurat/QBi_app)).

Designed in **KiCad 10**, 2 layers, 65 × 56 mm (the standard HAT size), and meant
to be **soldered by hand**: 0805/1206 passives and leaded IC packages only.

| | |
|---|---|
| Battery | 2S LiPo, 6.0–8.4 V, on an XT30 |
| Pi supply | 5.14 V, up to 5 A, from an on-board buck converter into the Pi's 5 V pins |
| Servos | 5 connectors on one half-duplex 5 V serial bus (Feetech STS3215, or any servo using the same protocol): one per leg, plus a spare for a fifth chain |
| Version | **V0, board rev 11.17** (printed on the board), working: every bring-up check passed |

## What the board does

- **Battery input and protection**: keyed XT30, a 10 A replaceable MINI blade fuse,
  a TVS diode on the servo supply.
- **On/off and runstop button**: one illuminated button on J3, run by an LTC2955
  controller and the Pi.
  - **Press** to turn the robot on.
  - **Short press** while running: the servos go limp (runstop), and the LED blinks.
    Press again to resume.
  - **Hold 2 s**: clean shutdown.
  - **Hold about 5 s**: hard power-off in hardware, whatever the software is doing.
- **Low-battery cut-off**: the board turns itself off below about 5.6 V, even if the
  Pi has hung.
- **Battery monitor**: an INA226 (I²C 0x40) measures pack voltage and current through
  a 2 mΩ shunt.
- **5 V for the Pi**: an AP64500 buck converter feeds the Pi straight through its header.
- **Servo bus**: two NXU0101 translators turn the Pi's 3.3 V UART into the servos'
  5 V half-duplex bus. GPIO17 sets the direction. The receive side switches low
  enough to read the servos' weak ~3 V replies. Five servo connectors (J4–J8):
  the robot uses four, one daisy chain per leg. The fifth is free for another
  chain, for example a 6-DOF arm mounted on the robot's back.
- **IMU**: a 10-pin BNO085 module (I²C 0x4B) on the robot's centre line.
- **Lidar connector (not used in this release)**: J9 is ready for a 2D lidar such as
  the RPLidar C1, on the Pi's UART4 and powered from the 5 V rail. The current
  build has no lidar fitted.
- **Eyes**: two connectors for 0.96" SSD1306 OLED displays, each on its own I²C bus.

> **Two warnings before you plug anything in**
> - **There is no reverse-polarity protection.** The XT30 is keyed. Don't defeat it.
> - **Never plug the Pi's own USB-C supply in while the HAT is fitted.** The two
>   supplies fight on the 5 V rail, and USB-C would back-feed the servo rail.

## What's in this repository

```
KiCAD_design_files/   the KiCad project: schematic (3 sheets), PCB layout, design rules, board 3D model (STEP)
KiCAD_libraries/      custom symbols, footprints and 3D models the project uses
Datasheets/           datasheets for the main parts
BOM/                  bill of materials: priced spreadsheet + a Digi-Key upload file
Released/             manufacturing files for V0 11.17: Gerbers, drill, schematic, layout, positions, 3D model
Guides/               the design guide and the bring-up guide (PDF), and the sources that build them
```

## Understand the board

Start with **[Guides/QBi_PHAT_design_guide.pdf](Guides/QBi_PHAT_design_guide.pdf)**.
It's written for someone learning electronics: every block, what each part is for,
and the arithmetic behind each value. It also has the full GPIO map. Then open the
schematic
([QBi_PHAT_V0_11.17_schematic.pdf](Released/QBi_PHAT_V0_11.17/QBi_PHAT_V0_11.17_schematic.pdf)):
sheet 1 is an overview, sheet 2 is power, sheet 3 is the Pi and the servo bus.

| GPIO (pin) | Use |
|---|---|
| 2, 3 (3, 5) | I²C1: INA226 (0x40), BNO085 (0x4B) |
| 14, 15 (8, 10) | Servo bus TX / RX (UART0, `/dev/ttyAMA0`) |
| 17 (11) | Servo bus direction (high = Pi transmits) |
| 22 (15) | Button interrupt (input, active low) |
| 23 (16) | Button LED (output, low = off) |
| 24 (18) | INA226 alert (input, active low) |
| 27 (13) | Power off (output, high = cut power) |
| 12, 13 (32, 33) | Lidar connector J9, unused in this release (UART4, `/dev/ttyAMA4`) |
| 0, 1 (27, 28) | Left eye display (I²C0) |
| 6, 7 (31, 26) | Right eye display (I²C3) |

## Get the parts

- **[BOM/QBi_PHAT_V0_BOM.xlsx](BOM/QBi_PHAT_V0_BOM.xlsx)**: every part with its
  manufacturer number, supplier, link and price. One board comes to about **$73**
  at quantity-1 prices, PCB, XT30 and BNO085 module included. Everything that
  plugs into the board (servos, battery, displays, button) is in the robot's
  BOM in [QBi_cad](https://github.com/qdaurat/QBi_cad), and the cable drawings
  will be added there in January 2027.
- **Digi-Key**: upload **[BOM/QBi_PHAT_digikey_bom.csv](BOM/QBi_PHAT_digikey_bom.csv)**
  to Digi-Key's [BOM Manager](https://www.digikey.com/bom). It matches every line by
  part number and shows live price and stock.
- **Not at Digi-Key**: the XT30PW-M battery connector (J2) and the BNO085 module (U7).
  Buy them from Amazon or LCSC.
- **PCB**: upload
  [QBi_PHAT_V0_11.17_gerbers_oshpark.zip](Released/QBi_PHAT_V0_11.17/QBi_PHAT_V0_11.17_gerbers_oshpark.zip)
  to [OSH Park](https://oshpark.com) (3 boards for about $28), or to any other fab
  that takes Gerbers. Settings: 2 layers, 1.6 mm, 1 oz copper.
- **Not fitted**: C25, C26 and R30–R33 have pads but stay empty unless a guide says otherwise.

## Build and bring it up

Follow **[Guides/QBi_PHAT_bringup_guide.pdf](Guides/QBi_PHAT_bringup_guide.pdf)**.
It needs only a multimeter and a current-limited bench supply, and goes stage by stage:

- **A–B** visual and unpowered checks (shorts, diode tests, fine-pitch pins).
- **C** first power on the bench supply, without the Pi.
- **D** the hardware off paths: 5 s hold and low-battery cut-off.
- **E** with the Pi: I²C devices, button, LED, servo-bus direction.
- **F** servos and eyes (and the lidar connector, if you fit one).
- **G** on the battery.

Each stage only adds power or parts once the one before has passed. Numbered probe
points are marked on board maps in the guide.

Hand-soldering tips:

- Solder the SMD parts on the bottom first.
- Feed solder into the hole under U4's exposed pad from the back.
- Trim J1's long tails flush on the top side.
- The board sits 16 mm above the Pi on M2.5 standoffs.

The Pi needs these lines in `/boot/firmware/config.txt`:

```
dtoverlay=uart0-pi5          # servo bus. NOT ",ctsrts": GPIO17 must stay a GPIO
dtoverlay=uart4-pi5          # lidar connector J9 on GPIO12/13 (only if you fit a lidar)
dtoverlay=gpio-poweroff,gpiopin=27
gpio=23=op,dh                # button LED on early in boot
usb_max_current_enable=1
dtoverlay=i2c0-pi5,baudrate=400000   # left eye
dtoverlay=i2c3-pi5,baudrate=400000   # right eye
dtparam=i2c_arm_baudrate=400000
```

Also, take any serial console off `/dev/ttyAMA0`. If `dtparam=spi=on` is set
(Ubuntu sets it), comment it out: SPI0 claims GPIO7, the right eye's clock line.

The robot's software, which drives the bus direction, the button and the battery
monitor, is in [QBi_Core](https://github.com/qdaurat/QBi_Core).

## Modify the design

1. Install **KiCad 10** (the files don't open in KiCad 9 or older).
2. Open `KiCAD_design_files/QBi_PHAT.kicad_pro`. The custom libraries load by
   themselves, through `fp-lib-table` and `sym-lib-table` paths relative to the
   project (`${KIPRJMOD}/../KiCAD_libraries`). Keep the two folders side by side.
3. **New parts**: use KiCad's stock symbols and footprints where you can. Custom
   symbols go in `KiCAD_libraries/symbols/QBi_symbols.kicad_sym`, footprints in
   `KiCAD_libraries/footprints/`, and STEP models in `KiCAD_libraries/3dmodels/`
   (its README has the alignment values).
4. **Keep these net names**: `VBAT`, `VBAT_IN`, `VSW`, `VSYS`, `+5V_HAT`, `BUCK_SW`.
   The wide-track net classes are assigned by name, so a renamed net silently drops
   back to 0.25 mm tracks.
5. `QBi_PHAT.kicad_dru` holds OSH Park's 6/6 mil rules. Run DRC before you export.
   It should report no errors and no unconnected items. The 22 `silk_edge_clearance`
   warnings come from the connectors that sit flush with the board edge, on purpose.
6. **Export** (*File → Fabrication Outputs* in the PCB editor, or with `kicad-cli`
   from the repo root):
   ```bash
   kicad-cli pcb export gerbers -o out/ --layers F.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts,F.Paste,B.Paste --subtract-soldermask KiCAD_design_files/QBi_PHAT.kicad_pcb
   ```
   ```bash
   kicad-cli pcb export drill -o out/ --format excellon --drill-origin absolute --excellon-units mm --excellon-zeros-format decimal --excellon-oval-format alternate KiCAD_design_files/QBi_PHAT.kicad_pcb
   ```
7. Change the version text on the silkscreen (`QBi_PHAT_V0 - 11.17`) and the title
   blocks, then put the new outputs in their own folder under `Released/`.
8. If you change the circuit, rebuild the guides:
   `python3 Guides/source/design_guide/build.py` and
   `python3 Guides/source/bringup_guide/build.py` (they need `kicad-cli` and Google
   Chrome; the scripts name the paths they expect).

## License

[MIT](LICENSE). The datasheets in `Datasheets/` belong to their manufacturers and are
here for convenience only.
