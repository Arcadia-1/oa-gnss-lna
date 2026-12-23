"""Drawing primitives on the IHP SG13G2 PCells: boxes, via arrays, metal stacks, MOS and tap modules. Units are um."""

import contextlib

import pya

# fmt: off
LAYER = dict(
    Activ=(1, 0), GatPoly=(5, 0), Cont=(6, 0), pSD=(14, 0), NWell=(31, 0), nBuLay=(32, 0), TGO=(44, 0), PWB=(46, 21),
    M1=(8, 0), V1=(19, 0), M2=(10, 0), V2=(29, 0), M3=(30, 0), V3=(49, 0), M4=(50, 0), V4=(66, 0), M5=(67, 0),
    TV1=(125, 0), TM1=(126, 0), TV2=(133, 0), TM2=(134, 0),
    IND=(27, 0), INDpin=(27, 2), INDtxt=(27, 25), TEXT=(63, 0),
)
CUT = dict(  # size, space, enclosure
    Cont=(0.16, 0.20, 0.07), V1=(0.19, 0.29, 0.05), V2=(0.19, 0.29, 0.05), V3=(0.19, 0.29, 0.05), V4=(0.19, 0.29, 0.05),
    TV1=(0.42, 0.42, 0.42), TV2=(0.90, 1.06, 0.50),
)
STACK = ["M1", "V1", "M2", "V2", "M3", "V3", "M4", "V4", "M5", "TV1", "TM1", "TV2", "TM2"]
# fmt: on


def snap(v, grid=0.005):
    return round(v / grid) * grid


class Draw:
    def __init__(self, name):
        self.ly = pya.Layout()
        self.ly.technology_name = "sg13g2"
        self.ly.dbu = 0.001
        self.top = self.cur = self.ly.create_cell(name)
        self.origin = (0.0, 0.0)
        self.cache = {}

    @contextlib.contextmanager
    def sub(self, name):
        """Draw into a child cell placed at (0, 0)."""
        cell = self.ly.create_cell(name)
        self.top.insert(pya.DCellInstArray(cell.cell_index(), pya.DTrans()))
        old, self.cur = self.cur, cell
        yield
        self.cur = old

    @contextlib.contextmanager
    def at(self, dx, dy):
        """Shift everything drawn inside by (dx, dy)."""
        old = self.origin
        self.origin = (old[0] + dx, old[1] + dy)
        yield
        self.origin = old

    def shapes(self, layer):
        return self.cur.shapes(self.ly.layer(*LAYER[layer]))

    def r(self, layer, x1, y1, x2, y2):
        ox, oy = self.origin
        x1, x2 = sorted((snap(x1 + ox), snap(x2 + ox)))
        y1, y2 = sorted((snap(y1 + oy), snap(y2 + oy)))
        self.shapes(layer).insert(pya.DBox(x1, y1, x2, y2))

    def poly(self, layer, points):
        ox, oy = self.origin
        self.shapes(layer).insert(pya.DPolygon([pya.DPoint(x + ox, y + oy) for x, y in points]))

    def text(self, layer, string, x, y):
        ox, oy = self.origin
        self.shapes(layer).insert(pya.DText(string, pya.DTrans(pya.DVector(x + ox, y + oy))))

    def pin(self, net, layer, x, y, half=1.0):
        ox, oy = self.origin
        x, y, n = x + ox, y + oy, LAYER[layer][0]
        self.cur.shapes(self.ly.layer(n, 2)).insert(pya.DBox(x - half, y - half, x + half, y + half))
        self.cur.shapes(self.ly.layer(n, 25)).insert(pya.DText(net, pya.DTrans(pya.DVector(x, y))))

    def via(self, layer, x1, y1, x2, y2, enc=None):
        """Fill the metal outline common to both layers with cuts."""
        ox, oy = self.origin
        x1, x2 = sorted((x1 + ox, x2 + ox))
        y1, y2 = sorted((y1 + oy, y2 + oy))
        size, space, e = CUT[layer]
        e = e if enc is None else enc
        pitch = size + space
        if x2 - x1 < 2 * e + size - 1e-6 or y2 - y1 < 2 * e + size - 1e-6:
            raise ValueError(f"{layer} does not fit {x1, y1, x2, y2}")
        nx = int((x2 - x1 - 2 * e - size) / pitch + 1e-6) + 1
        ny = int((y2 - y1 - 2 * e - size) / pitch + 1e-6) + 1
        x0 = snap((x1 + x2) / 2 - ((nx - 1) * pitch + size) / 2)
        y0 = snap((y1 + y2) / 2 - ((ny - 1) * pitch + size) / 2)
        shapes = self.shapes(layer)
        for x in (snap(x0 + i * pitch) for i in range(nx)):
            for y in (snap(y0 + j * pitch) for j in range(ny)):
                shapes.insert(pya.DBox(x, y, x + size, y + size))

    def stack(self, low, high, *box):
        """All metals from low to high on one box, with the vias between them."""
        for layer in STACK[STACK.index(low) : STACK.index(high) + 1]:
            (self.via if "V" in layer else self.r)(layer, *box)

    def inst(self, name, x, y, rot=0, mir=False, **kw):
        """Place a PCell with its own origin on (x, y)."""
        key = (name, tuple(sorted(kw.items())))
        if key not in self.cache:
            self.cache[key] = self.ly.create_cell(name, "SG13_dev", kw)
        shift = pya.DVector(snap(x + self.origin[0]), snap(y + self.origin[1]))
        self.cur.insert(pya.DCellInstArray(self.cache[key].cell_index(), pya.DTrans(rot, mir, shift)))

    def mim(self, x, y, w, l):
        """MIM capacitor with its dielectric on (x, y): bottom plate M5, top plate TM1."""
        self.inst("cmim", x, y, Calculate="C", w=f"{w:.2f}u", l=f"{l:.2f}u")

    def ptap(self, x1, y1, x2, y2):
        self.r("pSD", x1 - 0.05, y1 - 0.05, x2 + 0.05, y2 + 0.05)
        self.ntap(x1, y1, x2, y2)

    def ntap(self, *box):
        self.r("Activ", *box)
        self.via("Cont", *box)
        self.r("M1", *box)

    def mos(self, kind, x, y, w, l, ng=1, gate="top", sbar="top", dbar="bot", wbar=0.36, tie_sd=False):
        """MOS PCell with M1 combs and a gate bar. (x, y) is the lower left of Activ.

        Returns the M1 boxes S, D, G and the active box A.
        """
        wf, pitch = w / ng, l + 0.38
        top, taken = y + wf, {"top": 0, "bot": 0}
        self.inst(kind, x, y, w=f"{w:.3f}u", l=f"{l:.3f}u", ng=str(ng))

        def bar(side):
            """The next free bar position above or below the device."""
            d = 0.24 + taken[side] * (wbar + 0.24)
            taken[side] += 1
            return (top + d, top + d + wbar) if side == "top" else (y - d - wbar, y - d)

        def widen(x1, x2):
            c = (x1 + x2) / 2
            return (x1, x2) if x2 - x1 >= 0.36 else (c - 0.18, c + 0.18)

        ys = bar(sbar)
        yd = ys if tie_sd else bar(dbar)
        strips = [x + 0.07 + i * pitch for i in range(ng + 1)]
        box = {}
        for i, xs in enumerate(strips):
            lo, hi = yd if i % 2 else ys
            self.r("M1", xs, min(y, lo), xs + 0.16, max(top, hi))
        for name, (lo, hi), xs in (("S", ys, strips if tie_sd else strips[::2]), ("D", yd, strips[1::2])):
            if name == "S" or not tie_sd:
                x1, x2 = widen(xs[0], xs[-1] + 0.16)
                box[name] = (x1, lo, x2, hi)
                self.r("M1", *box[name])
        lo, hi = bar(gate)
        x1, x2 = widen(x + 0.34, x + 0.34 + (ng - 1) * pitch + l)
        self.r("GatPoly", x1, lo + 0.01, x2, hi - 0.01)
        for i in range(ng):
            xg = x + 0.34 + i * pitch
            if gate == "top":
                self.r("GatPoly", xg, min(top + 0.18, lo + 0.01), xg + l, hi - 0.01)
            else:
                self.r("GatPoly", xg, lo + 0.01, xg + l, y - 0.18)
        self.r("M1", x1, lo, x2, hi)
        self.via("Cont", x1, lo + 0.01, x2, hi - 0.01, enc=0.08)
        box["G"] = (x1, lo, x2, hi)
        box["A"] = (x, y, x + 0.68 + ng * l + (ng - 1) * 0.38, top)
        return box

    def write(self, path):
        self.ly.write(path)
