"""Re-placement for the vertical servo bank and the eye connectors on the left edge.
usage: place2.py IN.kicad_pcb OUT.kicad_pcb
 - outline back to the 78.5 x 56 rectangle (no tab); all tracks, vias and zones removed (full re-route follows)
 - J4-J8 -> Molex 5267-03A vertical, one stacked column at the right edge (rot 180: pin 1 GND outer, pin 3 DATA inner)
 - J11 (right eye) above J10 (left eye) on the left edge, facing the front (-x); R30-R33 under them (bottom)
 - D1 (TVS) below the bank next to R7's VSYS pad; C25/C26 + R5 on the bottom between bank rows; R6/C3 next to U2
All SWIG work happens before any removal: removing items can break pcbnew's SWIG type registry for later calls.
"""
import sys
import pcbnew

IN, OUT = sys.argv[1:3]
b = pcbnew.LoadBoard(IN)
MM, toMM = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
FPLIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
SPOX = ("Connector_Molex", "Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical")


def fp(ref):
    f = b.FindFootprintByReference(ref)
    assert f, ref
    return f


def place(ref, x, y, rot, bottom=None):
    f = fp(ref)
    if bottom is not None and f.IsFlipped() != bottom:
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetPosition(V(x, y))
    f.SetOrientationDegrees(rot)
    return f


def place_oriented(ref, x, y, rot, bottom, left_pin):
    """place, then turn 180 deg if left_pin isn't the leftmost pad (bottom-side mirroring)."""
    f = place(ref, x, y, rot, bottom)
    xs = {p.GetNumber(): toMM(p.GetPosition().x) for p in f.Pads()}
    if min(xs, key=xs.get) != left_pin:
        f.SetOrientationDegrees((rot + 180) % 360)
    return f


# ---------------------------------------------------------------- servo bank (right edge): new footprints first
BANK_X, BANK_Y0, PITCH = 173.25, 75.9, 7.0       # pin 1 x, first row y, row pitch
ROWS = [BANK_Y0 + PITCH * k for k in range(5)]
olds = []
for k, ref in enumerate(("J4", "J5", "J6", "J7", "J8")):
    old = fp(ref)
    new = pcbnew.FootprintLoad(f"{FPLIB}/{SPOX[0]}.pretty", SPOX[1])
    new.SetFPID(pcbnew.LIB_ID(*SPOX))
    new.SetReference(ref)
    new.SetValue(old.GetValue())
    new.SetPath(old.GetPath())
    new.SetSheetname(old.GetSheetname())
    new.SetSheetfile(old.GetSheetfile())
    for key, v in {"DigiKey": "WM18887-ND", "MPN": "0022035035", "Manufacturer": "Molex"}.items():
        new.SetField(key, v)
        new.GetField(key).SetVisible(False)
    nets = {p.GetNumber(): p.GetNet() for p in old.Pads()}
    b.Add(new)
    new.SetPosition(V(BANK_X, ROWS[k]))
    new.SetOrientationDegrees(180)
    for p in new.Pads():
        p.SetNet(nets[p.GetNumber()])
    olds.append(old)

# ---------------------------------------------------------------- eyes (left edge, facing the front)
place("J11", 107.25, 90.1, 270, False)            # right eye: with the front at -x, the robot's right is the board's top
place("J10", 107.25, 103.6, 270, False)           # left eye
for ref, y in (("R32", 95.1), ("R33", 97.6), ("R30", 108.6), ("R31", 111.1)):   # pull-up on its SCL/SDA pin row
    place_oriented(ref, 104.0, y, 0, True, left_pin="1")                        # pad 1 (3V3) left, pad 2 toward the pin

# ---------------------------------------------------------------- VSYS parts around the bank
f = place("D1", 162.4, 104.3, 90, False)                                         # TVS, vertical, left of the bank, next to R7
ys = {p.GetNumber(): toMM(p.GetPosition().y) for p in f.Pads()}
if ys["1"] < ys["2"]:                                                           # VSYS (1) at the bottom (band/feed), GND (2) on top
    f.SetOrientationDegrees(270)
for ref, x in (("C6", 151.5), ("C7", 157.4)):                                   # VSYS bulk caps: vertical, VSYS pad in the band,
    f = place(ref, x, 105.3, 90, False)                                         # GND pad above it (no GND link across the band)
    ys = {p.GetNumber(): toMM(p.GetPosition().y) for p in f.Pads()}
    if ys["1"] < ys["2"]:
        f.SetOrientationDegrees(270)
G = [(ROWS[k] + ROWS[k + 1]) / 2 for k in range(4)]                             # the four gaps between bank rows (bottom side)
place_oriented("C25", 172.0, G[0], 0, True, left_pin="1")                       # bulk caps: VSYS (1) left, GND (2) right
place_oriented("C26", 172.0, G[1], 0, True, left_pin="1")
place_oriented("R5", 169.4, G[2], 0, True, left_pin="2")                        # UV divider, all in the bank: R5 VSYS (1) right
place_oriented("R6", 167.6, G[3], 0, True, left_pin="2")                        # R6: GND (2) left, UV_SENSE (1) right
place_oriented("C3", 171.4, G[3], 0, True, left_pin="1")                        # C3: UV_SENSE (1) left, GND (2) right

# ---------------------------------------------------------------- outline rectangle (added before removals)
segs = [d for d in list(b.GetDrawings()) if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_SEGMENT]
assert len(segs) == 6, len(segs)
r = pcbnew.PCB_SHAPE(b)
r.SetShape(pcbnew.SHAPE_T_RECT)
r.SetLayer(pcbnew.Edge_Cuts)
r.SetWidth(MM(0.1))
r.SetStart(V(98, 67))
r.SetEnd(V(176.5, 123))
b.Add(r)

report = []
for ref in ("J4", "J8", "J10", "J11", "R30", "R32", "D1", "R5", "C25", "C26", "C3", "R6"):
    f = [x for x in b.GetFootprints() if x.GetReference() == ref and x.GetFPIDAsString() != "QBi_footprints:CONN_22057035_MOL"][0]
    report.append((ref, "B" if f.IsFlipped() else "T", f.GetOrientationDegrees(),
                   [(p.GetNumber(), p.GetNetname().split("/")[-1], round(toMM(p.GetPosition().x), 2), round(toMM(p.GetPosition().y), 2)) for p in f.Pads()]))

# ---------------------------------------------------------------- removals last
tracks, zones = list(b.GetTracks()), list(b.Zones())
for o in olds:
    b.Remove(o)
for d in segs:
    b.Remove(d)
for t in tracks:
    b.Remove(t)
for z in zones:
    b.Remove(z)
b.Save(OUT)
for line in report:
    print(*line)
