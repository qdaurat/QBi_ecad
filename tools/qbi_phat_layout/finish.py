# Final touches: drop dangling vias (+ their stub tracks), mark GND pockets on Cmts.User, refill.
#  usage: finish.py BOARD_IN DRC_REPORT BOARD_OUT POCKETS_TXT
import pcbnew, sys, re, math
IN, DRC, OUT, PK = sys.argv[1:5]
b = pcbnew.LoadBoard(IN); mm = pcbnew.FromMM; toMM = pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
# ---- dangling vias from the DRC report ----
rep = open(DRC).read()
dang = [(float(m.group(1)), float(m.group(2))) for m in re.finditer(r'\[via_dangling\][^\n]*\n[^\n]*\n\s*@\(([-\d.]+) mm, ([-\d.]+) mm\)', rep)]
removed = 0
tracks = list(b.GetTracks())
for x, y in dang:
    for t in tracks:
        if t.GetClass() == 'PCB_VIA' and math.hypot(toMM(t.GetPosition().x) - x, toMM(t.GetPosition().y) - y) < 0.01:
            # stub tracks that end on this via and nowhere useful (one end on the via)
            for s in tracks:
                if s.GetClass() != 'PCB_VIA' and s.GetNetCode() == t.GetNetCode():
                    for e in (s.GetStart(), s.GetEnd()):
                        if math.hypot(toMM(e.x) - x, toMM(e.y) - y) < 0.01 and toMM(s.GetLength()) < 2.5:
                            b.Remove(s); break
            b.Remove(t); removed += 1
            break
print('dangling vias removed:', removed)
# ---- GND pocket markers ----
lay = pcbnew.Cmts_User
for d in list(b.GetDrawings()):
    if d.GetLayer() == lay: b.Remove(d)
n = 0
for line in open(PK):
    m = re.match(r'POCKET (.+?) \| ([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+) \| (.*)', line.strip())
    if not m: continue
    pads, x1, y1, x2, y2, hint = m.group(1), *map(float, m.groups()[1:5]), m.group(6)
    r = pcbnew.PCB_SHAPE(b); r.SetShape(pcbnew.SHAPE_T_RECT); r.SetStart(V(x1 - 0.4, y1 - 0.4)); r.SetEnd(V(x2 + 0.4, y2 + 0.4))
    r.SetLayer(lay); r.SetWidth(mm(0.15)); b.Add(r)
    tx = pcbnew.PCB_TEXT(b); tx.SetText('GND pocket: ' + pads); tx.SetLayer(lay); tx.SetPosition(V((x1 + x2) / 2, y1 - 1.2))
    tx.SetTextSize(V(0.8, 0.8)); tx.SetTextThickness(mm(0.12)); b.Add(tx); n += 1
print('pocket markers:', n)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(OUT)
