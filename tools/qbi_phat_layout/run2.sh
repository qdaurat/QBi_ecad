#!/bin/zsh
# Full layout pipeline: start board -> placement -> power copper -> DSN -> Freerouting -> import/stitch/DRC
#  usage: run2.sh <tag> [passes]
set -e
T=$(cd "$(dirname "$0")" && pwd)
S=${QBI_LAYOUT_WORK:?set QBI_LAYOUT_WORK to the work folder (see README.md)}
R=$S/r2
W=$S/w/boards/QBi_PHAT
P=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9
TAG=${1:-b}
PASSES=${2:-40}
NOISE='memory leak|assert|Debug|wxApp'
$P $T/place2.py $R/start.kicad_pcb $R/placed.kicad_pcb 2>&1 | grep -v -E "$NOISE" | grep -E 'D1|C7' || true
$P $T/power2.py $R/placed.kicad_pcb $R/powered.kicad_pcb 2>&1 | grep -v -E "$NOISE" || true
cp $R/powered.kicad_pcb $W/QBi_PHAT.kicad_pcb
$P - <<PY 2>&1 | grep -v -E "$NOISE" || true
import pcbnew
b = pcbnew.LoadBoard('$W/QBi_PHAT.kicad_pcb')
pcbnew.ExportSpecctraDSN(b, '$R/r.dsn')
PY
cmp -s $W/QBi_PHAT.kicad_pro $S/QBi_PHAT.kicad_pro.good || { echo 'PRO CHANGED - restoring'; cp $S/QBi_PHAT.kicad_pro.good $W/QBi_PHAT.kicad_pro; }
(cd $R && python3 $T/prep2.py $R/r.dsn $R/r_prep.dsn $T/place_v1.json | tail -1)
(cd $S/fr && /opt/homebrew/opt/openjdk/bin/java -Duser.home=$S/fhome0 -jar freerouting-2.5.0.jar -de $R/r_prep.dsn -do $R/${TAG}.ses -mp $PASSES --gui.enabled=false > $R/${TAG}_fr.log 2>&1) || true
grep -v DEBUG $R/${TAG}_fr.log | grep -E 'stage completed|unrouted connection' | sed -E 's/.*(final score[^,]*,[^,]*).*/\1/' | head -4
zsh $T/post2.sh $TAG $R/${TAG}.ses
