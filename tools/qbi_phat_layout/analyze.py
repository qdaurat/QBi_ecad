"""Track length per layer (signal vs power vs GND), via counts, and the longest bottom-layer signal runs."""
import sys, collections
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
toMM = pcbnew.ToMM
POWER = {"VSYS", "+5V_HAT", "/Power + 5V/VBAT", "/Power + 5V/VBAT_IN", "/Power + 5V/VSW", "/Power + 5V/BUCK_SW"}
L = collections.defaultdict(float)
vias = collections.Counter()
bottom_runs = collections.defaultdict(float)
for t in b.GetTracks():
    n = t.GetNetname()
    kind = "GND" if n == "GND" else ("power" if n in POWER else "signal")
    if t.GetClass() == "PCB_VIA":
        vias[kind] += 1
        continue
    lay = "top" if t.GetLayer() == pcbnew.F_Cu else "bottom"
    L[(kind, lay)] += toMM(t.GetLength())
    if kind == "signal" and lay == "bottom":
        bottom_runs[n.split("/")[-1]] += toMM(t.GetLength())
for k in ("signal", "power", "GND"):
    top, bot = L[(k, "top")], L[(k, "bottom")]
    tot = top + bot or 1
    print(f"{k:6s}: top {top:7.1f} mm, bottom {bot:7.1f} mm ({100 * bot / tot:4.1f}% bottom), vias {vias[k]}")
print("longest bottom signal runs:", ", ".join(f"{n} {l:.1f}" for n, l in sorted(bottom_runs.items(), key=lambda kv: -kv[1])[:10]))
