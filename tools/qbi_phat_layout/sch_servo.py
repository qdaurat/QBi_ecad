"""J4-J8: right-angle Mini-SPOX 22-05-7035 -> vertical Mini-SPOX 22-03-5035 (same pinout), and the servo block notes."""
import sys

SCH = sys.argv[1]
t = open(SCH).read()

NEW = {
    "Footprint": "Connector_Molex:Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical",
    "Datasheet": "https://www.molex.com/en-us/products/part-detail-pdf/22035035?display=pdf",
    "Description": "Servo bus connector: Molex Mini-SPOX 5267 vertical header, 3 pins (1 GND, 2 VSYS, 3 DATA)",
    "DigiKey": "WM18887-ND",
    "MPN": "0022035035",
}


def block(text, start):
    d = 0
    for j in range(start, len(text)):
        if text[j] == '(':
            d += 1
        elif text[j] == ')':
            d -= 1
            if d == 0:
                return j + 1
    raise ValueError


for ref in ("J4", "J5", "J6", "J7", "J8"):
    i = t.find(f'(property "Reference" "{ref}"')
    assert i > 0, ref
    s = t.rfind('\n\t(symbol\n', 0, i) + 1
    e = block(t, s + 1)
    blk = t[s:e]
    assert '(lib_id "rpi5_hat_power_board_symbols:22057035")' in blk, ref
    for k, v in NEW.items():
        a = blk.find(f'(property "{k}" "')
        assert a >= 0, (ref, k)
        q1 = a + len(f'(property "{k}" "')
        q2 = blk.find('"', q1)
        blk = blk[:q1] + v + blk[q2:]
    t = t[:s] + blk + t[e:]

reps = [
    ("SERVO CONNECTORS (Molex Mini-SPOX 22-05-7035, same pinout as V1)",
     "SERVO CONNECTORS (Molex Mini-SPOX 22-03-5035 vertical, same pinout as V1)"),
    ("1 = GND, 2 = VSYS (battery after the main switch), 3 = DATA. ~3 A per contact.",
     "1 = GND, 2 = VSYS (battery after the main switch), 3 = DATA. ~3 A per contact.\\n"
     "On the PCB the five headers are one stacked bank at the rear (right) end, next to the shunt R7, with all pin 1s, 2s and 3s in line,\\n"
     "so VSYS, GND and DATA are each one straight run and servo current stays away from the IMU."),
]
for a, b in reps:
    assert t.count(a) == 1, a
    t = t.replace(a, b)
open(SCH, "w").write(t)
print("ok")
