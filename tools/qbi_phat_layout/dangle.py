"""Remove (or trim) the copper a DRC report lists as dangling.  usage: dangle.py IN DRC OUT
A dangling track is cut back to the same-net contact nearest its free end (T-junction) or deleted if nothing touches it."""
import sys, re, math
import pcbnew

IN, DRC, OUT = sys.argv[1:4]
b = pcbnew.LoadBoard(IN); toMM = pcbnew.ToMM; mm = pcbnew.FromMM
rep = open(DRC).read()
def items(cat):
    return [(float(x), float(y), float(l) if l else None) for x, y, l in
            re.findall(r'\[%s\][^\n]*\n[^\n]*\n\s*@\(([-\d.]+) mm, ([-\d.]+) mm\)[^\n]*?(?:length ([\d.]+) mm)?\n' % cat, rep)]
dt, dv = items('track_dangling'), items('via_dangling')
allt = list(b.GetTracks())
pads = [(f, p) for f in b.GetFootprints() for p in f.Pads()]

def seg(t):
    return toMM(t.GetStart().x), toMM(t.GetStart().y), toMM(t.GetEnd().x), toMM(t.GetEnd().y)

def proj(px, py, x1, y1, x2, y2):
    vx, vy = x2 - x1, y2 - y1; L = vx * vx + vy * vy
    u = 0 if L == 0 else max(0.0, min(1.0, ((px - x1) * vx + (py - y1) * vy) / L))
    return u, math.hypot(px - x1 - u * vx, py - y1 - u * vy)

def connected_end(t, x, y):
    """is the point (x, y) of track t touched by other same-net copper (track end, via, pad)?"""
    n, l = t.GetNetname(), t.GetLayer()
    for o in allt:
        if o is t or o.GetNetname() != n: continue
        if o.GetClass() == 'PCB_VIA':
            if math.hypot(toMM(o.GetPosition().x) - x, toMM(o.GetPosition().y) - y) < toMM(o.GetWidth(l)) / 2: return True
        elif o.GetLayer() == l:
            x1, y1, x2, y2 = seg(o)
            if proj(x, y, x1, y1, x2, y2)[1] < (toMM(o.GetWidth()) + toMM(t.GetWidth())) / 2: return True
    pt = pcbnew.VECTOR2I(mm(x), mm(y))
    return any(p.GetNetname() == n and p.IsOnLayer(l) and p.HitTest(pt) for f, p in pads)

kill, trimmed = [], 0
for t in allt:
    if t.GetClass() == 'PCB_VIA':
        x, y = toMM(t.GetPosition().x), toMM(t.GetPosition().y)
        if any(math.hypot(x - a, y - c) < 0.02 for a, c, _ in dv): kill.append(t)
        continue
    x1, y1, x2, y2 = seg(t)
    for a, c, L in dt:
        if L is None or abs(toMM(t.GetLength()) - L) > 0.002 or proj(a, c, x1, y1, x2, y2)[1] > 0.05: continue
        # which end is free?
        free_start, free_end = not connected_end(t, x1, y1), not connected_end(t, x2, y2)
        if free_start and free_end:
            kill.append(t); break
        fx, fy, ox, oy = (x1, y1, x2, y2) if free_start else (x2, y2, x1, y1)
        # same-net contacts along the segment (other track ends / vias), nearest to the free end
        n, l = t.GetNetname(), t.GetLayer(); best = None
        for o in allt:
            if o is t or o.GetNetname() != n: continue
            pts = [(toMM(o.GetPosition().x), toMM(o.GetPosition().y))] if o.GetClass() == 'PCB_VIA' else ([seg(o)[:2], seg(o)[2:]] if o.GetLayer() == l else [])
            for px, py in pts:
                u, d = proj(px, py, fx, fy, ox, oy)
                if d < 0.3 and 0.0 < u < 1.0 and (best is None or u < best[0]): best = (u, fx + (ox - fx) * u, fy + (oy - fy) * u)
        if best is None:
            kill.append(t)
        else:
            _, nx, ny = best
            if free_start: t.SetStart(pcbnew.VECTOR2I(mm(nx), mm(ny)))
            else: t.SetEnd(pcbnew.VECTOR2I(mm(nx), mm(ny)))
            trimmed += 1
        break
for t in kill: b.Remove(t)
b.Save(OUT); print('removed', len(kill), 'trimmed', trimmed, 'of', len(dt) + len(dv))
