# Prepare the KiCad DSN for Freerouting.
#  - GND: planes, net and wires removed (handled by planes + fan-out/stitching vias)
#  - power pours (VSYS, VBAT_IN, VSW, BUCK_SW, VBAT, +5V_HAT): plane -> keepout on that layer (no signal crosses a pour)
#  - nets VSYS, VBAT_IN, VSW, BUCK_SW removed; VBAT / +5V_HAT keep only the pins the pours don't reach + an anchor
#  - fixed copper of removed nets kept as net-less fixed obstacles; all existing wiring fixed
#  - boundary inset 0.5 mm and cutout keepout grown 0.5 mm (Freerouting doesn't know the copper-to-edge rule)
import re, sys, json, math
src, dst, placef = sys.argv[1:4]
t = open(src).read()
place = json.load(open(placef))
bottom = {r for r, p in place.items() if p.get('side') == 'B'}

def blocks(t, pattern):
    for m in re.finditer(pattern, t):
        d = 0; j = m.start()
        while True:
            c = t[j]
            if c == '(': d += 1
            elif c == ')':
                d -= 1
                if d == 0: break
            j += 1
        yield m.start(), j + 1
def drop(t, pattern):
    out, i = [], 0
    for a, z in blocks(t, pattern):
        if a < i: continue
        out.append(t[i:a]); i = z
    out.append(t[i:]); return ''.join(out)
def q(n): return '"%s"' % n if re.search(r'[\s/()]', n) else n

POUR = ['VSYS', '/Power + 5V/VBAT_IN', '/Power + 5V/VSW', '/Power + 5V/BUCK_SW', '/Power + 5V/VBAT', '+5V_HAT']
import os
REMOVE = (['GND'] if not os.environ.get('KEEP_GND') else []) + ['VSYS', '/Power + 5V/VBAT_IN', '/Power + 5V/VSW', '/Power + 5V/BUCK_SW']

t = drop(t, r'\(plane GND ')
for n in POUR:                                   # plane -> keepout
    t = re.sub(r'\(plane %s \(polygon (\w+) ' % re.escape(q(n)), r'(keepout "" (polygon \1 ', t)
for n in REMOVE:
    t = drop(t, r'\(net %s\s' % re.escape(q(n)))
    t = re.sub(r'\(net %s\)' % re.escape(q(n)), '', t)          # wiring of removed nets -> net-less fixed copper
    # class lists
    t = re.sub(r'(\(class [^\n]*?(?:\n[^\n(]*?)*?)\s%s(?=[\s)])' % re.escape(q(n)), r'\1', t)

# VBAT / +5V_HAT: keep only pins outside the pours + anchors
def keep_pins(t, net, ok):
    a, z = next(blocks(t, r'\(net %s\s' % re.escape(q(net))))
    blk = t[a:z]
    pins = re.search(r'\(pins ([^)]*)\)', blk).group(1).split()
    keep = [p for p in pins if ok(p.rsplit('-', 1)[0], p)]
    return t[:a] + '(net %s\n      (pins %s)\n    )' % (q(net), ' '.join(keep)) + t[z:], keep
t, k1 = keep_pins(t, '/Power + 5V/VBAT', lambda r, p: p in ('U1-6', 'C1-1', 'F1-2'))
t, k2 = keep_pins(t, '+5V_HAT', lambda r, p: p in ('U8-6', 'C23-1', 'D4-2'))
# +5V copper: only the feed via at (143.6, 86.0) stays a +5V item for Freerouting; the rest becomes net-less fixed copper
i = t.find('(wiring')
def strip5(m):
    s = m.group(0)
    return s if ('143600 -86000' in s and s.startswith('(via')) else s.replace('(net +5V_HAT)', '')
t = t[:i] + re.sub(r'\((?:wire|via) [^\n]*', strip5, t[i:])

# narrow traces for the few power connections that are routed
for cls, w in (('Power', '1000'), ('Power5V', '600')):
    i = t.find('(class ' + cls + ' ')
    if i >= 0:
        j = t.find('(width ' + w + ')', i); t = t[:j] + '(width 400)' + t[j + len('(width ' + w + ')'):]

# boundary inset 0.5 mm
t = t.replace('(path pcb 0  176500 -123000  98000 -123000  98000 -67000  176500 -67000\n            176500 -123000)',
              '(path pcb 0  176000 -122500  98500 -122500  98500 -67500  176000 -67500  176000 -122500)')
# grow the cutout keepout (signal layers) by 0.5 mm around its centre
def grow(m):
    nums = list(map(float, m.group(2).split())); cx, cy = 154500, -90000; out = []
    for x, y in zip(nums[0::2], nums[1::2]):
        r = math.hypot(x - cx, y - cy); s = (r + 500) / r; out += ['%.1f' % (cx + (x - cx) * s), '%.1f' % (cy + (y - cy) * s)]
    return m.group(1) + ' '.join(out) + ')'
t = re.sub(r'(\(keepout "" \(polygon signal 0 )([-\d.\s]+)\)', grow, t, count=1)

# keep the strip between the board's top edge and J1's outer row free for GND (both layers)
i = t.find('    (boundary'); 
import json as _j
res = _j.load(open(src.replace('r.dsn', 'powered.kicad_pcb.reserved.json').replace('rp.dsn', 'powered.kicad_pcb.reserved.json')))
def rp(r): return '%d %d  %d %d  %d %d  %d %d' % (r[0]*1000, -r[1]*1000, r[2]*1000, -r[1]*1000, r[2]*1000, -r[3]*1000, r[0]*1000, -r[3]*1000)
ko = ''.join('    (keepout "" (polygon Front 0  %s))\n' % rp(r) for r in res)      # reserved top GND areas: no signal traces
ko += '    (keepout "" (polygon Front 0  98500 -67500  176000 -67500  176000 -68300  98500 -68300))\n    (keepout "" (polygon Back 0  98500 -67500  176000 -67500  176000 -68300  98500 -68300))\n'
t = t[:i] + ko + t[i:]
i = t.find('(wiring'); t = t[:i] + t[i:].replace('(type route)', '(type fix)')
# routing costs: the top is the signal layer, the bottom stays a near-solid GND plane (short crossings only)
BOT = float(os.environ.get('BOT_COST', '2.5'))
VIAC = int(os.environ.get('VIA_COST', '30'))
ars = """    (autoroute_settings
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
""" % (VIAC, BOT, BOT + 1.0)
# (autoroute_settings in the DSN aborts Freerouting 2.5.0's parser: the costs go in a .rules file passed with -dr)
open(dst.rsplit('.', 1)[0] + '.rules', 'w').write('(rules PCB %s\n' % dst.rsplit('/', 1)[-1].rsplit('.', 1)[0] + ars.replace('\n    ', '\n  ') + ')\n')
open(dst, 'w').write(t)
print('VBAT pins', k1); print('+5V pins', k2)
print('GND refs left:', sum(1 for l in t.split('\n') if re.search(r'(?<![-\w])GND(?![-\w])', l) and 'PN GND' not in l))
