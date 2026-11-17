"""Bring QBi_PHAT.kicad_pcb in line with the 2026-11-16 schematic (what F8 would do, plus placement of the new parts).

- removes U2 (TPS3808) and R3 (KILL pull-up): their job moved to the R5/R6 divider on KILL
- updates R5/R6 values and part fields (120k / 20k)
- adds R9, R10 (INA226 input resistors, 10 ohm) right of U3, and R11, R12, C18 (Q2 gate network) under U1 / beside C1, all on the bottom
- re-assigns every pad's net from the current schematic netlist (new nets: Q2 gate, U3 IN+/IN-; KILL_N now includes R5/R6/C3)

usage (KiCad's python): sync_1116.py NETLIST.net IN.kicad_pcb OUT.kicad_pcb
The netlist comes from `kicad-cli sch export netlist --format kicadsexpr`. Run it on a project copy: board.Save() rewrites the
.kicad_pro next to the board.
"""
import re, sys
import pcbnew

NET, IN, OUT = sys.argv[1:4]
mm, MM = pcbnew.ToMM, pcbnew.FromMM


def tokens(s): return re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+', s)


def parse(ts):
    st = [[]]
    for t in ts:
        if t == "(": st.append([])
        elif t == ")": x = st.pop(); st[-1].append(x)
        else: st[-1].append(t[1:-1] if t.startswith('"') else t)
    return st[0][0]


def find(n, k): return [c for c in n if isinstance(c, list) and c and c[0] == k]
def one(n, k):
    r = find(n, k); return r[0] if r else None


tree = parse(tokens(open(NET, encoding="utf-8").read()))
comps = {}
for c in find(one(tree, "components"), "comp"):
    ref = one(c, "ref")[1]
    fields = {one(f, "name")[1]: (f[-1] if len(f) > 2 else "") for f in find(one(c, "fields") or [], "field")}
    sheet = one(one(c, "sheetpath"), "tstamps")[1]
    comps[ref] = dict(value=one(c, "value")[1], fields=fields, path=sheet + one(c, "tstamps")[1])
pin_net = {}
for n in find(one(tree, "nets"), "net"):
    name = one(n, "name")[1]
    for node in find(n, "node"):
        pin_net[(one(node, "ref")[1], one(node, "pin")[1])] = name

b = pcbnew.LoadBoard(IN)

# 2) new footprints, cloned from a part of the same kind (keeps side, footprint, 3D model), then placed
NEW = {  # ref: (template, x, y, orientation)  -- bottom side, positions in mm
    "R10": ("R2", 172.75, 111.10, 0),
    "R9":  ("R2", 172.75, 113.05, 0),
    "R11": ("R2", 159.90, 114.30, 0),
    "R12": ("R2", 154.30, 111.30, 90),
    "C18": ("C1", 155.20, 114.30, 0),
}
for ref, (tpl, x, y, rot) in NEW.items():
    if b.FindFootprintByReference(ref):
        continue
    nf = b.FindFootprintByReference(tpl).Duplicate(False).Cast()
    nf.SetReference(ref)
    nf.SetPath(pcbnew.KIID_PATH(comps[ref]["path"]))
    nf.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    nf.SetOrientationDegrees(rot)
    b.Add(nf)

# 3) values and part fields from the schematic, for the new and the changed parts
for ref in list(NEW) + ["R5", "R6"]:
    f, c = b.FindFootprintByReference(ref), comps[ref]
    f.SetValue(c["value"])
    for fl in f.GetFields():
        if fl.GetName() in ("DigiKey", "MPN", "Manufacturer", "Description") and fl.GetName() in c["fields"]:
            fl.SetText(c["fields"][fl.GetName()])
for ref in ("C25", "C26"):                         # not fitted since 2026-11-16 (DNP in the schematic)
    b.FindFootprintByReference(ref).SetDNP(True)

# 4) nets: every pad of every schematic part gets the net the netlist gives it
def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
    return n

for f in b.GetFootprints():
    ref = f.GetReference()
    if ref not in comps:
        continue                                   # mounting holes H1-H4 keep their GND
    for p in f.Pads():
        key = (ref, p.GetNumber())
        if key in pin_net:
            p.SetNet(net(pin_net[key]))

# 5) the pad that faces its partner: turn a two-terminal part 180 degrees if pad 1 is on the far side
FACE = {"R10": ("U3", "9"), "R9": ("U3", "10"), "R11": ("U1", "7"), "R12": ("TP1", "1"), "C18": ("C1", "1")}   # pad 1 goes near this pad
for ref, (oref, opad) in FACE.items():
    f = b.FindFootprintByReference(ref)
    target = b.FindFootprintByReference(oref).FindPadByNumber(opad).GetPosition()
    p1, p2 = f.FindPadByNumber("1").GetPosition(), f.FindPadByNumber("2").GetPosition()
    d = lambda p: (p.x - target.x) ** 2 + (p.y - target.y) ** 2
    if d(p1) > d(p2):
        f.SetOrientationDegrees((f.GetOrientationDegrees() + 180) % 360)

for ref in NEW:
    f = b.FindFootprintByReference(ref)
    print(ref, f.GetValue(), "B" if f.IsFlipped() else "F", f.GetOrientationDegrees(),
          " ".join("%s:(%.2f,%.2f)%s" % (p.GetNumber(), mm(p.GetPosition().x), mm(p.GetPosition().y), p.GetNetname()) for p in f.Pads()))

# 6) removals last (a SWIG Remove() breaks later type lookups): footprints that left the schematic, then unused nets
gone = [f for f in b.GetFootprints() if f.GetReference() in ("U2", "R3")]
for f in gone:
    b.Remove(f)
used = {p.GetNetname() for f in b.GetFootprints() for p in f.Pads()} | {z.GetNetname() for z in b.Zones()}
for n in list(b.GetNetsByName().values()):
    if n.GetNetCode() > 0 and n.GetNetname() not in used:
        b.Remove(n)

b.Save(OUT)
# After this script: silk3.py (reference placement). It hides U1's reference since R11 moved in (no room at the board's 0.8 mm minimum;
# on the body it clips the pads). J9's was already hidden. Both still show on the fab layer.
