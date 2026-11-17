"""PCB edits from the 2026-11-14 design audit: clear the bottom copper under the buck (U4) and re-route the signals
that crossed it, with a two-layer maze router (0.1 mm grid; the grid code comes from gnd_rip.py).

usage (KiCad's Python; save to a scratch folder and copy only the .kicad_pcb back, Save() rewrites the .kicad_pro):
  audit_route.py strip IN.kicad_pcb OUT.kicad_pcb     remove footprints + rip nets (removals only, then save)
  audit_route.py route IN.kicad_pcb OUT.kicad_pcb     route the ripped nets (additions only), refill, save
  audit_route.py vias  IN.kicad_pcb OUT.kicad_pcb x,y [x,y ...]   add GND vias where both layers allow one
"""
import sys, math, heapq
import pcbnew

MODE, IN, OUT = sys.argv[1:4]
b = pcbnew.LoadBoard(IN)
mm, toMM = pcbnew.FromMM, pcbnew.ToMM
F, B = pcbnew.F_Cu, pcbnew.B_Cu
LAYS = (F, B)

REMOVE_FP = ["R13", "R14", "D5", "TP6", "TP7", "TP8"]
RIP = ["/Power + 5V/BUCK_EN", "BTN_SENSE", "PI_TXD", "PI_RXD", "BUS_DIR", "PWR_OFF", "BTN_LED", "PWR_BTN_N", "/Pi + Servo Bus/UART4_RXD"]
CORRIDOR = (128.5, 72.6, 146.5, 88.0)       # loose GND stitching vias in here are removed before routing (re-stitched afterwards)
ROUTE = ["PI_TXD", "PI_RXD", "BUS_DIR", "I2C_SDA", "I2C_SCL", "PWR_OFF", "BTN_LED", "PWR_BTN_N", "/Pi + Servo Bus/UART4_RXD"]
if len(sys.argv) > 4 and MODE == "route":
    ROUTE = sys.argv[4].split(",")
# no new signal copper here: the ground under and around the buck (both layers)
RESERVED = [("FB", 116.6, 75.9, 128.3, 84.3),       # under and around U4
            ("F", 130.6, 77.4, 139.4, 84.6)]         # top side under the inductor L1

RES = 0.1
X0, Y0, X1, Y1 = 98.0, 67.0, 176.5, 123.0
W, H = int(round((X1 - X0) / RES)), int(round((Y1 - Y0) / RES))
N = W * H
CLR, VD, VDR, TW = 0.2, 0.6, 0.3, 0.2      # re-routed signals: 0.2 mm tracks, 0.2 mm spacing (rules: 0.12 / 0.15 minimum)
CUT = (154.5, 90.0, 9.0)
VIA_COST = 30.0


def save():
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(OUT)
    print("saved", OUT)


if MODE == "strip":
    vsys = b.FindNet("VSYS")
    for f in b.GetFootprints():
        if f.GetReference() == "U4":
            for p in f.Pads():
                if p.GetNumber() == "3":
                    p.SetNet(vsys)                       # EN tied to VIN
    tracks = [t for t in b.GetTracks() if t.GetNetname() in RIP]
    for t in b.GetTracks():                      # I2C: only the J1 -> U7 legs (the diagonals that fenced the corridor)
        if t.GetNetname() in ("I2C_SDA", "I2C_SCL"):
            pts = [t.GetPosition()] if t.GetClass() == "PCB_VIA" else [t.GetStart(), t.GetEnd()]
            if all(toMM(p.y) < 88.7 and toMM(p.x) < 138.0 for p in pts):
                tracks.append(t)
    gtr = [t for t in b.GetTracks() if t.GetNetname() == "GND" and t.GetClass() == "PCB_TRACK"]
    for v in b.GetTracks():
        p = v.GetPosition()
        if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND" and CORRIDOR[0] < toMM(p.x) < CORRIDOR[2] and CORRIDOR[1] < toMM(p.y) < CORRIDOR[3] \
                and not any(t.HitTest(p) for t in gtr):
            tracks.append(v)
    fps = [f for f in b.GetFootprints() if f.GetReference() in REMOVE_FP]
    print("ripping", len(tracks), "tracks/vias; removing", [f.GetReference() for f in fps])
    for t in tracks:
        b.Remove(t)
    for f in fps:
        b.Remove(f)
    save()
    sys.exit(0)


# ---------------------------------------------------------------- grid (from gnd_rip.py)
def scan(ps, grid, val=1):
    for i in range(ps.OutlineCount()):
        chains = [ps.Outline(i)] + [ps.Hole(i, h) for h in range(ps.HoleCount(i))]
        edges, ymin, ymax = [], 1e9, -1e9
        for ch in chains:
            n = ch.PointCount()
            pts = [(toMM(ch.CPoint(j).x), toMM(ch.CPoint(j).y)) for j in range(n)]
            for j in range(n):
                (xa, ya), (xb, yb) = pts[j], pts[(j + 1) % n]
                if ya != yb:
                    edges.append((xa, ya, xb, yb))
                ymin, ymax = min(ymin, ya), max(ymax, ya)
        iy0, iy1 = max(0, int((ymin - Y0) / RES) - 1), min(H - 1, int((ymax - Y0) / RES) + 1)
        for iy in range(iy0, iy1 + 1):
            yc = Y0 + (iy + 0.5) * RES
            xs = sorted(xa + (yc - ya) * (xb - xa) / (yb - ya) for (xa, ya, xb, yb) in edges if (ya <= yc < yb) or (yb <= yc < ya))
            for k in range(0, len(xs) - 1, 2):
                a = max(0, int(math.ceil((xs[k] - X0) / RES - 0.5)))
                c = min(W - 1, int(math.floor((xs[k + 1] - X0) / RES - 0.5)))
                if c >= a:
                    if isinstance(grid, set):
                        grid.update(range(iy * W + a, iy * W + c + 1))
                    else:
                        grid[iy * W + a: iy * W + c + 1] = bytes([val]) * (c - a + 1)


def poly(item, layer, infl):
    ps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, layer, mm(infl), mm(0.01), pcbnew.ERROR_OUTSIDE)
    return ps


def circle(x, y, r):
    ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
    for k in range(24):
        ps.Append(mm(x + r * math.cos(k * math.pi / 12)), mm(y + r * math.sin(k * math.pi / 12)))
    return ps


def rect(x0, y0, x1, y1):
    ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ps.Append(mm(x), mm(y))
    return ps


def edge_mask(m):
    g = bytearray(N)
    for iy in range(H):
        yc = Y0 + (iy + 0.5) * RES
        for ix in range(W):
            xc = X0 + (ix + 0.5) * RES
            if xc - X0 < m or X1 - xc < m or yc - Y0 < m or Y1 - yc < m or math.hypot(xc - CUT[0], yc - CUT[1]) < CUT[2] + m:
                g[iy * W + ix] = 1
    return g


EDGE_T, EDGE_V = edge_mask(0.5 + TW / 2 + 0.05), edge_mask(0.5 + VD / 2 + 0.05)


POWER = {"VSYS", "+5V_HAT", "/Power + 5V/VBAT", "/Power + 5V/VBAT_IN", "/Power + 5V/VSW", "/Power + 5V/BUCK_SW", "GND", "+3V3"}
SOFT = None                                   # probe mode: {layer: {cell: set(net names)}} for signal tracks, which become crossable


def obstacles(own, reserve=True):
    """blocked grids for a track (ht) / a via (hv) of net `own`; GND pours are not obstacles (they re-flow)"""
    ti, vi = CLR + TW / 2, CLR + VD / 2
    ht = {l: bytearray(EDGE_T) for l in LAYS}
    hv = {l: bytearray(EDGE_V) for l in LAYS}
    for t in b.GetTracks():
        if t.GetNetname() == own:
            continue
        for l in LAYS:
            if t.IsOnLayer(l):
                if SOFT is not None and t.GetClass() == "PCB_TRACK" and t.GetNetname() not in POWER:
                    cells = set(); scan(poly(t, l, ti), cells)
                    for c in cells:
                        SOFT[l].setdefault(c, set()).add(t.GetNetname().split("/")[-1])
                else:
                    scan(poly(t, l, ti), ht[l])
                scan(poly(t, l, vi), hv[l])
    for f in b.GetFootprints():
        for p in f.Pads():
            hole = p.GetDrillSize().x
            x, y = toMM(p.GetPosition().x), toMM(p.GetPosition().y)
            npth = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
            if hole and (npth or p.GetNetname() == own):
                for l in LAYS:
                    scan(circle(x, y, toMM(hole) / 2 + 0.25 + VD / 2), hv[l])
                    if npth:
                        scan(circle(x, y, toMM(hole) / 2 + 0.25 + TW / 2), ht[l])
            if p.GetNetname() == own and not npth:
                continue
            for l in LAYS:
                if p.IsOnLayer(l):
                    scan(poly(p, l, ti), ht[l]); scan(poly(p, l, vi), hv[l])
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() in (own, "GND"):
            continue
        for l in LAYS:
            if z.IsOnLayer(l):
                for infl, g in ((ti, ht[l]), (vi, hv[l])):
                    ps = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(l))
                    ps.Inflate(mm(infl), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.01))
                    scan(ps, g)
    if reserve:
        for ls, rx0, ry0, rx1, ry1 in RESERVED:
            for l in LAYS:
                if ("F" if l == F else "B") in ls:
                    scan(rect(rx0, ry0, rx1, ry1), ht[l])
                scan(rect(rx0 - VD / 2, ry0 - VD / 2, rx1 + VD / 2, ry1 + VD / 2), hv[l])
    return ht, hv


def dilate(cells, r):
    offs = [(dx, dy) for dx in range(-r, r + 1) for dy in range(-r, r + 1) if dx * dx + dy * dy <= r * r]
    out = set()
    for c in cells:
        iy, ix = divmod(c, W)
        for dx, dy in offs:
            x, y = ix + dx, iy + dy
            if 0 <= x < W and 0 <= y < H:
                out.add(y * W + x)
    return out


def dijkstra(src, goal, ht, hv, ct=None, cv=None):
    """ct: {layer: {cell: extra cost}} for stepping onto a cell, cv: {cell: extra cost} for a via (negotiated routing)"""
    INF = float("inf")
    dist = {l: {} for l in LAYS}; prev = {l: {} for l in LAYS}; hp = []
    for li, l in enumerate(LAYS):
        for idx in src[l]:
            if not ht[l][idx]:
                dist[l][idx] = 0.0; hp.append((0.0, li, idx))
    heapq.heapify(hp)
    steps = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (1, 1, 1.414)]
    while hp:
        d, li, idx = heapq.heappop(hp)
        l = LAYS[li]
        if d > dist[l].get(idx, INF):
            continue
        if idx in goal[l]:
            path, cur = [(li, idx)], (li, idx)
            while True:
                p = prev[LAYS[cur[0]]].get(cur[1])
                if p is None:
                    break
                cur = p; path.append(cur)
            return path[::-1]
        iy, ix = divmod(idx, W)
        g = ht[l]
        for dx, dy, c in steps:
            nx, ny = ix + dx, iy + dy
            if not (0 <= nx < W and 0 <= ny < H):
                continue
            n = ny * W + nx
            if g[n] or (dx and dy and (g[iy * W + nx] or g[ny * W + ix])):
                continue
            nd = d + c + (40.0 if SOFT is not None and n in SOFT[l] else 0.0) + (ct[l].get(n, 0.0) if ct else 0.0)
            if nd < dist[l].get(n, INF):
                dist[l][n] = nd; prev[l][n] = (li, idx); heapq.heappush(hp, (nd, li, n))
        if not hv[F][idx] and not hv[B][idx]:
            ol = 1 - li; L2 = LAYS[ol]
            nd = d + VIA_COST + (cv.get(idx, 0.0) if cv else 0.0)
            if nd < dist[L2].get(idx, INF):
                dist[L2][idx] = nd; prev[L2][idx] = (li, idx); heapq.heappush(hp, (nd, ol, idx))
    return None


def xy(idx):
    return X0 + (idx % W + 0.5) * RES, Y0 + (idx // W + 0.5) * RES


def smooth_run(cells, l, free):
    def clear(ca, cb):
        (xa, ya), (xb, yb) = xy(ca), xy(cb)
        n = max(1, int(math.hypot(xb - xa, yb - ya) / 0.04))
        for k in range(n + 1):
            x, y = xa + (xb - xa) * k / n, ya + (yb - ya) * k / n
            if not free(l, int((y - Y0) / RES) * W + int((x - X0) / RES)):
                return False
        return True
    out, i, n = [cells[0]], 0, len(cells)
    while i < n - 1:
        j = n - 1
        while j > i + 1 and not clear(cells[i], cells[j]):
            j -= 1
        out.append(cells[j]); i = j
    return out


def add_track(net, l, a, c, w=TW):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); t.SetEnd(pcbnew.VECTOR2I(mm(c[0]), mm(c[1])))
    t.SetWidth(mm(w)); t.SetLayer(l); t.SetNet(net); b.Add(t)
    return t


def add_via(net, x, y):
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); v.SetWidth(mm(VD)); v.SetDrill(mm(VDR))
    v.SetLayerPair(F, B); v.SetNet(net); b.Add(v)
    return v


def emit(path, net, free, pads):
    def pad_stub(li, idx):
        x, y = xy(idx); pt = pcbnew.VECTOR2I(mm(x), mm(y))
        for p in pads:
            if p.IsOnLayer(LAYS[li]) and p.HitTest(pt):
                c = (toMM(p.GetPosition().x), toMM(p.GetPosition().y))
                if math.hypot(c[0] - x, c[1] - y) > 0.01:
                    add_track(net, LAYS[li], (x, y), c)
                return
    def flush(run):
        if len(run) < 2:
            return
        l = LAYS[run[0][0]]
        pts = [xy(c) for c in (smooth_run([c for _, c in run], l, free) if free else [c for _, c in run])]
        keep = [pts[0]]
        for k in range(1, len(pts) - 1):
            (ax, ay), (bx, by), (cx, cy) = keep[-1], pts[k], pts[k + 1]
            if abs((bx - ax) * (cy - ay) - (by - ay) * (cx - ax)) > 1e-9:
                keep.append(pts[k])
        keep.append(pts[-1])
        for a, c in zip(keep, keep[1:]):
            add_track(net, l, a, c)
    run = [path[0]]
    for stp in path[1:]:
        if stp[0] != run[-1][0]:
            flush(run); add_via(net, *xy(stp[1])); run = [stp]
        else:
            run.append(stp)
    flush(run)
    pad_stub(*path[0]); pad_stub(*path[-1])


def components(net_name):
    objs = [t for t in b.GetTracks() if t.GetNetname() == net_name] + [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net_name]
    parent = list(range(len(objs)))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    shapes = [{l: poly(o, l, 0.0) for l in LAYS if o.IsOnLayer(l)} for o in objs]
    for i in range(len(objs)):
        for j in range(i + 1, len(objs)):
            for l in shapes[i]:
                if l in shapes[j]:
                    a = pcbnew.SHAPE_POLY_SET(shapes[i][l]); a.BooleanIntersection(shapes[j][l])
                    if a.OutlineCount():
                        parent[find(i)] = find(j); break
    comps = {}
    for i in range(len(objs)):
        comps.setdefault(find(i), []).append(i)
    out = []
    for ks in comps.values():
        cells = {l: set() for l in LAYS}
        for k in ks:
            for l, ps in shapes[k].items():
                scan(ps, cells[l])
        out.append(cells)
    return out


def route(net_name):
    net = b.FindNet(net_name)
    pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net_name]
    comps = components(net_name)
    while len(comps) > 1:
        ht, hv = obstacles(net_name)
        comps.sort(key=lambda c: -sum(len(v) for v in c.values()))
        src = comps[-1]
        goal = {l: set().union(*[c[l] for c in comps[:-1]]) for l in LAYS}
        path = dijkstra(src, goal, ht, hv)
        if not path:
            print("  NO PATH for", net_name); return False
        emit(path, net, lambda l, c: not ht[l][c], pads)
        comps = components(net_name)
    n = [t for t in b.GetTracks() if t.GetNetname() == net_name]
    print(f"  {net_name}: {sum(toMM(t.GetLength()) for t in n if t.GetClass() == 'PCB_TRACK'):.1f} mm, {sum(1 for t in n if t.GetClass() == 'PCB_VIA')} vias")
    return True


def negotiate(names, iters=40):
    ok = True
    """route one link per net (the topmost component, i.e. the J1 pin, to the rest) for all nets together:
    every net is routed with the others' current paths as soft obstacles whose cost grows until no two paths clash"""
    RT = int(math.ceil((TW + CLR) / RES - 1e-9))                    # cells: track-track,
    RV = int(math.ceil((TW / 2 + VD / 2 + CLR) / RES - 1e-9))       # track-via,
    RVV = int(math.ceil((VD + CLR) / RES - 1e-9))                   # via-via centre spacing
    jobs = {}
    for name in names:
        comps = components(name)
        comps.sort(key=lambda c: -min(min(v) for v in c.values() if v))
        src = comps.pop()
        goal = {l: set().union(*[c[l] for c in comps]) for l in LAYS}
        ht, hv = obstacles(name)
        jobs[name] = dict(src=src, goal=goal, ht=ht, hv=hv, path=None)
    hist = {l: {} for l in LAYS}; histv = {}
    occ = {}                                    # name -> (track cells per layer, via cells)
    pres = 4.0
    def footprint(path):
        tc = {l: set() for l in LAYS}; vc = set()
        for k, (li, c) in enumerate(path):
            tc[LAYS[li]].add(c)
            if k and path[k - 1][0] != li:
                vc.add(c)
        return tc, vc
    for it in range(iters):
        clash = 0
        for name in names:
            j = jobs[name]
            ct = {l: dict(hist[l]) for l in LAYS}; cv = dict(histv)
            for other, (tc, vc) in occ.items():
                if other == name:
                    continue
                for l in LAYS:
                    for c in dilate(tc[l], RT) | dilate(vc, RV):
                        ct[l][c] = ct[l].get(c, 0.0) + pres
                    for c in dilate(tc[l], RV) | dilate(vc, RVV):
                        cv[c] = cv.get(c, 0.0) + pres
            path = dijkstra(j["src"], j["goal"], j["ht"], j["hv"], ct, cv)
            if not path:
                print("  NO PATH for", name); return False
            j["path"] = path; occ[name] = footprint(path)
        for name in names:                      # clashes -> history cost
            tc, vc = occ[name]
            for other, (tc2, vc2) in occ.items():
                if other <= name:
                    continue
                for l in LAYS:
                    bad = (tc[l] & (dilate(tc2[l], RT) | dilate(vc2, RV))) | (vc & dilate(tc2[l], RV))
                    for c in bad:
                        hist[l][c] = hist[l].get(c, 0.0) + 2.0
                    clash += len(bad)
                badv = vc & dilate(vc2, RVV)
                for c in badv:
                    histv[c] = histv.get(c, 0.0) + 4.0
                clash += len(badv)
                allbad = set(badv)
                for l in LAYS:
                    allbad |= (tc[l] & (dilate(tc2[l], RT) | dilate(vc2, RV))) | (vc & dilate(tc2[l], RV))
                if allbad and it % 10 == 9:
                    xs = [xy(c) for c in allbad]
                    print(f"    {name} x {other}: {len(allbad)} cells around ({sum(x for x, _ in xs) / len(xs):.1f},{sum(y for _, y in xs) / len(xs):.1f}), "
                          f"x {min(x for x, _ in xs):.1f}..{max(x for x, _ in xs):.1f} y {min(y for _, y in xs):.1f}..{max(y for _, y in xs):.1f}")
        print(f"  iteration {it}: {clash} clashing cells, lengths " + " ".join(f"{len(jobs[n]['path']) * RES:.0f}" for n in names))
        if not clash:
            break
        pres = min(pres * 1.5, 400.0)
    else:
        ok = False                              # still emit the paths, so the clash can be looked at
    for name in names:
        j = jobs[name]; net = b.FindNet(name)
        pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == name]
        blocked = {l: set() for l in LAYS}
        for other, (tc, vc) in occ.items():
            if other != name:
                for l in LAYS:
                    blocked[l] |= dilate(tc[l], RT) | dilate(vc, RV)
        emit(j["path"], net, (lambda l, c, ht=j["ht"], bl=blocked: not ht[l][c] and c not in bl[l]) if ok else None, pads)
    return ok


if MODE == "route":
    gnd = b.FindNet("GND"); vsys = b.FindNet("VSYS")
    u4 = {p.GetNumber(): p for f in b.GetFootprints() if f.GetReference() == "U4" for p in f.Pads() if p.GetNumber() in ("2", "3")}
    p2, p3 = u4["2"].GetPosition(), u4["3"].GetPosition()
    add_track(vsys, F, (toMM(p2.x), toMM(p2.y)), (toMM(p3.x), toMM(p3.y)), 0.5)      # EN (pin 3) to VIN (pin 2)
    for f in b.GetFootprints():                      # IMU header pads 2.0 -> 1.7 mm: a track fits between two pins
        if f.GetReference() == "U7":
            for p in f.Pads():
                if p.GetNumber() and toMM(p.GetDrillSize().x) < 1.5:
                    for l in LAYS:
                        p.SetSize(l, pcbnew.VECTOR2I(mm(1.7), mm(1.7)))
    ok = negotiate(ROUTE)
    if ok:
        ok = all([route(n) for n in ROUTE])          # any pad the first link did not reach
    print("all routed" if ok else "ROUTING INCOMPLETE")
    save()
elif MODE == "probe":                         # which signal tracks does each net's cheapest path cross?
    for f in b.GetFootprints():
        if f.GetReference() == "U7":
            for p in f.Pads():
                if p.GetNumber() and toMM(p.GetDrillSize().x) < 1.5:
                    for l in LAYS:
                        p.SetSize(l, pcbnew.VECTOR2I(mm(1.7), mm(1.7)))
    for name in sys.argv[4].split(","):
        SOFT = {l: {} for l in LAYS}
        ht, hv = obstacles(name)
        comps = components(name)
        comps.sort(key=lambda c: -min(min(v) for v in c.values() if v))      # topmost component (the J1 pin) last
        for _ in (0,):
            src = comps.pop()
            goal = {l: set().union(*[c[l] for c in comps]) for l in LAYS}
            path = dijkstra(src, goal, ht, hv)
            if not path:
                print(name, "NO PATH even when crossing signals"); break
            crossed = {}
            for li, c in path:
                for n in SOFT[LAYS[li]].get(c, ()):
                    crossed[n] = crossed.get(n, 0) + 1
            (xa, ya), (xb, yb) = xy(path[0][1]), xy(path[-1][1])
            print(f"{name}: ({xa:.1f},{ya:.1f})->({xb:.1f},{yb:.1f}) {len(path) * RES:.0f} mm, vias {sum(1 for a, c in zip(path, path[1:]) if a[0] != c[0])}, crosses {crossed}")
elif MODE == "tidy":                          # value/net sync, then removals (stubs left where R13 and D5 were)
    for f in b.GetFootprints():
        if f.GetReference() == "J1":
            for p in f.Pads():
                if p.GetNumber() == "22":
                    p.SetNetCode(0)                  # GPIO25 is unconnected now
        if f.GetReference() in ("R28", "R29"):
            f.SetValue("470")
            for fld in f.GetFields():
                if fld.GetName() == "MPN": fld.SetText("RMCF0805FT470R")
                if fld.GetName() == "DigiKey": fld.SetText("RMCF0805FT470RCT-ND")
                if fld.GetName() == "Manufacturer": fld.SetText("Stackpole Electronics")
    def near(p, x, y):
        return abs(toMM(p.x) - x) < 0.03 and abs(toMM(p.y) - y) < 0.03
    dead = []
    for t in b.GetTracks():
        n = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            if n == "VSYS" and near(t.GetPosition(), 119.0, 84.27): dead.append(t)
        elif n == "VSYS" and (near(t.GetStart(), 118.5, 83.4) or near(t.GetEnd(), 118.5, 83.4)): dead.append(t)
        elif n.endswith("PB_N") and t.GetLayer() == B and all(106.9 < toMM(p.x) < 109.8 and 113.5 < toMM(p.y) < 116.8 for p in (t.GetStart(), t.GetEnd())):
            dead.append(t)                       # the bottom branch that only went to D5
    print("removing", len(dead), "stub items")
    for t in dead:
        b.Remove(t)
    save()
elif MODE == "vias":
    gnd = b.FindNet("GND")
    ht, hv = obstacles("GND", reserve=False)
    add_track(gnd, F, (115.5, 77.44), (118.5, 77.44), 0.5)      # C8 and C9 ground pads tied on top, with a via between them
    zf = [z for z in b.Zones() if z.GetNetname() == "GND"]
    def poured(x, y):
        pt = pcbnew.VECTOR2I(mm(x), mm(y))
        return all(any(z.IsOnLayer(l) and z.HitTestFilledArea(l, pt) for z in zf) for l in LAYS)
    placed = []
    def try_via(x, y, need_pour):
        idx = int((y - Y0) / RES) * W + int((x - X0) / RES)
        if hv[F][idx] or hv[B][idx] or (need_pour and not poured(x, y)) or any(math.hypot(x - px, y - py) < (1.2 if need_pour else 0.85) for px, py in placed):
            return False
        add_via(gnd, x, y); placed.append((x, y)); return True
    for v in b.GetTracks():
        if v.GetClass() == "PCB_VIA" and v.GetNetname() == "GND":
            placed.append((toMM(v.GetPosition().x), toMM(v.GetPosition().y)))
    for a in sys.argv[4:]:
        x, y = map(float, a.split(","))
        print("  via" if try_via(x, y, False) else "  blocked:", a)
    n = 0                                        # stitching grid where both layers are ground (corridor + buck area)
    gy = 73.4
    while gy < 88.0:
        gx = 111.5
        while gx < 146.5:
            n += try_via(gx, gy, True)
            gx += 2.4
        gy += 2.4
    print("  stitching vias added:", n)
    save()
