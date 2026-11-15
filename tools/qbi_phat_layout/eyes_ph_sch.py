"""J10/J11 (eye displays): JST XH 4-pin -> JST PH 4-pin right-angle, the same part as J3 (runstop). Text-level edit, pinout unchanged.
usage: eyes_ph_sch.py <boards/QBi_PHAT>          (2026-11-15, one-off, already applied)
"""
import sys, os

path = os.path.join(sys.argv[1], "pi_servo.kicad_sch")
t = open(path, "rb").read().decode("utf-8")

SWAP = [
    ('(property "Footprint" "Connector_JST:JST_XH_S4B-XH-A_1x04_P2.50mm_Horizontal"',
     '(property "Footprint" "Connector_JST:JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal"'),
    ('(property "Datasheet" "https://www.jst-mfg.com/product/pdf/eng/eXH.pdf"',
     '(property "Datasheet" "https://www.jst-mfg.com/product/pdf/eng/ePH.pdf"'),
    ('JST XH 4-pin right-angle header (1 GND, 2 3V3, 3 SCL, 4 SDA)',
     'JST PH 4-pin right-angle header, same part as J3 (1 GND, 2 3V3, 3 SCL, 4 SDA)'),
    ('(property "DigiKey" "455-2243-ND"', '(property "DigiKey" "455-1721-ND"'),
    ('(property "MPN" "S4B-XH-A(LF)(SN)"', '(property "MPN" "S4B-PH-K-S(LF)(SN)"'),
]
for ref in ("J10", "J11"):
    i = t.index('(property "Reference" "%s"' % ref)
    end = t.index('(property "Manufacturer"', i)            # last property of the block we touch
    blk = t[i:end]
    for old, new in SWAP:
        assert blk.count(old) == 1, (ref, old)
        blk = blk.replace(old, new)
    t = t[:i] + blk + t[end:]

old = "J10/J11 = JST XH 4-pin right-angle (S4B-XH-A)"
assert t.count(old) == 1
t = t.replace(old, "J10/J11 = JST PH 4-pin right-angle (S4B-PH-K-S, the same part as the runstop J3)")
open(path, "wb").write(t.encode("utf-8"))
print("ok")
