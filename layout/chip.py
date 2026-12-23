"""From the core to the chip: seal ring, chip ID, pad labels and density fill (um).

Run from the repository root: klayout -n sg13g2 -zz -rd core=core.gds -rd out=chip.gds -r layout/chip.py
"""

import sys

import pya

sys.path.insert(0, "layout")
from coils import CX, CY, LX, LY, octagon

OX = OY = 51.4
WC, HC = 352.0, 383.0
ly = pya.Layout()
ly.read(core)
ly.technology_name = "sg13g2"
c0 = ly.top_cell()
top = ly.create_cell("oa_gnss_lna_top")
top.insert(pya.DCellInstArray(c0.cell_index(), pya.DTrans(OX, OY)))
sr = ly.create_cell("sealring", "SG13_dev", dict(l="%.1fu" % (WC + 52.8), w="%.1fu" % (HC + 52.8)))
top.insert(pya.DCellInstArray(sr.cell_index(), pya.DTrans()))
L = lambda a, b: ly.layer(a, b)
# chip ID, 2.2 um pixels on TopMetal2
F = {
    "O": ["111", "101", "101", "101", "111"],
    "A": ["111", "101", "111", "101", "101"],
    "G": ["1111", "1000", "1011", "1001", "1111"],
    "N": ["11111", "10001", "10001", "10001", "10001"],
    "S": ["111", "100", "111", "001", "111"],
    "L": ["100", "100", "100", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "V": ["101", "101", "101", "101", "111"],
}


def label(t, x, y, px=2.2):
    for ch in t:
        g = F[ch]
        reg = pya.Region()
        for j, row in enumerate(g):
            for i, b in enumerate(row):
                if b == "1":
                    reg += pya.Region(
                        pya.DBox(x + i * px, y + (4 - j) * px, x + (i + 1) * px, y + (5 - j) * px).to_itype(ly.dbu)
                    )
        top.shapes(L(134, 0)).insert(reg.merged())
        x += (len(g[0]) + 1) * px


label("OA", OX + 222, OY + 62)
label("V3", OX + 245, OY + 62)
label("GNSS", OX + 222, OY + 42)
label("LNA", OX + 222, OY + 22)


# no-fill: coils, RF pads, input and output RF wiring
def disc(cx, cy, r):
    return pya.Region(pya.DPolygon([pya.DPoint(OX + x, OY + y) for x, y in octagon(cx, cy, r)]).to_itype(ly.dbu))


def bx(x1, y1, x2, y2):
    return pya.Region(pya.DBox(OX + x1, OY + y1, OX + x2, OY + y2).to_itype(ly.dbu))


coils = disc(CX, CY, 81) + disc(LX, LY, 47)
tap = bx(86.5, 26, 96.5, 85)  # dc-feedback tap of the base feed: a few fF here cost 0.01 dB of noise figure
rf = (
    tap
    + bx(1.2, 97, 92, 200)
    + bx(262, 97, 350.8, 200)
    + bx(3, 80, 150, 107)
    + bx(70, 100, 150, 166)
    + bx(150, 84, 200, 188)
    + bx(162, 180, 230, 217)
    + bx(218, 146, 280, 190)
)
nf = (coils + rf).merged()
top.shapes(L(160, 0)).insert(nf)
for a in (1, 5):
    top.shapes(L(a, 23)).insert(coils.merged())
lo = (
    tap
    + bx(1.2, 97, 92, 200)
    + bx(262, 97, 350.8, 200)
    + bx(3, 78, 98, 110)
    + bx(92, 98, 152, 168)
    + bx(150, 84, 200, 188)
    + bx(162, 180, 230, 217)
    + bx(218, 144, 280, 190)
)
for q in (1, 2):  # no M2 and M1 fill under the RF pads, C_blk, the HBTs and the resonator capacitors
    top.shapes(L(160, q)).insert(lo.merged())
XL, XR, PY = 44.2, 307.8, (44.2, 142.4, 240.6, 338.8)
for n, x, y in (
    ("EN", XL, PY[3]),
    ("RFIN", XL, PY[1]),
    ("VSS", XL, PY[0]),
    ("VSS", XL, PY[2]),
    ("VSS", XR, PY[0]),
    ("VSS", XR, PY[2]),
    ("RFOUT", XR, PY[1]),
    ("VCC", XR, PY[3]),
):
    top.shapes(L(134, 2)).insert(pya.DBox(OX + x - 5, OY + y - 5, OX + x + 5, OY + y + 5))
    top.shapes(L(134, 25)).insert(pya.DText(n, pya.DTrans(pya.DVector(OX + x, OY + y))))

# ---------------------------------------------------------------------- fill
# Denser than the PDK macro, because the coils and the seal ring take about 45% of this small die.
u = 1 / ly.dbu
R = lambda a, b=0: pya.Region(top.begin_shapes_rec(ly.layer(a, b))).merged()
S = lambda r, d: r.sized(int(round(d * u)), 2)
seal = R(39)
inside = pya.Region()
for p in seal.each():
    inside += pya.Region(pya.Polygon([pt for pt in p.each_point_hole(0)])) if p.holes() else pya.Region()
inside = inside.merged()
inside = S(inside, -1.0)
trans, nw, nbl, pwb = R(26), R(31), R(32), R(46, 21)


def fcell(name, shapes):
    c = ly.create_cell(name)
    for l, b in shapes:
        c.shapes(ly.layer(*l)).insert(pya.DBox(*b).to_itype(ly.dbu))
    return c


def fill(region, cell, w, h):
    """Regular array per polygon with a free origin."""
    region = region.snapped(10, 10).merged()
    bx = pya.Box(0, 0, int(round(w * u)), int(round(h * u)))
    top.fill_region(region, cell.cell_index(), bx, None, pya.Region(), pya.Vector(), None)


A = lambda l: R(l[0], l[1]).area() * ly.dbu**2 if isinstance(l, tuple) else l.area() * ly.dbu**2
chip = R(39, 4).area() * ly.dbu**2
rep = {}
# ---- metals
nf_all = R(160)  # coils + RF wiring
coils = R(1, 23)  # coils only
for n, l in enumerate((8, 10, 30, 50, 67)):
    nf = coils + R(160, 2) if n == 0 else nf_all
    if n == 1:
        nf = coils + R(160, 1)
    reg = inside - S(R(l), 0.45) - nf - S(R(l, 23), 0) - S(trans, 1.05)
    for w in (5.0, 3.0, 1.8, 1.0):
        c = fcell(f"FILL_M{n+1}_{w:g}", [((l, 22), (0, 0, w, w))])
        g = 0.46
        reg = S(S(reg, -w / 2 + 0.01), w / 2 - 0.01) & reg if w > 1 else reg
        fill(reg, c, w + g, w + g)
        reg = inside - S(R(l), 0.45) - nf - S(R(l, 22), 0.45) - S(trans, 1.05)
    rep[f"M{n+1}"] = (A((l, 0)) + A((l, 22))) / chip
# ---- active + poly: 4.6x5 active crossed by two 5.0x1.4 poly bars
act = (
    inside
    - S(R(1), 0.45)
    - S(R(5) + R(6), 1.12)
    - (S(nw + nbl, 1.12) - S(nw + nbl, -1.12))
    - S(trans, 1.15)
    - S(pwb, 1.55)
    - coils
)
gp = (
    inside
    - S(R(1) + R(5) + R(6) + R(14) + R(7, 21) + R(28), 1.13)
    - S(nw + nbl, 1.13)
    - S(trans, 1.13)
    - coils
    - S(R(128) + R(111) + R(44), 1.13)
)
act -= S(nw + nbl, 1.12)
# Resistor bodies are PolyRes, not GatPoly. DRC allows active fill under them, LVS does not.
act -= S(R(128) + R(111) + R(28) + R(24), 1.13)
both = act & gp
c = fcell("FILL_AG", [((1, 22), (0.2, 0, 4.8, 5.0)), ((5, 22), (0, 0.45, 5.0, 1.85)), ((5, 22), (0, 3.15, 5.0, 4.55))])
fill(both, c, 5.82, 5.45)
for w in (5.0, 3.0, 1.6):
    r2 = act - S(R(1, 22), 0.45) - S(R(5, 22), 1.12)
    c = fcell(f"FILL_A{w:g}", [((1, 22), (0, 0, w, w))])
    fill(r2, c, w + 0.45, w + 0.45)
rep["Activ"] = (A((1, 0)) + A((1, 22))) / chip
rep["GatPoly"] = (A((5, 0)) + A((5, 22))) / chip
# ---- top metals
for l, t in ((126, "TM1"), (134, "TM2")):
    r2 = inside - S(R(l), 3.05) - nf_all - S(R(l, 23), 0) - S(trans, 4.95)
    for a, b in ((5, 10), (10, 5), (5, 5)):
        c = fcell(f"FILL_{t}_{a}x{b}", [((l, 22), (0, 0, a, b))])
        fill(r2, c, a + 3.05, b + 3.05)
        r2 = r2 - S(R(l, 22), 3.05)
    rep[t] = (A((l, 0)) + A((l, 22))) / chip
# ---- one flat cell with every shape on the 5 nm grid. Shapes move by up to 2 nm, the gaps have 30 nm to spare.
FL = [(1, 22), (5, 22)] + [(l, 22) for l in (8, 10, 30, 50, 67, 126, 134)]
keep = {l: pya.Region(top.begin_shapes_rec(ly.layer(*l))).snapped(5, 5) for l in FL}
for c in [c for c in ly.each_cell() if c.name.startswith("FILL_")]:
    c.delete()
fc = ly.create_cell("OA_FILL")
top.insert(pya.DCellInstArray(fc.cell_index(), pya.DTrans()))
for l, r_ in keep.items():
    fc.shapes(ly.layer(*l)).insert(r_)
ly.write(out)
print("density %", {k: round(v * 100, 1) for k, v in rep.items()})
