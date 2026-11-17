"""GND pocket repair with local rip-up: for each isolated GND island, find the cheapest GND path to the main GND that
may cross signal tracks (high cost); rip up only the crossed signal track chains, add the GND link, and re-route each
displaced signal with a maze search. Commit only if every displaced signal re-routes; otherwise undo.
usage: gnd_rip.py IN.kicad_pcb OUT.kicad_pcb [added.json]"""
import sys, math, heapq, json
import pcbnew

IN, OUT = sys.argv[1:3]
JOUT = sys.argv[3] if len(sys.argv) > 3 else None
b = pcbnew.LoadBoard(IN)
mm, toMM = pcbnew.FromMM, pcbnew.ToMM
F, B = pcbnew.F_Cu, pcbnew.B_Cu
LAYS = (F, B)
RES = 0.1
_bb = b.GetBoardEdgesBoundingBox()      # outline from the board (was hard-coded for the 78.5 x 56 board)
X0, Y0, X1, Y1 = toMM(_bb.GetX()), toMM(_bb.GetY()), toMM(_bb.GetRight()), toMM(_bb.GetBottom())
W, H = int(round((X1 - X0) / RES)), int(round((Y1 - Y0) / RES))
N = W * H
CLR, VD, VDR = 0.22, 0.6, 0.3
GTW, STW = 0.2, 0.2                     # GND link width, re-routed signal width
CUT = (0.0, 0.0, -1e9)                  # no fan cutout since 2026-11-15 (was (154.5, 90.0, 9.0))
VIA_COST, SOFT_COST = 15.0, 60.0
POWER = {"VSYS", "+5V_HAT", "/Power + 5V/VBAT", "/Power + 5V/VBAT_IN", "/Power + 5V/VSW", "/Power + 5V/BUCK_SW", "GND"}
gnd = b.FindNet("GND")
added_items = []                       # for re-adding after a later SES import
attempt = []                           # pcbnew items created during the current attempt
PARK = pcbnew.VECTOR2I(mm(10), mm(10))


def park(o):
    """take an item out of play without b.Remove() (removals break later SWIG calls): net 0, moved off the board"""
    o.SetNetCode(0)
    if o.GetClass() == "PCB_VIA":
        o.SetPosition(PARK)
    else:
        o.SetStart(PARK); o.SetEnd(pcbnew.VECTOR2I(mm(10), mm(10.01)))


def live_tracks():
    return [t for t in b.GetTracks() if not (t.GetNetCode() == 0 and toMM(t.GetStart().x) < 50)]


def refill(never=True):
    for z in b.Zones():
        if z.GetNetname() == "GND":
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER if never else pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())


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
                    if isinstance(grid, dict):
                        for ix in range(a, c + 1):
                            grid.setdefault(iy * W + ix, set()).add(val)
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


EDGEMASK = {}
def edge_mask(m):
    if m not in EDGEMASK:
        g = bytearray(N)
        for iy in range(H):
            yc = Y0 + (iy + 0.5) * RES
            for ix in range(W):
                xc = X0 + (ix + 0.5) * RES
                if xc - X0 < m or X1 - xc < m or yc - Y0 < m or Y1 - yc < m or math.hypot(xc - CUT[0], yc - CUT[1]) < CUT[2] + m:
                    g[iy * W + ix] = 1
        EDGEMASK[m] = g
    return EDGEMASK[m]


def obstacles(tw, own_net=None, soft_signals=False):
    """blocked grids for a track of width tw / a via, for copper of net own_net (None = GND search).
    soft_signals: signal tracks go to separate soft grids + an id map (cell -> track ids) instead of hard."""
    ti, vi = CLR + tw / 2, CLR + VD / 2
    ht = {l: bytearray(edge_mask(0.5 + tw / 2 + 0.05)) for l in LAYS}
    hv = {l: bytearray(edge_mask(0.5 + VD / 2 + 0.05)) for l in LAYS}
    st = {l: bytearray(N) for l in LAYS}
    ids = {l: {} for l in LAYS}
    tracks = live_tracks()
    me = own_net if own_net is not None else "GND"
    for k, t in enumerate(tracks):
        n = t.GetNetname()
        if n == me:
            continue
        soft = soft_signals and t.GetClass() == "PCB_TRACK" and n not in POWER
        for l in LAYS:
            if t.IsOnLayer(l):
                if soft:
                    scan(poly(t, l, ti), st[l]); scan(poly(t, l, ti), ids[l], k)
                else:
                    scan(poly(t, l, ti), ht[l])
                scan(poly(t, l, vi), hv[l])
    for f in b.GetFootprints():
        for p in f.Pads():
            hole = p.GetDrillSize().x
            x, y = toMM(p.GetPosition().x), toMM(p.GetPosition().y)
            if hole and (p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or p.GetNetname() == me):
                for l in LAYS:
                    scan(circle(x, y, toMM(hole) / 2 + 0.25 + tw / 2), ht[l]); scan(circle(x, y, toMM(hole) / 2 + 0.25 + VD / 2), hv[l])
            if p.GetNetname() == me and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                continue
            for l in LAYS:
                if p.IsOnLayer(l):
                    scan(poly(p, l, ti), ht[l]); scan(poly(p, l, vi), hv[l])
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() == me or z.GetNetname() == "GND":
            continue                    # GND pours re-flow around signals; the GND search itself treats them as targets
        for l in LAYS:
            if z.IsOnLayer(l):
                for infl, g in ((ti, ht[l]), (vi, hv[l])):
                    ps = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(l))
                    ps.Inflate(mm(infl), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.01))
                    scan(ps, g)
    return ht, hv, st, ids, tracks


def dijkstra(src, goal, ht, hv, st=None):
    INF = float("inf")
    dist = {l: {} for l in LAYS}
    prev = {l: {} for l in LAYS}
    hp = []
    for li, l in enumerate(LAYS):
        for idx in src[l]:
            if not ht[l][idx]:
                dist[l][idx] = 0.0; hp.append((0.0, li, idx))
    heapq.heapify(hp)
    steps = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (1, 1, 1.414)]
    while hp:
        d, li, idx = heapq.heappop(hp)
        l = LAYS[li]
        if d > dist[l].get(idx, INF): continue
        if idx in goal[l]:
            path, cur = [(li, idx)], (li, idx)
            while cur in prev[LAYS[cur[0]]] or cur[1] in prev[LAYS[cur[0]]]:
                p = prev[LAYS[cur[0]]].get(cur[1])
                if p is None: break
                cur = p; path.append(cur)
            return path[::-1]
        iy, ix = divmod(idx, W)
        g = ht[l]; s = st[l] if st else None
        for dx, dy, c in steps:
            nx, ny = ix + dx, iy + dy
            if not (0 <= nx < W and 0 <= ny < H): continue
            n = ny * W + nx
            if g[n]: continue
            if dx and dy and (g[iy * W + nx] or g[ny * W + ix]): continue
            nd = d + c + (SOFT_COST if s and s[n] else 0.0)
            if nd < dist[l].get(n, INF):
                dist[l][n] = nd; prev[l][n] = (li, idx); heapq.heappush(hp, (nd, li, n))
        if not hv[F][idx] and not hv[B][idx] and not (st and (st[F][idx] or st[B][idx])):
            ol = 1 - li; L2 = LAYS[ol]
            nd = d + VIA_COST
            if nd < dist[L2].get(idx, INF):
                dist[L2][idx] = nd; prev[L2][idx] = (li, idx); heapq.heappush(hp, (nd, ol, idx))
    return None


def smooth_run(cells, l, free):
    """greedy line-of-sight simplification of a same-layer run of grid cells"""
    def clear(ca, cb):
        xa, ya = X0 + (ca % W + 0.5) * RES, Y0 + (ca // W + 0.5) * RES
        xb, yb = X0 + (cb % W + 0.5) * RES, Y0 + (cb // W + 0.5) * RES
        n = max(1, int(math.hypot(xb - xa, yb - ya) / 0.04))
        for k in range(n + 1):
            x, y = xa + (xb - xa) * k / n, ya + (yb - ya) * k / n
            c = int((y - Y0) / RES) * W + int((x - X0) / RES)
            if not free(l, c): return False
        return True
    out, i, n = [cells[0]], 0, len(cells)
    while i < n - 1:
        j = n - 1
        while j > i + 1 and not clear(cells[i], cells[j]): j -= 1
        out.append(cells[j]); i = j
    return out


def emit(path, net, tw, free=None):
    xy = lambda idx: (X0 + (idx % W + 0.5) * RES, Y0 + (idx // W + 0.5) * RES)
    items = []
    run = [path[0]]
    def flush(run):
        if len(run) < 2: return
        l = LAYS[run[0][0]]
        cells = [c for _, c in run]
        pts = [xy(c) for c in (smooth_run(cells, l, free) if free else cells)]
        keep = [pts[0]]
        for k in range(1, len(pts) - 1):
            (ax, ay), (bx_, by), (cx, cy) = keep[-1], pts[k], pts[k + 1]
            if abs((bx_ - ax) * (cy - ay) - (by - ay) * (cx - ax)) > 1e-9: keep.append(pts[k])
        keep.append(pts[-1])
        for (xa, ya), (xb, yb) in zip(keep, keep[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(xa), mm(ya))); t.SetEnd(pcbnew.VECTOR2I(mm(xb), mm(yb)))
            t.SetWidth(mm(tw)); t.SetLayer(l); t.SetNet(net); b.Add(t); items.append(t); attempt.append(t)
            added_items.append(["trk", net.GetNetname(), "F" if l == F else "B", [[xa, ya], [xb, yb]], tw])
    for stp in path[1:]:
        if stp[0] != run[-1][0]:
            flush(run)
            x, y = xy(stp[1])
            v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); v.SetWidth(mm(VD)); v.SetDrill(mm(VDR))
            v.SetLayerPair(F, B); v.SetNet(net); b.Add(v); items.append(v); attempt.append(v)
            added_items.append(["via", net.GetNetname(), x, y, VD, VDR])
            run = [stp]
        else:
            run.append(stp)
    flush(run)
    return items


def cells_of_polys(entries):
    s = {l: set() for l in LAYS}
    for (l, ps, i) in entries:
        one = pcbnew.SHAPE_POLY_SET(); one.AddOutline(ps.Outline(i))
        for h in range(ps.HoleCount(i)): one.AddHole(ps.Hole(i, h))
        g = {}
        scan(one, g, 1)
        s[l].update(g.keys())
    return s


def gnd_groups():
    refill(True)
    polys = []
    for z in b.Zones():
        if z.GetNetname() != "GND" or z.GetIsRuleArea(): continue
        for l in LAYS:
            if z.IsOnLayer(l):
                ps = z.GetFilledPolysList(l)
                for i in range(ps.OutlineCount()):
                    polys.append((l, ps, i))
    parent = list(range(len(polys)))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    P = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
    def where(l, x, y):
        for k, (ll, ps, i) in enumerate(polys):
            if ll == l and ps.Outline(i).PointInside(P(x, y)) and ps.Contains(P(x, y)): return k
    def ring(l, x, y):
        k = where(l, x, y)
        if k is not None: return k
        for r in (0.5, 0.8, 1.1, 1.5, 1.9):
            for a in range(12):
                k = where(l, x + r * math.cos(a * math.pi / 6), y + r * math.sin(a * math.pi / 6))
                if k is not None: return k
    links = []
    for t in live_tracks():
        if t.GetNetname() != "GND": continue
        if t.GetClass() == "PCB_VIA":
            links.append((toMM(t.GetPosition().x), toMM(t.GetPosition().y)))
        else:
            ks = list({k for k in (ring(t.GetLayer(), toMM(t.GetStart().x), toMM(t.GetStart().y)), ring(t.GetLayer(), toMM(t.GetEnd().x), toMM(t.GetEnd().y))) if k is not None})
            for k in ks[1:]: parent[find(k)] = find(ks[0])
    padinfo = []
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() != "GND": continue
            x, y = toMM(p.GetPosition().x), toMM(p.GetPosition().y)
            padinfo.append((f.GetReference() + "-" + p.GetNumber(), x, y, [l for l in LAYS if p.IsOnLayer(l)]))
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH: links.append((x, y))
    for x, y in links:
        a, c = ring(F, x, y), ring(B, x, y)
        if a is not None and c is not None: parent[find(a)] = find(c)
    area = lambda k: abs(polys[k][1].Outline(polys[k][2]).Area())
    main = find(max(range(len(polys)), key=area))
    groups = {}
    for k in range(len(polys)): groups.setdefault(find(k), []).append(k)
    out = []
    for g, ks in groups.items():
        if g == main: continue
        pads = [n for (n, x, y, ls) in padinfo if any(ring(l, x, y) in ks for l in ls)]
        if pads: out.append((pads, [polys[k] for k in ks]))
    return [polys[k] for k in groups[main]], out


# ------------------------------------------------------------------ net connectivity (for re-routing a signal)
def net_components(net_name):
    """components of a net's pads/tracks/vias (touching endpoints / pad areas); returns list of (cells per layer)"""
    items = [t for t in live_tracks() if t.GetNetname() == net_name]
    pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == net_name]
    objs = items + pads
    parent = list(range(len(objs)))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    shapes = []
    for o in objs:
        ls = [l for l in LAYS if o.IsOnLayer(l)]
        shapes.append({l: poly(o, l, 0.0) for l in ls})
    for i in range(len(objs)):
        for j in range(i + 1, len(objs)):
            for l in shapes[i]:
                if l in shapes[j]:
                    a = pcbnew.SHAPE_POLY_SET(shapes[i][l]); a.BooleanIntersection(shapes[j][l])
                    if a.OutlineCount():
                        parent[find(i)] = find(j); break
    comps = {}
    for i in range(len(objs)): comps.setdefault(find(i), []).append(i)
    out = []
    for ks in comps.values():
        cells = {l: set() for l in LAYS}
        for k in ks:
            for l, ps in shapes[k].items():
                g = {}; scan(ps, g, 1); cells[l].update(g.keys())
        out.append(cells)
    return out


def chain_of(track, tracks):
    """the run of segments of track's net between junctions (pads, vias, branches) that contains track"""
    net = track.GetNetname()
    segs = [t for t in tracks if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net]
    key = lambda p, l: (p.x, p.y, l)
    ends = {}
    for t in segs:
        for p in (t.GetStart(), t.GetEnd()):
            ends.setdefault(key(p, t.GetLayer()), []).append(t)
    stops = set()
    for t in tracks:
        if t.GetClass() == "PCB_VIA" and t.GetNetname() == net:
            for l in LAYS: stops.add(key(t.GetPosition(), l))
    padpos = []
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() == net:
                padpos.append(p)
    def at_pad(pt, l):
        return any(p.IsOnLayer(l) and p.HitTest(pt) for p in padpos)
    chain, todo = {id(track): track}, [track]
    while todo:
        t = todo.pop()
        for p in (t.GetStart(), t.GetEnd()):
            k = key(p, t.GetLayer())
            if k in stops or at_pad(p, t.GetLayer()) or len(ends.get(k, [])) != 2: continue
            for u in ends[k]:
                if id(u) not in chain: chain[id(u)] = u; todo.append(u)
    return list(chain.values())


def reroute(net_name):
    comps = net_components(net_name)
    if len(comps) <= 1: return True
    net = b.FindNet(net_name)
    ht, hv, _, _, _ = obstacles(STW, own_net=net_name)
    while len(comps) > 1:
        comps.sort(key=lambda c: -sum(len(v) for v in c.values()))
        src = comps[-1]
        goal = {l: set().union(*[c[l] for c in comps[:-1]]) for l in LAYS}
        path = dijkstra(src, goal, ht, hv)
        if not path: return False
        emit(path, net, STW, free=lambda l, c: not ht[l][c])
        comps = net_components(net_name)
    return True


# ------------------------------------------------------------------ main loop
main, pockets = gnd_groups()
print("pockets:", [p for p, _ in pockets])
results = []
removed_victims = []
for pads, entries in pockets:
    main, cur = gnd_groups()
    still = [e for p, e in cur if set(p) & set(pads)]
    if not still:
        results.append((pads, "already joined")); continue
    entries = still[0]
    pocket_pads = [p for p, e in cur if set(p) & set(pads)][0]
    n_pockets_before = len(cur)
    ht, hv, st, ids, tracks = obstacles(GTW, soft_signals=True)
    goal = cells_of_polys(main)
    src = {l: set() for l in LAYS}
    for f in b.GetFootprints():
        for pd in f.Pads():
            if f.GetReference() + "-" + pd.GetNumber() in pocket_pads:
                for l in LAYS:
                    if pd.IsOnLayer(l):
                        g = {}; scan(poly(pd, l, 0.0), g, 1); src[l].update(g.keys())
    path = dijkstra(src, goal, ht, hv, st)
    if not path:
        results.append((pads, "no path")); continue
    crossed = set()
    for li, c in path:
        crossed |= ids[LAYS[li]].get(c, set())
    victims = {}
    for k in crossed:
        for t in chain_of(tracks[k], tracks):
            victims[id(t)] = t
    saved = [(t, t.GetNet(), pcbnew.VECTOR2I(t.GetStart()), pcbnew.VECTOR2I(t.GetEnd())) for t in victims.values()]
    nets = sorted({t.GetNetname() for t in victims.values()})
    for t in victims.values():
        park(t)
    n_before = len(added_items)
    attempt.clear()
    onpath = {l: {c for li, c in path if LAYS[li] == l} for l in LAYS}
    emit(path, gnd, GTW, free=lambda l, c: (not ht[l][c] and not st[l][c]) or c in onpath[l])
    ok = all(reroute(n) for n in nets)
    if ok:                                          # dangling vias left by the ripped-up chains
        for n in nets:
            ends = {(t.GetStart().x, t.GetStart().y) for t in live_tracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == n} | \
                   {(t.GetEnd().x, t.GetEnd().y) for t in live_tracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == n}
            for v in live_tracks():
                if v.GetClass() == "PCB_VIA" and v.GetNetname() == n and (v.GetPosition().x, v.GetPosition().y) not in ends:
                    park(v)
        _, after = gnd_groups()                     # verify on the refilled board
        ok = not any(set(p) & set(pads) for p, _ in after) and len(after) < n_pockets_before
        if not ok:
            nets = nets + ["(GND check failed)"]
    if ok:
        results.append((pads, f"joined, re-routed {nets}" if nets else "joined"))
        removed_victims.extend(t for t, _, _, _ in saved)
    else:                                           # undo: park everything this attempt created, restore the victims
        for it in attempt: park(it)
        del added_items[n_before:]
        for t, net, s0, e0 in saved:
            t.SetNet(net); t.SetStart(s0); t.SetEnd(e0)
        results.append((pads, f"undone (re-route failed for {nets})"))
refill(False)
for t in list(b.GetTracks()):                      # deletions only now, right before saving
    if t.GetNetCode() == 0 and toMM(t.GetStart().x) < 50:
        b.Remove(t)
b.Save(OUT)
if JOUT:
    json.dump(added_items, open(JOUT, "w"))
for r in results: print(r)
