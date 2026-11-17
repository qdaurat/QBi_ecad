"""GND repair by maze routing: join every isolated GND island (with pads) to the main GND with new GND tracks/vias,
threading through existing gaps on both layers. Existing copper is never moved.
usage: gnd_maze.py IN.kicad_pcb OUT.kicad_pcb
Grid 0.1 mm, 2 layers. Obstacles = every non-GND copper item as KiCad's own polygon inflated by clearance + half track
width (tracks) or + via radius (vias), board edge and cutout. Dijkstra from the island's copper to main-GND copper."""
import sys, math, heapq
import pcbnew

IN, OUT = sys.argv[1:3]
b = pcbnew.LoadBoard(IN)
mm, toMM = pcbnew.FromMM, pcbnew.ToMM
F, B = pcbnew.F_Cu, pcbnew.B_Cu
LAYS = (F, B)
RES = 0.1
_bb = b.GetBoardEdgesBoundingBox()      # outline from the board (was hard-coded for the 78.5 x 56 board)
X0, Y0, X1, Y1 = toMM(_bb.GetX()), toMM(_bb.GetY()), toMM(_bb.GetRight()), toMM(_bb.GetBottom())
W, H = int(round((X1 - X0) / RES)), int(round((Y1 - Y0) / RES))
N = W * H
CLR, TW, VD, VDR = 0.22, 0.2, 0.6, 0.3
TINF, VINF = CLR + TW / 2, CLR + VD / 2
CUT = (0.0, 0.0, -1e9)                  # no fan cutout since 2026-11-15 (was (154.5, 90.0, 9.0))
VIA_COST = 15.0
gnd = b.FindNet("GND")


def fill_gnd():
    for z in b.Zones():
        if z.GetNetname() == "GND":
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())


def scan(ps, grid, val=1):
    """even-odd scanline fill of a SHAPE_POLY_SET (outlines with holes) at cell centres"""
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
                    grid[iy * W + a: iy * W + c + 1] = bytes([val]) * (c - a + 1)


def item_poly(item, layer, infl):
    ps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, layer, mm(infl), mm(0.01), pcbnew.ERROR_OUTSIDE)
    return ps


def circle_poly(x, y, r):
    ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
    for k in range(24):
        ps.Append(mm(x + r * math.cos(k * math.pi / 12)), mm(y + r * math.sin(k * math.pi / 12)))
    return ps


# ------------------------------------------------------------------ obstacles
def build_obstacles():
    bt = {l: bytearray(N) for l in LAYS}          # blocked for a GND track centre line
    bv = {l: bytearray(N) for l in LAYS}          # blocked for a GND via centre
    for t in b.GetTracks():
        if t.GetNetname() == "GND":
            continue
        for l in LAYS:
            if t.IsOnLayer(l):
                scan(item_poly(t, l, TINF), bt[l]); scan(item_poly(t, l, VINF), bv[l])
    for f in b.GetFootprints():
        for p in f.Pads():
            hole = p.GetDrillSize().x
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or (hole and p.GetNetname() == "GND"):
                if hole:                         # keep GND tracks/vias off every hole edge (hole clearance)
                    x, y = toMM(p.GetPosition().x), toMM(p.GetPosition().y)
                    for l in LAYS:
                        scan(circle_poly(x, y, toMM(hole) / 2 + 0.25 + TW / 2), bt[l]); scan(circle_poly(x, y, toMM(hole) / 2 + 0.25 + VD / 2), bv[l])
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    continue
            if p.GetNetname() == "GND":
                continue
            for l in LAYS:
                if p.IsOnLayer(l):
                    scan(item_poly(p, l, TINF), bt[l]); scan(item_poly(p, l, VINF), bv[l])
    for z in b.Zones():
        if z.GetNetname() == "GND" or z.GetIsRuleArea():
            continue
        for l in LAYS:
            if z.IsOnLayer(l):
                for infl, g in ((TINF, bt[l]), (VINF, bv[l])):
                    ps = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(l))
                    ps.Inflate(mm(infl), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.01))
                    scan(ps, g)
    # board edge and cutout
    for l in LAYS:
        for g, m in ((bt[l], 0.5 + TW / 2 + 0.05), (bv[l], 0.5 + VD / 2 + 0.05)):
            for iy in range(H):
                yc = Y0 + (iy + 0.5) * RES
                for ix in range(W):
                    xc = X0 + (ix + 0.5) * RES
                    if xc - X0 < m or X1 - xc < m or yc - Y0 < m or Y1 - yc < m or math.hypot(xc - CUT[0], yc - CUT[1]) < CUT[2] + m:
                        g[iy * W + ix] = 1
    return bt, bv


# ------------------------------------------------------------------ GND islands (as in islands2.py)
def gnd_groups():
    fill_gnd()
    zs = [z for z in b.Zones() if z.GetNetname() == "GND" and not z.GetIsRuleArea()]
    polys = []
    for z in zs:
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
            if ll == l and ps.Outline(i).PointInside(P(x, y)) and ps.Contains(P(x, y)):
                return k
    def ring(l, x, y):
        k = where(l, x, y)
        if k is not None: return k
        for r in (0.5, 0.8, 1.1, 1.5, 1.9):
            for a in range(12):
                k = where(l, x + r * math.cos(a * math.pi / 6), y + r * math.sin(a * math.pi / 6))
                if k is not None: return k
    links = []
    for t in b.GetTracks():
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
    for k in range(len(polys)):
        groups.setdefault(find(k), []).append(k)
    out = []
    for g, ks in groups.items():
        if g == main: continue
        pads = [n for (n, x, y, ls) in padinfo if any(ring(l, x, y) in ks for l in ls)]
        if pads: out.append((pads, [polys[k] for k in ks]))
    return [polys[k] for k in groups[main]], out


def poly_of(entry):
    l, ps, i = entry
    one = pcbnew.SHAPE_POLY_SET(); one.AddOutline(ps.Outline(i))
    for h in range(ps.HoleCount(i)): one.AddHole(ps.Hole(i, h))
    return l, one


# ------------------------------------------------------------------ search
def route(src, goal, bt, bv):
    """multi-source Dijkstra over (layer, cell); src/goal: dict layer -> bytearray"""
    INF = float("inf")
    dist = {l: [INF] * N for l in LAYS}
    prev = {l: [-1] * N for l in LAYS}            # encoded (layer index * N + cell)
    hp = []
    for li, l in enumerate(LAYS):
        s = src[l]
        for idx in range(N):
            if s[idx] and not bt[l][idx]:
                dist[l][idx] = 0.0; hp.append((0.0, li, idx))
    heapq.heapify(hp)
    steps = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (1, 1, 1.414)]
    while hp:
        d, li, idx = heapq.heappop(hp)
        l = LAYS[li]
        if d > dist[l][idx]: continue
        if goal[l][idx]:
            path, cur = [], (li, idx)
            while cur[1] >= 0:
                path.append(cur)
                p = prev[LAYS[cur[0]]][cur[1]]
                cur = (p // N, p % N) if p >= 0 else (0, -1)
            return path[::-1]
        iy, ix = divmod(idx, W)
        g = bt[l]
        for dx, dy, c in steps:
            nx, ny = ix + dx, iy + dy
            if not (0 <= nx < W and 0 <= ny < H): continue
            n = ny * W + nx
            if g[n]: continue
            if dx and dy and (g[iy * W + nx] or g[ny * W + ix]): continue
            nd = d + c
            if nd < dist[l][n]:
                dist[l][n] = nd; prev[l][n] = li * N + idx; heapq.heappush(hp, (nd, li, n))
        if not bv[F][idx] and not bv[B][idx]:      # via
            ol = 1 - li; L2 = LAYS[ol]
            nd = d + VIA_COST
            if nd < dist[L2][idx]:
                dist[L2][idx] = nd; prev[L2][idx] = li * N + idx; heapq.heappush(hp, (nd, ol, idx))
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


def emit(path):
    """path of (layer index, cell) -> GND tracks (merged straight runs) and vias"""
    xy = lambda idx: (X0 + (idx % W + 0.5) * RES, Y0 + (idx // W + 0.5) * RES)
    added = 0
    pathcells = {c for _, c in path}
    run = [path[0]]
    def flush(run):
        nonlocal added
        if len(run) < 2: return
        l = LAYS[run[0][0]]
        pts = [xy(c) for c in smooth_run([c for _, c in run], l, lambda ll, c: not bt[ll][c] or c in pathcells)]
        keep = [pts[0]]                            # drop collinear interior points
        for k in range(1, len(pts) - 1):
            (ax, ay), (bx_, by), (cx, cy) = keep[-1], pts[k], pts[k + 1]
            if abs((bx_ - ax) * (cy - ay) - (by - ay) * (cx - ax)) > 1e-9: keep.append(pts[k])
        keep.append(pts[-1])
        for (xa, ya), (xb, yb) in zip(keep, keep[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(xa), mm(ya))); t.SetEnd(pcbnew.VECTOR2I(mm(xb), mm(yb)))
            t.SetWidth(mm(TW)); t.SetLayer(l); t.SetNet(gnd); b.Add(t); added += 1
    for st in path[1:]:
        if st[0] != run[-1][0]:                    # layer change at the same cell: via
            flush(run)
            x, y = xy(st[1])
            v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); v.SetWidth(mm(VD)); v.SetDrill(mm(VDR))
            v.SetLayerPair(F, B); v.SetNet(gnd); b.Add(v); added += 1
            run = [st]
        else:
            run.append(st)
    flush(run)
    return added


bt, bv = build_obstacles()
print("obstacles rasterised")
main, pockets = gnd_groups()
goal = {l: bytearray(N) for l in LAYS}
for e in main:
    l, ps = poly_of(e); scan(ps, goal[l])
done, failed = 0, []
for pads, entries in sorted(pockets, key=lambda pe: -len(pe[0])):
    src = {l: bytearray(N) for l in LAYS}
    for e in entries:
        l, ps = poly_of(e); scan(ps, src[l])
    path = route(src, goal, bt, bv)
    if not path:
        failed.append(pads); continue
    n = emit(path)
    vias = sum(1 for a, c in zip(path, path[1:]) if a[0] != c[0])
    print(f"joined {pads}: {len(path) * RES:.1f} mm path, {vias} via(s), {n} items")
    for e in entries:                              # now part of main for the next pockets
        l, ps = poly_of(e); scan(ps, goal[l])
    for li, c in path:
        goal[LAYS[li]][c] = 1
    done += 1
for z in b.Zones():
    if z.GetNetname() == "GND":
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(OUT)
print("pockets joined:", done, "failed:", failed)
