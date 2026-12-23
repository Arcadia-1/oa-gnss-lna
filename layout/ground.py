"""Ground mesh: VSS lines on M1 to M4 and substrate taps in the free areas away from the RF nodes. Units are um."""

import pya

from coils import CX, CY, LX, LY, octagon

PITCH, WIDTH, GAP = 12.0, 9.0, 2.0  # line pitch, line width, distance to other metal
RF = [  # no fill and no mesh on any metal: RF pads, C_blk, HBTs, load capacitors, tap of the base feed
    (86.5, 26, 96.5, 85),
    (1.2, 97, 92, 200),
    (262, 97, 350.8, 200),
    (3, 80, 150, 107),
    (70, 100, 150, 166),
    (150, 84, 200, 188),
    (162, 180, 230, 217),
    (218, 146, 280, 190),
]
RF_LOW = [  # the same for M1 and M2
    (86.5, 26, 96.5, 85),
    (1.2, 97, 92, 200),
    (262, 97, 350.8, 200),
    (3, 78, 98, 110),
    (92, 98, 152, 168),
    (150, 84, 200, 188),
    (162, 180, 230, 217),
    (218, 144, 280, 190),
]
BIAS = [(82, 2, 137, 97), (80, 166, 146, 218)]  # high-ohmic strips and bias: keep their capacitance as drawn


def ground_mesh(d, ring, pads, x1, y1, x2, y2):
    """Fill the frame inside the VSS ring. Lines overlap the ring by 0.5 um and alternate in direction from layer to layer."""
    dbu = d.ly.dbu
    box = lambda *b: pya.Region(pya.DBox(*b).to_itype(dbu))
    disc = lambda cx, cy, r: pya.Region(pya.DPolygon([pya.DPoint(*p) for p in octagon(cx, cy, r)]).to_itype(dbu))
    grow = lambda reg, v: reg.sized(int(round(v / dbu)), 2)
    drawn = lambda *n: sum((pya.Region(d.top.begin_shapes_rec(d.ly.layer(k, 0))) for k in n), pya.Region()).merged()
    keep = sum((box(*b) for b in RF + RF_LOW + BIAS), disc(CX, CY, 95) + disc(LX, LY, 58))

    def line(blocked, s, across):
        """The parts of box s that nothing blocks, at full line width and on a 50 nm grid."""
        span = lambda q: (q.left, q.right) if across else (q.bottom, q.top)
        out, at, end = pya.Region(), *span(s)
        for a, b in sorted(span(p.bbox()) for p in (blocked & pya.Region(s)).merged().each()) + [(end, end)]:
            a, b = a // 50 * 50, -(-b // 50) * 50
            if a - at >= 6 / dbu:
                out.insert(pya.Box(at, s.bottom, a, s.top) if across else pya.Box(s.left, at, s.right, a))
            at = max(at, b)
        return out

    def stripes(across, blocked):
        out = pya.Region()
        for k in range(int(((y2 - y1) if across else (x2 - x1)) / PITCH)):
            s = (y1 if across else x1) + PITCH - WIDTH + k * PITCH
            s = pya.DBox(x1 - 0.5, s, x2 + 0.5, s + WIDTH) if across else pya.DBox(s, y1 - 0.5, s + WIDTH, y2 + 0.5)
            out += line(blocked, s.to_itype(dbu), across)
        return out

    a, b = 32.1, 39.15  # recommended rule: metal that crosses the edge of a pad is 7 um wide and reaches 7 um out
    bands = [box(x + s * a, y - a, x + s * b, y + a) for x, y in pads for s in (-1, 1)]
    bands += [box(x - a, y + s * a, x + a, y + s * b) for x, y in pads for s in (-1, 1)]
    lines = {}
    for n, across in ((8, True), (10, False), (30, True), (50, False)):
        blocked, narrow = (keep + grow(drawn(n) - ring, GAP)).merged(), None
        while narrow is None or not narrow.is_empty():
            lines[n] = stripes(across, blocked)
            parts = [p for q in bands for p in (lines[n] & q).merged().each()]
            narrow = pya.Region([p for p in parts if min(p.bbox().width(), p.bbox().height()) < 7 / dbu])
            blocked += narrow
    cross = {v: (a, b, (lines[a] & lines[b]).merged()) for v, a, b in (("V1", 8, 10), ("V2", 10, 30), ("V3", 30, 50))}
    live, count = {n: m.interacting(ring) for n, m in lines.items()}, -1
    while count != (count := sum(m.count() for m in live.values())):  # drop whatever is not tied to the ring
        for a, b, c in cross.values():
            on = c.interacting(live[a] + live[b])
            live[a], live[b] = lines[a].interacting(live[a] + on), lines[b].interacting(live[b] + on)
    for n, m in live.items():
        d.top.shapes(d.ly.layer(n, 0)).insert(m)
        d.top.shapes(d.ly.layer(n, 23)).insert(grow(grow(m, 1.6), -1.1))  # no floating fill between the lines
    for v, (a, b, c) in cross.items():
        for p in (c & live[a] & live[b]).merged().each():
            q = p.bbox().to_dtype(dbu)
            if min(q.width(), q.height()) >= 2:
                d.via(v, q.left, q.bottom, q.right, q.top, enc=0.4)
    busy = drawn(1, 5, 6, 7, 14, 26, 28, 31, 32, 44)
    clear = grow(live[8], -0.4) - grow(busy, 2.5) - disc(CX, CY, 102) - disc(LX, LY, 66)
    for x, y in pads:
        clear -= box(x - 44.5, y - 44.5, x + 44.5, y + 44.5)
    for k in range(int((y2 - y1) / PITCH)):  # substrate taps along the middle of the M1 lines
        s = y1 + PITCH - WIDTH / 2 + k * PITCH
        for p in (clear & box(x1 + 2, s - 0.3, x2 - 2, s + 0.3)).merged().each():
            q = p.bbox().to_dtype(dbu)
            if p.is_box() and q.width() >= 2:
                d.ptap(q.left, q.bottom, q.right, q.top)
