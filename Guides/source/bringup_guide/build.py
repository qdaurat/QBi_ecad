#!/usr/bin/env python3
"""Build Guides/QBi_PHAT_bringup_guide.pdf from guide.html.

- exports the schematic netlist with kicad-cli and draws the J1 pin diagram ({{J1_DIAGRAM}}) from it
- fills {{DATE}}
- prints the page to PDF with headless Google Chrome

The board maps in img/ come from board_map.py (run it with KiCad's Python first if the PCB changed).
Run:  python3 Guides/source/bringup_guide/build.py   (macOS paths; adjust KICAD_CLI / CHROME elsewhere)
"""
import datetime, html, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BOARD = os.path.join(REPO, "KiCAD_design_files")
KICAD_CLI = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
OUT = os.path.join(REPO, "Guides", "QBi_PHAT_bringup_guide.pdf")

sys.path.insert(0, os.path.join(HERE, "..", "design_guide"))
from build import sexp_tokens, parse, find, one  # noqa: E402  (the design guide's netlist parser)

SHORT = {   # net name → (label in the diagram, fill colour)
    "+5V_HAT": ("5 V", "#e3d2f3"), "+3V3": ("3.3 V", "#d3e5f8"), "GND": ("GND", "#d9dde3"),
    "I2C_SDA": ("SDA", "#fff"), "I2C_SCL": ("SCL", "#fff"), "PI_TXD": ("servo TX", "#fff"), "PI_RXD": ("servo RX", "#fff"),
    "BUS_DIR": ("BUS_DIR", "#fff"), "PWR_OFF": ("PWR_OFF", "#fff"), "PWR_BTN_N": ("button", "#fff"),
    "BTN_LED": ("LED", "#fff"), "BATT_ALERT_N": ("ALERT", "#fff"),
    "/Pi + Servo Bus/UART4_TXD": ("lidar TX", "#fff"), "/Pi + Servo Bus/UART4_RXD": ("lidar RX", "#fff"),
    "/Pi + Servo Bus/EYE_L_SDA": ("L eye SDA", "#fff"), "/Pi + Servo Bus/EYE_L_SCL": ("L eye SCL", "#fff"),
    "/Pi + Servo Bus/EYE_R_SDA": ("R eye SDA", "#fff"), "/Pi + Servo Bus/EYE_R_SCL": ("R eye SCL", "#fff"),
}


def j1_pins():
    with tempfile.TemporaryDirectory() as tmp:
        net = os.path.join(tmp, "n.net")
        subprocess.run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", net,
                        os.path.join(BOARD, "QBi_PHAT.kicad_sch")], check=True, capture_output=True)
        tree = parse(sexp_tokens(open(net, encoding="utf-8").read()))
    pins = {}
    for n in find(one(tree, "nets"), "net"):
        name = one(n, "name")[1]
        for nd in find(n, "node"):
            if one(nd, "ref")[1] == "J1":
                pins[int(one(nd, "pin")[1])] = name
    return pins


def j1_diagram(pins):
    cw, ch, x0, y0 = 46, 46, 34, 24
    W, H = x0 + 20 * cw + 10, y0 + 2 * ch + 30
    s = [f'<svg viewBox="0 0 {W} {H}" width="100%" xmlns="http://www.w3.org/2000/svg" style="font-family:Helvetica Neue,Helvetica,Arial,sans-serif">',
         f'<text x="2" y="{y0 + ch * 0.6}" font-size="9" fill="#5b6475">edge</text>',
         f'<text x="2" y="{y0 + ch * 1.6}" font-size="9" fill="#5b6475">inner</text>',
         f'<text x="{x0}" y="14" font-size="10" fill="#5b6475">← SD-card end (J9 side)</text>',
         f'<text x="{W - 6}" y="14" font-size="10" fill="#5b6475" text-anchor="end">USB / Ethernet end →</text>']
    for col in range(20):
        for row, pin in ((0, 2 * col + 2), (1, 2 * col + 1)):
            net = pins.get(pin, "")
            lab, fill = SHORT.get(net, ("—", "#f6f7f9")) if not net.startswith("unconnected") else ("—", "#f6f7f9")
            x, y = x0 + col * cw, y0 + row * ch
            stroke = "#1d2330" if pin == 1 else "#b9c0cb"
            s.append(f'<rect x="{x + 1}" y="{y + 1}" width="{cw - 2}" height="{ch - 2}" rx="3" fill="{fill}" stroke="{stroke}" stroke-width="{2 if pin == 1 else 1}"/>')
            s.append(f'<text x="{x + cw / 2}" y="{y + 15}" font-size="14" font-weight="700" text-anchor="middle" fill="#1d2330">{pin}</text>')
            s.append(f'<text x="{x + cw / 2}" y="{y + 35}" font-size="{9.6 if len(lab) <= 8 else 8.2}" text-anchor="middle" fill="#1d2330">{html.escape(lab)}</text>')
    s.append(f'<text x="{x0}" y="{H - 6}" font-size="9.5" fill="#5b6475">Pin 1 has the dark border (square pad). "—" = not connected on the HAT. '
             'Purple = 5 V from the HAT, blue = 3.3 V from the Pi, grey = GND, white = signals (all 3.3 V logic).</text>')
    s.append("</svg>")
    return "\n".join(s)


def main():
    pins = j1_pins()
    if pins.get(2) != "+5V_HAT" or pins.get(1) != "+3V3":
        sys.exit("unexpected J1 pinout: %r" % pins)
    page = open(os.path.join(HERE, "guide.html"), encoding="utf-8").read()
    # keep numbers and their units on one line (only in text, not inside tags)
    unit = re.compile(r"(\d) (k?Ω|MΩ|mV|V|mA|A|kHz|µF|nF|ms|s|%|°C)(?=[\s,.;:)<])")
    page = re.sub(r">[^<]+<", lambda m: unit.sub(lambda u: u.group(1) + "\u00a0" + u.group(2), m.group(0)), page)
    page = page.replace("{{J1_DIAGRAM}}", j1_diagram(pins)).replace("{{DATE}}", datetime.date.today().isoformat())
    built = os.path.join(HERE, "guide.built.html")   # next to img/ so relative paths resolve
    open(built, "w", encoding="utf-8").write(page)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={OUT}", "file://" + built], check=True, capture_output=True)
    os.remove(built)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
