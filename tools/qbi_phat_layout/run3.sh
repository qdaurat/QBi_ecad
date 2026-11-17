#!/bin/zsh
# Compact-board pipeline (2026-11-17): placed board -> power3.py -> DSN -> prep3.py -> Freerouting -> import -> readd.py -> stitch2.py -> DRC
#  usage: run3.sh <tag> [passes]
#  work folder $QBI_LAYOUT_WORK:  r/placed.kicad_pcb (start), w/boards/QBi_PHAT (project copy, libraries symlinked two levels up),
#  QBi_PHAT.kicad_pro.good, fr/freerouting-2.5.0.jar, fhome/Library/Application Support/freerouting/freerouting.json with
#  {"profile": {"id": "<any uuid>", "allow_telemetry": false}, "usage_and_diagnostic_data": {"disable_analytics": true},
#   "router": {"fanout": {"enabled": false}}}   (without a profile id the CLI crashes; without the flags it sends analytics)
set -e
T=$(cd "$(dirname "$0")" && pwd)
S=${QBI_LAYOUT_WORK:?set QBI_LAYOUT_WORK}
R=$S/r
W=$S/w/boards/QBi_PHAT
P=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
TAG=${1:-a}
PASSES=${2:-40}
NOISE='memory leak|assert|Debug|wxApp'
restore() { cmp -s $W/QBi_PHAT.kicad_pro $S/QBi_PHAT.kicad_pro.good || cp $S/QBi_PHAT.kicad_pro.good $W/QBi_PHAT.kicad_pro; }
$P $T/power3.py $R/placed.kicad_pcb $R/powered.kicad_pcb 2>&1 | grep -v -E "$NOISE" || true
cp $R/powered.kicad_pcb $W/QBi_PHAT.kicad_pcb
$P -c "import pcbnew; b=pcbnew.LoadBoard('$W/QBi_PHAT.kicad_pcb'); pcbnew.ExportSpecctraDSN(b, '$R/r.dsn')" 2>&1 | grep -v -E "$NOISE" || true
restore
python3 $T/prep3.py $R/r.dsn $R/rp.dsn $R/powered.kicad_pcb.keepouts.json
(cd $S/fr && /opt/homebrew/opt/openjdk/bin/java -Duser.home=$S/fhome -jar freerouting-2.5.0.jar -de $R/rp.dsn -do $R/$TAG.ses -dr $R/rp.rules \
   -mp $PASSES --gui.enabled=false > $R/${TAG}_fr.log 2>&1) || true
grep -v DEBUG $R/${TAG}_fr.log | grep -E 'stage completed|Optimization stage completed' | sed -E 's/.*(final score[^,]*,[^,]*).*/\1/' | head -3
$P - <<PY 2>&1 | grep -v -E "$NOISE" || true
import pcbnew
b = pcbnew.LoadBoard('$R/powered.kicad_pcb')
print('SES import', pcbnew.ImportSpecctraSES(b, '$R/$TAG.ses'))
b.Save('$R/${TAG}_imported.kicad_pcb')
PY
$P $T/readd.py $R/${TAG}_imported.kicad_pcb $R/powered.kicad_pcb.manual.json $R/${TAG}_readded.kicad_pcb 2>&1 | grep -v -E "$NOISE" || true
$P $T/stitch2.py $R/${TAG}_readded.kicad_pcb $R/${TAG}_stitched.kicad_pcb 3.0 2>&1 | grep -v -E "$NOISE" | tail -1 || true
cp $R/${TAG}_stitched.kicad_pcb $W/QBi_PHAT.kicad_pcb
restore
$K pcb drc --refill-zones --severity-all -o $R/${TAG}_drc.rpt $W/QBi_PHAT.kicad_pcb 2>&1 | grep Found || true
grep -E '^\[' $R/${TAG}_drc.rpt | sed 's/\]:.*/]/' | sort | uniq -c | sort -rn || true
restore
