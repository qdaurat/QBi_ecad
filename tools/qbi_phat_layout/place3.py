"""Compact re-placement (2026-11-15): fan cutout gone, board shrunk to the 65 x 56 HAT outline, NO routing.
usage: place3.py IN.kicad_pcb OUT.kicad_pcb
 - outline 111.5..176.5 x 67..123 (the Pi 5 holes with 3.5 mm margins: the smallest board that keeps all four holes)
 - J1, H1-H4 and the servo bank (J4-J8 + C25/C26/R5/R6/C3 in its gaps) do not move
 - left (front) edge, top to bottom: J9 lidar, J11 right eye, J10 left eye. J10/J11 become JST PH 4-pin (same part as J3)
 - bottom edge, left to right: J2 XT30, F1 fuse, J3 runstop, D1; Q2 + R7 right above, TP1 between F1 and Q2
 - buck as a vertical column right of J9: C19 / L1 + C15-C17 / U4 / C8 C9 / C6 C7, output at the top next to the Pi's 5 V pins
 - IMU moved right (body x 138.9..164.5), still centred on y = 95, header toward J1
 - all tracks, vias and power zones removed; the two GND zones are kept, re-shaped to the new outline and left unfilled
All SWIG edits first, removals last (removing items can break pcbnew's SWIG type registry for later calls).
"""
import sys
import pcbnew

IN, OUT = sys.argv[1:3]
b = pcbnew.LoadBoard(IN)
MM, toMM = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
FPLIB = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
PH4 = ("Connector_JST", "JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal")
X0, Y0, X1, Y1 = 111.5, 67.0, 176.5, 123.0


def fp(ref):
    f = b.FindFootprintByReference(ref)
    assert f, ref
    return f


def pads(f):
    return {p.GetNumber(): (toMM(p.GetPosition().x), toMM(p.GetPosition().y)) for p in f.Pads() if p.GetNumber()}


def place(ref, x, y, rot, bottom=False, pad=None, where=None):
    """place; if pad/where given ('W','E','N','S'), turn 180 deg when that pad is not on that side of the footprint."""
    f = fp(ref) if isinstance(ref, str) else ref
    if f.IsFlipped() != bottom:
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetPosition(V(x, y))
    f.SetOrientationDegrees(rot)
    if pad:
        px, py = pads(f)[pad]
        ok = {"W": px < x, "E": px > x, "N": py < y, "S": py > y}[where]
        if not ok:
            f.SetOrientationDegrees((rot + 180) % 360)
    return f


# ------------------------------------------------ J10/J11: JST XH -> JST PH 4-pin (S4B-PH-K-S, the same part as J3)
olds, news = [], {}
for ref in ("J10", "J11"):
    old = fp(ref)
    new = pcbnew.FootprintLoad(FPLIB + "\\" + PH4[0] + ".pretty", PH4[1])
    new.SetFPID(pcbnew.LIB_ID(*PH4))
    new.SetReference(ref)
    new.SetValue(old.GetValue())
    new.SetPath(old.GetPath())
    new.SetSheetname(old.GetSheetname())
    new.SetSheetfile(old.GetSheetfile())
    for fld in old.GetFields():
        name = fld.GetName()
        if name in ("Reference", "Value", "Footprint"):
            continue
        new.SetField(name, fld.GetText())
        new.GetField(name).SetVisible(False)
    for key, v in {"DigiKey": "455-1721-ND", "MPN": "S4B-PH-K-S(LF)(SN)", "Manufacturer": "JST Sales America",
                   "Datasheet": "https://www.jst-mfg.com/product/pdf/eng/ePH.pdf"}.items():
        new.SetField(key, v)
        new.GetField(key).SetVisible(False)
    nets = {p.GetNumber(): p.GetNet() for p in old.Pads()}
    b.Add(new)
    for p in new.Pads():
        if p.GetNumber() in nets:
            p.SetNet(nets[p.GetNumber()])
    news[ref] = new
    olds.append(old)

# ------------------------------------------------ left (front) edge, plugs facing -x, bodies flush with x = 111.5
# rot 270: courtyard J9 (XH5) x -9.74..+2.85, y -3..+12.99 ; PH4 x -6.79..+1.90, y -2.50..+8.49 (relative to pin 1)
place("J9", 120.74, 76.70, 270)                 # courtyard y 73.70..89.69 (clear of H4 / J1)
place(news["J11"], 117.79, 92.30, 270)          # right eye (upper), courtyard y 89.80..100.79
place(news["J10"], 117.79, 103.40, 270)         # left eye (lower),  courtyard y 100.90..111.89

# ------------------------------------------------ bottom edge (y = 123): J2 | F1 | J3 | D1, between H1 and H3
place("J2", 124.50, 109.86, 180)                # XT30, courtyard x 119.80..134.20 (clear of J10)
place("F1", 139.90, 120.50, 0)                  # fuse holder, courtyard x 134.20..153.10; legs x 139.9 (VBAT_IN) / 147.4 (VBAT)
place("J3", 155.60, 116.71, 0)                  # runstop, next to the fuse: courtyard x 153.10..164.09
place("D1", 166.90, 117.75, 270, pad="1", where="N")     # TVS standing in the corner: VSYS pad up (to R7), GND pad down by H3
place("TP1", 154.55, 111.00, 0)                 # VBAT, on the F1 -> Q2 pour
place("Q2", 159.65, 111.60, 0, pad="1", where="W")       # VBAT pins (1-3) west toward F1, VSW pins (5-8) east toward R7
place("R7", 167.50, 110.60, 0, pad="1", where="W")       # shunt below the bank: VSW pad west (Q2), VSYS pad east under J8 pin 2

# ------------------------------------------------ buck, vertical column right of J9 (top)
# Everything starts at y >= 75.7 so the top layer right under J1 (y 72.6..75.7) stays free: J1's signals can leave east on top
# (the 2026-11-14 audit fault was a +5 V strip there that forced every J1 signal onto the bottom, through the buck's ground).
# +5V copper: L1 pad 2 -> C19 -> J9 pin 1 -> up the 1.3 mm channel between H4 and J1 pin 1 -> Pi pins 2/4 (both layers in the channel).
place("C19", 124.90, 79.40, 90, pad="1", where="N")      # 22u at the Pi's 5 V pins, standing beside L1: +5V pad up, GND pad down
place("TP3", 127.90, 77.00, 0)                           # +5V, in the output copper
place("L1", 129.80, 83.20, 90, pad="2", where="N")       # +5V pad up, SW pad down to U4 pin 8
for ref, y in (("C15", 79.90), ("C16", 82.35), ("C17", 84.80)):
    place(ref, 136.10, y, 0, pad="1", where="W")         # output caps right of L1: +5V west, GND east (vias to U4's ground)
place("U4", 129.80, 91.60, 90)                           # VIN side (pins 1-4) down, SW/GND/COMP/FB side up
place("C12", 125.70, 91.60, 90, pad="1", where="S")      # BST cap: pad 1 (BST, U4 pin 1) down, pad 2 (SW, pin 8) up
place("R15", 135.20, 89.10, 0, pad="2", where="W")       # FB divider at U4 pin 5: FB pads west, +5V / GND east
place("R16", 135.20, 91.20, 0, pad="1", where="W")
place("C8", 127.50, 97.00, 0, pad="1", where="E")        # input caps lying under U4: VSYS pads in the middle under the VIN pins,
place("C9", 132.60, 97.00, 0, pad="1", where="W")        # GND pads outboard (vias to the bottom ground under the exposed pad)
place("C6", 134.20, 101.20, 90, pad="1", where="S")      # VSYS bulk, standing: VSYS pad down in the band, GND pad up
place("C7", 136.70, 101.20, 90, pad="1", where="S")
place("TP2", 141.00, 105.20, 0)                          # VSYS, in the band
place("TP4", 141.50, 78.50, 0)                           # GND
# buck parts on the bottom (the back pad under U4 stays clear)
place("C10", 130.05, 97.00, 0, True)                     # VIN 100n right under C8/C9's VSYS pads
for ref, y in (("R17", 87.60), ("C13", 89.70), ("C14", 91.80), ("C11", 93.90)):
    place(ref, 135.60, y, 0, True)                       # compensation (U4 pin 6) and soft-start (pin 4), stacked east of U4

# ------------------------------------------------ IMU: moved right, still centred on y = 95 (body 138.9..164.5 x 87.29..102.71)
place("U7", 151.70, 95.00, 0)                           # the module STEP puts the BNO085 chip at the footprint origin: chip on y = 95
place("TP5", 163.00, 76.50, 0)                           # SERVO_DATA, next to J4 pin 3

# ------------------------------------------------ servo-bus cluster: bottom, under the IMU (same arrangement as before, +22 mm in x, -2 mm in y)
# kept > 2.5 mm from the module's mounting holes (141.2 / 162.2, 96.75) in case they get screws or standoffs
for ref, x, y, rot in (("C22", 155.6, 90.2, 90), ("C23", 161.4, 91.2, 90), ("C24", 146.6, 90.2, 90), ("D4", 153.6, 94.4, 0),
                       ("R22", 158.2, 93.6, 0), ("R23", 153.0, 90.6, 90), ("R24", 149.5, 93.4, 0), ("U8", 158.5, 90.2, 0),
                       ("U9", 149.5, 90.2, 0)):
    f = fp(ref)
    assert f.IsFlipped() and abs(f.GetOrientationDegrees() - rot) < 0.1, ref
    f.SetPosition(V(x, y))
place("R25", 153.60, 97.40, 0, True)                     # SERVO_DATA pull-up to +5V, now with the cluster (no +5V island on top)

# ------------------------------------------------ bottom-right: button / KILL / INA226 / LED
place("U1", 159.60, 111.30, 0, True)                     # LTC2955 under Q2 (EN_N to Q2 pin 4, PB_N to J3 pin 4)
place("C1", 156.30, 111.30, 90, True)
place("C2", 162.90, 111.30, 90, True)
place("R2", 159.60, 107.90, 0, True)
place("Q3", 156.50, 104.50, 0, True)                     # PWR_OFF -> KILL_N
place("R4", 153.50, 104.50, 90, True)
place("U2", 164.00, 104.50, 0, True)                     # TPS3808 backstop, UV_SENSE from R6/C3 in the bank gap
place("R3", 161.00, 104.50, 90, True)
place("U3", 167.40, 110.60, 0, True)                     # INA226 under R7 (Kelvin from its pads)
place("R8", 165.00, 114.60, 0, True)
place("C5", 168.90, 114.60, 0, True)
place("Q7", 155.60, 119.90, 0, True)                     # button LED, under J3's body
place("R26", 160.00, 119.20, 0, True)
place("R27", 160.00, 121.40, 0, True)

# ------------------------------------------------ lidar / eyes support (bottom, east of the connector pins)
place("R29", 123.70, 79.20, 0, True, pad="2", where="W")  # LIDAR_TX side west, on J9 pin 2's row
place("R28", 123.70, 81.70, 0, True, pad="2", where="W")  # LIDAR_RX side west, on J9 pin 3's row
place("C27", 124.30, 84.80, 0, True)                      # 22u at J9
place("C4", 124.20, 87.40, 0, True)
for ref, y in (("R32", 96.30), ("R33", 98.40), ("R30", 104.40), ("R31", 106.50)):
    place(ref, 121.30, y, 0, True, pad="2", where="W")    # eye pull-ups (not fitted): signal pad west toward the pins

# ------------------------------------------------ outline and GND zones (edits before removals)
edges = [d for d in list(b.GetDrawings()) if d.GetLayer() == pcbnew.Edge_Cuts]
others = [d for d in list(b.GetDrawings()) if d.GetLayer() != pcbnew.Edge_Cuts]
r = pcbnew.PCB_SHAPE(b)
r.SetShape(pcbnew.SHAPE_T_RECT)
r.SetLayer(pcbnew.Edge_Cuts)
r.SetWidth(MM(0.1))
r.SetStart(V(X0, Y0))
r.SetEnd(V(X1, Y1))
b.Add(r)
zones = list(b.Zones())
keep = [z for z in zones if z.GetNetname() == "GND" and z.GetZoneName() in ("GND_F", "GND_B")]
assert len(keep) == 2, [z.GetZoneName() for z in keep]
for z in keep:
    o = z.Outline()
    o.RemoveAllContours()
    o.NewOutline()
    for x, y in ((X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)):
        o.Append(MM(x), MM(y))
    z.UnFill()

report = []
for f in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
    if "XH_S4B" in f.GetFPIDAsString():
        continue
    report.append("%-4s %s r%-5.0f %s" % (f.GetReference(), "B" if f.IsFlipped() else "T", f.GetOrientationDegrees(),
                  " ".join("%s:%s@%.2f,%.2f" % (n, p.GetNetname().split("/")[-1][:10], toMM(p.GetPosition().x), toMM(p.GetPosition().y))
                           for n, p in [(p.GetNumber(), p) for p in f.Pads()] if n)))

# ------------------------------------------------ removals last
tracks = list(b.GetTracks())
for o in olds:
    b.Remove(o)
for d in edges:
    b.Remove(d)
for t in tracks:
    b.Remove(t)
for z in zones:
    if z.GetZoneName() not in ("GND_F", "GND_B"):
        b.Remove(z)
b.Save(OUT)
print("other drawings:", [(d.GetClass(), d.GetLayerName()) for d in others])
print("\n".join(report))
