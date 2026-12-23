"""Octagonal spirals on a 5 nm grid: the stacked load transformer and the emitter inductor. Units are um."""

import math

from draw import snap

CX, CY = 180.0, 299.0  # centre of the load coils L1 and L2
LX, LY = 172.0, 48.1  # centre of the emitter inductor
E1L, E2L = 4.0, 12.0  # inner edge of the L1 and L2 terminals, from the coil axis
WT1, WT2 = 4.0, 6.0  # width of the L1 and L2 terminals
JOG = 3.2  # half length of the pad where a stacked winding changes layer


class Coil:
    """Side k faces 45 * (k0 + turn * k) degrees at a centre-line distance dout/2 - w/2 - k * (w + sp) / 8."""

    def __init__(self, cx, cy, dout, w, sp, n8, k0, turn=1):
        self.cx, self.cy, self.dout, self.w, self.sp = cx, cy, dout, w, sp
        self.n8, self.k0, self.turn = n8, k0, turn

    def a(self, k):
        return self.dout / 2 - self.w / 2 - k * (self.w + self.sp) / 8

    def din(self):
        return 2 * (self.a(self.n8) - self.w / 2)

    def side(self, k, offset):
        """Line A x + B y = C of side k, with A and B in {-1, 0, 1} and C on the grid."""
        n = (self.k0 + self.turn * k) % 8
        a, b = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)][n]
        return a, b, snap((self.a(k) + offset) * (math.sqrt(2) if n % 2 else 1), 0.01)

    def corner(self, k, offset):
        """Where sides k and k + 1 meet."""
        (a1, b1, c1), (a2, b2, c2) = self.side(k, offset), self.side(k + 1, offset)
        d = a1 * b2 - a2 * b1
        return (c1 * b2 - c2 * b1) / d + self.cx, (a1 * c2 - a2 * c1) / d + self.cy

    def middle(self, k, offset, along):
        """Middle of side k, moved along the winding direction."""
        a, b, c = self.side(k, offset)
        return a * c - b * self.turn * along + self.cx, b * c + a * self.turn * along + self.cy

    def path(self, offset, start, end):
        """Points at a distance from the centre line, extended before the first and after the last side."""
        corners = [self.corner(k, offset) for k in range(self.n8)]
        return [self.middle(0, offset, -start), *corners, self.middle(self.n8, offset, end)]

    def poly(self, start=0.0, end=0.0):
        outline = self.path(self.w / 2, start, end) + self.path(-self.w / 2, start, end)[::-1]
        return [(snap(x), snap(y)) for x, y in outline]


def octagon(cx, cy, r):
    c, r = snap(r * (math.sqrt(2) - 1)), snap(r)
    corners = ((r, -c), (r, c), (c, r), (-c, r), (-r, c), (-r, -c), (-c, -r), (c, -r))
    return [(cx + x, cy + y) for x, y in corners]


def pair(dout, w, sp, n8=32):
    """TopMetal2 winding inward and TopMetal1 winding outward, in the same sense of rotation."""
    return tuple(Coil(CX, CY, dout, w, sp, n8, 6, turn) for turn in (-1, 1))


def load_coils():
    """L1 around L2. The common sense of rotation makes the coupling from collector to output positive."""
    l1 = pair(155.0, 2.2, 2.08)
    return l1, pair(round((l1[0].din() - 2 * 4.0) / 0.02) * 0.02, 4.2, 2.12)


def emitter_coil():
    return Coil(LX, LY, 88.0, 4.2, 2.12, 36, 2)


def stacked(coil, edge):
    """TM2 and TM1 polygons of a stacked winding and the box of its layer change, terminals `edge` from the axis."""
    inward, outward = coil
    y = inward.cy - inward.a(inward.n8) - inward.w / 2
    box = (inward.cx - JOG, y, inward.cx + JOG, y + max(4.4, inward.w))
    return inward.poly(-edge, JOG), outward.poly(-edge, JOG), box


def strap_vias(coil, start, end, size=0.9, pitch=1.96):
    """Cut centres that tie two parallel windings together, on the sides parallel to an axis."""
    points = coil.path(0, start, end)
    centres = []
    for i, ((x1, y1), (x2, y2)) in enumerate(zip(points, points[1:])):
        dx, dy = x2 - x1, y2 - y1
        length = abs(dx) + abs(dy)
        margin = 2.6 if 0 < i < len(points) - 2 else 1.2
        if min(abs(dx), abs(dy)) > 1e-6 or length < 2 * margin + size:
            continue
        ux, uy = dx / length, dy / length
        n = int((length - 2 * margin - size) / pitch + 1e-6) + 1
        rows = max(1, int((coil.w - 1.1 - size) / pitch + 1e-6) + 1)
        for along in ((length - (n - 1) * pitch) / 2 + q * pitch for q in range(n)):
            for across in ((r - (rows - 1) / 2) * pitch for r in range(rows)):
                centres.append((snap(x1 + ux * along - uy * across), snap(y1 + uy * along + ux * across)))
    return centres
