"""Placement picture: outline, courtyards (top = red, bottom = blue dashed), pads coloured per net, references, and a ratsnest
(minimum spanning tree per net; GND left out unless --gnd). For reviewing a placement before routing.
usage: render_place.py BOARD.kicad_pcb OUT.svg [--gnd]
then:  msedge --headless=new --screenshot=out.png --window-size=W,H file:///OUT.svg
"""
import sys, math, colorsys, hashlib
import pcbnew

IN, OUT = sys.argv[1:3]
GND = "--gnd" in sys.argv
b = pcbnew.LoadBoard(IN)
mm = pcbnew.ToMM
bb = b.GetBoardEdgesBoundingBox()
X0, Y0, X1, Y1 = mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())
S, M = 14.0, 6.0                       # px per mm, margin mm
W, H = (X1 - X0 + 2 * M) * S, (Y1 - Y0 + 2 * M) * S
tx = lambda x: (x - X0 + M) * S
ty = lambda y: (y - Y0 + M) * S


def col(net):
    if net == "GND":
        return "#777"
    h = int(hashlib.md5(net.encode()).hexdigest()[:6], 16) / 0xFFFFFF
    r, g, bl = colorsys.hls_to_rgb(h, 0.5, 0.85)
    return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(bl * 255))


out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" font-family="Arial">' % (W, H),
       '<rect width="100%" height="100%" fill="#fff"/>']
out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#f4f8f0" stroke="#000" stroke-width="2"/>' %
           (tx(X0), ty(Y0), (X1 - X0) * S, (Y1 - Y0) * S))
nets = {}
for f in b.GetFootprints():
    front = not f.IsFlipped()
    try:
        poly = f.GetCourtyard(pcbnew.F_CrtYd if front else pcbnew.B_CrtYd)
        for i in range(poly.OutlineCount()):
            ol = poly.Outline(i)
            pts = " ".join("%.1f,%.1f" % (tx(mm(ol.CPoint(k).x)), ty(mm(ol.CPoint(k).y))) for k in range(ol.PointCount()))
            out.append('<polygon points="%s" fill="%s" fill-opacity="0.07" stroke="%s" stroke-width="1.5" %s/>' %
                       (pts, "#d00" if front else "#00c", "#d00" if front else "#00c", "" if front else 'stroke-dasharray="5,3"'))
    except Exception:
        pass
    if f.GetReference() == "U7":                       # module outline (no courtyard): draw its silkscreen box
        for g in f.GraphicalItems():
            if g.GetClass() == "PCB_SHAPE" and g.GetLayer() == pcbnew.F_SilkS:
                out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#d00" stroke-width="1.5"/>' %
                           (tx(mm(g.GetStart().x)), ty(mm(g.GetStart().y)), tx(mm(g.GetEnd().x)), ty(mm(g.GetEnd().y))))
    for p in f.Pads():
        n = p.GetNetname().split("/")[-1]
        pb = p.GetBoundingBox()
        x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
        th = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
        c = col(n) if n and not n.startswith("unconnected") else "#ccc"
        style = 'fill="%s"' % c if (th or front) else 'fill="none" stroke="%s" stroke-width="2"' % c
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" %s/>' %
                   (tx(mm(pb.GetLeft())), ty(mm(pb.GetTop())), mm(pb.GetWidth()) * S, mm(pb.GetHeight()) * S, style))
        if th:
            out.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#fff"/>' % (tx(x), ty(y), max(1.0, mm(p.GetDrillSize().x) * S / 2)))
        if n and not n.startswith("unconnected"):
            nets.setdefault(n, []).append((x, y))
    fb = f.GetBoundingBox(False)
    cx, cy = mm(fb.GetCenter().x), mm(fb.GetCenter().y)
    out.append('<text x="%.1f" y="%.1f" font-size="%d" text-anchor="middle" fill="%s" font-weight="bold">%s</text>' %
               (tx(cx), ty(cy) + 4, 11 if f.GetReference()[0] in "JUFL" else 9, "#900" if front else "#006", f.GetReference()))
for n, pts in nets.items():
    if (n == "GND" and not GND) or len(pts) < 2:
        continue
    seen, rest = [pts[0]], pts[1:]
    while rest:                                     # Prim
        d, i, j = min((math.hypot(a[0] - c[0], a[1] - c[1]), i, j) for i, a in enumerate(seen) for j, c in enumerate(rest))
        a, c = seen[i], rest.pop(j)
        seen.append(c)
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.2" stroke-opacity="0.8"/>' %
                   (tx(a[0]), ty(a[1]), tx(c[0]), ty(c[1]), col(n)))
out.append('<text x="10" y="20" font-size="14">%s  |  %.1f x %.1f mm  |  red = top courtyard, blue dashed = bottom, filled pad = top/THT, '
           'outlined = bottom SMD; lines = ratsnest%s</text>' % (IN.split("\\")[-1], X1 - X0, Y1 - Y0, "" if GND else " (no GND)"))
out.append("</svg>")
open(OUT, "w", encoding="utf-8").write("\n".join(out))
print(int(W), int(H))
