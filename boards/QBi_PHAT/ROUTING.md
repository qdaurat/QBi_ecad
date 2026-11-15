# QBi_PHAT routing guide (65 × 56 placement of 2026-11-15)

The board is placed and not routed. This is the plan for routing it by hand. Coordinates are in mm in the PCB editor (board 111.5–176.5 × 67–123, the SD-card
end on the left is the robot's front). Pad positions are the real ones from the placement.

## 0. Rules to set first (Board Setup)
| Item | Value | Why |
|---|---|---|
| Default clearance / track | 0.15 / 0.25 mm | already set |
| Signal tracks | **0.25 mm** (0.2 mm allowed in the J1 pin gaps) | 1 track fits between two J1 pads (0.84 mm gap) |
| Vias | 0.6 / 0.3 mm signal, **0.8 / 0.4 mm power** | 0.3 mm vias carry ~1 A each |
| Power class (VBAT_IN, VBAT, VSW, VSYS) | track 1.0 mm min, but use **pours** (below) | 10 A fuse |
| Power5V class (+5V_HAT, BUCK_SW) | 0.6 mm min, pours for the main path | 5 A Pi load |
| Zone priority | power pours **priority 10–20**, GND_F / GND_B **0** | power pours win, ground fills around them |
| Zone clearance | 0.25 mm (power), 0.2 mm (GND), thermal spokes 0.4 mm, min spokes 1 | hand soldering |

Copper width for 1 oz outer layer, ~10 °C rise (IPC-2221): **10 A ≈ 4.3 mm, 5 A ≈ 1.8 mm, 3 A ≈ 1.0 mm, 1 A ≈ 0.3 mm.** Short necks (< 3 mm long) can be half that.

## 1. Order of work
1. **Power pours** (section 2), the ground keepout under the buck (section 3), and **fill (B)**.
2. **Buck small-signal loop** (FB, COMP, SS, BST): all < 6 mm.
3. **J1 signals** (section 4), on top as far as possible.
4. **Eye / lidar lanes** (section 5) on the bottom.
5. **Bottom clusters** (button/KILL/INA226/LED, servo bus).
6. **+3V3 and the small +5V loads** as tracks.
7. **Ground stitching** (section 3), refill, then DRC with *Refill zones*, then look at each ground island (*Inspect → Net Inspector*, GND).

## 2. Power copper (top layer unless noted)
| Net | Shape | Width | Pads it must cover |
|---|---|---|---|
| **VBAT_IN** | J2 + to F1 inlet legs, one rectangle x 127.5–141.5, y 108.2–112 (+ to the lower leg at 139.9, 120.5 down the left side of F1) | ≥ 3.5 mm | J2.2 (129.50, 109.86), F1.1 (139.90, 110.30 and 120.50) |
| **VBAT** | F1 outlet legs → TP1 → Q2 pins 1–3, x 145.7–157.6, y 108.6–113.5, plus a strip down to the lower leg (147.40, 120.50) | ≥ 3.5 mm | F1.2 (147.40, 110.30 / 120.50), TP1 (154.55, 111.00), Q2.1–3 (157.18, 109.69–112.23) |
| **VSW** | Q2 pins 5–8 → R7 pad 1, x 161.6–165.2, y 108.8–114 | ≥ 3.5 mm | Q2.5–8 (162.12, 109.69–113.50), R7.1 (164.45, 110.60) |
| **VSYS, bank** | R7 pad 2 → up the pin-2 line of J8…J4 (x 169.3–172.2, y 74.5–112.3), between the DATA (168.25) and GND (173.25) pads | as wide as the gap, ≥ 2.5 mm; the servo current shares it per header | R7.2 (170.55, 110.60), J4–J8 pin 2 (170.75, 75.9 … 103.9), D1.1 (166.90, 115.05) via a strip x 166–171, y 112.3–116 |
| **VSYS, buck branch** | band from R7 pad 2 west: x 166 → 127, y 100.5–107 (passes **under J8 pin 3**, y ≥ 105.8 there; ≥ 1 mm from J2's pads at y 108.1 and F1's legs at 108.65) then up into C6/C7/C8/C9 and U4 pins 2–3 | **≥ 2.8 mm** (5 A at low battery) | C6.1 (134.20, 102.76), C7.1 (136.70, 102.76), C8.1 (129.06, 97.00), C9.1 (131.04, 97.00), U4.2/3 (129.16 / 130.44, 94.08), TP2 (141.00, 105.20) |
| **+5V_HAT** | L1 pad 2 → C19 → TP3 → J9 pin 1 → up the channel between H4 and J1 pin 1 (**x 117.9–118.8**) → J1 pins 2 and 4. Same shape on **both layers** in the channel, with 4–6 vias (0.8/0.4) at y ≈ 74–76 | ≥ 2 mm, 0.9 mm in the channel (×2 layers) | L1.2 (129.80, 80.47), C19.1 (124.90, 77.84), TP3 (127.90, 77.00), C15–C17.1 (134.54, 79.90 / 82.35 / 84.80), J9.1 (120.74, 76.70), J1.2 (119.87, 69.23), J1.4 (122.41, 69.23) |
| **BUCK_SW** | U4 pin 8 → L1 pad 1 → C12 pad 2, small pour x 125–131, y 85–90 | as small as possible (it radiates) | U4.8 (127.89, 89.12), L1.1 (129.80, 85.92), C12.2 (125.70, 90.56) |

**Keep the +5V pour below y ≈ 76.3 only between x 117.7 and 124** (around J9 pin 1). Everywhere else it starts at y ≥ 76.5, so **the top layer right under J1
(y 72.6–76) stays free for J1's signals.** That is the main lesson of the 2026-11-14 audit.

## 3. Ground: keep the planes whole
- **GND_F / GND_B** already cover the board (priority 0). The **bottom layer is the ground plane**: use it for signals only in the two planned places (the
  eye/lidar lanes, section 5, and short hops < 10 mm). Every bottom track cuts the return path of something on top; route signals on top first.
- **No signals on the bottom under the buck:** add a rule area (*keepout: tracks, vias allowed*) on **B.Cu, x 123.5–138, y 86–99.5** (U4, C8, C9, C10, C11–C14).
  The input loop C8/C9 → U4 pins 2–3 → exposed pad → GND must close through solid bottom copper.
- **Buck ground vias (0.6/0.3):** 2 at each of C8.2 (125.94, 97.00) and C9.2 (134.16, 97.00), 1 at each output cap GND pad (137.66, 79.90 / 82.35 / 84.80) and C19.2 (124.90, 80.96),
  1 at C6.2 / C7.2 (y 99.64), and U4's exposed-pad vias are already in the footprint. U4 pin 7 (129.16, 89.12): tie to the exposed pad on top.
- **Stitching:** a via next to **every top-side GND pad**, then a ~3 mm grid wherever both layers are ground (*Tools → Add stitching vias*, or by hand).
  Extra vias along the VSYS band edges and around J2's GND pad (124.50, 109.86): that's where the battery return enters.
- **H1–H4 are GND pads:** let both pours connect to them (they tie the HAT ground to the Pi's).
- **Islands:** after each refill, check that there is no GND island (Net Inspector / DRC "unconnected"). A pocket enclosed by tracks on both layers can't be fixed with a via;
  move one of the tracks.

## 4. J1 signals (keep them short, on top)
J1's inner row is y 71.77, the outer row y 69.23. Outer-row pins come out between two inner-row pads (one 0.25 mm track per gap).
**Top lane band: y 72.8–76.2, x 120–165**, then turn south. The IMU header row is at **y 85.10** (pads x 140.27–163.13, one track per gap).
The module stands on its header, so top tracks may run under it (x 138.9–164.5, y 83.8–99.3).

| Net | From (J1) | To | Path | ≈ length |
|---|---|---|---|---|
| I2C_SDA | 3 (122.41, 71.77) | U7.4 (155.51, 85.10) → U3.4 bottom (165.25, 110.10) | top lane → header; then under the module on top to y ≈ 99.5, via, bottom to U3 | 45 + 30 |
| I2C_SCL | 5 (124.95, 71.77) | U7.3 (158.05, 85.10) → U3.5 (165.25, 109.60) | same, next to SDA (route the pair together) | 45 + 28 |
| PI_TXD | 8 (127.49, 69.23) | U8.3 bottom (157.66, 89.55) | gap between pins 7/9 → top lane → header gap → via near U8 | 45 |
| PI_RXD | 10 (130.03, 69.23) | U9.4 bottom (150.34, 89.55) | gap 9/11 → top lane → header gap → via | 35 |
| BUS_DIR | 11 (132.57, 71.77) | U8.5 (159.34, 90.20), R22.1 (157.20, 93.60) | top lane → header gap → via | 45 |
| PWR_OFF | 13 (135.11, 71.77) | Q3.1 (155.56, 105.45), R4.1 (153.50, 105.50) | top, under the module, via at y ≈ 99.5 (north of the VSYS band), bottom | 45 |
| PWR_BTN_N | 15 (137.65, 71.77) | U1.8 (160.74, 112.28), R2.1 (158.60, 107.90) | same corridor, bottom under the band | 55 |
| BTN_LED | 16 (137.65, 69.23) | Q7.1 (154.66, 120.85), R27.1 (159.00, 121.40) | same corridor; bottom between F1's legs (x 141.6–145.7) is free | 65 |
| BATT_ALERT_N | 18 (140.19, 69.23) | U3.3 (165.25, 110.60), R8.1 (164.00, 114.60) | same corridor | 55 |
| +3V3 | 17 (140.19, 71.77) and 1 (119.87, 71.77) | U7.1, U3.6, U8/U9, C22/C24, R2, R8, R27, C5, J10/J11 pin 2, R30–R33 | **0.4 mm** tracks: pin 17 → east (IMU, servo cluster, U3 side); pin 1 (on the bottom) → the eye side | — |

**Servo bus (bottom cluster under the IMU, x 145.6–162.4, y 88–98):** TX_DRV, RX_IN are < 5 mm inside the cluster. **SERVO_DATA**: one 0.4 mm top track down the
pin-3 line **x = 168.25** through J4…J8 pin 3 (75.9 … 103.9) and TP5 (163.00, 76.50). From the cluster (R23.2 153.00, 89.60; R24.1 148.50, 93.40; D4.3 154.54, 94.40;
R25.1 152.60, 97.40) go east on the bottom to **J6 pin 3 (168.25, 89.90)** (THT, so it lands on both layers): ~15 mm.
**+5V for the cluster** (U8.6 159.34, 90.85; C23.1 161.40, 92.24; D4.2; R25.2 154.60, 97.40): 0.4 mm from the output caps C15–C17 east on top along y ≈ 77–83,
then a via. Same feed continues to U2.6 (165.14, 105.45), R3.2 (161.00, 103.50) and R26.2 (161.00, 119.20).

## 5. Eye and lidar lanes (bottom, the only long bottom run)
Six signals leave J1's rear pins and go west **on the bottom at y 73.4–77**, just below the socket body. Order them so nothing crosses: the **eye nets on the north
side (closest to J1), the lidar nets south**.
| Net | From | To | Notes |
|---|---|---|---|
| UART4_RXD | J1.33 (160.51, 71.77) | R29.1 (124.70, 79.20) → R29.2 → J9.2 (120.74, 79.20) | lidar TX into the Pi |
| UART4_TXD | J1.32 (157.97, 69.23) | R28.1 (124.70, 81.70) → R28.2 → J9.3 (120.74, 81.70) | |
| EYE_R_SCL / SDA | J1.26 (150.35, 69.23) / J1.31 (157.97, 71.77) | J11.3 (117.79, 96.30) / J11.4 (117.79, 98.30) | pass **above J9 pin 1** (y < 75.7), then south **under J9's and J11's bodies at x 112.5–116.8** |
| EYE_L_SCL / SDA | J1.28 (152.89, 69.23) / J1.27 (152.89, 71.77) | J10.3 (117.79, 107.40) / J10.4 (117.79, 109.40) | same corridor, west of J11's pins |
Pull-ups R30–R33 (not fitted) hang on the eye pins from the **east** (pads at x 120.30), so they never cross the lanes. These lanes are ~55–65 mm long: fine for
400 kHz I²C and 460800 baud. Put a GND stitching via every ~5 mm beside the lane group, on both sides.

## 6. Bottom-right cluster (all bottom, < 10 mm each)
KILL_N: Q3.3 (157.44, 104.50), R3.1 (161.00, 105.50), U2.1 (162.86, 105.45), U1.2 (158.46, 111.62).
UV_SENSE: R5.2 (168.40, 93.40), R6.1 (168.60, 100.40), C3.1 (170.36, 100.40) → U2.5 (165.14, 104.50).
EN_N: U1.7 (160.74, 111.62) → via → Q2.4 top (157.18, 113.50). PB_N: U1.5 (160.74, 110.33) → J3.4 (161.60, 116.71). PB_TMR: U1.3 → C2.1 (162.90, 112.34).
VBAT to U1.6 (160.74, 110.97) and C1.1 (156.30, 112.34): 0.4 mm + via into the VBAT pour.
INA226 Kelvin: **two separate 0.25 mm tracks from the inner edge of each R7 pad** (not from the pour), U3.10 ← R7.1 (VSW), U3.8/9 ← R7.2 (VSYS), routed side by side.
LED: Q7.3 (156.54, 119.90) → J3.2 (157.60, 116.71); R26.1 (159.00, 119.20) → J3.3 (159.60, 116.71).

## 7. Buck small-signal (top + short vias)
FB: U4.5 (131.71, 89.12) → R15.2 / R16.1 (133.40, 89.10 / 91.20), keep it away from BUCK_SW; R15.1 (+5V, 135.40, 89.10) → C17.1 (134.54, 84.80), a 0.25 mm track.
COMP: U4.6 (130.44, 89.12) → via → R17/C14 (bottom, x 134.6). SS: U4.4 (131.71, 94.08) → via → C11 (bottom). BST: U4.1 (127.89, 94.08) → C12.1 (125.70, 92.64).

## 8. Before calling it done
- DRC with refill: 0 unconnected, no errors (the 22 `silk_edge_clearance` warnings on the edge connectors are expected).
- Bottom under U4/C8–C10 is ground only; the +5V channel past H4 exists on both layers; no GND islands.
- The longest power neck: VSYS band ≥ 2.8 mm, VBAT/VSW ≥ 3.5 mm, bank pin-2 line ≥ 2.5 mm.
- Then ask Claude for a review (net-coloured picture + checks) before the fab outputs.
