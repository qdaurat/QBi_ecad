"""One-off schematic edits from the 2026-11-14 design audit (already applied; kept as a record).
usage: audit_sch.py <boards/QBi_PHAT folder>

- R13, R14 removed: the AP64501's EN pin is tied to VIN (VSYS). The divider's UVLO (on 5.77 V / off 4.92 V) sat below
  U2's 5.67 V cut-off, so it never acted.
- D5 and the BTN_SENSE net (GPIO25) removed: the LTC2955 datasheet (Operation, fig. 4) says ~INT goes high as soon as
  the button is released, so the direct button sense is not needed. J1 pin 22 gets a no-connect flag.
- TP6, TP7, TP8 removed: PI_TXD, PI_RXD and BUS_DIR can be probed on J1 pins 8, 10, 11 (solder joints on the top side).
- R28, R29: 1k -> 470 ohm, the same part as R26 (one BOM line less).
- Notes updated (soft-start is ~19 ms with C11 = 100 nF: Css[nF] = 5.3 x tss[ms]).
The edits are text-level on the top-level blocks, so everything else stays byte-for-byte."""
import sys, os, re, uuid


def blocks(text):
    out = []; depth = 0; i = 0; n = len(text); start = None; instr = False
    while i < n:
        c = text[i]
        if instr:
            if c == '\\':
                i += 2; continue
            if c == '"':
                instr = False
        elif c == '"':
            instr = True
        elif c == '(':
            depth += 1
            if depth == 2:
                start = i
        elif c == ')':
            if depth == 2:
                out.append((start, i + 1))
            depth -= 1
        i += 1
    return out


def find(text, head, pred):
    hits = [(s, e) for s, e in blocks(text) if text.startswith('(' + head, s) and pred(text[s:e])]
    if len(hits) != 1:
        raise SystemExit(f'expected one {head} block, found {len(hits)}')
    return hits[0]


def cut(text, spans):
    for s, e in sorted(spans, reverse=True):
        while s > 0 and text[s - 1] in ' \t':
            s -= 1
        e += 2 if text[e:e + 2] == '\r\n' else (1 if text[e:e + 1] == '\n' else 0)
        text = text[:s] + text[e:]
    return text


def sym(ref):
    return lambda t: f'(reference "{ref}")' in t


def at(x, y):
    return lambda t: re.search(r'\(at %s %s[ )]' % (re.escape(x), re.escape(y)), t) is not None


def wire(a, b):
    return lambda t: f'(xy {a}) (xy {b})' in t or f'(xy {b}) (xy {a})' in t


def swap(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f'expected one occurrence of {old[:50]!r}, found {text.count(old)}')
    return text.replace(old, new)


def edit(path, fn):
    text = open(path, encoding='utf8', newline='').read()
    new = fn(text)
    open(path, 'w', encoding='utf8', newline='').write(new)
    print(os.path.basename(path), len(text), '->', len(new))


def power(t):
    # U4 EN: the BUCK_EN label becomes a VSYS global label (copied from the one that fed R13)
    s, e = find(t, 'label "BUCK_EN"', at('27.94', '279.4'))
    gs, ge = find(t, 'global_label "VSYS"', at('148.59', '271.78'))
    g = t[gs:ge].replace('(at 148.59 271.78 180)', '(at 27.94 279.4 180)')
    g = re.sub(r'\(uuid "[^"]+"\)', f'(uuid "{uuid.uuid4()}")', g, count=1)
    t = t[:s] + g + t[e:]
    spans = [find(t, 'symbol', sym(r)) for r in ('R13', 'R14', 'D5', '#PWR034')]
    spans += [find(t, 'wire', wire(a, b)) for a, b in (
        ('177.8 280.67', '177.8 278.13'), ('177.8 288.29', '177.8 290.83'),      # R14
        ('158.75 271.78', '161.29 271.78'), ('151.13 271.78', '148.59 271.78'),  # R13
        ('190.5 220.98', '190.5 223.52'), ('182.88 215.9', '180.34 215.9'))]     # D5
    spans += [find(t, 'label "BUCK_EN"', at('177.8', '278.13')), find(t, 'label "BUCK_EN"', at('161.29', '271.78')),
              find(t, 'label "PB_N"', at('190.5', '223.52')), find(t, 'global_label "BTN_SENSE"', at('180.34', '215.9')),
              find(t, 'global_label "VSYS"', at('148.59', '271.78')), find(t, 'no_connect', at('198.12', '215.9'))]
    t = cut(t, spans)
    t = swap(t, 'R13/R14 set the start-up UVLO to ~5.8 V. C11 = ~40 ms soft-start.',
             'EN is tied to VIN: the buck starts with VSYS (U2 is the undervoltage cut-off). C11 = ~19 ms soft-start.')
    t = swap(t, 'D5 (not fitted): fit it to read the button directly on GPIO25 if ~INT turns out to latch.',
             '~INT goes high again as soon as the button is released (LTC2955 datasheet, fig. 4).')
    return t


def pi_servo(t):
    spans = [find(t, 'symbol', sym(r)) for r in ('TP6', 'TP7', 'TP8')]
    for x in ('121.92', '139.7', '157.48'):
        spans.append(find(t, 'wire', wire(f'{x} 256.54', f'{x} 259.08')))
        spans.append(find(t, 'global_label', at(x, '259.08')))
    # J1 pin 22 (GPIO25): label and stub out, no-connect flag on the pin
    spans.append(find(t, 'global_label "BTN_SENSE"', at('35.56', '86.36')))
    spans.append(find(t, 'wire', wire('38.1 86.36', '35.56 86.36')))
    t = cut(t, spans)
    ns, ne = [(s, e) for s, e in blocks(t) if t.startswith('(no_connect', s)][0]
    nc = re.sub(r'\(at [-\d.]+ [-\d.]+\)', '(at 38.1 86.36)', t[ns:ne])
    nc = re.sub(r'\(uuid "[^"]+"\)', f'(uuid "{uuid.uuid4()}")', nc)
    indent = t[t.rfind('\n', 0, ns) + 1:ns]
    t = t[:ns] + nc + '\n' + indent + t[ns:]
    for ref in ('R28', 'R29'):
        s, e = find(t, 'symbol', sym(ref))
        blk = t[s:e]
        for old, new in (('(property "Value" "1k"', '(property "Value" "470"'), ('"RC0805FR-071KL"', '"RMCF0805FT470R"'),
                         ('"311-1.00KCRCT-ND"', '"RMCF0805FT470RCT-ND"'), ('(property "Manufacturer" "YAGEO"', '(property "Manufacturer" "Stackpole Electronics"')):
            if blk.count(old) != 1:
                raise SystemExit(f'{ref}: {old} x{blk.count(old)}')
            blk = blk.replace(old, new)
        t = t[:s] + blk + t[e:]
    t = swap(t, 'GPIO23 = button LED (low = off), GPIO25 = direct button sense (D5, not fitted), GPIO27 = power off,',
             'GPIO23 = button LED (low = off), GPIO27 = power off,')
    t = swap(t, 'GPIO4/5 and 16 are unconnected.', 'GPIO4/5, 16 and 25 are unconnected. Probe PI_TXD, PI_RXD and BUS_DIR on J1 pins 8, 10, 11.')
    return t


def root(t):
    t = swap(t, 'GPIO25 button sense (D5, not fitted) | GPIO27 power off', 'GPIO27 power off')
    return t


if __name__ == '__main__':
    d = sys.argv[1]
    edit(os.path.join(d, 'power.kicad_sch'), power)
    edit(os.path.join(d, 'pi_servo.kicad_sch'), pi_servo)
    edit(os.path.join(d, 'QBi_PHAT.kicad_sch'), root)
