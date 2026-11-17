# Reference designator cleanup for the compact board (2026-11-15): silk2.py without the cutout, outline read from the board.
# 0.8 mm text, placed where it doesn't overlap pads, other references, footprint silkscreen or the edge. usage: silk3.py IN OUT
import pcbnew, sys, math
IN, OUT = sys.argv[1:3]
b = pcbnew.LoadBoard(IN); mm = pcbnew.FromMM; toMM = pcbnew.ToMM
_e = b.GetBoardEdgesBoundingBox(); EDGE = (toMM(_e.GetX()), toMM(_e.GetY()), toMM(_e.GetRight()), toMM(_e.GetBottom()))
H = 0.8; TH = 0.12; CW = 0.62 * H              # text height / stroke / char width (KiCad default font, approx.)
fps = list(b.GetFootprints())
pads = {True: [], False: []}                    # by side (front?)
for f in fps:
    for p in f.Pads():
        bb = p.GetBoundingBox(); r = (toMM(bb.GetLeft()), toMM(bb.GetTop()), toMM(bb.GetRight()), toMM(bb.GetBottom()))
        if p.IsOnLayer(pcbnew.F_Cu) or p.IsOnLayer(pcbnew.F_Mask): pads[True].append(r)
        if p.IsOnLayer(pcbnew.B_Cu) or p.IsOnLayer(pcbnew.B_Mask): pads[False].append(r)
vias = [(toMM(t.GetPosition().x), toMM(t.GetPosition().y)) for t in list(b.GetTracks()) if t.GetClass() == 'PCB_VIA']
silk = {True: [], False: []}                    # footprint silkscreen graphics (outlines, pin-1 marks)
for f in fps:
    for g in f.GraphicalItems():
        if g.GetClass() == 'PCB_SHAPE' and g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            bb = g.GetBoundingBox()
            silk[g.GetLayer() == pcbnew.F_SilkS].append((toMM(bb.GetLeft()), toMM(bb.GetTop()), toMM(bb.GetRight()), toMM(bb.GetBottom())))
placed = {True: [], False: []}
def overl(a, c, m=0.0):
    return not (a[2] + m <= c[0] or c[2] + m <= a[0] or a[3] + m <= c[1] or c[3] + m <= a[1])
def ok(r, front, own):
    if r[0] < EDGE[0] + 0.3 or r[2] > EDGE[2] - 0.3 or r[1] < EDGE[1] + 0.3 or r[3] > EDGE[3] - 0.3: return False
    if any(overl(r, p, 0.15) for p in pads[front]): return False
    if any(overl(r, q, 0.2) for q in placed[front]): return False
    if any(overl(r, q, 0.12) for q in silk[front]): return False
    if any(r[0] - 0.3 < vx < r[2] + 0.3 and r[1] - 0.3 < vy < r[3] + 0.3 for vx, vy in vias): return False
    return True
moved = hidden = 0
for f in sorted(fps, key=lambda f: -toMM(f.GetBoundingBox(False).GetWidth()) * toMM(f.GetBoundingBox(False).GetHeight())):
    ref = f.Reference(); front = not f.IsFlipped()
    if f.GetReference().startswith('H'):
        ref.SetVisible(False); hidden += 1; continue
    ref.SetVisible(True)
    ref.SetTextSize(pcbnew.VECTOR2I(mm(H), mm(H))); ref.SetTextThickness(mm(TH))
    ref.SetTextAngleDegrees(0); ref.SetKeepUpright(True)
    crt = f.GetCourtyard(pcbnew.F_CrtYd if front else pcbnew.B_CrtYd)
    bb = crt.BBox() if crt.OutlineCount() else f.GetBoundingBox(False)
    l, t, r_, bt = toMM(bb.GetLeft()), toMM(bb.GetTop()), toMM(bb.GetRight()), toMM(bb.GetBottom())
    cx, cy = (l + r_) / 2, (t + bt) / 2
    w = CW * len(f.GetReference()) + 0.2; h = H + 0.2
    cands = []
    for vert in (False, True):
        ww, hh = (h, w) if vert else (w, h)
        cands += [((cx, t - hh / 2 - 0.1), vert), ((cx, bt + hh / 2 + 0.1), vert), ((l - ww / 2 - 0.1, cy), vert), ((r_ + ww / 2 + 0.1, cy), vert),
                  ((cx, cy), vert)]
        for dx in (-2, -1, 1, 2):
            cands += [((cx + dx * ww / 2, t - hh / 2 - 0.1), vert), ((cx + dx * ww / 2, bt + hh / 2 + 0.1), vert)]
        for d in (0.8, 1.6, 2.4):
            cands += [((cx, t - hh / 2 - 0.1 - d), vert), ((cx, bt + hh / 2 + 0.1 + d), vert), ((l - ww / 2 - 0.1 - d, cy), vert), ((r_ + ww / 2 + 0.1 + d, cy), vert)]
    done = False
    for (x, y), vert in cands:
        ww, hh = (h, w) if vert else (w, h)
        rect = (x - ww / 2, y - hh / 2, x + ww / 2, y + hh / 2)
        if ok(rect, front, f):
            ref.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); ref.SetTextAngleDegrees(90 if vert else 0)
            placed[front].append(rect); moved += 1; done = True; break
    if not done:
        ref.SetVisible(False); hidden += 1
        print('hidden ref (no room):', f.GetReference())
# fixed spots: servo-bank labels inside each header's outline below the pins (outside, they read as the neighbour's).
# J9 stays hidden: its silkscreen outline covers its whole body and there's no free spot around it.
for f in fps:
    if f.GetReference() in ("J4", "J5", "J6", "J7", "J8"):
        p = {q.GetNumber(): q.GetPosition() for q in f.Pads()}["2"]
        f.Reference().SetVisible(True); f.Reference().SetTextAngleDegrees(0)
        f.Reference().SetPosition(pcbnew.VECTOR2I(p.x, p.y + mm(2.3)))
b.Save(OUT)
print('references placed', moved, 'hidden', hidden)
