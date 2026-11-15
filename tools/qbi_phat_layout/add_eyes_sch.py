#!/usr/bin/env python3
"""Add the two eye-display connectors (J10/J11) + DNP pull-ups (R30-R33) to pi_servo.kicad_sch,
wire J1 pins 27/28 (GPIO0/1, i2c0) and 31/26 (GPIO6/7, i2c3), and update the notes."""
import re, sys, uuid

BOARD = sys.argv[1]  # boards/QBi_PHAT
SCH = f"{BOARD}/pi_servo.kicad_sch"
ROOT = f"{BOARD}/QBi_PHAT.kicad_sch"
LIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/Connector_Generic.kicad_sym"
PATH = "/1f0c67af-7a6d-46b1-96fe-4475516782ed/783bffd1-b6fa-43b2-906a-38757248e221"

t = open(SCH).read()
U = lambda: str(uuid.uuid4())
uuids = {}  # symbol uuids, for the PCB step

def sexpr_block(text, start):
    d = 0
    for j in range(start, len(text)):
        if text[j] == '(':
            d += 1
        elif text[j] == ')':
            d -= 1
            if d == 0:
                return j + 1
    raise ValueError

# ---------------------------------------------------------------- 1. drop the 4 no-connects
for (x, y) in [(104.14, 53.34), (104.14, 55.88), (104.14, 73.66), (104.14, 78.74)]:
    pat = f"\t(no_connect\n\t\t(at {x:g} {y:g})\n"
    i = t.find(pat)
    assert i >= 0, (x, y)
    e = sexpr_block(t, i + 1)
    t = t[:i] + t[e + 1:]  # also eat the newline

# ---------------------------------------------------------------- 2. embed Conn_01x04
lib = open(LIB).read()
i = lib.find('(symbol "Conn_01x04"')
s = lib.rfind('\n', 0, i) + 1
blk = lib[s:sexpr_block(lib, i)]
blk = blk.replace('(symbol "Conn_01x04"', '(symbol "Connector_Generic:Conn_01x04"', 1)
blk = '\n'.join('\t' + ln for ln in blk.split('\n'))  # lib file is 1 tab deep, embedded is 2
anchor = t.find('\t\t(symbol "Connector_Generic:Conn_01x05"')
assert anchor > 0 and 'Connector_Generic:Conn_01x04' not in t
t = t[:anchor] + blk + '\n' + t[anchor:]

# ---------------------------------------------------------------- helpers
def prop(name, val, x, y, ang, hide=False, justify=None):
    h = "\t\t\t(hide yes)\n" if hide else ""
    j = f"\t\t\t\t(justify {justify})\n" if justify else ""
    return (f'\t\t(property "{name}" "{val}"\n\t\t\t(at {x:g} {y:g} {ang})\n{h}'
            f'\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n\t\t\t(effects\n\t\t\t\t(font\n'
            f'\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n{j}\t\t\t)\n\t\t)\n')

def symbol(lib_id, ref, x, y, ang, fields, pins, dnp=False, in_bom=True, key=None):
    su = U()
    if key:
        uuids[key] = su
    out = (f'\t(symbol\n\t\t(lib_id "{lib_id}")\n\t\t(at {x:g} {y:g} {ang})\n\t\t(unit 1)\n\t\t(body_style 1)\n'
           f'\t\t(exclude_from_sim no)\n\t\t(in_bom {"yes" if in_bom else "no"})\n\t\t(on_board yes)\n'
           f'\t\t(in_pos_files yes)\n\t\t(dnp {"yes" if dnp else "no"})\n\t\t(uuid "{su}")\n')
    out += ''.join(fields)
    for p in pins:
        out += f'\t\t(pin "{p}"\n\t\t\t(uuid "{U()}")\n\t\t)\n'
    out += (f'\t\t(instances\n\t\t\t(project "QBi_PHAT"\n\t\t\t\t(path "{PATH}"\n'
            f'\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
    return out

def wire(x1, y1, x2, y2):
    return (f'\t(wire\n\t\t(pts\n\t\t\t(xy {x1:g} {y1:g}) (xy {x2:g} {y2:g})\n\t\t)\n\t\t(stroke\n'
            f'\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')

def label(name, x, y, ang):
    just = {0: "left bottom", 180: "right bottom", 90: "left bottom", 270: "right bottom"}[ang]
    return (f'\t(label "{name}"\n\t\t(at {x:g} {y:g} {ang})\n\t\t(effects\n\t\t\t(font\n'
            f'\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just})\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')

pwr_n = [90]
def pwr(kind, x, y, ang):
    pwr_n[0] += 1
    ref = f"#PWR{pwr_n[0]:03d}"
    if kind == "GND":
        vx, vy, va, vj = {0: (x, y + 4.6, 0, None), 270: (x - 4.4, y, 90, "right")}[ang]
        desc = 'Power symbol creates a global label with name \\"GND\\" , ground'
    else:
        vx, vy, va, vj = {0: (x, y - 4.6, 0, None), 90: (x - 4.4, y, 270, "right")}[ang]
        desc = 'Power symbol creates a global label with name \\"+3V3\\"'
    f = [prop("Reference", ref, x, y, ang if ang else 0, hide=True),
         prop("Value", kind, vx, vy, va, justify=vj),
         prop("Footprint", "", x, y, 0, hide=True),
         prop("Datasheet", "", x, y, 0, hide=True),
         prop("Description", "", x, y, 0, hide=True)]
    return symbol(f"power:{kind}", ref, x, y, ang, f, ["1"])

def text(s, x, y, size=1.27, bold=False):
    b = "\t\t\t\t(bold yes)\n" if bold else ""
    return (f'\t(text "{s}"\n\t\t(exclude_from_sim no)\n\t\t(at {x:g} {y:g} 0)\n\t\t(effects\n\t\t\t(font\n'
            f'\t\t\t\t(size {size:g} {size:g})\n{b}\t\t\t)\n\t\t\t(justify left top)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')

def rect(x1, y1, x2, y2):
    return (f'\t(rectangle\n\t\t(start {x1:g} {y1:g})\n\t\t(end {x2:g} {y2:g})\n\t\t(stroke\n\t\t\t(width 0.254)\n'
            f'\t\t\t(type dash)\n\t\t)\n\t\t(fill\n\t\t\t(type none)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')

XH_DS = "https://www.jst-mfg.com/product/pdf/eng/eXH.pdf"
new = []

# ---------------------------------------------------------------- 3. J1 pins -> labels
for y, name in [(53.34, "EYE_L_SDA"), (55.88, "EYE_L_SCL"), (73.66, "EYE_R_SDA"), (78.74, "EYE_R_SCL")]:
    new.append(wire(104.14, y, 106.68, y))
    new.append(label(name, 106.68, y, 0))

# ---------------------------------------------------------------- 4. eye block
BOX = (225, 302, 405, 362)
new.append(rect(*BOX))
new.append(text("EYE DISPLAYS (2x 0.96in SSD1306 OLED, 128x64, I2C 0x3C; one I2C bus per eye)", 226, 304.0, 1.8, True))
new.append(text(
    "J10 = left eye on i2c0 (GPIO0 = SDA, GPIO1 = SCL; dtoverlay=i2c0-pi5). J11 = right eye on i2c3 (GPIO6 = SDA, GPIO7 = SCL; dtoverlay=i2c3-pi5).\\n"
    "Separate buses: a full frame is 1 KB (~23 ms at 400 kHz) and must not hold up the IMU/INA226 on I2C1, and both modules keep address 0x3C.\\n"
    "Powered from 3V3, so the modules' own SDA/SCL pull-ups can't pull the Pi's pins to 5 V (~10-30 mA per display).\\n"
    "J10/J11 = JST XH 4-pin right-angle (S4B-XH-A): 1 = GND, 2 = 3V3, 3 = SCL, 4 = SDA, the module's pin order, so the cable is straight through.\\n"
    "R30-R33 are not fitted (the modules have pull-ups): fit them if a long cable or 10k module pull-ups make the edges too slow at 400 kHz.",
    226, 308.9))

for (ref, val, jx, net, rx) in [("J10", "EYE_L", 289.56, "EYE_L", (236.22, 246.38)),
                                ("J11", "EYE_R", 381.0, "EYE_R", (327.66, 337.82))]:
    jy = 335.28
    f = [prop("Reference", ref, jx, jy - 5.08, 0),
         prop("Value", val, jx, jy + 7.62, 0),
         prop("Footprint", "Connector_JST:JST_XH_S4B-XH-A_1x04_P2.50mm_Horizontal", jx, jy, 0, hide=True),
         prop("Datasheet", XH_DS, jx, jy, 0, hide=True),
         prop("Description", f"Eye display ({'left' if ref == 'J10' else 'right'}), 0.96in SSD1306 OLED: JST XH 4-pin right-angle header (1 GND, 2 3V3, 3 SCL, 4 SDA)", jx, jy, 0, hide=True),
         prop("DigiKey", "455-2243-ND", jx, jy, 0, hide=True),
         prop("MPN", "S4B-XH-A(LF)(SN)", jx, jy, 0, hide=True),
         prop("Manufacturer", "JST Sales America", jx, jy, 0, hide=True)]
    new.append(symbol("Connector_Generic:Conn_01x04", ref, jx, jy, 0, f, ["1", "2", "3", "4"], key=ref))
    px, sx = jx - 5.08, jx - 10.16
    pins_y = [jy - 2.54, jy, jy + 2.54, jy + 5.08]
    lx = jx - 20.32  # signal stubs run past the sideways power symbols so the label text clears them
    for k, py in enumerate(pins_y):
        new.append(wire(px, py, sx if k < 2 else lx, py))
    new.append(pwr("GND", sx, pins_y[0], 270))
    new.append(pwr("+3V3", sx, pins_y[1], 90))
    new.append(label(f"{net}_SCL", lx, pins_y[2], 180))
    new.append(label(f"{net}_SDA", lx, pins_y[3], 180))
    # pull-ups
    rn = {"J10": (30, 31), "J11": (32, 33)}[ref]
    for k, (x, sig) in enumerate(zip(rx, ("SCL", "SDA"))):
        r = f"R{rn[k]}"
        ry = 340.36
        f = [prop("Reference", r, x + 2.286, ry - 1.27, 0, justify="left"),
             prop("Value", "2.2k", x + 2.286, ry + 1.27, 0, justify="left"),
             prop("Footprint", "Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder", x, ry, 0, hide=True),
             prop("Datasheet", "", x, ry, 0, hide=True),
             prop("Description", f"Resistor (optional {sig} pull-up for the {'left' if ref == 'J10' else 'right'} eye, not fitted)", x, ry, 0, hide=True),
             prop("DigiKey", "311-2.20KCRCT-ND", x, ry, 0, hide=True),
             prop("MPN", "RC0805FR-072K2L", x, ry, 0, hide=True),
             prop("Manufacturer", "YAGEO", x, ry, 0, hide=True)]
        new.append(symbol("Device:R", r, x, ry, 0, f, ["1", "2"], dnp=True, key=r))
        new.append(wire(x, ry - 3.81, x, ry - 6.35))
        new.append(pwr("+3V3", x, ry - 6.35, 0))
        new.append(wire(x, ry + 3.81, x, ry + 6.35))
        new.append(label(f"{net}_{sig}", x, ry + 6.35, 270))

# ---------------------------------------------------------------- 5. J1 note
old = "GPIO24 = battery alert. GPIO12/13 = lidar UART4 TX/RX (uart4-pi5). GPIO0/1, 4/5 and 16 are unconnected."
assert old in t
t = t.replace(old, "GPIO24 = battery alert. GPIO12/13 = lidar UART4 TX/RX (uart4-pi5).\\n"
                   "GPIO0/1 = left eye display (i2c0-pi5), GPIO6/7 = right eye display (i2c3-pi5). GPIO4/5 and 16 are unconnected.")

# ---------------------------------------------------------------- 6. append and write
end = t.rstrip().rfind(')')
t = t[:end] + ''.join(new) + t[end:]
assert max(int(n) for n in re.findall(r'"#PWR(\d+)"', t)) == pwr_n[0]
open(SCH, 'w').write(t)

# ---------------------------------------------------------------- 7. root sheet summary
r = open(ROOT).read()
reps = [
    ("via JST XH 5-pin J9, powered from +5V_HAT\\n",
     "via JST XH 5-pin J9, powered from +5V_HAT\\n"
     "- 2x eye displays (0.96in SSD1306 OLED, I2C 0x3C, 3V3) on JST XH 4-pin J10/J11, one bus each: i2c0 (GPIO0/1) and i2c3 (GPIO6/7)\\n"),
    ("| GPIO12/13 lidar UART4 TX/RX | GPIO0/1/4/5/16 unconnected",
     "| GPIO12/13 lidar UART4 TX/RX |\\nGPIO0/1 left eye (i2c0) | GPIO6/7 right eye (i2c3) | GPIO4/5/16 unconnected"),
    ("gpio=23=op,dh   usb_max_current_enable=1\\n",
     "gpio=23=op,dh   usb_max_current_enable=1\\n"
     "            dtoverlay=i2c0-pi5,baudrate=400000   dtoverlay=i2c3-pi5,baudrate=400000   (eye displays)\\n"),
]
for a, b in reps:
    assert r.count(a) == 1, a
    r = r.replace(a, b)
open(ROOT, 'w').write(r)

print("symbol uuids:", uuids)
open(sys.argv[2], 'w').write(repr(uuids))
