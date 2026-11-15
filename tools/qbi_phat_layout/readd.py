# Re-add the manual power tracks/vias after the SES import (the import replaces all copper); drop net-less copper.
import pcbnew, sys, json
brd, man, out = sys.argv[1:4]
extra = sys.argv[4:]
b = pcbnew.LoadBoard(brd); mm = pcbnew.FromMM
def N(name):
    for n in (name, '/Power + 5V/' + name, '/Pi + Servo Bus/' + name):
        ni = b.FindNet(n)
        if ni: return ni
    raise KeyError(name)
existing = set()
for t in list(b.GetTracks()):
    if t.GetNetCode() == 0: b.Remove(t); continue
    if t.GetClass() == 'PCB_VIA': existing.add(('via', t.GetNetname(), t.GetPosition().x, t.GetPosition().y))
    else: existing.add(('trk', t.GetNetname(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y))
n = 0
items = json.load(open(man))
for e in extra:
    try: items += json.load(open(e))
    except FileNotFoundError: pass
for it in items:
    if it[0] == 'via':
        _, net, x, y, d, dr = it; ni = N(net)
        if ('via', ni.GetNetname(), mm(x), mm(y)) in existing: continue
        v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); v.SetDrill(mm(dr)); v.SetWidth(mm(d))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(ni); b.Add(v); n += 1
    else:
        _, net, lay, pts, w = it; ni = N(net)
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if ('trk', ni.GetNetname(), mm(x1), mm(y1), mm(x2), mm(y2)) in existing: continue
            t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1))); t.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
            t.SetWidth(mm(w)); t.SetLayer(pcbnew.F_Cu if lay == 'F' else pcbnew.B_Cu); t.SetNet(ni); b.Add(t); n += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(out); print('re-added', n)
