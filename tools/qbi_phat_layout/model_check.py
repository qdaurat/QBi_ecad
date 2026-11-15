"""3D-model alignment check: one footprint on a scratch board with a given model / offset / rotation, rendered from top, front and right.
usage: model_check.py FP_DIR FP_NAME MODEL.step "ox,oy,oz" "rx,ry,rz" OUTDIR [rot_deg]
FP_DIR is a folder of .kicad_mod files (a .pretty or libraries/footprints). Writes OUTDIR/<name>_{top,front,right}.png.
The model is written into the saved board as text: f.Models() returns a copy in the SWIG wrapper, so edits to it are lost.
"""
import os, re, subprocess, sys
import pcbnew

fpdir, name, model, off, rot, out = sys.argv[1:7]
fprot = float(sys.argv[7]) if len(sys.argv) > 7 else 0.0
off = [float(v) for v in off.split(",")]
rot = [float(v) for v in rot.split(",")]
CLI = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
b = pcbnew.BOARD()
f = pcbnew.FootprintLoad(fpdir, name)
f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(100), pcbnew.FromMM(100)))
f.SetOrientationDegrees(fprot)
b.Add(f)
bb = f.GetBoundingBox(False)
r = pcbnew.PCB_SHAPE(b)
r.SetShape(pcbnew.SHAPE_T_RECT)
r.SetLayer(pcbnew.Edge_Cuts)
r.SetWidth(pcbnew.FromMM(0.1))
pad = pcbnew.FromMM(4)
r.SetStart(pcbnew.VECTOR2I(bb.GetLeft() - pad, bb.GetTop() - pad))
r.SetEnd(pcbnew.VECTOR2I(bb.GetRight() + pad, bb.GetBottom() + pad))
b.Add(r)
os.makedirs(out, exist_ok=True)
pcb = os.path.join(out, name + ".kicad_pcb")
b.Save(pcb)

txt = open(pcb, encoding="utf-8").read()
i = txt.index("(footprint")
depth = 0
for j in range(i, len(txt)):
    depth += {"(": 1, ")": -1}.get(txt[j], 0)
    if depth == 0:
        break
fpt = re.sub(r"\n\t+\(model .*?\n\t\t\)", "", txt[i:j], flags=re.S)   # drop the library's model block(s)
blk = ('\t(model "%s"\n\t\t\t(offset (xyz %g %g %g))\n\t\t\t(scale (xyz 1 1 1))\n\t\t\t(rotate (xyz %g %g %g))\n\t\t)\n\t'
       % (model.replace("\\", "/"), off[0], off[1], off[2], rot[0], rot[1], rot[2]))
open(pcb, "w", encoding="utf-8").write(txt[:i] + fpt + blk + txt[j:])

for side in ("top", "front", "right"):
    png = os.path.join(out, "%s_%s.png" % (name, side))
    subprocess.run([CLI, "pcb", "render", "--side", side, "--width", "900", "--height", "700", "--quality", "basic",
                    "--background", "opaque", "-o", png, pcb], capture_output=True)
    print(png, os.path.exists(png))
