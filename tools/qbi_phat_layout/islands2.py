"""List copper islands of a net that aren't joined to the main body (fill polygons joined through vias / THT pads).
usage: islands2.py BOARD [NET]   (refills zones with island removal off, like stitch.py's analysis)"""
import sys, math
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
NET = sys.argv[2] if len(sys.argv) > 2 else "GND"
toMM, mm = pcbnew.ToMM, pcbnew.FromMM
F, B = pcbnew.F_Cu, pcbnew.B_Cu
P = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
zs = [z for z in b.Zones() if z.GetNetname() == NET and not z.GetIsRuleArea()]
for z in zs:
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
polys = []                       # (layer, SHAPE_LINE_CHAIN-ish outline index in a set)
sets = []
for z in zs:
    for l in (F, B):
        if z.IsOnLayer(l):
            ps = z.GetFilledPolysList(l)
            for i in range(ps.OutlineCount()):
                polys.append((l, ps, i))
parent = list(range(len(polys)))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def where(l, x, y):
    for k, (ll, ps, i) in enumerate(polys):
        if ll == l and ps.Outline(i).PointInside(P(x, y)) and ps.Contains(P(x, y)):
            return k
    return None
def ring(l, x, y):
    k = where(l, x, y)
    if k is not None: return k
    for r in (0.5, 0.8, 1.1, 1.5, 1.9):
        for a in range(12):
            k = where(l, x + r * math.cos(a * math.pi / 6), y + r * math.sin(a * math.pi / 6))
            if k is not None: return k
links, items = [], []
for t in b.GetTracks():
    if t.GetNetname() != NET: continue
    if t.GetClass() == "PCB_VIA":
        x, y = toMM(t.GetPosition().x), toMM(t.GetPosition().y); links.append((x, y)); items.append(("via", x, y))
    else:   # tracks join the polygons they touch on their layer
        l = t.GetLayer()
        ks = {k for k in (ring(l, toMM(t.GetStart().x), toMM(t.GetStart().y)), ring(l, toMM(t.GetEnd().x), toMM(t.GetEnd().y))) if k is not None}
        ks = list(ks)
        for k in ks[1:]: parent[find(k)] = find(ks[0])
pads = []
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() != NET: continue
        x, y = toMM(p.GetPosition().x), toMM(p.GetPosition().y)
        pads.append((f.GetReference() + "-" + p.GetNumber(), x, y, p.IsOnLayer(F), p.IsOnLayer(B), p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH))
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH: links.append((x, y))
for x, y in links:
    a, c = ring(F, x, y), ring(B, x, y)
    if a is not None and c is not None: parent[find(a)] = find(c)
area = lambda k: abs(polys[k][1].Outline(polys[k][2]).Area()) / 1e12
main = find(max(range(len(polys)), key=area))
groups = {}
for k in range(len(polys)):
    groups.setdefault(find(k), []).append(k)
for g, ks in groups.items():
    if g == main: continue
    xs0, ys0, xs1, ys1 = 1e9, 1e9, -1e9, -1e9
    for k in ks:
        bb = polys[k][1].Outline(polys[k][2]).BBox()
        xs0, ys0, xs1, ys1 = min(xs0, toMM(bb.GetLeft())), min(ys0, toMM(bb.GetTop())), max(xs1, toMM(bb.GetRight())), max(ys1, toMM(bb.GetBottom()))
    inside = [n for (n, x, y, onF, onB, pth) in pads if any(k in ks for k in [ring(l, x, y) for l in (F, B) if (onF if l == F else onB)])]
    if not inside: continue
    lay = "+".join(sorted({"F" if polys[k][0] == F else "B" for k in ks}))
    print(f"ISLAND {lay} bbox ({xs0:.1f},{ys0:.1f})-({xs1:.1f},{ys1:.1f}) area {sum(area(k) for k in ks):.1f} mm2 pads {inside}")
