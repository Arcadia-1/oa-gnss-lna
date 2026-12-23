"""OA-GNSS-LNA core: pads, coils, RF core, bias, regulator and ESD, drawn in core coordinates (um).

Run from the repository root: klayout -n sg13g2 -zz -rd out=core.gds -r layout/core.py
"""

import sys

import pya

sys.path.insert(0, "layout")
from coils import CX, CY, E1L, E2L, LX, LY, WT1, WT2, emitter_coil, load_coils, octagon, stacked, strap_vias
from draw import Draw
from ground import ground_mesh

d = Draw("oa_gnss_lna")
r, st, via = d.r, d.stack, d.via

ST, SS, SO = 19.91, 21.21, 37.81  # sides of the MIM capacitors C_t, C_s, C_o

# ---------------------------------------------------------------------- pads, 60 um openings on a 98.2 um pitch
XL, XR, HP = 44.2, 307.8, 32.1
PY = (44.2, 142.4, 240.6, 338.8)
PL, PR = XL + HP, XR - HP
PADS = [(XL, "VSS RFIN VSS EN"), (XR, "VSS RFOUT VSS VCC")]
for x, nets in PADS:
    for y, net in zip(PY, nets.split()):
        kw = dict(bottomMetal="TM1") if net.startswith("RF") else {}
        d.inst("bondpad", x, y, shape="square", diameter="64.2u", **kw)
        d.pin(net, "TM2", x, y, 5)

# ---------------------------------------------------------------------- VSS bus around the core, open above the coils
RI, X2, Y2, K = -9.0, 361.0, 392.0, 13.0
XI, YI = X2 - 10.0, 382.0
OG = (166.0, 196.0)
# fmt: off
LEFT = [(RI, RI + K), (RI + K, RI), (6, RI), (6, 2), (1, 2), (1, YI), (OG[0], YI), (OG[0], Y2), (RI + K, Y2), (RI, Y2 - K)]
RIGHT = [(XI - 5, RI), (X2 - K, RI), (X2, RI + K), (X2, Y2 - K), (X2 - K, Y2), (OG[1], Y2), (OG[1], YI), (XI, YI), (XI, 2), (XI - 5, 2)]
# fmt: on
for m in ("M1", "M2", "M3", "M4"):
    d.poly(m, LEFT)
    d.poly(m, RIGHT)
    r(m, 5, RI, XI - 4, 2.0)
for m in ("M5", "TM1", "TM2"):
    r(m, RI + K, RI, X2 - K, 2.0)
for y0 in range(14, 372, 24):
    for x0 in (RI + 1, XI + 0.5):
        for v in ("V1", "V2", "V3"):
            via(v, x0, y0, x0 + 8.5, y0 + 3)
for x0 in range(8, 334, 24):
    for v in ("V1", "V2", "V3", "V4", "TV1"):
        via(v, x0, -8, x0 + 12, -4)
    via("TV2", x0, -8.4, x0 + 12, -3.6)
    d.ptap(x0 + 13, -7, x0 + 23, -6.3)
for y0 in range(18, 360, 24):
    d.ptap(-7, y0, -6.3, y0 + 16)
    d.ptap(X2 - 2.7, y0, X2 - 2, y0 + 16)
for x, a, b in ((XL, 0, PL - 2 * HP + 4), (XR, XR + HP - 4, XI + 1)):  # ground pads
    for m in ("M3", "M4"):
        for y in (PY[0], PY[2]):
            r(m, a, y - HP + 4, b, y + HP - 4)
    for m in ("M3", "M4", "M5", "TM1", "TM2"):
        r(m, x - HP + 4, 1, x + HP - 4, PY[0] - HP + 3.9)

# ---------------------------------------------------------------------- load coils
a1, a2 = load_coils()
yL1 = CY - a1[0].dout / 2
yL2 = CY - a2[0].dout / 2
XC, XV = CX - E1L - WT1, CX + E1L + WT1  # L1 leads: c2 on TM2 from XC, VCC on TM1 up to XV
XS, XG = CX - E2L, CX + E2L  # L2 leads: s2 on TM2 up to XS, VSS on TM1 from XG
YV1, YV2 = 214.8, 219.2  # VCC strap below the coil
with d.sub("LOAD_XFMR"):
    for c, e in ((a1, E1L), (a2, E2L)):
        p2, p1, vb = stacked(c, e)
        d.poly("TM2", p2)
        d.poly("TM1", p1)
        for m in ("TM2", "TM1"):
            r(m, *vb)
        via("TV2", *vb, enc=0.55)
for m in ("M5", "M4", "M3"):
    for xa, xb in ((XS - WT2, XS), (XG, XG + WT2)):
        r(m, xa, 186.0, xb, yL2 + a2[0].w)
for xa, xb in ((XS - WT2, XS), (XG, XG + WT2)):
    for v in ("V3", "V4"):
        via(v, xa, 188.0, xb, yL2 + a2[0].w)
    via("TV1", xa, yL2, xb, yL2 + a2[0].w, enc=0.43)
via("TV2", XS - WT2, yL2, XS, yL2 + a2[0].w, enc=0.55)
r("TM1", XS - WT2, yL2, XS, yL2 + a2[0].w)
r("TM1", XG, yL2, XG + WT2, yL2 + a2[0].w)
r("TM2", XC, 119.4, XC + WT1, yL1 + 1.5)  # c2 lead straight down to the collectors
r("TM1", XV - WT1, YV2 - 1, XV, yL1 + 1.5)
r("TM1", 83, YV1, 268, YV2)  # L1 cold end on the VCC strap

# ---------------------------------------------------------------------- RF core: Q1 (3 rows of 10 fingers) and Q2 (8 fingers)
XQ, YQ, PQ = 162.0, 102.1, 6.21
E1, E2 = XQ - 0.925, XQ + 17.575
yr = [YQ + i * PQ for i in range(3)]
for y in yr:
    d.inst("npn13G2", XQ, y, Nx=10)
LV = 5.0
XV0, YV0 = XQ - 3.735, 117.4
d.inst("npn13G2V", XV0, YV0, Nx=8, le="%.1fu" % LV)  # high-voltage cascode, shares its lower guard ring with Q1
for y in [YQ - 2.88 + i * PQ for i in range(4)] + [YV0 + 5.75 + LV]:
    via("Cont", XQ - 1.2, y - 0.15, XQ + 17.8, y + 0.15, enc=0.07)
    r("M1", XQ - 1.4, y - 0.17, XQ + 18.0, y + 0.17)
BX1, BX2, CXB1, CXB2 = XQ - 9.5, XQ - 5.5, XQ + 21.4, XQ + 25.4
C2R = XQ + 18.0
for i, y in enumerate(yr):
    r("M1", BX1, y - 2.25, XQ + 17.625, y - 1.02)
    y1, y2 = y + 1.02, y + 2.45
    r("M2", BX1, y - 2.9, XQ + 17.7, y - 1.03)
    via("V1", BX2 + 0.3, y - 2.25, XQ + 17.625, y - 1.02, enc=0.06)  # M2 strap: a third of the M1-only base resistance
    for m in ("M1", "M2"):
        r(m, E1, y1, CXB2, y2)
    via("V1", E1, y1 + 0.45, E2, y2)
    via("V2", E1, y - 0.785, E2, y + 0.77)
st("M1", "TM1", BX1, yr[0] - 2.25, BX2, yr[2] - 1.02)  # base bus
QB1, QB2, QE1, QE2, QC1, QC2 = YV0 + 1.45, YV0 + 2.1, YV0 + 2.82, YV0 + 3.38 + LV, YV0 + 4.1 + LV, YV0 + 4.75 + LV
QX1, QX2 = XV0 + 2.7, XV0 + 21.42
r("M1", BX1, QB1, XV0 + 4, QB2)
st("M1", "TM1", BX1, QB1 - 0.4, BX2, QB1 + 4.6)
r("TM1", BX1, QB1 + 3, BX2, 168.5)  # cascode-base bus up to C_cas
r("M3", QX1, QE1, CXB2, QE2)
via("V2", QX1, QE1, QX2, QE2)  # Q2 emitters -> c1 bus
st("M1", "M3", CXB1, yr[0] + 1.02, CXB2, QE2)
for m in ("M2", "M3", "M4", "M5"):
    r(m, QX1, QC1 + 0.02, QX2, QC1 + 1.9)
via("V1", QX1, QC1, QX2, QC2)
for v in ("V2", "V3", "V4"):
    via(v, QX1, QC1 + 0.05, QX2, QC1 + 1.8)
via("TV1", QX1, QC1 + 0.1, QX2, QC1 + 1.85, enc=0.42)
r("TM1", QX1, QC1 + 0.02, C2R, QC1 + 4.6)
via("TV2", XC - 0.4, QC1 + 0.6, XC + WT1 + 0.4, QC1 + 4.4, enc=0.55)
r("TM2", XC - 0.4, QC1 + 0.6, XC + WT1 + 0.4, QC1 + 4.4)
for m in ("M3", "M4", "M5"):
    r(m, E1, 87.7, E2, yr[2] + 0.88)  # emitter plane
for y in yr[:3]:
    for v in ("V3", "V4"):
        via(v, E1, y - 0.785, E2, y + 0.77)
# emitter coil
le = emitter_coil()
LE0, LE1 = 7.5, 5.0
hw = le.w / 2
yt, yb = LY + le.a(0), LY - le.a(le.n8)
with d.sub("LE_COIL"):
    for m in ("TM1", "TM2"):
        d.poly(m, le.poly(LE0, LE1))
    for x, y in strap_vias(le, LE0, LE1):
        r("TV2", x - 0.45, y - 0.45, x + 0.45, y + 0.45)
via("TV1", LX - 7.0, yt - hw, LX + 7.5, yt + hw)
for v in ("V3", "V4"):
    via(v, E1 + 1, yt - hw + 0.1, E2 - 1, yt + hw - 0.1)
    via(v, LX - 5, yb - hw, LX + 5, yb + hw)
    via(v, LX - 5, 2, LX + 5, 5)
for m in ("M3", "M4", "M5"):
    r(m, LX - 5, RI, LX + 5, yb + hw)
via("TV1", LX - 2.5, yb - hw, LX + 5, yb + hw)
# C_blk: one part in the pad gap, one beside the input pad (top plate TM1 = RFIN, bottom plate M5 = base)
d.mim(3.4, 81.2, 86.0, 23.6)
d.mim(95.2, 102.6, 50.0, 62.0)
r("TM1", XL - 28, 100, XL + 28, PY[1] - HP + 3)
r("TM1", PL - 4, PY[1] - 28, 97, PY[1] + 20)
r("M5", 86, 88, 104, 105.0)
r("M5", 144, yr[0] - 2.25, BX1 + 1, yr[2] - 1.02)
for m, v in (("M3", "V3"), ("M4", "V4")):
    r(m, 146.4, yr[0] - 2.25, BX1 + 1, yr[2] - 1.02)
    via(v, 146.4, yr[0] - 2.25, BX1 - 0.3, yr[2] - 1.02)
# secondary resonator: C_S between the leads, C_O at the output pad
d.mim(171.2, 187.4, SS, SS)
r("M5", 190, 189, 195, 187.4 + SS - 1)
r("TM1", XS - WT2, 183, 226, 189.6)
via("TV1", XS - WT2, 186.2, XS, 189.6, enc=0.43)
XO, YO = 222.5, 147.6
d.mim(XO, YO, SO, SO)
r("TM1", XO, YO + SO - 4, XO + 18, 189.6)
r("M5", XO + SO - 1, 151, XR - HP + 4, 173)
via("TV1", XR - HP + 0.1, 151.2, XR - HP + 3.9, 172.8, enc=0.1)
# primary: C_T from the collector to VCC right at the cold end of L1
YT = YV1 + 0.6 - ST
d.mim(205.4, YT, ST, ST)
r("TM1", 206, YV1 - 1, 205.4 + ST - 1, YV1 + 0.5)
ya = YT + ST / 2 - 2.2
r("TM2", XC, ya, 203.8, ya + 4.4)
r("TM1", 200.2, ya, 203.7, ya + 4.4)
via("TV2", 200.2, ya, 203.8, ya + 4.4, enc=0.55)
r("M5", 200.2, ya - 1, 206, ya + 5.4)
via("TV1", 200.2, ya, 203.7, ya + 4.4, enc=0.43)
# VSS: lead of L2 -> strap to the GND4 pad, spine down to the decoupling tiles
r("M3", XG, 200.8, XR - HP + 4, 212.5)
r("M4", 229, 200.8, XR - HP + 4, 212.5)
via("V3", 229.5, 202, PR - 1, 212)
for m in ("M1", "M2"):
    r(m, XG, 200.8, XR - HP + 4, 212.5)
for x in (XG + 0.5, XR - HP - 8):
    for v in ("V1", "V2"):
        via(v, x, 201.4, x + 11, 211.9)
for m in ("M3", "M4", "M5"):
    r(m, XG, 97, XG + WT2, 188)
for v in ("V3", "V4"):
    via(v, XG, 134, XG + WT2, 184)
    via(v, XG, 98, XG + WT2, 126)


# ---------------------------------------------------------------------- decoupling: MIM over MOS tiles, and MOS rows under C_o and C_blk
def rows(x, y, n, M=("M1", "M2")):
    d.r("TGO", x + 3.6, y + 0.2, x + 46.6, y + n * 12.9 + 1.9)
    for k in range(n):
        o = d.mos("nmosHV", x + 4.6, y + 2.4 + k * 12.9, 140, 2.5, ng=14, tie_sd=True, sbar="bot", gate="top", wbar=0.5)
        yb0, yb1 = o["S"][1] - 0.75, o["S"][3]
        for m in M:
            r(m, x + 4.4, yb0, x + 47.4, yb1)
            r(m, x, o["G"][1], x + 45.0, o["G"][3])
        r("Activ", x + 5, yb0 + 0.1, x + 45, yb0 + 0.6)
        r("pSD", x + 4.95, yb0 + 0.07, x + 45.05, yb0 + 0.63)
        via("Cont", x + 5, yb0 + 0.1, x + 45, yb0 + 0.6)
        if "M2" in M:
            via("V1", x + 4, o["G"][1], x + 45, o["G"][3])
            via("V1", x + 5, yb0, x + 45, yb1)


def tile(x, y):
    rows(x, y, 3)
    d.mim(x + 4.6, y + 1.6, 42.2, 40.0)
    st("M1", "M4", x, y + 1, x + 3, y + 42)
    for a, b in ((1, 16), (28, 42)):
        st("M4", "TM1", x, y + a, x + 3, y + b)
    r("TM1", x, y + 4, x + 7, y + 14)
    r("TM1", x, y + 30, x + 7, y + 40)
    st("M1", "M5", x + 46.1, y + 1, x + 47.4, y + 42)


TX, TY = 218.5, 5.0
for j in range(3):
    tile(TX, TY + 46 * j)
r("M5", TX + 12, 1, TX + 36, TY + 2)
for j in range(2):
    r("M5", TX + 12, TY + 46 * j + 41, TX + 36, TY + 46 * j + 48)
    r("TM1", TX + 16, TY + 46 * j + 40, TX + 32, TY + 46 * j + 49)
r("M5", XG, 113.8, TX + 5, 124.2)  # spine -> tile VSS plate
rows(TX, 146.6, 3)
for a, b in ((TX, TX + 3), (TX + 46.1, TX + 47.4)):
    st("M1", "M3", a, 147.6, b, 186.8)
    r("M1", a, 137, b, 149.6)
    r("M2", a, 137, b, 149.6)
    r("M3", a, 137, b, 149.6)
RX, RY = 202.0, 139.9
d.inst("rsil", RX, RY, Calculate="R", w="14u", l="4u")  # damping resistor
r("M1", RX + 0.02, RY - 1.6, TX + 2, RY - 0.13)
r("M2", RX + 0.02, RY - 1.6, TX + 2, RY - 0.2)
via("V1", RX + 0.1, RY - 1.55, RX + 13.9, RY - 0.2)
st("M1", "M4", RX + 0.02, RY + 4.13, RX + 13.98, RY + 5.9)
r("M4", RX + 0.02, RY + 1.5, 272, RY + 5.9)
st("M4", "TM2", 264.6, RY + 1.2, 271.4, RY + 5.9)
GX = 96.4
rows(GX, 104.4, 4, ("M1",))  # under C_blk
for a, b in ((GX, GX + 3), (GX + 46.1, GX + 47.4)):
    st("M1", "M3", a, 105.4, b, 157.6)
d.inst("rsil", GX, 158.9, Calculate="R", w="4u", l="5u")
r("M1", GX + 0.02, 156, GX + 3.98, 158.77)
st("M1", "M3", GX + 0.02, 164.03, GX + 3.98, 165.4)
r("M3", 85.2, 163.4, GX + 3.98, 165.4)
r("M1", GX + 46.1, 99.6, GX + 47.4, 106)
r("M1", 110, 99.6, 146, 101.2)
# VCC trunk and pad
r("TM2", 264.5, RY + 1.2, 271.5, 374)
r("TM2", 264.5, PY[3] - 28, PR + 4, PY[3] + 28)
via("TV2", 264.5, YV1, 268.2, YV2, enc=0.5)

# ---------------------------------------------------------------------- reference, start-up and enable, under C_cas
DYB = 25.0
with d.at(0.0, DYB):
    TR = {}  # M3 track height -> where it is contacted

    def stub(box, x, ty, y=None):
        """Connect an M1 bar to the M3 track at height ty through an M2 stub at x."""
        yb = (box[1] + box[3]) / 2 if y is None else y
        r("M1", min(box[0], x - 0.18), box[1], max(box[2], x + 0.18), box[3])
        via("V1", x - 0.18, yb - 0.18, x + 0.18, yb + 0.18)
        r("M2", x - 0.18, min(yb, ty) - 0.18, x + 0.18, max(yb, ty) + 0.18)
        r("M1", x - 0.18, yb - 0.18, x + 0.18, yb + 0.18)
        via("V2", x - 0.18, ty - 0.18, x + 0.18, ty + 0.18)
        TR.setdefault(ty, []).append(x)

    VSS_B, VCC_B = (141.4, 143.0), (175.3, 176.8)
    for m in ("M1", "M2"):
        r(m, 92, VSS_B[0], 160.3, VSS_B[1])
        r(m, 99.4, VCC_B[0], 160.5, VCC_B[1])
    for x in range(104, 160, 8):
        via("V1", x, VSS_B[0], x + 4, VSS_B[1])
        via("V1", x, VCC_B[0], x + 4, VCC_B[1])
    d.ptap(132.0, 144.0, 146.4, 144.6)
    r("M1", 132.0, 142.5, 146.4, 144.6)
    d.ptap(148.4, 144.0, 150.9, 144.6)
    r("M1", 148.4, 142.5, 150.9, 144.6)
    r("NWell", 99.0, 163.0, 160.0, 179.2)
    d.ntap(100.5, 177.3, 158.5, 177.9)
    r("M1", 100.5, 176.5, 158.5, 177.9)
    TK = dict(
        nb=151.9, pg=161.9, x=160.9, vf=159.9, en2=158.9, sn=157.9, enb=156.9, eni=155.9, re=154.9, br=153.9, bs=152.9
    )
    # --- HBTs
    yh = 147.3
    xb_, xa_, xq_ = 103.6, 122.35, 128.15  # Qb, Qa, Qs (start-up sense), shared ring
    d.inst("npn13G2", xb_, yh, Nx=8)
    d.inst("npn13G2", xa_, yh, Nx=1)
    d.inst("npn13G2", xq_, yh, Nx=1)
    via("Cont", xb_ - 1.5, yh - 3.03, xq_ + 1.5, yh - 2.73, enc=0.07)
    r("M1", xb_ - 1.7, 142.5, xq_ + 1.7, yh - 2.70)
    Bb = (99.5, yh - 1.26, xa_ + 0.975, yh - 1.02)
    r("M1", *Bb)
    stub((99.4, yh - 1.32, 100.0, yh - 0.96), 99.7, TK["br"])
    stub((xb_ - 0.925, yh + 1.02, xb_ + 13.875, yh + 1.46), xb_ + 1.0, TK["nb"])
    stub((xa_ - 0.925, yh + 1.01, xa_ + 0.925, yh + 1.25), xa_, TK["x"], y=yh + 1.19)
    r("M2", xa_ - 0.72, 142, xa_ + 0.72, yh - 0.5)
    r("M2", xq_ - 0.72, 142, xq_ + 0.72, yh - 0.5)  # Qa, Qs emitters -> VSS
    stub((xq_ - 0.925, yh + 1.01, xq_ + 0.925, yh + 1.25), xq_, TK["sn"], y=yh + 1.19)
    stub((xq_ + 0.6, yh - 1.32, xq_ + 1.58, yh - 0.96), xq_ + 1.4, TK["bs"])
    r("M2", xb_ + 11.5, yh, xb_ + 13, TK["re"] + 0.18)
    via("V2", xb_ + 11.5, TK["re"] - 0.18, xb_ + 13, TK["re"] + 0.18)
    TR.setdefault(TK["re"], []).extend([xb_ + 11.7, xb_ + 12.8])
    # --- NMOS row
    yn = 146.6
    N = {}
    for k, x, w, l in (
        ("MN3", 132.6, 1, 0.45),
        ("MS", 135.3, 0.5, 1),
        ("MN5", 138.4, 0.3, 0.45),
        ("MN2", 141.2, 0.5, 0.45),
        ("MN1", 144.0, 3, 0.45),
    ):
        o = d.mos("nmosHV", x, yn, w, l, sbar="bot", dbar="top", gate="top")
        N[k] = o
        r("M1", o["S"][0], 144.3, o["S"][2], o["S"][3])

    def ds(k, dn, gn):
        o = N[k]
        w = o["A"][2] - o["A"][0]
        x0 = o["A"][0]
        stub(o["D"], x0 + w + 0.12, TK[dn])
        stub(o["G"], x0 - 0.02, TK[gn])

    ds("MN3", "x", "enb")
    ds("MS", "pg", "sn")
    ds("MN5", "sn", "enb")
    ds("MN2", "en2", "enb")
    ds("MN1", "enb", "eni")
    # --- PMOS row
    yp = 165.2
    P = {}
    r("TGO", 101.0, 164.5, 146.2, 175.0)
    for k, x, w, l, ng in (
        ("MP2", 101.6, 72, 0.6, 8),
        ("MP1", 111.6, 72, 0.6, 8),
        ("MP5", 124.0, 1, 0.45, 1),
        ("MP6", 126.5, 0.5, 2, 1),
        ("MP4", 138.9, 1, 0.45, 1),
        ("MP3", 142.72, 0.5, 2, 1),
    ):
        o = d.mos("pmosHV", x, yp, w, l, ng=ng, sbar="top", dbar="bot", gate="bot")
        P[k] = o
        r("M1", o["S"][0], o["S"][1], o["S"][2], VCC_B[0] + 0.3)
    o = P["MP2"]
    stub(o["D"], 103.4, TK["pg"])
    stub(o["G"], 106.0, TK["pg"])
    o = P["MP1"]
    stub(o["D"], 113.4, TK["x"])
    stub(o["G"], 116.0, TK["pg"])
    for k, dn, xd, gn, xg in (
        ("MP5", "pg", 125.3, "en2", 123.9),
        ("MP6", "sn", 129.03, "enb", 127.2),
        ("MP4", "en2", 140.4, "enb", 139.01),
        ("MP3", "enb", 145.25, "eni", 143.2),
    ):
        stub(P[k]["D"], xd, TK[dn])
        stub(P[k]["G"], xg, TK[gn])
    # --- resistors: R_ptat (re -> VSS), R_en (EN -> eni), R_iso (vf -> cascode base)
    xr = 152.0
    LP = 17.5
    d.inst("rppd", xr, 161.45 - LP, Calculate="R", w="2u", l="%.2fu" % LP, b="0")
    r("M1", xr + 0.02, 141.6, xr + 1.98, 161.32 - LP)
    stub((xr + 0.02, 161.58, xr + 1.98, 161.9), xr + 1.0, TK["re"], y=161.75)
    xe = 148.6
    d.inst("rppd", xe, 147.0, Calculate="R", w="1u", l="4u", b="0")
    stub((xe + 0.02, 151.13, xe + 0.98, 151.43), xe + 0.5, TK["eni"], y=151.3)
    r("M1", xe + 0.02, 146.2, xe + 0.98, 146.87)
    st("M1", "M3", xe + 0.02, 146.2, xe + 0.98, 146.87)
    LI = 12.0
    xc_ = 157.0
    d.inst("rsil", xc_, 146.0, Calculate="R", w="1u", l="%.2fu" % LI)
    r("M1", xc_ + 0.02, 146.13 + LI, xc_ + 0.98, 147.0 + LI)
    stub((xc_ + 0.1, 146.4 + LI, xc_ + 0.9, 146.76 + LI), xc_ + 0.5, TK["vf"])
    CH = dict(pg=161.2, vf=161.8, en2=162.4, br=163.0, nb=163.6)  # M2 columns to the regulator block
    for n, xk in CH.items():
        TR.setdefault(TK[n], []).append(xk)
        via("V2", xk - 0.18, TK[n] - 0.18, xk + 0.18, TK[n] + 0.18)
        r("M2", xk - 0.18, TK[n] - 0.18, xk + 0.18, TK[n] + 0.18)
    # --- draw the M3 tracks and drop the lines to the followers on M4
    DN = {k: v - 7.2 for k, v in dict(x=112.6, br=121.9, vf=126.6, eni=133.4, bs=129.55).items()}  # x of M4 verticals
    for n, xd in DN.items():
        ty = TK[n]
        TR[ty].append(xd)
        via("V3", xd - 0.2, ty - 0.18, xd + 0.2, ty + 0.18)
        r("M4", xd - 0.2, 162.6 - DYB, xd + 0.2, ty + 0.18)
        via("V3", xd - 0.2, 162.6 - DYB, xd + 0.2, 163.4 - DYB)
        r("M3", xd - 0.2, 97.0 - DYB, xd + 0.2, 163.4 - DYB)  # low metal under C_blk: half the load on the RF base
        if n in ("br", "bs"):
            via("V3", xd - 0.2, 97.0 - DYB, xd + 0.2, 97.8 - DYB)
            r("M3", xd - 0.2, ty - 0.18, xd + 0.2, ty + 0.18)
    for ty, xs in TR.items():
        r("M3", min(xs) - 0.18, ty - 0.18, max(xs) + 0.18, ty + 0.18)
    # --- EN wire comes down beside the rail on M2, crosses above C_cas on M4
    st("M2", "M4", 91.2, 189.5, 92.2, 191.5)
    r("M4", 91.2, 190.0, 149.6, 191.0)
    r("M4", 148.6, 146.0, 149.6, 191.0)
    via("V3", xe + 0.02, 146.2, xe + 0.98, 146.87)
    r("M4", xe, 146.1, xe + 1.0, 148)
    # --- supplies
    r("M3", 88, VCC_B[0], 102.4, 180)
    via("V2", 99.4, VCC_B[0], 102.4, VCC_B[1])
    via("V1", 99.6, VCC_B[0], 102.4, VCC_B[1])
    r("M4", 157.3, 153.0, 160.3, VCC_B[1])
    st("M2", "M4", 157.3, VCC_B[0], 160.3, VCC_B[1])
    r("M4", 157.3, 153.0, 190.0, 156.0)  # VCC for the regulator
    r("M1", xc_ - 0.4, 144.0, xc_ + 1.4, 145.87)
    st("M1", "M3", xc_ - 0.4, 144.0, xc_ + 1.4, 145.6)
    r("M3", xc_ - 0.4, 136.4, xc_ + 1.4, 145.6)
    r("M3", BX1, 136.4, xc_ + 1.4, 139.8)
    st("M3", "TM1", BX1, 136.4, BX2, 139.8)
    for m in ("M1", "M2"):
        r(m, 92, VSS_B[0], 97.4, 180)
        r(m, 82, 163, 93, 179)
    for y in range(146, 174, 8):
        via("V1", 92, y, 97.4, y + 4)
    # --- C_cas on top (bottom plate VSS)
    d.mim(103.6, 142.0, 56.4, 45.4)
    r("M5", 92, 144, 104, 172)
    st("M2", "M5", 95.2, 150, 97.4, 156)
    st("M2", "M5", 95.2, 160, 97.4, 166)

# ---------------------------------------------------------------------- base-feed followers in isolated p-wells and the high-ohmic strips
with d.at(-7.2, 0.0):
    yf = 91.0
    f1 = d.mos("nmos", 102.6, yf, 15, 1, ng=15, sbar="top", dbar="bot", gate="top")
    f0 = d.mos("nmos", 129.4, yf, 1, 1, sbar="top", dbar="bot", gate="top")
    for a, b in ((102.6, 123.6), (129.4, 131.08)):
        d.ptap(a, 88.6, b, 89.2)
    r("nBuLay", 100.4, 86.4, 133.1, 94.0)
    for b in (
        (100.4, 86.4, 133.1, 87.7),
        (100.4, 92.9, 133.1, 94.0),
        (100.4, 86.4, 101.7, 94.0),
        (124.5, 86.4, 128.5, 94.0),
        (132.0, 86.4, 133.1, 94.0),
    ):
        r("NWell", *b)
    d.ntap(125.4, 87.4, 127.6, 89.4)
    r("M1", f1["D"][0], f1["D"][1], f0["D"][2], f1["D"][3])  # vf
    st("M1", "M3", 126.2, 90.3, 127.0, 90.8)
    r("M3", 126.2, 90.3, 127.0, 97.6)
    st("M3", "M4", 126.2, 97.0, 127.0, 97.8)
    # resistor strips
    yr0, LR, x0r, pr = 29.0, 51.35, 99.6, 1.5
    for i in range(1, 23):
        d.inst("rhigh", x0r + i * pr, yr0, Calculate="R", w="0.5u", l=f"{LR}u", b="0")
    yb1, yb2, yt1, yt2 = yr0 - 0.42, yr0 - 0.14, yr0 + LR + 0.14, yr0 + LR + 0.42

    def link(i, top):
        """Connect strips i and i + 1 at their top or bottom ends."""
        lo, hi = (yt1, yt2) if top else (yb1, yb2)
        r("M1", x0r + i * pr + 0.02, lo, x0r + (i + 1) * pr + 0.48, hi)

    # strip 0 is R_b1 in two pieces with the tap m between them: lower piece from x, upper piece to b
    La, Lb = (44.45, 6.79)
    yu = yr0 + LR - Lb
    yl = yu - 0.43 - 0.70 - 0.43 - La
    d.inst("rhigh", x0r, yl, Calculate="R", w="0.5u", l=f"{La}u", b="0")
    d.inst("rhigh", x0r, yu, Calculate="R", w="0.5u", l=f"{Lb}u", b="0")
    r("M1", x0r + 0.02, yl - 0.42, x0r + pr + 0.48, yb2)
    r("M1", x0r + 0.02, yl + La + 0.14, x0r + 0.48, yu - 0.14)
    # R_c is strip -1 with its top end at the tap, which keeps m below 1 fF. Its bottom end runs up on M1 and over the
    # array on M3 to the link of strips 13 and 14, two strips from br.
    LC = 43.5
    d.inst("rhigh", x0r - pr, yr0, Calculate="R", w="0.5u", l=f"{LC}u", b="0")
    r("M1", x0r - pr + 0.02, yr0 + LC + 0.14, x0r + 0.48, yr0 + LC + 0.42)
    r("M1", x0r - 2.3, yb1, x0r - pr + 0.48, yb2)
    r("M1", x0r - 2.3, yb1, x0r - 2.0, 81.9)
    st("M1", "M3", x0r - 2.5, 81.1, x0r - 1.8, 81.9)
    r("M3", x0r - 2.5, 81.5, x0r + 20.9, 81.9)
    st("M1", "M3", x0r + 20.1, 81.1, x0r + 20.9, 81.9)
    r("M1", x0r + 20.1, yt1, x0r + 20.9, 81.9)
    for i in range(1, 15):
        link(i, i % 2 == 1)
    for i, t in ((16, True), (17, False), (19, False), (20, True), (21, False)):  # 16-18 is R_s, 19-22 is R_pd
        link(i, t)
    # b: strip 0 top, follower source + its p-well, C_blk top plate
    r("M1", x0r + 0.02, yt1, x0r + 0.48, yt2 + 0.6)
    via("V1", x0r + 0.02, yt1, x0r + 0.48, yt2 + 0.6)
    r("M2", x0r - 0.1, yt1, x0r + 0.6, 100.0)
    r("M2", x0r - 0.1, f1["S"][1], f1["S"][0] + 1.6, f1["S"][3])
    via("V1", f1["S"][0], f1["S"][1], f1["S"][0] + 1.6, f1["S"][3])
    r("M2", x0r - 0.1, 88.6, 104.2, 89.2)
    via("V1", 102.7, 88.6, 104.2, 89.2)
    st("M2", "M5", 98.4, 97.6, 100.6, 100.0)
    r("M5", 98.4, 97.6, 100.6, 103)
    # x: C_xn plate over the strips, strip 0/1 bottom, follower gates, line to the reference
    d.mim(99.4, 29.6, 33.0, 50.4)
    r("M1", x0r + 0.02, 25.4, x0r + 2.0, yb2)
    st("M1", "TM1", 99.95, 25.4, 102.6, 28.0)
    r("TM1", 99.95, 25.4, 102.6, 31)
    r("TM1", 111.6, 79, 113.6, 85.4)
    st("M2", "TM1", 111.6, 82.8, 113.6, 85.2)
    r("M2", 112.2, 83, 113.0, 98.0)
    st("M2", "M4", 112.2, 97.0, 113.0, 97.8)
    via("V1", 112.2, f1["G"][1], 113.0, f1["G"][3])
    r("M2", 112.2, f1["G"][1], f0["G"][2], f1["G"][3])
    via("V1", f0["G"][0], f0["G"][1], f0["G"][2], f0["G"][3])
    # br: strip 15 top, small follower source + p-well, C_ff bottom plate, line to the reference
    xs15 = x0r + 15 * pr
    d.mim(123.9, 82.6, 8.04, 8.04)
    r("M1", xs15 + 0.02, yt1, xs15 + 0.48, 83.0)
    st("M1", "M5", 120.6, 82.4, 122.8, 84.6)
    r("M5", 120.6, 82.4, 124.2, 84.6)
    r("M4", 121.7, 82.4, 122.1, 98)
    r("TM1", 125, 79, 130, 84)
    r("M3", 122.5, 83.8, 132.9, 84.4)
    r("M3", 132.3, 83.8, 132.9, 92.6)
    r("M3", f0["S"][0], 92.24, 132.9, 92.6)
    st("M1", "M3", f0["S"][0], 92.24, f0["S"][0] + 0.8, 92.6)
    r("M3", 129.6, 88.6, 132.9, 89.2)
    st("M1", "M3", 129.6, 88.6, 131.0, 89.2)
    # x -> R_s bottom (C_xn top plate), R_s top -> bs line; eni -> R_pd top, R_pd end -> VSS
    XB = DN["bs"] + 7.2
    xs16, xs18, xs19, xs22 = (x0r + i * pr for i in (16, 18, 19, 22))
    r("M1", xs16 + 0.02, 27.8, xs16 + 0.48, yb2)
    st("M1", "TM1", 122.5, 25.4, 125.15, 28.0)
    r("TM1", 122.5, 25.4, 125.15, 31)
    st("M1", "M4", xs18 + 0.02, yt1, xs18 + 0.72, yt2 + 0.42)
    r("M4", xs18 + 0.02, yt1, XB + 0.2, yt2 + 0.42)
    r("M4", XB - 0.2, yt1, XB + 0.2, 98)
    via("V1", xs19 + 0.02, yt1, xs19 + 0.48, yt2, enc=0.04)
    r("M2", xs19 - 0.05, yt1 - 0.05, 133.7, yt2 + 0.1)
    r("M2", 133.1, yt1, 133.7, 97.8)
    st("M2", "M4", 132.9, 97.0, 133.7, 97.8)
    r("M1", xs22 + 0.02, yt1, 135.0, yt2)
    r("M1", 134.4, yt1, 135.0, 102)
    # VSS around the strips and VCC for the deep n-well
    r("M5", 95.6, 38, 100, 72)
    st("M2", "M5", 95.4, 38, 98.6, 72)
    d.ptap(99.3 - 0.2, 20, 134, 20.6)
    r("M1", 95.4, 20, 98.6, 27.2)
    r("M2", 95.4, 21, 98.6, 40)
    via("V1", 95.5, 21.1, 98.5, 27.1)
    r("M1", 95.4, 20, 134, 20.6)
    for m in ("M3", "M4"):
        r(m, 78.4, 40, 96, 70)
    r("M3", 92.4, 86.3, 94.4, 194)
    st("M1", "M3", 125.5, 87.5, 127.5, 89.3)
    r("M3", 92.4, 86.3, 127.5, 87.3)
    r("M3", 125.5, 86.3, 127.5, 89.3)
# VSS mesh (M1) under the pad-gap part of C_blk and under the RF pads
for y in (81.6, 85.6, 89.6, 93.6, 97.6, 101.6):
    r("M1", 0, y, 84.0, y + 2.2)
for x in range(5, 80, 14):
    r("M1", x, 81.6, x + 2, 103.8)
for X in (XL, XR):
    for k in range(16):
        r("M1", X - 30, PY[1] - 31 + 4 * k, X + 30, PY[1] - 29 + 4 * k)
    for x in range(-30, 30, 14):
        r("M1", X + x, PY[1] - 31, X + x + 2, PY[1] + 31)
    for y in (PY[1] - 26, PY[1] + 14):
        r("M1", 0 if X < 100 else X + 29, y, X - 29 if X < 100 else XI + 1, y + 12)


# ---------------------------------------------------------------------- regulated supply vf for the cascode base and the followers
def wire(m, *p, w=0.3):
    for (x1, y1), (x2, y2) in zip(p, p[1:]):
        r(m, min(x1, x2) - w / 2, min(y1, y2) - w / 2, max(x1, x2) + w / 2, max(y1, y2) + w / 2)


def post(lo, hi, x, y):
    st(lo, hi, x - 0.2, y - 0.2, x + 0.2, y + 0.2)


def mid(b):
    return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2


TKA = {n: v + DYB for n, v in TK.items()}
# pass transistor MP7 and the PMOS MR3, MR4, MR6 share one n-well on VCC
XP, Y1, Y2 = 166.0, 162.46, 172.0
pa = d.mos("pmosHV", XP, Y1, 150, 0.45, ng=20, sbar="bot", dbar="top", gate="top")
pb = d.mos("pmosHV", XP, Y2, 150, 0.45, ng=20, sbar="top", dbar="bot", gate="bot")  # gates and drains face each other
r("NWell", XP - 0.8, Y1 - 1.1, 191.0, 182.0)
r("TGO", XP - 0.7, Y1 - 0.7, 190.9, 180.2)
yS, yS0 = pb["S"][1], pa["S"]
r("M1", XP, yS, 190.2, 181.2)
d.ntap(XP + 0.2, 180.5, 190.0, 181.1)
r("M4", XP + 0.1, yS0[1] - 0.6, XP + 16.8, 181.0)
r("M4", XP + 0.1, yS + 0.05, 189.9, 181.0)
for m in ("M2", "M3"):
    r(m, XP + 0.1, yS + 0.05, 189.9, 181.0)
    r(m, XP + 0.1, yS0[1] - 0.6, XP + 16.8, yS0[3])
r("M1", XP + 0.1, yS0[1] - 0.6, XP + 16.8, yS0[3])
for v in ("V1", "V2", "V3"):
    via(v, XP + 0.1, yS + 0.05, 189.9, 180.3)
    via(v, XP + 0.1, yS0[1] - 0.6, XP + 16.8, yS0[3])
mr3 = d.mos("pmosHV", 184.4, 172.6, 4, 1, sbar="top", dbar="bot", gate="bot")
mr4 = d.mos("pmosHV", 186.8, 172.6, 4, 1, sbar="top", dbar="bot", gate="bot")
mr6 = d.mos("pmosHV", 189.2, 175.6, 1, 0.45, sbar="top", dbar="bot", gate="bot")
for o in (mr3, mr4, mr6):
    r("M1", o["S"][0], o["S"][1], o["S"][2], yS + 0.4)
# thin-oxide sense PMOS MR0 in its own n-well on vs1
XC_, YC_ = 166.2, 150.6
mr0 = d.mos("pmos", XC_, YC_, 10, 0.5, ng=2, sbar="top", dbar="bot", gate="bot")
r("NWell", XC_ - 0.7, YC_ - 0.5, XC_ + 2.9, YC_ + 7.6)
d.ntap(XC_, YC_ + 6.4, XC_ + 2.2, YC_ + 7.0)
r("M1", XC_, mr0["S"][1], XC_ + 2.2, YC_ + 7.0)
# NMOS mirror MR1 and MR2, divider switch MR5, and Mc2, which shields the collector of Qb
mr1 = d.mos("nmosHV", 170.2, 152.0, 2, 1, sbar="bot", dbar="top", gate="top")
mr2 = d.mos("nmosHV", 172.6, 152.0, 2, 1, sbar="bot", dbar="top", gate="top")
r("TGO", 169.6, 151.4, 174.9, 154.6)
mr5 = d.mos("nmosHV", 171.6, 131.6, 1, 0.45, sbar="bot", dbar="top", gate="top")
mc2 = d.mos("nmosHV", 165.6, 137.0, 20, 0.45, ng=4, sbar="bot", dbar="top", gate="top")
for o in (mr1, mr2):
    r("M1", o["S"][0], 150.0, o["S"][2], o["S"][3])
r("M1", 169.8, 149.5, 174.6, 150.4)
d.ptap(170.0, 149.65, 174.4, 150.25)
r("M1", mr5["S"][0], 130.0, mr5["S"][2], mr5["S"][3])
d.ptap(165.6, 130.0, 172.6, 130.6)
r("M1", 165.4, 129.85, 172.8, 130.75)
d.ptap(170.6, 137.0, 171.2, 145.0)
r("M1", 170.45, 130.0, 171.35, 150.4)
st("M1", "M3", 173.4, 149.5, 174.6, 150.4)
r("M3", 173.4, 133.6, 174.6, 150.4)
r("M3", 173.4, 133.6, 193.0, 135.0)  # VSS -> ground spine
# resistor strips: R_x (2), R_dn (ND in series), R_z
(ND, LD), LX_, LZ = (7, 28.0), 13.0, 11.0
xs0, ys0, ps = 176.2, 130.0, 1.4
X_ = lambda i: xs0 + i * ps
YT = ys0 + LD
for i in (0, 1):
    d.inst("rhigh", X_(i), YT - LX_, Calculate="R", w="0.5u", l="%.2fu" % LX_, b="0")
for i in range(2, 2 + ND):
    d.inst("rhigh", X_(i), ys0, Calculate="R", w="0.5u", l="%.2fu" % LD, b="0")
iz = 2 + ND
d.inst("rhigh", X_(iz), YT - LZ, Calculate="R", w="0.5u", l="%.2fu" % LZ, b="0")
tc, bc_ = (YT + 0.14, YT + 0.42), (ys0 - 0.42, ys0 - 0.14)
r("M1", X_(0) + 0.02, YT - LX_ - 0.42, X_(1) + 0.48, YT - LX_ - 0.14)
for k, i in enumerate(range(2, 1 + ND)):
    a, b = bc_ if k % 2 == 0 else tc
    r("M1", X_(i) + 0.02, a, X_(i + 1) + 0.48, b)
cx_ = lambda i: X_(i) + 0.25
yT = YT + 0.28
# vf: drain bar of MP7 on M1/M2/M3, column 161.8 up to the vf track and down to the gate of Mc2; top of R_x
Da, Db, yG = pa["D"], pb["D"], pb["G"]
yD = (Da[0], Da[1], Db[2], Db[3])
for m in ("M2", "M3"):
    r(m, XP + 0.1, yD[1] - 0.05, XP + 16.8, yD[3] + 0.05)
r("M3", 161.6, yD[1] - 0.05, XP + 1, yD[3] + 0.05)
for o in (Da, Db):
    via("V1", o[0] + 0.05, o[1], o[2] - 0.05, o[3])
via("V2", XP + 0.2, yD[1], XP + 16.6, yD[3])
gc2 = mc2["G"]
yv2 = mid(gc2)[1]
r("M2", 161.62, yv2 - 0.18, 161.98, TKA["vf"] + 0.18)
via("V2", 161.62, yD[1], 161.98, yD[3])
post("M2", "M3", 161.8, yv2)
wire("M3", (161.8, yv2), (gc2[0] + 0.3, yv2))
post("M1", "M3", gc2[0] + 0.3, yv2)
post("M2", "M3", 161.8, yT)
wire("M3", (161.8, yT), (cx_(0), yT))
post("M1", "M3", cx_(0), yT)
# vs1: source and n-well of MR0 -> R_x
yv = YC_ + 6.7
post("M1", "M3", XC_ + 1.5, yv)
wire("M3", (XC_ + 1.5, yv), (cx_(1), yv), (cx_(1), yT))
post("M1", "M3", cx_(1), yT)
# g7: gate bar -> R_dn, R_z, drains of MR4 and MR6
yg = 160.0
r("M1", yG[0], yG[1], 183.66, yG[3])
r("M1", 183.3, yg - 0.18, 183.66, yG[3])
r("M1", X_(2) + 0.02, yg - 0.18, 190.9, yg + 0.18)
for i in (2, iz):
    r("M1", X_(i) + 0.02, tc[0], X_(i) + 0.48, yg + 0.1)
r("M1", mr4["D"][0], mr4["D"][1], 190.56, mr4["D"][3])
r("M1", 190.2, yg - 0.18, 190.56, mr6["D"][3])
r("M1", mr6["D"][0], mr6["D"][1], 190.56, mr6["D"][3])
# pm: diode MR3, gate of MR4, drain of MR2
gp1, gp2, dp1, dn2 = mr3["G"], mr4["G"], mr3["D"], mr2["D"]
r("M1", gp1[0], gp1[1], gp2[2], gp2[3])
r("M1", dp1[2] - 0.36, gp1[1], dp1[2], dp1[3])
xq, yq = gp1[0] + 0.25, mid(gp1)[1]
ym = 159.2
post("M1", "M2", xq, yq)
wire("M2", (xq, yq), (xq, ym))
post("M2", "M3", xq, ym)
wire("M3", (xq, ym), (mid(dn2)[0], ym))
post("M2", "M3", mid(dn2)[0], ym)
wire("M2", (mid(dn2)[0], ym), mid(dn2))
post("M1", "M2", *mid(dn2))
# nn: diode MR1, gate of MR2, drain of MR0
gn1, gn2, dn1, dc_ = mr1["G"], mr2["G"], mr1["D"], mr0["D"]
yn_ = mid(gn1)[1]
r("M1", gn1[0], gn1[1], gn2[2], gn2[3])
r("M1", dn1[0], dn1[1], dn1[0] + 0.36, gn1[3])
post("M1", "M2", *mid(dc_))
wire("M2", mid(dc_), (169.5, mid(dc_)[1]), (169.5, yn_), (gn1[0] + 0.2, yn_))
post("M1", "M2", gn1[0] + 0.2, yn_)
# br, nb, pg, en2 columns
gc_ = mr0["G"]
yb_ = mid(gc_)[1]
wire("M2", (163.0, TKA["br"]), (163.0, yb_))
post("M2", "M3", 163.0, yb_)
wire("M3", (163.0, yb_), (gc_[0] + 0.2, yb_))
post("M1", "M3", gc_[0] + 0.2, yb_)
sc2, dc2 = mc2["S"], mc2["D"]
ysb, ydb = mid(sc2)[1], mid(dc2)[1]
wire("M2", (163.6, TKA["nb"]), (163.6, ysb), (sc2[0] + 0.6, ysb))
via("V1", sc2[0], sc2[1], sc2[0] + 0.75, sc2[3])
wire("M2", (161.2, TKA["pg"]), (161.2, ydb))
post("M2", "M3", 161.2, ydb)
wire("M3", (161.2, ydb), (dc2[0] + 0.3, ydb))
post("M1", "M3", dc2[0] + 0.3, ydb)
gn7, dn7 = mr5["G"], mr5["D"]
yen = mid(gn7)[1]
wire("M2", (162.4, TKA["en2"]), (162.4, yen))
post("M2", "M3", 162.4, yen)
wire("M3", (162.4, yen), (172.1, yen))
post("M1", "M3", 172.05, yen)
r("M1", gn7[0], gn7[1], 172.25, gn7[3])
g8 = mr6["G"]
ye8 = 166.0
post("M2", "M3", 162.4, ye8)
wire("M3", (162.4, ye8), (189.45, ye8))
post("M2", "M3", 189.45, ye8)
wire("M2", (189.45, ye8), (189.45, mid(g8)[1]))
post("M1", "M2", 189.5, mid(g8)[1])
# sg: bottom of R_dn -> switch
post("M1", "M2", cx_(1 + ND), ys0 - 0.28)
wire("M2", (cx_(1 + ND), ys0 - 0.28), (174.6, ys0 - 0.28), (174.6, mid(dn7)[1]), mid(dn7))
post("M1", "M2", *mid(dn7))
# compensation MIM above the strips: top plate vf, bottom plate -> R_z
d.mim(177.4, 137.0, 12.8, 34.0)
yz = YT - LZ - 0.28
r("M1", X_(iz) + 0.02, yz - 0.6, X_(iz) + 0.48, yz + 0.14)
st("M1", "M5", X_(iz) - 0.1, yz - 0.9, X_(iz) + 0.6, yz - 0.2)
r("M3", XP + 16, yD[1] - 0.05, 190.2, yD[3] + 0.05)
r("M3", 184.0, yD[1], 190.2, 174.4)
st("M3", "TM1", 184.0, 172.5, 190.2, 174.4)
r("TM1", 184.0, 167.0, 190.2, 174.4)  # vf -> top plate


# ---------------------------------------------------------------------- ESD diodes beside the signal pads, supply clamps and their rails
def diodes(xa, xs, yo, up, pad_edge, padlo, gnd_edge, xrail):
    """diodevdd at xa and diodevss at xs, in the gap between a signal pad and a ground pad. up: the signal pad is above."""
    R_ = 3 if up else 1
    d.inst("esd", xa, yo, rot=R_, model="diodevdd_2kv")
    d.inst("esd", xs, yo, rot=R_, model="diodevss_2kv")
    s = -1 if up else 1

    def b(x0, x1, y1, x2, y2):
        """Box in the coordinates of the cell at x0 -> core coordinates."""
        (xa_, xb_), (ya_, yb_) = sorted((x0 - s * y1, x0 - s * y2)), sorted((yo + s * x1, yo + s * x2))
        return xa_, ya_, xb_, yb_

    fr = (pad_edge - 3.9, pad_edge - 0.15) if not up else (pad_edge + 0.15, pad_edge + 3.9)  # pad frame band
    gf = (gnd_edge + 0.15, gnd_edge + 3.9) if not up else (gnd_edge - 3.9, gnd_edge - 0.15)  # GND pad frame band
    span = lambda *v: (min(v), max(v))
    for x0, o in ((xa, 0), (xs, 0.04)):  # PAD comb -> pad frame
        c = b(x0, -2.1 + o, 9, 1.46 + o, 28)
        y = span(c[1], c[3], *fr)
        a = (c[0] + c[2]) / 2
        h = 4.0 if padlo else (c[2] - c[0]) / 2  # RF pads: 8 um strap (less C)
        for m in ("M2", "M3"):
            r(m, a - h, y[0], a + h, y[1])
        r("M3", *c)
        via("V2", *c)
        via("V2", a - h, fr[0], a + h, fr[1])
        if padlo:
            st("M3", padlo, a - h, fr[0], a + h, fr[1])
    v = b(xa, 7.36, 4.5, 10.92, 32.5)
    st("M2", "M4", *v)  # diodevdd cathode -> M4 -> rail
    w = b(xs, 0.02, 0.02 if not up else 35.72, 9.7, 1.33 if not up else 37.03)
    st("M1", "M4", *w)
    r("M4", min(v[0], w[0], xrail), v[1], max(v[2], w[2], xrail), v[3])
    c = b(xs, 7.4, 6, 10.96, 31)
    y = span(c[1], c[3], *gf)  # diodevss anode -> GND pad frame
    for m in ("M2", "M3"):
        r(m, c[0], y[0], c[2], y[1])
    via("V2", *c)
    via("V2", c[0], gf[0], c[2], gf[1])
    lft = xa < 176
    far = (lft and not up) or (not lft and up)  # ring end that faces the perimeter bus
    g = b(xa, 0.02, 35.72 if far else 0.02, 9.7, 37.03 if far else 1.33)
    st("M1", "M3", *g)
    for m in ("M1", "M2", "M3"):
        r(m, min(g[0], -0.5) if lft else g[0], g[1], g[2] if lft else max(g[2], XI + 1.5), g[3])  # guard ring -> VSS


RAIL = (82.0, 90.0)
GAPS = [(PY[k] + HP, PY[k + 1] - HP) for k in range(3)]
YO = 4.86
ga, gb = GAPS[1]
diodes(39.3, 79.0, (ga + gb) / 2 - YO, False, ga, "TM1", gb, RAIL[1])
diodes(351.0, 311.3, (ga + gb) / 2 - YO, False, ga, "TM1", gb, 264.6)
yv = (ga + gb) / 2 - YO
st("M4", "TM2", 264.7, yv + 7.3, 271.3, yv + 11.0)
r("M4", 264.6, yv + 7.36, 276, yv + 10.92)
ga, gb = GAPS[2]
diodes(3.3, 42.9, (ga + gb) / 2 + YO, True, gb, None, ga, RAIL[1])
# VCC clamps, mirrored (VSS on top, against the perimeter bus), >= 11.2 um from the pad openings
YK = 379.5
XK = (87.4, 231.7)
for xk in XK:
    d.inst("esd", xk, YK, mir=True, model="nmoscl_2")
    r("M3", xk - 0.21, YK + 0.12, xk + 32.78, YI + 1.5)
st("M3", "M5", XK[0] - 0.6, YK - 20.6, XK[0] + 33.2, YK - 16.2)
r("M3", XK[1] - 0.6, YK - 20.6, 271.4, YK - 16.2)
r("M4", XK[1] - 0.6, YK - 20.6, 271.4, YK - 16.2)
via("V3", XK[1] - 0.6, YK - 20.6, XK[1] + 33.2, YK - 16.2)
st("M4", "TM2", 264.7, YK - 20.6, 271.3, YK - 16.2)
# VCC rail for the left diodes and clamp, VSS rail under it
for m in ("M3", "M4", "M5"):
    r(m, RAIL[0], 186, RAIL[1], YK - 16.2)
for y in range(190, 352, 14):
    for v in ("V3", "V4"):
        via(v, RAIL[0], y, RAIL[1], y + 3)
st("M5", "TM1", 83, YV1, 89.8, YV2)
for m in ("M1", "M2"):
    r(m, RAIL[0], 188, RAIL[1], 277)
for y in range(206, 272, 14):
    via("V1", RAIL[0], y, RAIL[1], y + 3)
    d.ptap(85.5, y + 6, 89.5, y + 6.6)
r("M2", PL - 3.8, 222, RAIL[0] + 1, 264)
via("V2", PL - 3.8, 223, PL - 0.1, 263)
# EN wire: pad frame -> M2 beside the rail
st("M2", "M3", PL - 3.8, 312, PL - 0.1, 324)
r("M2", PL - 3.8, 312.5, 92.2, 313.5)
r("M2", 91.2, 214.5, 92.2, 313.5)


# ---------------------------------------------------------------------- inductor recognition layers and p-well block under the coils
def ring(cx, cy, radius):
    return pya.Region(pya.DPolygon([pya.DPoint(x, y) for x, y in octagon(cx, cy, radius)]).to_itype(d.ly.dbu))


def rbox(*b):
    return pya.Region(pya.DBox(*b).to_itype(d.ly.dbu))


def mark(region, pins, name):
    d.shapes("IND").insert(region)
    for b, t in pins:
        r("INDpin", *b)
        d.text("INDtxt", t, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    q = next(region.merged()[0].each_point_hull()).to_dtype(d.ly.dbu)
    d.text("TEXT", name, q.x + 0.5, q.y + 0.5)


ro1, ri1, ro2, ri2 = a1[0].dout / 2 + 0.25, a1[0].din() / 2 - 3.0, a2[0].dout / 2 + 0.5, a2[0].din() / 2 - 3.4
yo = CY - ro1
wl = a2[0].w
with d.sub("IND_L1"):
    mark(
        ring(CX, CY, ro1) - ring(CX, CY, ri1),
        [((XC, yo, XC + WT1, yo + 1), "LA"), ((XV - WT1, yo, XV, yo + 1), "LB")],
        "inductor2_L1",
    )
I2 = (
    ring(CX, CY, ro2)
    - ring(CX, CY, ri2)
    - rbox(XS - WT2, yL2 - 2, XS + 1.5, yL2 + wl + 1.0)
    - rbox(XG - 1.5, yL2 - 2, XG + WT2, yL2 + wl + 1.0)
)
with d.sub("IND_L2"):
    mark(
        I2,
        [((XG + WT2, yL2, XG + WT2 + 1, yL2 + wl), "LA"), ((XS - WT2 - 1, yL2, XS - WT2, yL2 + wl), "LB")],
        "inductor2_L2",
    )
IE = (
    ring(LX, LY, le.dout / 2 + 2)
    - ring(LX, LY, le.a(le.n8) - hw - 2.0)
    - rbox(LX - 3, yb - hw - 1.2, LX + 6.4, yb + 12)
    - rbox(LX - 8, yt - hw - 1.2, LX + 32, yt + hw + 4)
)
with d.sub("IND_LE"):
    mark(IE, [((LX - 9, yt - hw, LX - 8, yt + hw), "LA"), ((LX - 4, yb - hw, LX - 3, yb + hw), "LB")], "inductor2_LE")
d.shapes("PWB").insert(ring(CX, CY, 72) - rbox(XG + 2, CY - 80, XG + 4, CY - 20))
d.shapes("PWB").insert(ring(LX, LY, 41))

# ---------------------------------------------------------------------- ground mesh in the free areas, tied to the VSS ring
vss = pya.Region([pya.DPolygon([pya.DPoint(*p) for p in q]).to_itype(d.ly.dbu) for q in (LEFT, RIGHT)])
ground_mesh(d, (vss + rbox(5, RI, XI - 4, 2.0)).merged(), [(x, y) for x in (XL, XR) for y in PY], 1, 2, XI, YI)

d.write(out)
