# GND stitching for QBi_PHAT.
#  1. grid of stitching vias wherever both GND fills (top + bottom) have room
#  2. island pass: every GND fill island not connected to the main GND gets a via into main GND on the other layer
#  3. pad pass: every GND pad still outside main GND gets a short track + via into main GND
#  4. final fill with island removal (dead copper removed)
import pcbnew, sys, math
IN, OUT = sys.argv[1], sys.argv[2]
PITCH = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
b = pcbnew.LoadBoard(IN); mm = pcbnew.FromMM; toMM = pcbnew.ToMM
F, B = pcbnew.F_Cu, pcbnew.B_Cu
gnd = b.FindNet('GND')
gz = {z.GetLayer(): z for z in b.Zones() if z.GetNetname() == 'GND'}
VR = 0.3                                  # via radius (0.6 / 0.3)
CLR = 0.2

def refill():
    for z in gz.values(): z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    return {l: z.GetFilledPolysList(l) for l, z in gz.items()}
def P(x, y): return pcbnew.VECTOR2I(mm(x), mm(y))
def inside_set(ps, x, y, r=0.0):
    if not ps.Contains(P(x, y)): return False
    return all(ps.Contains(P(x + r * math.cos(a), y + r * math.sin(a))) for a in [k * math.pi / 4 for k in range(8)]) if r else True
FOREIGN = [(z.GetLayer(), z.Outline()) for z in b.Zones() if z.GetNetname() != 'GND' and not z.GetIsRuleArea()]
PADS = []
for f in list(b.GetFootprints()):
    for p in f.Pads():
        bb = p.GetBoundingBox()
        PADS.append((toMM(bb.GetLeft()), toMM(bb.GetTop()), toMM(bb.GetRight()), toMM(bb.GetBottom()),
                     toMM(p.GetPosition().x), toMM(p.GetPosition().y), toMM(p.GetDrillSize().x) / 2 if p.GetDrillSize().x else 0))
def via_ok(x, y):
    for lay, ol in FOREIGN:                                  # never inside another net's pour
        for a in [k * math.pi / 4 for k in range(8)] + [None]:
            xx, yy = (x, y) if a is None else (x + 0.65 * math.cos(a), y + 0.65 * math.sin(a))
            if ol.Contains(P(xx, yy)): return False
    for l, t, r, bt, cx, cy, hr in PADS:                      # no via in pad, keep off holes
        if math.hypot(max(l - x, 0, x - r), max(t - y, 0, y - bt)) < VR + 0.2: return False
        if hr and math.hypot(x - cx, y - cy) < hr + 0.15 + 0.3: return False
    for vx, vy, _ in via_list():
        if math.hypot(x - vx, y - vy) < 0.95: return False
    return True
def add_via(x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetDrill(mm(0.3)); v.SetWidth(mm(0.6))
    v.SetLayerPair(F, B); v.SetNet(gnd); b.Add(v); return v
def add_track(layer, x1, y1, x2, y2, w=0.3):
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(x1, y1)); t.SetEnd(P(x2, y2)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(gnd); b.Add(t)
def via_list():
    return [(toMM(t.GetPosition().x), toMM(t.GetPosition().y), t.GetNetname()) for t in list(b.GetTracks()) if t.GetClass() == 'PCB_VIA']

# ---------- 1. grid ----------
fills = refill()
vias = [(x, y) for x, y, n in via_list()]
n_grid = 0
y = 68.3
while y < 122.5:
    x = 99.0 + (PITCH / 2 if int(round((y - 68.3) / PITCH)) % 2 else 0)
    while x < 176.0:
        for dx, dy in ((0, 0), (0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5), (0.5, 0.5), (-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5)):
            px, py = x + dx, y + dy
            if inside_set(fills[F], px, py, VR + CLR) and inside_set(fills[B], px, py, VR + CLR) and all(math.hypot(px - vx, py - vy) > 1.5 for vx, vy in vias) and via_ok(px, py):
                add_via(px, py); vias.append((px, py)); n_grid += 1; break
        x += PITCH
    y += PITCH

# ---------- connectivity of GND copper ----------
def components(fills):
    nodes = [(l, i) for l in (F, B) for i in range(fills[l].OutlineCount())]
    parent = {n: n for n in nodes}
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    def which(l, x, y):
        for i in range(fills[l].OutlineCount()):
            if fills[l].Outline(i).PointInside(P(x, y)) and fills[l].Contains(P(x, y)): return (l, i)
        return None
    links = [(x, y) for x, y, n in via_list() if n == 'GND']
    for f in list(b.GetFootprints()):
        for p in f.Pads():
            if p.GetNetname() == 'GND' and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                links.append((toMM(p.GetPosition().x), toMM(p.GetPosition().y)))
    for x, y in links:
        a, c = which(F, x, y), which(B, x, y)
        if a is None or c is None:      # a via/pad sitting in a thermal hole: look around its ring
            for r in (0.9, 1.3, 1.8):
                for k in range(8):
                    xx, yy = x + r * math.cos(k * math.pi / 4), y + r * math.sin(k * math.pi / 4)
                    a = a or which(F, xx, yy); c = c or which(B, xx, yy)
        if a and c: parent[find(a)] = find(c)
    area = lambda n: abs(fills[n[0]].Outline(n[1]).Area())
    main = find(max(nodes, key=area))
    return nodes, (lambda n: find(n) == main), which, area

# ---------- 2. islands ----------
n_isl = 0
for it in range(3):
    fills = refill(); nodes, in_main, which, area = components(fills)
    added = False
    for (l, i) in nodes:
        if in_main((l, i)) or area((l, i)) < mm(1) * mm(1) * 1.5: continue
        other = B if l == F else F
        bb = fills[l].Outline(i).BBox()
        x0, y0, x1, y1 = toMM(bb.GetLeft()), toMM(bb.GetTop()), toMM(bb.GetRight()), toMM(bb.GetBottom())
        done = False
        yy = y0
        while yy <= y1 and not done:
            xx = x0
            while xx <= x1 and not done:
                if fills[l].Outline(i).PointInside(P(xx, yy)) and inside_set(fills[l], xx, yy, VR + CLR) and inside_set(fills[other], xx, yy, VR + CLR):
                    o = which(other, xx, yy)
                    if o and in_main(o) and via_ok(xx, yy):
                        add_via(xx, yy); n_isl += 1; done = True; added = True
                xx += 0.25
            yy += 0.25
    if not added: break

# ---------- 3. GND pads outside main GND ----------
fills = refill(); nodes, in_main, which, area = components(fills)
def pad_in_main(p):
    x, y = toMM(p.GetPosition().x), toMM(p.GetPosition().y)
    for l in (F, B):
        if not p.IsOnLayer(l): continue
        bb = p.GetBoundingBox(); hw, hh = toMM(bb.GetWidth()) / 2, toMM(bb.GetHeight()) / 2
        for xx, yy in ((x, y), (x - hw - 0.15, y), (x + hw + 0.15, y), (x, y - hh - 0.15), (x, y + hh + 0.15)):
            o = which(l, xx, yy)
            if o and in_main(o): return True
    return False
def obstacles():
    obs = []
    for f in list(b.GetFootprints()):
        for p in f.Pads():
            bb = p.GetBoundingBox()
            obs.append(('pad', p.GetNetname(), p.IsOnLayer(F), p.IsOnLayer(B), (toMM(bb.GetLeft()), toMM(bb.GetTop()), toMM(bb.GetRight()), toMM(bb.GetBottom()))))
    for t in list(b.GetTracks()):
        if t.GetClass() == 'PCB_VIA':
            obs.append(('via', t.GetNetname(), True, True, (toMM(t.GetPosition().x), toMM(t.GetPosition().y), toMM(t.GetWidth(F)) / 2)))
        else:
            obs.append(('trk', t.GetNetname(), t.GetLayer() == F, t.GetLayer() == B,
                        (toMM(t.GetStart().x), toMM(t.GetStart().y), toMM(t.GetEnd().x), toMM(t.GetEnd().y), toMM(t.GetWidth()) / 2)))
    return obs
def dbox(x, y, g): return math.hypot(max(g[0] - x, 0, x - g[2]), max(g[1] - y, 0, y - g[3]))
def dseg(x, y, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1; L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((x - x1) * vx + (y - y1) * vy) / L))
    return math.hypot(x - x1 - t * vx, y - y1 - t * vy)
n_pad = 0; failed = []
for f in list(b.GetFootprints()):
    for p in f.Pads():
        if p.GetNetname() != 'GND' or pad_in_main(p): continue
        px, py = toMM(p.GetPosition().x), toMM(p.GetPosition().y)
        layers = [l for l in (F, B) if p.IsOnLayer(l)]
        obs = obstacles(); best = None
        for r in (0.9, 1.1, 1.4, 1.7, 2.1, 2.6, 3.2):
            for k in range(24):
                x, y = px + r * math.cos(k * math.pi / 12), py + r * math.sin(k * math.pi / 12)
                hit = [l2 for l2 in (F, B) if inside_set(fills[l2], x, y, VR + CLR) and which(l2, x, y) and in_main(which(l2, x, y))]
                if not hit or not via_ok(x, y): continue
                for lay in layers:
                    ok = True
                    for kind, net, onF, onB, g in obs:
                        if net == 'GND': continue
                        if kind == 'pad':
                            if dbox(x, y, g) < VR + CLR: ok = False; break
                            if (lay == F and onF) or (lay == B and onB):
                                if any(dbox(px + (x - px) * s / 8, py + (y - py) * s / 8, g) < 0.15 + CLR for s in range(2, 8)): ok = False; break
                        elif kind == 'via':
                            if math.hypot(x - g[0], y - g[1]) < VR + g[2] + CLR: ok = False; break
                        else:
                            if dseg(x, y, *g[:4]) < VR + g[4] + CLR: ok = False; break
                            if (lay == F and onF) or (lay == B and onB):
                                if any(dseg(px + (x - px) * s / 8, py + (y - py) * s / 8, *g[:4]) < 0.15 + g[4] + CLR for s in range(1, 8)): ok = False; break
                    if ok and lay == F and any(ol.Contains(P(px + (x - px) * s / 10, py + (y - py) * s / 10)) for zl, ol in FOREIGN if zl == F for s in range(1, 10)): ok = False
                    if ok: best = (x, y, lay); break
                if best: break
            if best: break
        if best:
            x, y, lay = best; add_track(lay, px, py, x, y); add_via(x, y); n_pad += 1
        else:
            failed.append('%s-%s' % (f.GetReference(), p.GetNumber()))

for z in gz.values(): z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(OUT)
print('stitching vias: grid %d, islands %d, pad fan-outs %d; pads still isolated: %s' % (n_grid, n_isl, n_pad, failed or 'none'))
