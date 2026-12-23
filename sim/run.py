#!/usr/bin/env python3
"""Gain, noise figure and matching of the extracted LNA on a 50-ohm board.

Needs ngspice with OSDI and the IHP SG13G2 models at $PDK_ROOT/$PDK.
"""

import argparse
import math
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAST = HERE / "lna_c.spice"  # extracted capacitance only
FULL = HERE / "lna_rc.spice"  # extracted resistance and capacitance
BANDS = {"L1": (1.57542e9, 15e-9), "L5": (1.17645e9, 27e-9)}  # carrier, external inductor
CORNERS = {
    "tt": ("hbt_typ", "mos_tt", "res_typ", "cap_typ", "dio_tt"),
    "ss": ("hbt_wcs", "mos_ss", "res_wcs", "cap_wcs", "dio_ss"),
    "ff": ("hbt_bcs", "mos_ff", "res_bcs", "cap_bcs", "dio_ff"),
}
NEWTON = ("reltol=1e-5 vntol=1e-9 abstol=1e-14 chgtol=1e-17", "")
RAMP = ("reltol=1e-4 vntol=1e-7 abstol=1e-12 chgtol=1e-15 method=gear", "optran 0 0 0 100n 10u 0")
NUM = r"([-+\d.eE]+)"


def board(band, dut, solver, start, control, vcc, temp, corner):
    """Source, external inductor (Q = 60 at 1.5 GHz), bond wires (Q = 60), LNA and load."""
    f, lext = BANDS[band]
    w = 2 * math.pi * f
    hbt, mos, res, cap, dio = CORNERS[corner]
    return f"""OA-GNSS-LNA evaluation board, {band}
.lib cornerHBT.lib {hbt}
.lib cornerMOSlv.lib {mos}
.lib cornerMOShv.lib {mos}
.lib cornerRES.lib {res}
.lib cornerCAP.lib {cap}
.lib cornerDIO.lib {dio}
.include sg13g2_esd.lib
.include {dut}
.temp {temp}
.option gmin=1e-13 itl1=500 {solver[0]}
Vp1 s0 0 dc 0 ac 1
Rs s0 s 50
Lext s s1 {lext}
Rext s1 p1 {w * lext / (60 * math.sqrt(f / 1.5e9)):.4g} tc1=2e-3
Cext s p1 45f
Lin p1 p2 0.6n
Rin p2 rfin {w * 0.6e-9 / 60:.4g}
Xdut rfin rfout vcc en vss oa_gnss_lna
Lout rfout q1 0.6n
Rout q1 o {w * 0.6e-9 / 60:.4g}
Rl o o0 50
Vp2 o0 0 dc 0 ac 0
Vcc v0 0 {vcc}
Lvcc v0 v1 0.8n
Rvcc v1 vcc {0.05 + w * 0.8e-9 / 60:.4g}
Ven en 0 {vcc}
Lgnd vss g1 0.2n
Rgnd g1 0 {0.02 + w * 0.2e-9 / 60:.4g}
{start}
.control
set numdgt=8
{solver[1]}
op
{control}
.endc
.end
"""


def ngspice(deck, limit=None):
    lib = "$PDK_ROOT/$PDK/libs.tech/ngspice"
    init = ["set ngbehavior=hsa", "set ng_nomodcheck", "set num_threads=1"]
    init += [f"setcs sourcepath = ( $sourcepath {lib}/models )"]
    init += [f"osdi '{lib}/osdi/{m}.osdi'" for m in ("psp103", "psp103_nqs", "r3_cmc", "mosvar")]
    with tempfile.TemporaryDirectory() as d:
        Path(d, ".spiceinit").write_text("\n".join(init) + "\n")
        Path(d, "deck.sp").write_text(deck)
        try:
            run = subprocess.run(["ngspice", "-b", "deck.sp"], cwd=d, capture_output=True, text=True, timeout=limit)
        except subprocess.TimeoutExpired:
            return ""
    return run.stdout


def bias(band, dut, at):
    """Ramp up the supply of the small netlist and start every node of `dut` from the result.

    Node <net>_<n> is a point on the extracted wiring of <net>.
    """
    log = ngspice(board(band, FAST, RAMP, "", "print all", **at))
    volts = dict(re.findall(rf"^xdut\.(\w+) = {NUM}", log, re.M))
    cards = (line.split() for line in dut.read_text().splitlines() if line[:1] in "XRCL")
    nodes = {n for card in cards for n in card[1:6] if n.split("_")[0] in volts}
    return "\n".join(f".nodeset v(xdut.{n})={volts.get(n, volts[n.split('_')[0]])}" for n in sorted(nodes))


def measure(band, dut, **at):
    f = BANDS[band][0]
    ac = f"ac lin 1 {f} {f}\nprint v(s) v(o)"
    control = f"""print i(vcc)
{ac}
alter @vp1[acmag]=0
alter @vp2[acmag]=1
{ac}
alter @vp1[acmag]=1
alter @vp2[acmag]=0
noise v(o) vp1 lin 1 {f} {f} 1
print onoise_spectrum onoise_rs onoise_rl"""
    for solver, start, limit in ((NEWTON, bias(band, dut, at), 5 if dut == FAST else 120), (RAMP, "", None)):
        log = ngspice(board(band, dut, solver, start, control, **at), limit)
        icc = re.findall(rf"^i\(vcc\) = {NUM}", log, re.M)
        v = [complex(float(a), float(b)) for a, b in re.findall(rf"^v\([so]\) = {NUM},\s*{NUM}", log, re.M)]
        n = [float(x) ** 2 for x in re.findall(rf"^onoise_\w+ = {NUM}", log, re.M)]
        if len(icc) == 1 and len(v) == 4 and len(n) == 3:
            break
    else:
        raise SystemExit("ngspice found no solution:\n" + log[-2000:])
    # The .sp noise figure of ngspice leaves out OSDI transistors. Take it from .noise, referred to 290 K.
    nf = 10 * math.log10(1 + ((n[0] - n[2]) / n[1] - 1) * (at["temp"] + 273.15) / 290)
    gain, s11, s22, s12 = (20 * math.log10(abs(x)) for x in (2 * v[1], 2 * v[0] - 1, 2 * v[3] - 1, 2 * v[2]))
    return f"{band}  {gain:5.1f}  {nf:5.2f}  {s11:5.1f}  {s22:5.1f}  {s12:4.0f}  {-1e3 * float(icc[0]):5.2f}"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--vcc", type=float, default=1.2)
    p.add_argument("--temp", type=float, default=27)
    p.add_argument("--corner", choices=CORNERS, default="tt")
    p.add_argument("--fast", action="store_true", help="capacitance-only netlist: seconds instead of a minute")
    a = p.parse_args()
    print("     gain     NF    S11    S22   S12    ICC\n       dB     dB     dB     dB    dB     mA")
    for band in BANDS:
        print(measure(band, FAST if a.fast else FULL, vcc=a.vcc, temp=a.temp, corner=a.corner), flush=True)
