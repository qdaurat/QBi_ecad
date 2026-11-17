"""Prepare KiCad's DSN of the compact QBi_PHAT for Freerouting (2026-11-17; prep2.py's rules, the 65 x 56 outline).

- GND: planes removed; the net keeps only U1's ground pins + the notch via (the rest comes from the pours + stitching)
- power pours become keepouts on their layer, so no signal crosses a pour
- VSYS, VBAT_IN, VSW, BUCK_SW: nets removed; their hand-placed copper stays as net-less fixed obstacles
- VBAT and +5V_HAT keep only the pins the pours don't reach, plus their anchor vias (the router joins the rest to those)
- the few routed power branches get 0.4 mm; all existing wiring is fixed
- boundary inset 0.5 mm (Freerouting doesn't know KiCad's copper-to-edge rule); extra keepouts from power3.py's .keepouts.json
- writes DST and DST-basename.rules (layer and via costs; an autoroute_settings block inside the DSN aborts Freerouting 2.5.0)

usage: prep3.py IN.dsn OUT.dsn KEEPOUTS.json
"""
import json, os, re, sys

src, dst, kof = sys.argv[1:4]
t = open(src).read()


def blocks(t, pattern):
    for m in re.finditer(pattern, t):
        d = 0; j = m.start()
        while True:
            c = t[j]
            if c == '(':
                d += 1
            elif c == ')':
                d -= 1
                if d == 0:
                    break
            j += 1
        yield m.start(), j + 1


def drop(t, pattern):
    out, i = [], 0
    for a, z in blocks(t, pattern):
        if a < i:
            continue
        out.append(t[i:a]); i = z
    out.append(t[i:])
    return ''.join(out)


def q(n): return '"%s"' % n if re.search(r'[\s/()]', n) else n


POUR = ['VSYS', '/Power + 5V/VBAT_IN', '/Power + 5V/VSW', '/Power + 5V/BUCK_SW', '/Power + 5V/VBAT', '+5V_HAT']
REMOVE = ['VSYS', '/Power + 5V/VBAT_IN', '/Power + 5V/VSW', '/Power + 5V/BUCK_SW', '/Power + 5V/VBAT']   # VBAT: all its loads are hand-routed

t = drop(t, r'\(plane GND ')
for n in POUR:
    t = re.sub(r'\(plane %s \(polygon (\w+) ' % re.escape(q(n)), r'(keepout "" (polygon \1 ', t)
for n in REMOVE:
    t = drop(t, r'\(net %s\s' % re.escape(q(n)))
    t = re.sub(r'\(net %s\)' % re.escape(q(n)), '', t)
    t = re.sub(r'(\(class [^\n]*?(?:\n[^\n(]*?)*?)\s%s(?=[\s)])' % re.escape(q(n)), r'\1', t)


def keep_pins(t, net, keep):
    a, z = next(blocks(t, r'\(net %s\s' % re.escape(q(net))))
    pins = re.search(r'\(pins ([^)]*)\)', t[a:z]).group(1).split()
    k = [p for p in pins if p in keep]
    return t[:a] + '(net %s\n      (pins %s)\n    )' % (q(net), ' '.join(k)) + t[z:], k


k1 = []
# GND: only U1's ground pins stay a routed net, with the notch via as their anchor (the U1 cluster boxed them in on every
# earlier pass); everything else on GND comes from the pours + stitching after the import
t, kg = keep_pins(t, 'GND', {'U1-1', 'U1-4', 'C1-2', 'U3-1', 'U3-2', 'U3-7', 'C2-2', 'J3-1', 'H3-1'})   # J3-1, H3-1: through-hole GND anchors
GKEEP = ('154300 -109050', '157000 -112280')     # notch via, C2.2 -> U1.1 track
i = t.find('(wiring')
t = t[:i] + re.sub(r'\((?:wire|via) [^\n]*', lambda m: m.group(0) if any(c in m.group(0) for c in GKEEP) else m.group(0).replace('(net GND)', ''), t[i:])
t, k2 = keep_pins(t, '+5V_HAT', {'U8-6', 'C23-1', 'D4-2', 'R25-2', 'R26-2'})     # C4/C27 are fed by hand next to J9

# +5V wiring: only the two anchor vias stay +5V items; the channel vias become net-less obstacles
ANCHOR5 = ('134400 -86100',)
i = t.find('(wiring')
def strip5(m):
    s = m.group(0)
    return s if (s.startswith('(via') and any(a in s for a in ANCHOR5)) else s.replace('(net +5V_HAT)', '')
t = t[:i] + re.sub(r'\((?:wire|via) [^\n]*', strip5, t[i:])
# VBAT: U1.6's hand-placed via/track lead into the pour, not to the other VBAT pins: make them net-less obstacles
U16 = ('159300 -109250', '159600 -109600', '159600 -110970')
i = t.find('(wiring')
t = t[:i] + re.sub(r'\((?:wire|via) [^\n]*', lambda m: m.group(0).replace('(net "/Power + 5V/VBAT")', '') if any(c in m.group(0) for c in U16) else m.group(0), t[i:])
i = t.find('(wiring'); t = t[:i] + t[i:].replace('(type route)', '(type fix)')

t = t.replace('(clearance 150)', '(clearance 160)')     # OSH Park: 6 mil (0.1524 mm) minimum; 0.16 leaves a margin
for cls, w in (('Power', '1000'), ('Power5V', '600')):
    i = t.find('(class ' + cls + ' ')
    if i >= 0:
        j = t.find('(width ' + w + ')', i)
        t = t[:j] + '(width 400)' + t[j + len('(width ' + w + ')'):]

# boundary: inset 0.5 mm
m = re.search(r'\(path pcb 0\s+([-\d\s]+)\)', t)
nums = list(map(int, m.group(1).split()))
xs, ys = nums[0::2], nums[1::2]
x0, x1, y0, y1 = min(xs) + 500, max(xs) - 500, min(ys) + 500, max(ys) - 500
t = t[:m.start()] + '(path pcb 0  %d %d  %d %d  %d %d  %d %d  %d %d)' % (x1, y0, x0, y0, x0, y1, x1, y1, x1, y0) + t[m.end():]

def rp(r): return '%d %d  %d %d  %d %d  %d %d' % (r[0]*1000, -r[1]*1000, r[2]*1000, -r[1]*1000, r[2]*1000, -r[3]*1000, r[0]*1000, -r[3]*1000)
ko = ''
for lay, rects in json.load(open(kof)).items():
    ko += ''.join('    (keepout "" (polygon %s 0  %s))\n' % (lay, rp(r)) for r in rects)
i = t.find('    (via "Via[0-1]')
t = t[:i] + ko + t[i:]

BOT = float(os.environ.get('BOT_COST', '2.5'))
VIAC = int(os.environ.get('VIA_COST', '30'))
rules = """(rules PCB %s
  (autoroute_settings
    (fanout off)
    (autoroute on)
    (postroute on)
    (vias on)
    (via_costs %d)
    (plane_via_costs 5)
    (start_ripup_costs 100)
    (start_pass_no 1)
    (layer_rule Front
      (active on)
      (preferred_direction horizontal)
      (preferred_direction_trace_costs 1.0)
      (against_preferred_direction_trace_costs 1.3)
    )
    (layer_rule Back
      (active on)
      (preferred_direction vertical)
      (preferred_direction_trace_costs %.1f)
      (against_preferred_direction_trace_costs %.1f)
    )
  )
)
""" % (os.path.basename(dst).rsplit('.', 1)[0], VIAC, BOT, BOT + 1.0)
open(dst.rsplit('.', 1)[0] + '.rules', 'w').write(rules)
open(dst, 'w').write(t)
print('VBAT pins', k1, '| +5V pins', k2)
print('GND pins kept', kg)
print('GND refs left:', sum(1 for l in t.split('\n') if re.search(r'(?<![-\w])GND(?![-\w])', l) and 'PN GND' not in l))
