#!/usr/bin/env python3
"""Draw the bring-up guide's board maps from QBi_PHAT.kicad_pcb.

Writes into img/: map_top.svg, map_bottom.svg (whole board) and two zooms (zoom_buck.svg on top,
zoom_u1u3.svg on the bottom). Copper is coloured by net, the parts of the shown side are outlined and
labelled, and the numbered probe points (PROBES below) are the numbers the guide's text uses.
The bottom views are mirrored left-right: they show the board as you see it after turning it over
(left and right edges swap, top edge stays on top).

Run with KiCad's Python (it needs pcbnew):
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9 Guides/source/bringup_guide/board_map.py
"""
import html, os
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, "..", "..", "..", "KiCAD_design_files", "QBi_PHAT.kicad_pcb")

# Probe points: (number, ref, pad, side to draw on, badge direction). Coordinates come from the board.
# Badge direction = where the numbered badge sits relative to the pad (dx, dy in badge widths).
PROBES = [
    (1,  "TP1", "1", "T", (-1, -1)),
    (2,  "TP2", "1", "T", (-1, -1)),
    (3,  "TP3", "1", "T", (-1, -1)),
    (4,  "TP4", "1", "T", (-1, -1)),
    (5,  "TP5", "1", "T", (-1, -1)),
    (6,  "J2",  "2", "T", (-1, -1)),
    (7,  "J2",  "1", "T", (-1, -1)),
    (8,  "L1",  "1", "T", (-1.3, 0)),
    (9,  "R16", "1", "T", (1.3, -0.6)),
    (10, "Q2",  "4", "T", (-1.2, 0.6)),
    (11, "J3",  "1", "T", (-1, 1)),
    (12, "J3",  "4", "T", (1, 1)),
    (13, "J1",  "1", "T", (-1, -1)),
    (14, "C3",  "1", "B", (0, -1.3)),
    (15, "R11", "1", "B", (0, 1.3)),
    (16, "R13", "1", "B", (1.3, 0)),
    (17, "C5",  "1", "B", (0, 1.3)),
    (18, "R6",  "1", "B", (0.9, -1.2)),
    (19, "U1",  "1", "B", (0, -1.4)),
    (20, "U3",  "1", "B", (0, -1.4)),
    (21, "U8",  "1", "B", (0.6, -1.4)),
    (22, "U9",  "1", "B", (0.6, -1.4)),
    (23, "U4",  "1", "T", (-1.2, 0.8)),
    (24, "J4",  "1", "T", (1, -1)),
    (25, "J9",  "1", "T", (-1, -1)),
    (26, "J10", "1", "T", (-1, -1)),
    (27, "J11", "1", "T", (-1, -1)),
    (28, "R12", "2", "B", (0, 1.3)),
]

NET_COLOUR = {
    "GND": "#5d6676",
    "/Power + 5V/VBAT_IN": "#e98a15", "/Power + 5V/VBAT": "#e98a15", "/Power + 5V/VSW": "#f2b45c",
    "VSYS": "#d62f2f", "+5V_HAT": "#8a3ec9", "+3V3": "#2477d6",
    "/Power + 5V/BUCK_SW": "#d8b400", "/Pi + Servo Bus/SERVO_DATA": "#1f9e8c",
    "/Power + 5V/KILL_N": "#3aa357",
}
OTHER = "#aab3c0"


def poly_d(polyset, tx):
    out = []
    for i in range(polyset.OutlineCount()):
        rings = [polyset.Outline(i)] + [polyset.Hole(i, h) for h in range(polyset.HoleCount(i))]
        d = ""
        for r in rings:
            pts = [tx(r.CPoint(j).x, r.CPoint(j).y) for j in range(r.PointCount())]
            if pts:
                d += "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z "
        if d:
            out.append(d)
    return out


def draw(board, side, path, win=None, mm=10.0, margin=3.0, title="", lab_scale=1.0):
    bb = board.GetBoardEdgesBoundingBox()
    bx0, by0, bx1, by1 = (pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
    mirror = side == "B"
    # window in board coordinates (unmirrored); default = board + margin
    wx0, wy0, wx1, wy1 = win if win else (bx0 - margin, by0 - margin, bx1 + margin, by1 + margin)
    top_pad = 34 if title else 0
    W, H = (wx1 - wx0) * mm, (wy1 - wy0) * mm + top_pad + (26 if not win else 0)

    def tx(x, y):
        xm, ym = pcbnew.ToMM(x), pcbnew.ToMM(y)
        if mirror:
            xm = bx0 + bx1 - xm
            return ((xm - (bx0 + bx1 - wx1)) * mm, (ym - wy0) * mm + top_pad)
        return ((xm - wx0) * mm, (ym - wy0) * mm + top_pad)

    cu = pcbnew.F_Cu if side == "T" else pcbnew.B_Cu
    crt = pcbnew.F_CrtYd if side == "T" else pcbnew.B_CrtYd
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}">',
         '<style>text{font-family:"Helvetica Neue",Helvetica,Arial,sans-serif}</style>',
         f'<rect width="{W:.0f}" height="{H:.0f}" fill="#ffffff"/>',
         f'<clipPath id="c"><rect x="0" y="{top_pad}" width="{W:.0f}" height="{(wy1 - wy0) * mm:.0f}"/></clipPath><g clip-path="url(#c)">']
    edge = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(edge, True)
    for d in poly_d(edge, tx):
        s.append(f'<path d="{d}" fill="#1d5c3a" stroke="#0f3320" stroke-width="2"/>')
    for z in board.Zones():
        if not z.IsOnLayer(cu) or not z.IsFilled():
            continue
        col = NET_COLOUR.get(z.GetNetname(), OTHER)
        op = 0.28 if z.GetNetname() == "GND" else 0.55
        for d in poly_d(z.GetFilledPolysList(cu), tx):
            s.append(f'<path d="{d}" fill="{col}" fill-opacity="{op}" fill-rule="evenodd"/>')
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            x, y = tx(t.GetPosition().x, t.GetPosition().y)
            s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{pcbnew.ToMM(t.GetWidth(cu)) * mm / 2:.1f}" fill="#c9a24a"/>')
            continue
        if t.GetLayer() != cu:
            continue
        (ax, ay), (bx, by) = tx(t.GetStart().x, t.GetStart().y), tx(t.GetEnd().x, t.GetEnd().y)
        col = NET_COLOUR.get(t.GetNetname(), OTHER)
        s.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{col}" stroke-opacity="0.75" '
                 f'stroke-width="{pcbnew.ToMM(t.GetWidth()) * mm:.1f}" stroke-linecap="round"/>')
    for f in board.GetFootprints():
        if f.IsFlipped() == mirror:
            try:
                for d in poly_d(f.GetCourtyard(crt), tx):
                    s.append(f'<path d="{d}" fill="none" stroke="#e6edf3" stroke-opacity="0.55" stroke-width="1.2"/>')
            except Exception:
                pass
        for pd in f.Pads():
            if not pd.IsOnLayer(cu):
                continue
            ps = pcbnew.SHAPE_POLY_SET()
            pd.TransformShapeToPolygon(ps, cu, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_INSIDE)
            col = NET_COLOUR.get(pd.GetNetname(), OTHER)
            for d in poly_d(ps, tx):
                s.append(f'<path d="{d}" fill="{col}" stroke="#ffffff" stroke-opacity="0.5" stroke-width="0.6"/>')
            if pd.HasHole():
                x, y = tx(pd.GetPosition().x, pd.GetPosition().y)
                s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{pcbnew.ToMM(pd.GetDrillSize().x) * mm / 2:.1f}" fill="#10261a"/>')
    for f in board.GetFootprints():
        if f.IsFlipped() != mirror or f.GetReference().startswith(("H", "TP")):
            continue
        ref = f.GetReference()
        c = f.GetBoundingBox(False).GetCenter()
        x, y = tx(c.x, c.y)
        fs = (15 if ref.startswith(("J", "U", "L", "Q", "F", "D")) else 11) * lab_scale
        s.append(f'<text x="{x:.1f}" y="{y + fs * 0.35:.1f}" font-size="{fs:.0f}" font-weight="700" fill="#ffffff" '
                 f'stroke="#0f3320" stroke-width="{2.6 * lab_scale:.1f}" paint-order="stroke" text-anchor="middle">{ref}</text>')
    pads = {(f.GetReference(), pd.GetNumber()): pd for f in board.GetFootprints() for pd in f.Pads()}
    br = 10 * max(1.0, lab_scale * 0.9)
    for n, ref, pad, pside, (dx, dy) in PROBES:
        if pside != side:
            continue
        pd = pads[(ref, pad)]
        x, y = tx(pd.GetPosition().x, pd.GetPosition().y)
        bxp, byp = x + dx * br * 1.5, y + dy * br * 1.5
        s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{br * 0.42:.1f}" fill="none" stroke="#ffdd33" stroke-width="2"/>')
        s.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{bxp:.1f}" y2="{byp:.1f}" stroke="#ffdd33" stroke-width="2"/>')
        s.append(f'<circle cx="{bxp:.1f}" cy="{byp:.1f}" r="{br:.1f}" fill="#ffdd33" stroke="#1d2330" stroke-width="1.4"/>')
        s.append(f'<text x="{bxp:.1f}" y="{byp + br * 0.42:.1f}" font-size="{br * 1.2:.0f}" font-weight="700" fill="#1d2330" text-anchor="middle">{n}</text>')
    s.append("</g>")
    if title:
        s.append(f'<text x="4" y="22" font-size="17" font-weight="700" fill="#1d2330">{html.escape(title)}</text>')
    if not win:
        left, right = ("SD-card end = robot front", "servo bank = rear") if side == "T" else ("servo bank = rear", "SD-card end = robot front")
        s.append(f'<text x="{margin * mm:.0f}" y="{H - 8:.0f}" font-size="13" fill="#5b6475">← {left}</text>')
        s.append(f'<text x="{W - margin * mm:.0f}" y="{H - 8:.0f}" font-size="13" fill="#5b6475" text-anchor="end">{right} →</text>')
    s.append("</svg>")
    open(path, "w", encoding="utf-8").write("\n".join(s))
    print("wrote", path)


def main():
    board = pcbnew.LoadBoard(BOARD)
    img = os.path.join(HERE, "img")
    os.makedirs(img, exist_ok=True)
    draw(board, "T", os.path.join(img, "map_top.svg"), title="TOP side (connectors, buck, Q2, IMU)")
    draw(board, "B", os.path.join(img, "map_bottom.svg"), title="BOTTOM side, board turned over (left and right swap)")
    draw(board, "T", os.path.join(img, "zoom_buck.svg"), win=(119.5, 74.0, 143.0, 107.0), mm=22, lab_scale=1.5,
         title="TOP zoom: the buck (U4, L1) and the 5 V area")
    draw(board, "B", os.path.join(img, "zoom_u1u3.svg"), win=(150.5, 98.0, 176.5, 123.0), mm=22, lab_scale=1.5,
         title="BOTTOM zoom (turned over): U1, U3, Q3, Q7 and the KILL divider")
    draw(board, "B", os.path.join(img, "zoom_bus.svg"), win=(132.5, 85.0, 163.5, 99.5), mm=22, lab_scale=1.5,
         title="BOTTOM zoom (turned over): servo bus U8, U9, D4 and the buck's R13/R17")


if __name__ == "__main__":
    main()
