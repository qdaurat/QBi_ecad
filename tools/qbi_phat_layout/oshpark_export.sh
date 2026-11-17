#!/bin/zsh
# Fab outputs for OSH Park (2-layer / Super Swift), following docs.oshpark.com "Generating Gerbers" for KiCad:
#   Gerbers: F/B.Cu, F/B.Silkscreen, F/B.Mask, Edge.Cuts (+ F/B.Paste), X2 on, Protel extensions, silkscreen clipped by the mask
#   Drill:   Excellon, absolute origin, mm, decimal, alternate drill mode, PTH + NPTH in one file, no mirror
# Refuses to export unless DRC (with the board's OSH Park rules in QBi_PHAT.kicad_dru) has no errors and no unconnected items.
#  usage: oshpark_export.sh [TAG]        -> released/QBi_PHAT_<TAG>_oshpark/ and released/QBi_PHAT_<TAG>_oshpark.zip
set -e
REPO=$(cd "$(dirname "$0")/../.." && pwd)
B=$REPO/boards/QBi_PHAT/QBi_PHAT.kicad_pcb
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
TAG=${1:-$(date +%Y-%m-%d)}
OUT=$REPO/released/QBi_PHAT_${TAG}_oshpark
TMP=$(mktemp -d)
pgrep -qi -x kicad && { echo "KiCad is running: close it first (it rewrites project files on exit)"; exit 1; }

$K pcb drc --refill-zones --severity-error -o $TMP/drc.rpt $B >/dev/null 2>&1 || true
ERR=$(grep -c '^\[' $TMP/drc.rpt || true)
UNC=$(sed -nE 's/.*Found ([0-9]+) unconnected.*/\1/p' $TMP/drc.rpt | head -1)
if [[ $ERR != 0 || ${UNC:-0} != 0 ]]; then
  echo "DRC not clean: $ERR errors, ${UNC:-?} unconnected (report: $TMP/drc.rpt). Nothing exported."; exit 1
fi
echo "DRC (OSH Park rules): 0 errors, 0 unconnected"

rm -rf $OUT; mkdir -p $OUT
$K pcb export gerbers -o $OUT --layers F.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts,F.Paste,B.Paste \
   --subtract-soldermask $B 2>&1 | grep -v Fontconfig | tail -1
$K pcb export drill -o $OUT/ --format excellon --drill-origin absolute --excellon-units mm --excellon-zeros-format decimal \
   --excellon-oval-format alternate $B 2>&1 | grep -v Fontconfig | tail -1
rm -f $OUT/*.gbrjob
(cd $OUT && rm -f ../QBi_PHAT_${TAG}_oshpark.zip && zip -q -j ../QBi_PHAT_${TAG}_oshpark.zip *)
ls -1 $OUT
echo "zip: $REPO/released/QBi_PHAT_${TAG}_oshpark.zip"
