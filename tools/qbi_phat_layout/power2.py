# Power pours, fixed power tracks/vias and GND planes for QBi_PHAT.  usage: power.py IN.kicad_pcb OUT.kicad_pcb
import pcbnew, sys
IN, OUT = sys.argv[1:3]
b = pcbnew.LoadBoard(IN)
mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
F, B = pcbnew.F_Cu, pcbnew.B_Cu
def N(name):
    for n in (name, '/Power + 5V/' + name, '/Pi + Servo Bus/' + name):
        ni = b.FindNet(n)
        if ni: return ni
    raise KeyError(name)

def polyset(rects):
    ps = pcbnew.SHAPE_POLY_SET()
    for (x1, y1, x2, y2) in rects:
        r = pcbnew.SHAPE_POLY_SET(); r.NewOutline()
        for (x, y) in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)): r.Append(mm(x), mm(y))
        ps.BooleanAdd(r)
    ps.Simplify()
    return ps

def zone(net, layer, rects, prio, clr=0.3, spoke=0.8, gap=0.4, name='', solid=None, minw=0.25):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(N(net)); z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(clr)); z.SetMinThickness(mm(minw))
    if solid is None: solid = net != 'GND'
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THT_THERMAL)
    z.SetThermalReliefGap(mm(gap)); z.SetThermalReliefSpokeWidth(mm(spoke))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ps = polyset(rects)
    z.Outline().RemoveAllContours()
    for i in range(ps.OutlineCount()):
        z.Outline().AddOutline(ps.Outline(i))
    if name: z.SetZoneName(name)
    b.Add(z); return z

MANUAL = []
def track(net, layer, pts, w):
    MANUAL.append(('trk', net, 'F' if layer == F else 'B', pts, w))
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(N(net)); b.Add(t)

def via(net, x, y, d=0.6, drill=0.3):
    MANUAL.append(('via', net, x, y, d, drill))
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetDrill(mm(drill)); v.SetWidth(mm(d))
    v.SetLayerPair(F, B); v.SetNet(N(net)); b.Add(v); return v

# ---------------- battery path (top) ----------------
zone('VBAT_IN', F, [(126.8, 108.3, 142.7, 112.1), (139.3, 108.3, 142.7, 122.2)], 20, spoke=1.0, name='VBAT_IN')
zone('VBAT', F, [(146.8, 108.3, 150.2, 122.2), (146.8, 116.4, 156.6, 120.25), (150.2, 112.0, 157.0, 116.4)], 20, spoke=1.0, name='VBAT')
zone('VSW', F, [(160.4, 115.0, 167.2, 121.6)], 20, spoke=1.0, name='VSW')

# ---------------- VSYS: servo power (top), >= 4.3 mm everywhere ----------------
vsys = [
    (169.3, 74.4, 172.2, 105.6),                     # servo bank: the pin-2 line of J4-J8 (DATA pads left, GND pads right stay out)
    (163.2, 105.0, 172.2, 112.2),                    # feed: R7 VSYS pad -> bank bottom + D1 (TVS)
    (111.6, 104.6, 163.2, 107.4),                    # 2.8 mm band under the IMU to the buck (buck input <= ~5 A)
    (111.6, 79.6, 114.4, 107.4),                     # left column
    (111.6, 79.6, 119.9, 86.0),                      # buck input caps C8/C9, C10/R13 fan-out vias
]
zone('VSYS', F, vsys, 20, spoke=0.8, name='VSYS')
track('VSYS', F, [(118.5, 80.56), (120.3, 80.36), (121.53, 80.36)], 0.6)      # C9 -> U4 VIN (pin 2)

# ---------------- buck switching node and BST ----------------
zone('BUCK_SW', F, [(125.9, 78.45, 133.9, 79.75), (130.6, 78.45, 133.9, 83.0)], 21, clr=0.25, spoke=0.6, name='BUCK_SW')
track('BUCK_SW', F, [(125.04, 76.8), (125.9, 77.6), (126.47, 79.09)], 0.5)    # C12 -> SW pin 8

# ---------------- +5V_HAT ----------------
p5 = [
    (136.3, 75.6, 141.6, 83.4),                      # L1 out + C15-C17
    (118.0, 73.0, 147.4, 75.6),                      # strip under J1 (x >= 118)
    (109.0, 73.5, 118.0, 75.6),                      # strip below H4
    (106.2, 72.6, 112.0, 74.5),                      # to J9 pin 1 (lidar)
    (145.2, 75.6, 147.4, 77.3),                      # TP3
    (117.92, 68.4, 118.85, 73.6), (117.92, 68.5, 123.3, 69.95),   # finger past H4 + strap J1 pins 2/4
]
zone('+5V_HAT', F, p5, 21, clr=0.2, spoke=0.8, name='+5V_HAT')
P5MINI = [(150.6, 77.9, 154.4, 80.4)]
zone('+5V_HAT', F, P5MINI, 21, clr=0.2, spoke=0.8, name='+5V_MINI')     # own zone so it is exported (and kept out) on its own
track('+5V_HAT', F, [(146.9, 76.9), (150.9, 78.6)], 0.5)              # TP3 area -> R25/R3/U2 pad area
# signal stubs that keep the top below J1 (right half) free for GND: TP5-TP8 and R25 drop to the bottom right away
# servo bank: DATA spine on top straight through the five pin-3 pads; bulk caps / UV divider tap the pins on the bottom
track('SERVO_DATA', F, [(168.25, 75.9), (168.25, 103.9)], 0.4)
track('VSYS', B, [(170.4, 93.4), (170.75, 89.9)], 0.4)            # R5 -> J6 pin 2
for y_cap, y_pin in ((79.4, 75.9), (86.4, 82.9)):                  # C25 / C26 -> J4 / J5 pins 2 (VSYS) and 1 (GND)
    track('VSYS', B, [(170.44, y_cap), (170.75, y_pin)], 0.6)
    track('GND', B, [(173.56, y_cap), (173.25, y_pin)], 0.6)
via('+5V_HAT', 143.6, 86.0)                                           # +5V feed for U8/C23/D4 (routed by Freerouting)
track('+5V_HAT', F, [(133.0, 85.7), (140.0, 85.7), (140.64, 82.6)], 0.4)   # R15 (+5V end) -> C17, thin so the GND below L1 stays connected
track('+5V_HAT', F, [(140.0, 85.7), (143.6, 86.0)], 0.4)                    # -> feed via
# U1 (LTC2955, bottom): GND pins 1 and 4 joined under the body, then down into the GND below the cluster
track('GND', B, [(141.3, 103.025), (142.0, 103.025), (142.0, 104.975), (141.3, 104.975)], 0.25)
track('GND', B, [(140.8625, 104.975), (140.8625, 106.8)], 0.3)
# targeted GND links: U2 pin 2 up to the top GND, C10 to U4's exposed back pad, U3 pins 1/2 to pin 7 under the body
track('GND', B, [(155.2, 77.26), (155.2, 76.15)], 0.3); via('GND', 155.2, 76.15)
track('GND', B, [(121.24, 80.4), (123.15, 80.4)], 0.4)
track('GND', B, [(158.9, 113.5), (158.9, 113.0), (160.5, 113.0), (160.5, 112.0), (162.1, 112.0)], 0.25)
zone('+5V_HAT', B, [(117.92, 68.4, 118.85, 74.9), (117.92, 68.5, 123.3, 69.95), (117.92, 73.6, 121.0, 74.9)], 21, clr=0.2, spoke=0.8, name='+5V_HAT_B')
for x in (118.4, 119.6, 120.6):
    via('+5V_HAT', x, 74.25, 0.8, 0.4)

# ---------------- INA226 Kelvin connections (R7 pads -> U3 on the bottom, U3 rot 0: pins 6..10 at x 162.65, y 111.5..113.5) ----------------
track('VSYS', F, [(165.0, 110.9), (164.3, 112.2)], 0.3); via('VSYS', 164.3, 112.2)
track('VSYS', B, [(164.3, 112.2), (163.6, 112.75), (162.65, 112.75)], 0.25)
track('VSYS', B, [(163.2, 112.5), (163.2, 113.0)], 0.25); track('VSYS', B, [(162.65, 112.5), (163.2, 112.5)], 0.25); track('VSYS', B, [(162.65, 113.0), (163.2, 113.0)], 0.25)
track('VSW', F, [(165.0, 116.1), (164.3, 115.3)], 0.3); via('VSW', 164.3, 115.3)
track('VSW', B, [(164.3, 115.3), (163.6, 113.5), (162.65, 113.5)], 0.25)
track('GND', F, [(126.47, 80.36), (125.0, 80.36)], 0.5)          # U4 pin 7 -> exposed pad


# ---------------- fan-out vias (pads that need a via into a pour / plane) ----------------
import math
EDGE = (98.0, 67.0, 176.5, 123.0); CUT = (154.5, 90.0, 9.0)
def bbox(it):
    bb = it.GetBoundingBox(); return (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))
def dbox(x, y, bx):
    dx = max(bx[0] - x, 0, x - bx[2]); dy = max(bx[1] - y, 0, y - bx[3]); return math.hypot(dx, dy)
def dseg(x, y, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1; L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((x - x1) * vx + (y - y1) * vy) / L))
    return math.hypot(x - x1 - t * vx, y - y1 - t * vy)
def obstacles():
    obs = []
    for f in list(b.GetFootprints()):
        for p in f.Pads():
            obs.append(('pad', p.GetNetname(), p.IsOnLayer(F), p.IsOnLayer(B), bbox(p)))
    for t in list(b.GetTracks()):
        if t.GetClass() == 'PCB_VIA':
            obs.append(('via', t.GetNetname(), True, True, (pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y), pcbnew.ToMM(t.GetWidth(F)) / 2)))
        else:
            obs.append(('trk', t.GetNetname(), t.GetLayer() == F, t.GetLayer() == B,
                        (pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y), pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y), pcbnew.ToMM(t.GetWidth()) / 2)))
    return obs
def inrects(x, y, rects, m=0.0):
    return any(r[0] + m <= x <= r[2] - m and r[1] + m <= y <= r[3] - m for r in rects)
FOREIGN = {'VSYS': vsys, '+5V_HAT': p5}
def fanout(ref, padnum, netname, must_in=None, vd=0.6, vdr=0.3, w=0.3, clr=0.25):
    f = [x for x in list(b.GetFootprints()) if x.GetReference() == ref][0]
    pad = [p for p in f.Pads() if p.GetNumber() == padnum][0]
    px, py = pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)
    lay = F if pad.IsOnLayer(F) else B
    full = pad.GetNetname(); obs = obstacles(); best = None
    for r in (1.0, 1.25, 1.5, 1.8, 2.2, 2.7, 3.2, 3.8, 4.5):
        for a in range(0, 360, 15):
            x, y = px + r * math.cos(math.radians(a)), py + r * math.sin(math.radians(a))
            if not (EDGE[0] + 0.9 <= x <= EDGE[2] - 0.9 and EDGE[1] + 0.9 <= y <= EDGE[3] - 0.9): continue
            if math.hypot(x - CUT[0], y - CUT[1]) < CUT[2] + 0.9: continue
            if must_in is not None and not inrects(x, y, must_in, 0.7): continue
            ok = True
            if any(kind == 'via' and net == full and math.hypot(x - g[0], y - g[1]) < 0.95 for kind, net, onF, onB, g in obs): continue
            for kind, net, onF, onB, g in obs:
                if net == full: continue
                if kind == 'pad':
                    if dbox(x, y, g) < vd / 2 + clr: ok = False; break
                    if (lay == F and onF) or (lay == B and onB):      # connecting track on the pad layer
                        for s in range(1, 6):
                            sx, sy = px + (x - px) * s / 6, py + (y - py) * s / 6
                            if dbox(sx, sy, g) < w / 2 + clr: ok = False; break
                        if not ok: break
                elif kind == 'via':
                    if math.hypot(x - g[0], y - g[1]) < vd / 2 + g[2] + clr: ok = False; break
                else:
                    if dseg(x, y, *g[:4]) < vd / 2 + g[4] + clr: ok = False; break
                    if (lay == F and onF) or (lay == B and onB):
                        for s in range(1, 6):
                            sx, sy = px + (x - px) * s / 6, py + (y - py) * s / 6
                            if dseg(sx, sy, *g[:4]) < w / 2 + g[4] + clr: ok = False; break
                        if not ok: break
            if not ok: continue
            pad_inside = any(inrects(px, py, rs) for k, rs in FOREIGN.items() if k != netname)
            if lay == F and not (pad_inside and r <= 1.6) and any(inrects(px + (x - px) * s / 8, py + (y - py) * s / 8, rs, -0.45) for k, rs in FOREIGN.items() if k != netname for s in range(1, 9)): continue
            cost = r + sum(3 for k, rs in FOREIGN.items() if k != netname and inrects(x, y, rs, -0.5))
            if best is None or cost < best[0]: best = (cost, x, y)
        if best and best[0] < r + 0.01: break
    if not best:
        print('FANOUT FAILED', ref, padnum); return
    _, x, y = best
    track(netname, lay, [(px, py), (x, y)], w); via(netname, x, y, vd, vdr)

for ref, pad in (('C10', '1'), ('R13', '1')):
    fanout(ref, pad, 'VSYS', must_in=vsys)
for f in list(b.GetFootprints()):                 # +5V loads on the bottom -> via into the +5V strip
    for p in f.Pads():
        if p.GetNetname() == '+5V_HAT' and p.IsOnLayer(B) and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and f.GetReference() not in ('U8', 'C23', 'D4'):
            fanout(f.GetReference(), p.GetNumber(), '+5V_HAT', must_in=P5MINI if f.GetReference() in ('U2', 'R3') else p5)
for f in list(b.GetFootprints()):
    for p in f.Pads():
        if p.GetNetname() == 'GND' and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.IsOnLayer(F) and f.GetReference() != 'U4':
            fanout(f.GetReference(), p.GetNumber(), 'GND')


# ---------------- reserved top GND areas (no signal traces on top) + a fixed grid of GND vias in them ----------------
RESERVED = []
track('GND', F, [(130.03, 71.77), (128.76, 70.5), (128.76, 67.9)], 0.25)                   # J1 pin 9 -> top-edge GND strip
track('GND', B, [(110.4, 76.16), (109.3, 77.26), (109.3, 80.2), (107.25, 81.0)], 0.4)     # C27 (lidar cap) -> J9 pin 4
import json as _json
_json.dump(RESERVED, open(OUT + '.reserved.json', 'w'))
def grid_vias(pitch=2.5):
    n = 0
    for (x1, y1, x2, y2) in RESERVED:
        y = y1 + 0.9
        while y <= y2 - 0.9:
            x = x1 + 0.9
            while x <= x2 - 0.9:
                if math.hypot(x - CUT[0], y - CUT[1]) > CUT[2] + 1.0 and EDGE[0] + 1.0 <= x <= EDGE[2] - 1.0 and EDGE[1] + 1.0 <= y <= EDGE[3] - 1.0:
                    ok = True
                    for kind, net, onF, onB, g in obstacles():
                        if kind == 'pad':
                            if dbox(x, y, g) < 0.3 + 0.3: ok = False; break
                        elif kind == 'via':
                            if math.hypot(x - g[0], y - g[1]) < 1.2: ok = False; break
                        else:
                            if dseg(x, y, *g[:4]) < 0.3 + g[4] + 0.25: ok = False; break
                    if ok:
                        for z in list(b.Zones()):
                            if z.GetNetname() != 'GND' and not z.GetIsRuleArea() and z.Outline().Contains(V(x, y)): ok = False; break
                    if ok:
                        # keep off pad holes
                        for f in list(b.GetFootprints()):
                            for pd in f.Pads():
                                if pd.GetDrillSize().x and math.hypot(x - pcbnew.ToMM(pd.GetPosition().x), y - pcbnew.ToMM(pd.GetPosition().y)) < pcbnew.ToMM(pd.GetDrillSize().x) / 2 + 0.6:
                                    ok = False; break
                            if not ok: break
                    if ok: via('GND', x, y); n += 1
                x += pitch
            y += pitch
    print('reserved-area GND vias', n)
# grid_vias()   # not needed before routing: stitch.py adds vias afterwards

# ---------------- GND: solid bottom plane + top fill ----------------
edge = (98.0, 67.0, 176.5, 123.0)
for zz in (zone('GND', B, [edge], 0, clr=0.2, spoke=0.4, gap=0.3, minw=0.2, name='GND_B'), zone('GND', F, [edge], 0, clr=0.2, spoke=0.4, gap=0.3, minw=0.2, name='GND_F')):
    zz.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)      # keep islands until stitched (stitch.py)

b.Save(OUT)
import json; json.dump(MANUAL, open(OUT + '.manual.json', 'w'))
print('zones', len(list(b.Zones())))
