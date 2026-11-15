"""3D models for U7 (BNO085 module), F1 (Keystone 3549-2) and J4-J8 (Molex 22-03-5035), 2026-11-15. Text-level, no pcbnew save.
usage: models3d.py <repo root>
 - libraries/footprints: BNO085 module -> QBi_ELE_006_IMU_BNO085.STEP; 3549-2 holder -> 3549-2.STEP (was a placeholder VRML);
   new local copy of the stock Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical with 022035035.stp (KiCad's own model isn't installed)
 - pi_servo.kicad_sch: J4-J8 footprint field -> QBi_footprints:Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical
 - QBi_PHAT.kicad_pcb: the same model blocks (and the Molex lib id) in the board's footprint copies
Alignment (checked with model_check.py renders: pins in the holes, body on the board, outline on the silkscreen):
 - BNO085: offset (0, 0, 2.6), rotate (0, 0, 90). The STEP's header spacer bottom is at z = -2.6; the chip is at the footprint origin.
 - 3549-2: offset (3.88, 5.36, 6.75), rotate (-90, 0, 0). The STEP is Y-up; body bottom at y = -6.75; fuse entry faces +y (the board edge).
 - 022035035: offset (0, 0, 9.1), rotate (180, 0, 0). The STEP is upside down: board face at z = 9.1, the 3.5 mm tail along +z.
"""
import os, sys

root = sys.argv[1]
LIB = os.path.join(root, "libraries", "footprints")
M = "${KIPRJMOD}/../../libraries/3dmodels/"
STOCK = r"C:\Program Files\KiCad\10.0\share\kicad\footprints\Connector_Molex.pretty\Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical.kicad_mod"
MOLEX = "Molex_SPOX_5267-03A_1x03_P2.50mm_Vertical"
MODELS = {  # footprint name -> (file, offset, rotate)
    "BNO085_Module_10pin_P2.54mm": ("QBi_ELE_006_IMU_BNO085.STEP", (0, 0, 2.6), (0, 0, 90)),
    "Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal": ("3549-2.STEP", (3.88, 5.36, 6.75), (-90, 0, 0)),
    MOLEX: ("022035035.stp", (0, 0, 9.1), (180, 0, 0)),
}


def block(name, ind):
    f, o, r = MODELS[name]
    t = "\t" * ind
    return ('%s(model "%s%s"\n%s\t(offset\n%s\t\t(xyz %g %g %g)\n%s\t)\n%s\t(scale\n%s\t\t(xyz 1 1 1)\n%s\t)\n%s\t(rotate\n%s\t\t(xyz %g %g %g)\n%s\t)\n%s)'
            % (t, M, f, t, t, *o, t, t, t, t, t, t, *r, t, t))


def close(s, i):
    """index just past the parenthesis group starting at s[i] == '('"""
    d = 0
    for j in range(i, len(s)):
        d += {"(": 1, ")": -1}.get(s[j], 0)
        if d == 0:
            return j + 1
    raise ValueError("unbalanced")


def set_models(s, start, end, name, ind):
    """replace every (model ...) inside s[start:end] with one block; returns new s"""
    seg = s[start:end]
    out, k, done = [], 0, False
    while True:
        i = seg.find("(model ", k)
        if i < 0:
            break
        ls = seg.rfind("\n", 0, i) + 1                      # include the indentation
        out.append(seg[k:ls])
        if not done:
            out.append(block(name, ind))
            done = True
        else:
            out.append("")
        k = close(seg, i)
        if not done:
            pass
    assert done, name
    out.append(seg[k:])
    return s[:start] + "".join(out) + s[end:]


def rw(path, fn):
    raw = open(path, "rb").read().decode("utf-8")
    crlf = "\r\n" in raw
    t = fn(raw.replace("\r\n", "\n"))
    open(path, "wb").write((t.replace("\n", "\r\n") if crlf else t).encode("utf-8"))


# ---- footprint library
def libfix(name):
    def fn(t):
        i = t.index("(model ")
        return set_models(t, 0, len(t), name, 1)
    return fn


rw(os.path.join(LIB, "BNO085_Module_10pin_P2.54mm.kicad_mod"), libfix("BNO085_Module_10pin_P2.54mm"))
rw(os.path.join(LIB, "Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal.kicad_mod"), libfix("Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal"))
mol = open(STOCK, "rb").read().decode("utf-8").replace("\r\n", "\n")
mol = mol.replace('(generator "kicad-footprint-generator")', '(generator "pcbnew")')
mol = mol.replace("(tags \"connector Molex SPOX vertical\")",
                  "(tags \"connector Molex SPOX vertical\")") \
         .replace("http://www.molex.com/pdm_docs/sd/022035035_sd.pdf)",
                  "http://www.molex.com/pdm_docs/sd/022035035_sd.pdf). Copy of KiCad's stock footprint with Molex's own STEP (022035035.stp)")
mol = set_models(mol, 0, len(mol), MOLEX, 1)
open(os.path.join(LIB, MOLEX + ".kicad_mod"), "wb").write(mol.replace("\n", "\r\n").encode("utf-8"))


# ---- schematic: J4-J8 footprint field
def schfix(t):
    old = '(property "Footprint" "Connector_Molex:%s"' % MOLEX
    n = t.count(old)
    assert n == 5, n
    return t.replace(old, '(property "Footprint" "QBi_footprints:%s"' % MOLEX)


rw(os.path.join(root, "boards", "QBi_PHAT", "pi_servo.kicad_sch"), schfix)


# ---- board footprint copies
def pcbfix(t):
    hits = {}
    for name, lib in (("BNO085_Module_10pin_P2.54mm", "QBi_footprints"),
                      ("Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal", "QBi_footprints"),
                      (MOLEX, "Connector_Molex")):
        head = '(footprint "%s:%s"' % (lib, name)
        k = 0
        while True:
            i = t.find(head, k)
            if i < 0:
                break
            e = close(t, i)
            t = set_models(t, i, e, name, 2)
            if lib == "Connector_Molex":
                t = t[:i] + '(footprint "QBi_footprints:%s"' % name + t[i + len(head):]
            k = i + 10
            hits[name] = hits.get(name, 0) + 1
    assert hits == {"BNO085_Module_10pin_P2.54mm": 1, "Fuseholder_Blade_Mini_Keystone_3549-2_Horizontal": 1, MOLEX: 5}, hits
    return t


rw(os.path.join(root, "boards", "QBi_PHAT", "QBi_PHAT.kicad_pcb"), pcbfix)
print("ok")
