#!/bin/zsh
# Placement + power + DSN once, then several Freerouting runs (random item order) in parallel; post-process and score each.
#  usage: variants.sh <prefix> <count> [passes]
T=$(cd "$(dirname "$0")" && pwd)
S=${QBI_LAYOUT_WORK:?set QBI_LAYOUT_WORK to the work folder (see README.md)}
R=$S/r2
W=$S/w/boards/QBi_PHAT
P=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9
PFX=${1:-v}; CNT=${2:-4}; PASSES=${3:-40}
NOISE='memory leak|assert|Debug|wxApp'
$P $T/place2.py $R/start.kicad_pcb $R/placed.kicad_pcb 2>&1 | grep -v -E "$NOISE" > /dev/null
$P $T/power2.py $R/placed.kicad_pcb $R/powered.kicad_pcb 2>&1 | grep -v -E "$NOISE" | grep -i fail
cp $R/powered.kicad_pcb $W/QBi_PHAT.kicad_pcb
$P -c "import pcbnew; b=pcbnew.LoadBoard('$W/QBi_PHAT.kicad_pcb'); pcbnew.ExportSpecctraDSN(b, '$R/r.dsn')" 2>&1 | grep -v -E "$NOISE"
cmp -s $W/QBi_PHAT.kicad_pro $S/QBi_PHAT.kicad_pro.good || cp $S/QBi_PHAT.kicad_pro.good $W/QBi_PHAT.kicad_pro
(cd $R && python3 $T/prep2.py $R/r.dsn $R/r_prep.dsn $T/place_v1.json > /dev/null)
for i in $(seq 1 $CNT); do
  (cd $S/fr && /opt/homebrew/opt/openjdk/bin/java -Duser.home=$S/fhome0 -jar freerouting-2.5.0.jar -de $R/r_prep.dsn -do $R/${PFX}$i.ses \
     -mp $PASSES -is random -mt 2 --gui.enabled=false > $R/${PFX}${i}_fr.log 2>&1) &
done
wait
for i in $(seq 1 $CNT); do
  [ -f $R/${PFX}$i.ses ] || { echo "${PFX}$i: no session"; continue; }
  U=$(grep -v DEBUG $R/${PFX}${i}_fr.log | grep -o 'final score: [0-9.]* ([0-9]* unrouted' | tail -1)
  zsh $T/post2.sh ${PFX}$i $R/${PFX}$i.ses > $R/${PFX}${i}_post.txt 2>&1
  echo "${PFX}$i: $U | $(grep -E 'unconnected items' $R/${PFX}${i}_post.txt) | $(grep -E 'violations' $R/${PFX}${i}_post.txt)"
done
