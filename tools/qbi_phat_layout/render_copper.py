"""Net-coloured copper picture (zone fills, tracks, vias, pads), top and bottom side by side. For reviewing power pours and routing.
usage (KiCad's python): render_copper.py BOARD.kicad_pcb OUT.svg [--fill] [--win x0 y0 x1 y1]   (--fill refills the zones first)
then: Chrome --headless=new --screenshot=out.png --window-size=W,H file:///OUT.svg
"""
import colorsys, hashlib, sys
import pcbnew

IN, OUT = sys.argv[1:3]
b = pcbnew.LoadBoard(IN)
if '--fill' in sys.argv:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
mm = pcbnew.ToMM
bb = b.GetBoardEdgesBoundingBox()
X0, Y0, X1, Y1 = mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())
S, M = 12.0, 3.0
if '--win' in sys.argv:                      # --win x0 y0 x1 y1 : zoom on a window (mm)
    k = sys.argv.index('--win'); X0, Y0, X1, Y1 = map(float, sys.argv[k + 1:k + 5]); S, M = 45.0, 0.0
PW = (X1 - X0 + 2 * M) * S
W, H = 2 * PW, (Y1 - Y0 + 2 * M) * S + 30


def col(net):
    if net == 'GND':
        return '#9aa3ad'
    if not net:
        return '#000'
    fixed = {'VSYS': '#d62728', '+5V_HAT': '#ff7f0e', '/Power + 5V/VBAT': '#8c564b', '/Power + 5V/VBAT_IN': '#5a3a2e',
             '/Power + 5V/VSW': '#e377c2', '/Power + 5V/BUCK_SW': '#bcbd22', '+3V3': '#2ca02c'}
    if net in fixed:
        return fixed[net]
    h = int(hashlib.md5(net.encode()).hexdigest()[:6], 16) / 0xFFFFFF
    r, g, bl = colorsys.hls_to_rgb(h, 0.45, 0.8)
    return '#%02x%02x%02x' % (int(r * 255), int(g * 255), int(bl * 255))


def tx(x, side): return (x - X0 + M) * S + (PW if side == 'B' else 0)
def ty(y): return (y - Y0 + M) * S + 30


out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" font-family="Arial">' % (W, H), '<rect width="100%" height="100%" fill="#fff"/>']
for side, lay in (('F', pcbnew.F_Cu), ('B', pcbnew.B_Cu)):
    out.append('<text x="%.0f" y="20" font-size="16">%s copper (%s)</text>' % (tx(X0, side), 'TOP' if side == 'F' else 'BOTTOM', IN.split('/')[-1]))
    out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#fbfbf5" stroke="#000" stroke-width="1.5"/>' % (tx(X0, side), ty(Y0), (X1 - X0) * S, (Y1 - Y0) * S))
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(lay):
            continue
        ps = z.GetFilledPolysList(lay)
        for i in range(ps.OutlineCount()):
            for c in [ps.Outline(i)] + [ps.Hole(i, h) for h in range(ps.HoleCount(i))]:
                pts = ' '.join('%.1f,%.1f' % (tx(mm(c.CPoint(k).x), side), ty(mm(c.CPoint(k).y))) for k in range(c.PointCount()))
                fill = col(z.GetNetname()) if c is ps.Outline(i) or True else '#fff'
                out.append('<polygon points="%s" fill="%s" fill-opacity="%s" stroke="none"/>' % (pts, fill, '0.45' if z.GetNetname() == 'GND' else '0.8'))
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            continue
        if t.GetLayer() != lay:
            continue
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f" stroke-linecap="round"/>' % (
            tx(mm(t.GetStart().x), side), ty(mm(t.GetStart().y)), tx(mm(t.GetEnd().x), side), ty(mm(t.GetEnd().y)), col(t.GetNetname()), mm(t.GetWidth()) * S))
    for f in b.GetFootprints():
        for p in f.Pads():
            if not p.IsOnLayer(lay):
                continue
            pb = p.GetBoundingBox()
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="#000" stroke-width="0.6"/>' % (
                tx(mm(pb.GetLeft()), side), ty(mm(pb.GetTop())), mm(pb.GetWidth()) * S, mm(pb.GetHeight()) * S, col(p.GetNetname())))
        if f.IsFlipped() == (side == 'B'):
            pos = f.GetPosition()
            out.append('<text x="%.1f" y="%.1f" font-size="9" fill="#222" text-anchor="middle">%s</text>' % (tx(mm(pos.x), side), ty(mm(pos.y)) + 3, f.GetReference()))
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            r = mm(t.GetWidth(pcbnew.F_Cu)) / 2 * S
            out.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="#000" stroke-width="0.8"/>' % (tx(mm(t.GetPosition().x), side), ty(mm(t.GetPosition().y)), r, col(t.GetNetname())))
out.append('</svg>')
open(OUT, 'w').write('\n'.join(out))
print(int(W), int(H))
