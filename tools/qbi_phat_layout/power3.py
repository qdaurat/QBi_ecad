"""Power copper for the compact 65 x 56 QBi_PHAT (2026-11-17), following boards/QBi_PHAT/ROUTING.md section 2.

- moves C18 so the Q2-gate net has a clean path (gate pad west, VBAT pad east next to C1)
- pours (top unless noted): VBAT_IN, VBAT, VSW, VSYS (bank + feed + D1 strip + band + buck input), BUCK_SW, +5V_HAT (+ the channel past H4 on both layers)
- hand-placed copper where the layout matters more than the router's choice:
  INA226 Kelvin sense (R7 pads -> R9/R10 -> U3), Q2 gate network, buck FB/COMP/SS/BST, U4 pin 7 to its exposed pad, anchor vias
- writes OUT.manual.json (tracks/vias to re-add after the Freerouting import) and OUT.keepouts.json (DSN-only keepouts)

usage (KiCad's python): power3.py IN.kicad_pcb OUT.kicad_pcb
"""
import json, sys
import pcbnew

IN, OUT = sys.argv[1:3]
b = pcbnew.LoadBoard(IN)
mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
F, B = pcbnew.F_Cu, pcbnew.B_Cu


def N(name):
    for n in (name, '/Power + 5V/' + name, '/Pi + Servo Bus/' + name):
        ni = b.FindNet(n)
        if ni:
            return ni
    raise KeyError(name)


# ---------------- placement tweak ----------------
c18 = b.FindFootprintByReference('C18')
c18.SetPosition(V(153.95, 114.20))
p1, p2 = c18.FindPadByNumber('1').GetPosition(), c18.FindPadByNumber('2').GetPosition()
if p1.x < p2.x:                                   # pad 1 (VBAT) east, toward C1.1
    c18.SetOrientationDegrees((c18.GetOrientationDegrees() + 180) % 360)

# C1 (VIN decoupling) next to U1's VIN pin (east), C2 (timer cap) next to U1's TMR pin (west): swapped 2026-11-17, the U1 cluster
# could not be routed with C2 east of a west pin
def place(ref, x, y, pad1_north):
    f = b.FindFootprintByReference(ref); f.SetPosition(V(x, y))
    if (f.FindPadByNumber('1').GetPosition().y < f.FindPadByNumber('2').GetPosition().y) != pad1_north:
        f.SetOrientationDegrees((f.GetOrientationDegrees() + 180) % 360)
place('C1', 162.9, 111.3, True)      # VBAT pad north, toward U1.6
place('C2', 156.5, 111.3, True)      # TMR pad north, toward U1.3; GND pad south, toward U1.1

# remove copper from an earlier run (zones other than GND, tracks, vias): this script starts from the placed board
for t in list(b.GetTracks()):
    b.Remove(t)
for z in list(b.Zones()):
    if z.GetNetname() != 'GND' or z.GetIsRuleArea():
        b.Remove(z)


def polyset(rects):
    ps = pcbnew.SHAPE_POLY_SET()
    for (x1, y1, x2, y2) in rects:
        r = pcbnew.SHAPE_POLY_SET(); r.NewOutline()
        for (x, y) in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
            r.Append(mm(x), mm(y))
        ps.BooleanAdd(r)
    ps.Simplify()
    return ps


ZONES = []
def zone(net, layer, rects, prio, clr=0.3, spoke=0.8, name=''):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(N(net)); z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(clr)); z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetThermalReliefGap(mm(0.4)); z.SetThermalReliefSpokeWidth(mm(spoke))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ps = polyset(rects)
    z.Outline().RemoveAllContours()
    for i in range(ps.OutlineCount()):
        z.Outline().AddOutline(ps.Outline(i))
    z.SetZoneName(name or net)
    b.Add(z)
    ZONES.append((net, 'F' if layer == F else 'B', rects))
    return z


MANUAL = []
def track(net, layer, pts, w=0.25):
    MANUAL.append(('trk', net, 'F' if layer == F else 'B', pts, w))
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(mm(w))
        t.SetLayer(layer); t.SetNet(N(net)); b.Add(t)


def via(net, x, y, d=0.6, drill=0.3):
    MANUAL.append(('via', net, x, y, d, drill))
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetDrill(mm(drill)); v.SetWidth(mm(d))
    v.SetLayerPair(F, B); v.SetNet(N(net)); b.Add(v)


# ---------------- battery path ----------------
zone('VBAT_IN', F, [(127.5, 108.0, 141.8, 112.2), (138.0, 112.2, 141.8, 122.4)], 20, spoke=1.0)
# VBAT top edge at 108.8 (still over F1.2/Q2.1) leaves a top GND strip under the VSYS band; the notch x 152.8-156.0 (to 109.8) lets a
# GND via reach the bottom pocket round C1.2 / U1.4 (found on the routed board, 2026-11-17)
zone('VBAT', F, [(145.5, 108.8, 152.8, 112.75), (152.8, 109.8, 156.0, 112.75), (156.0, 108.8, 158.3, 112.75),
                 (145.5, 112.75, 149.3, 122.4), (158.3, 108.8, 159.7, 110.4)], 20, spoke=1.0)   # last: under Q2's body, for U1.6's via
via('GND', 154.3, 109.05)                                                  # in the notch: C1.2 / U1.4 pocket -> top GND strip
zone('VSW', F, [(160.9, 108.7, 163.4, 114.0), (163.4, 108.7, 165.25, 112.5)], 20, spoke=1.0)

# ---------------- VSYS ----------------
VSYS = [
    (169.3, 74.4, 172.2, 108.9),      # servo bank: the pin-2 line of J4..J8
    (167.0, 105.1, 172.2, 112.5),     # feed around R7 pad 2
    (172.2, 108.6, 174.6, 110.3),     # current-free pocket east of R7 pad 2: the INA226 VSYS sense via sits here
    (165.6, 112.5, 168.4, 117.1),     # strip to D1 (TVS)
    (137.9, 105.1, 169.3, 107.5),     # band west to the buck (passes under J8 pin 3)
    (128.2, 100.7, 137.9, 107.5),     # C6/C7 and the start of the band
    (128.2, 95.4, 131.95, 100.7),     # down to C8/C9
    (128.6, 93.0, 131.0, 95.4),       # U4 pins 2-3 (VIN)
]
zone('VSYS', F, VSYS, 20, spoke=0.8)

# ---------------- buck switch node ----------------
zone('BUCK_SW', F, [(125.0, 84.3, 131.7, 87.6), (125.0, 87.6, 128.3, 91.3)], 21, clr=0.25, spoke=0.6)

# ---------------- +5V_HAT ----------------
P5 = [
    (126.2, 76.3, 135.3, 82.2),       # L1 pad 2, TP3, C15/C16
    (133.5, 82.2, 135.3, 87.7),       # C16/C17 column
    (135.3, 86.6, 136.9, 88.6),       # R15 (+5V end of the feedback divider)
    (123.6, 76.3, 126.2, 78.9),       # C19
    (121.3, 75.5, 123.6, 77.9),       # to J9 pin 1 (keeps J1 pin 3's exit free)
    (122.2, 77.9, 123.6, 88.5),       # down beside J9's pins to C27/C4 (bottom) through one via
    (117.95, 73.0, 121.3, 77.9),      # J9 pin 1 + the top of the channel
    (117.95, 68.4, 118.8, 73.0),      # channel between H4 and J1 pin 1
    (117.95, 68.45, 123.3, 70.05),    # strap over J1 pins 2 and 4
]
zone('+5V_HAT', F, P5, 21, clr=0.2, spoke=0.8)
zone('+5V_HAT', B, [(117.95, 68.4, 118.8, 75.0), (117.95, 68.45, 123.3, 70.05), (117.95, 73.6, 120.3, 75.0)], 21, clr=0.2, spoke=0.8, name='+5V_HAT_B')
for x in (118.4, 119.6):
    via('+5V_HAT', x, 74.3, 0.8, 0.4)
via('+5V_HAT', 134.4, 86.1)            # anchor: the router feeds U8/C23/D4/R25/R26 from here
via('+5V_HAT', 122.75, 86.2)           # C27.1 / C4.1 (bottom) sit either side of this via
track('+5V_HAT', B, [(122.75, 85.5), (122.75, 86.9)], 0.4)

# ---------------- INA226 sense (Kelvin) ----------------
track('VSW', F, [(165.0, 109.05), (165.75, 108.25)])                       # R7.1 inner-top corner
via('VSW', 165.75, 108.25)
track('VSW', B, [(165.75, 108.25), (175.0, 108.25), (175.0, 113.05), (174.2, 113.05)])   # east round R10 into R9.2
track('Net-(U3-Vin+)', B, [(170.1, 111.6), (170.6, 111.6), (170.6, 113.05), (171.4, 113.05)])   # U3.10 -> R9.1
track('Net-(U3-Vin-)', B, [(170.1, 111.1), (171.4, 111.1)])                 # U3.9 -> R10.1
via('VSYS', 173.75, 109.4)                                                 # in the current-free pocket
track('VSYS', B, [(170.1, 110.6), (170.6, 110.6), (170.6, 109.9), (173.75, 109.9)])   # U3.8 (VBUS)
track('VSYS', B, [(173.75, 110.5), (173.75, 109.4)])                       # R10.2 -> sense via

# ---------------- Q2 gate network ----------------
track('Net-(Q2-G)', B, [(154.0, 112.8), (153.2, 113.6)])                   # R12.2 -> C18.2
track('Net-(Q2-G)', B, [(152.4, 114.2), (151.7, 114.2)]); via('Net-(Q2-G)', 151.7, 114.2)
track('Net-(Q2-G)', F, [(151.7, 114.2), (152.4, 113.5), (156.4, 113.5)])   # -> Q2.4
track('Net-(Q2-G)', F, [(157.6, 113.75), (157.6, 114.55)]); via('Net-(Q2-G)', 157.6, 114.55)
track('Net-(Q2-G)', B, [(157.6, 114.55), (158.5, 114.55)])                 # -> R11.2
track('VBAT', B, [(155.3, 113.6), (155.4, 113.3), (155.4, 111.0), (155.0, 110.7)])   # C18.1 -> R12.1 (C1 moved east)
track('VBAT', B, [(153.7, 110.3), (152.6, 110.3)]); via('VBAT', 152.6, 110.3)   # R12.1 -> VBAT pour (anchor)
track('VBAT', B, [(162.3, 110.6), (161.6, 110.97), (161.2, 110.97)])           # C1.1 -> U1.6 (east end)
track('PB_TMR', B, [(157.0, 110.7), (157.4, 110.97), (157.95, 110.97)])   # C2.1 -> U1.3
track('GND', B, [(157.0, 112.28), (157.95, 112.28)])                          # C2.2 -> U1.1 (ON, tied low)
via('VBAT', 159.3, 109.25)                                                 # U1.6 (VIN) between U1's pad columns -> VBAT under Q2
track('VBAT', B, [(159.3, 109.25), (159.6, 109.6), (159.6, 110.97), (160.2, 110.97)])

# ---------------- bottom VSYS pads (their net is hidden from the router) ----------------
via('VSYS', 129.0, 95.6); track('VSYS', B, [(129.0, 95.6), (129.0, 96.4)], 0.4)         # C10.1 -> VSYS pour above
track('VSYS', B, [(170.4, 93.4), (170.75, 89.9)], 0.4)                                  # R5.1 -> J6 pin 2
track('VSYS', B, [(170.44, 79.4), (170.75, 75.9)], 0.4)                                 # C25.1 -> J4 pin 2
track('VSYS', B, [(170.44, 86.4), (170.75, 82.9)], 0.4)                                 # C26.1 -> J5 pin 2

# ---------------- buck small signals ----------------
track('Net-(U4-FB)', F, [(131.7, 89.1), (134.2, 89.1)])                    # U4.5 -> R15.2
track('Net-(U4-FB)', F, [(134.2, 89.8), (134.2, 90.5)])                    # R15.2 -> R16.1
track('Net-(U4-COMP)', F, [(130.44, 88.3), (130.44, 87.85), (132.9, 87.85)]); via('Net-(U4-COMP)', 132.9, 87.9)
track('Net-(U4-COMP)', B, [(132.9, 87.9), (133.5, 87.9), (134.2, 87.6)])  # -> R17.1
track('Net-(U4-COMP)', B, [(133.5, 87.9), (133.5, 91.8), (134.2, 91.8)])  # -> C14.1
track('Net-(C13-Pad1)', B, [(136.4, 88.3), (135.0, 89.3)])                 # R17.2 -> C13.1
track('Net-(U4-SS)', F, [(131.7, 94.9), (132.7, 95.6)]); via('Net-(U4-SS)', 132.7, 95.6)
track('Net-(U4-SS)', B, [(132.7, 95.6), (134.2, 94.4)])                    # -> C11.1
track('Net-(U4-BST)', F, [(127.89, 93.3), (127.3, 92.6), (126.2, 92.6)])   # U4.1 -> C12.1
track('GND', F, [(129.17, 89.9), (129.17, 90.6)])                          # U4.7 -> exposed pad

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(OUT)
json.dump(MANUAL, open(OUT + '.manual.json', 'w'))
# DSN-only keepouts (not KiCad rule areas): bottom under the buck core stays ground (ROUTING.md section 3)
json.dump({'Back': [(124.0, 88.0, 132.4, 99.0)]}, open(OUT + '.keepouts.json', 'w'))
json.dump(ZONES, open(OUT + '.zones.json', 'w'))
print('zones', len(ZONES), 'manual items', len(MANUAL))
