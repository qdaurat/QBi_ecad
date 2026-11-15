#!/bin/zsh
# After Freerouting: import the session, re-add the scripted power copper, stitch GND, DRC.
#  usage: post2.sh <tag>    (reads r2/r.ses, r2/powered.kicad_pcb(+.manual.json); writes r2/<tag>_*.kicad_pcb, r2/<tag>_drc.rpt)
set -e
T=$(cd "$(dirname "$0")" && pwd)
S=${QBI_LAYOUT_WORK:?set QBI_LAYOUT_WORK to the work folder (see README.md)}
R=$S/r2
W=$S/w/boards/QBi_PHAT
P=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
TAG=${1:-a}
SES=${2:-$R/r.ses}
NOISE='memory leak|assert|Debug|wxApp'
$P - <<PY 2>&1 | grep -v -E "$NOISE" || true
import pcbnew
b = pcbnew.LoadBoard('$R/powered.kicad_pcb')
print('SES import', pcbnew.ImportSpecctraSES(b, '$SES'))
b.Save('$R/${TAG}_imported.kicad_pcb')
PY
$P $T/readd.py $R/${TAG}_imported.kicad_pcb $R/powered.kicad_pcb.manual.json $R/${TAG}_readded.kicad_pcb 2>&1 | grep -v -E "$NOISE" || true
$P $T/stitch2.py $R/${TAG}_readded.kicad_pcb $R/${TAG}_stitched.kicad_pcb 3.0 2>&1 | grep -v -E "$NOISE" || true
cp $R/${TAG}_stitched.kicad_pcb $W/QBi_PHAT.kicad_pcb
cmp -s $W/QBi_PHAT.kicad_pro $S/QBi_PHAT.kicad_pro.good || { echo 'PRO CHANGED - restoring'; cp $S/QBi_PHAT.kicad_pro.good $W/QBi_PHAT.kicad_pro; }
$K pcb drc --severity-all -o $R/${TAG}_drc.rpt $W/QBi_PHAT.kicad_pcb 2>&1 | grep Found || true
grep -E '^\[' $R/${TAG}_drc.rpt | sed 's/\]:.*/]/' | sort | uniq -c | sort -rn || true
