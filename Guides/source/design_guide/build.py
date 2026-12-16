#!/usr/bin/env python3
"""Build Guides/QBi_PHAT_design_guide.pdf from guide.html.

- exports the schematic netlist with kicad-cli and fills {{PARTS_TABLE}}, {{NPARTS}}, {{NNETS}}, {{DATE}}
- prints the page to PDF with headless Google Chrome

The block images in img/ are crops of the schematic PDF (re-crop them if the schematic layout changes).
Run:  python3 Guides/source/design_guide/build.py   (macOS paths; adjust KICAD_CLI / CHROME on Windows)
"""
import datetime, html, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BOARD = os.path.join(REPO, "KiCAD_design_files")
KICAD_CLI = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
OUT = os.path.join(REPO, "Guides", "QBi_PHAT_design_guide.pdf")

# One line per part: what it is for. Section numbers refer to guide.html.
JOB = {
 "C1": "Decoupling for U1 (LTC2955) VIN (§7)",
 "C2": "Sets U1's hold-to-force-off time: 64 ms + 5.2 s/µF × 1 µF ≈ 5.3 s (§7)",
 "C3": "Filters the low-battery divider on KILL, τ ≈ 17 ms (§8)",
 "C4": "Decoupling on +5V_HAT near the button LED (§9)",
 "C5": "Decoupling for U3 (INA226) VS (§5)",
 "C6": "Bulk on VSYS, next to the buck input (§6)", "C7": "Bulk on VSYS, next to the buck input (§6)",
 "C8": "Buck input capacitor at VIN (§10)", "C9": "Buck input capacitor at VIN (§10)",
 "C10": "High-frequency decoupling at the buck's VIN pins (§10)",
 "C12": "Buck bootstrap (BST–SW), drives the high-side MOSFET (§10)",
 "C13": "Buck compensation zero with R17, ≈ 3.9 kHz (§10)",
 "C14": "Buck compensation high-frequency pole, ≈ 320 kHz (§10)",
 "C15": "Buck output capacitor (§10)", "C16": "Buck output capacitor (§10)", "C17": "Buck output capacitor (§10)", "C19": "Buck output capacitor (§10)",
 "C18": "Q2 gate–source: slows turn-on (inrush) and holds V_GS = 0 at plug-in (§4)",
 "C22": "Decoupling for U8, 3.3 V side (§12)", "C23": "Decoupling for U8, 5 V side (§12)", "C24": "Decoupling for U9 (§12)",
 "C25": "Optional VSYS bulk at the servo bank (not fitted) (§6)", "C26": "Optional VSYS bulk at the servo bank (not fitted) (§6)",
 "C27": "Reservoir at the lidar connector for its 800 mA start-up (§14)",
 "D1": "TVS: clamps VSYS spikes (back-EMF, cable kicks) at ≤ 15.4 V (§6)",
 "D4": "Schottky clamp: keeps SERVO_DATA between GND and 5 V (§12)",
 "F1": "Fuse holder for F2 (§3)", "F2": "10 A MINI blade fuse, plugs into F1 (BOM only) (§3)",
 "J1": "Raspberry Pi 5 40-pin stacking socket (§11)",
 "J2": "Battery connector XT30 (§3)",
 "J3": "Power/runstop button (switch + LED) (§9)",
 "J4": "Servo header (GND, VSYS, DATA) (§13)", "J5": "Servo header (§13)", "J6": "Servo header (§13)", "J7": "Servo header (§13)", "J8": "Servo header (§13)",
 "J9": "RPLidar C1 connector, UART4 (§14)",
 "J10": "Left eye display, i2c0 (§14)", "J11": "Right eye display, i2c3 (§14)",
 "L1": "Buck inductor, 3.3 µH, Isat 12 A (§10)",
 "Q2": "Main power switch, P-MOSFET between VBAT and VSW (§4)",
 "Q3": "Lets the Pi (GPIO27) pull KILL low to switch off (§7)",
 "Q7": "Switches the button LED (GPIO23) (§9)",
 "R2": "Pull-up on ~INT (button press to GPIO22) (§7)",
 "R4": "Holds Q3 off while GPIO27 floats at boot (§7)",
 "R5": "Low-battery divider top onto KILL: trip = 0.80 × (1 + 120k/20k) = 5.6 V (§8)",
 "R6": "Low-battery divider bottom (§8)",
 "R7": "Current shunt, 2 mΩ: 1 A → 2 mV (§5)",
 "R8": "Pull-up on INA226 ~ALERT (GPIO24) (§5)",
 "R9": "INA226 IN+ protection, 10 Ω (TI §6.4.2) (§5)", "R10": "INA226 IN− protection, 10 Ω (§5)",
 "R11": "Q2 gate series resistor from ~EN: sets the soft turn-on (§4)",
 "R12": "Q2 gate–source: holds Q2 off; with R11 sets V_GS = −0.91 × VBAT when on (§4)",
 "R13": "Buck RT (AP64500 pin 4): f = 100000 / 174k = 575 kHz (§10)",
 "R15": "Buck feedback top: 0.8 × (1 + 120k/22.1k) = 5.14 V (§10)", "R16": "Buck feedback bottom (§10)",
 "R17": "Buck compensation resistor (sets the crossover) (§10)",
 "R22": "Pulls BUS_DIR low: servo bus released at boot (§12)",
 "R23": "Servo TX series resistor: limits contention current, damps ringing (§12)",
 "R24": "Servo RX series resistor: protects U9's input (§12)",
 "R25": "Servo bus idle-high pull-up to 5 V (§12)",
 "R26": "Button LED current limit, ≈ 5–7 mA (§9)",
 "R27": "Pulls Q7 on: LED lit from power-up (§9)",
 "R28": "Lidar RX series resistor (Pi TX → lidar) (§14)", "R29": "Lidar TX series resistor (lidar → Pi RX) (§14)",
 "R30": "Optional eye I²C pull-up (not fitted) (§14)", "R31": "Optional eye I²C pull-up (not fitted) (§14)",
 "R32": "Optional eye I²C pull-up (not fitted) (§14)", "R33": "Optional eye I²C pull-up (not fitted) (§14)",
 "TP1": "Test pad VBAT", "TP2": "Test pad VSYS", "TP3": "Test pad +5V_HAT", "TP4": "Test pad GND", "TP5": "Test pad SERVO_DATA",
 "U1": "Push-button on/off controller, drives Q2 (§7)",
 "U3": "Battery current/voltage monitor, I²C 0x40 (§5)",
 "U4": "5.14 V / 5 A buck converter (§10)",
 "U7": "IMU module (BNO085), I²C 0x4B (§14)",
 "U8": "Servo bus transmitter, 3.3 V → 5 V, 3-state (§12)",
 "U9": "Servo bus receiver, 3.3 V Schmitt input, 5.5 V tolerant (§12)",
}

def sexp_tokens(s):
    return re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+', s)

def parse(tokens):
    stack = [[]]
    for t in tokens:
        if t == "(":
            stack.append([])
        elif t == ")":
            last = stack.pop(); stack[-1].append(last)
        else:
            stack[-1].append(t[1:-1] if t.startswith('"') else t)
    return stack[0][0]

def find(node, key): return [c for c in node if isinstance(c, list) and c and c[0] == key]
def one(node, key):
    r = find(node, key); return r[0] if r else None

def main():
    with tempfile.TemporaryDirectory() as tmp:
        net = os.path.join(tmp, "n.net")
        subprocess.run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net,
                        os.path.join(BOARD, "QBi_PHAT.kicad_sch")], check=True, capture_output=True)
        tree = parse(sexp_tokens(open(net, encoding="utf-8").read()))
    comps = []
    for c in find(one(tree, "components"), "comp"):
        ref = one(c, "ref")[1]; val = one(c, "value")[1]
        fields = {one(f, "name")[1]: (f[-1] if len(f) > 2 else "") for f in find(one(c, "fields") or [], "field")}
        props = {one(p, "name")[1]: (one(p, "value") or [0, ""])[1] for p in find(c, "property")}
        dnp = "dnp" in props
        comps.append((ref, val, fields.get("MPN", ""), dnp))
    nnets = len([n for n in find(one(tree, "nets"), "net") if not one(n, "name")[1].startswith("unconnected-")])
    def key(r): m = re.match(r"([A-Z]+)(\d+)", r[0]); return (m.group(1), int(m.group(2)))
    comps.sort(key=key)
    missing = [r for r, *_ in comps if r not in JOB]
    if missing: sys.exit("no description for: " + ", ".join(missing))
    rows = ["<table><tr><th>Ref</th><th>Value</th><th>Part number</th><th>What it does</th></tr>"]
    for ref, val, mpn, dnp in comps:
        tag = ' <span class="tag">DNP</span>' if dnp else ""
        rows.append(f'<tr><td class="r">{ref}</td><td>{html.escape(val)}{tag}</td><td class="mono" style="background:none">{html.escape(mpn)}</td><td>{html.escape(JOB[ref])}</td></tr>')
    rows.append("</table>")
    page = open(os.path.join(HERE, "guide.html"), encoding="utf-8").read()
    page = (page.replace("{{PARTS_TABLE}}", "\n".join(rows)).replace("{{NPARTS}}", str(len(comps)))
                .replace("{{NNETS}}", str(nnets)).replace("{{DATE}}", datetime.date.today().isoformat()))
    built = os.path.join(HERE, "guide.built.html")   # next to img/ so relative paths resolve
    open(built, "w", encoding="utf-8").write(page)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={OUT}", "file://" + built], check=True, capture_output=True)
    os.remove(built)
    print("wrote", OUT, f"({len(comps)} parts, {nnets} nets)")

if __name__ == "__main__":
    main()
