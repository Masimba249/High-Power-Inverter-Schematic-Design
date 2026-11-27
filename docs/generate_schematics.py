"""
Generates the schematic / diagram images used in README.md.

    pip install schemdraw matplotlib numpy
    python docs/generate_schematics.py

All images are written to docs/images/.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import schemdraw
import schemdraw.elements as elm
import schemdraw.flow as flow
import schemdraw.logic as logic

schemdraw.use("matplotlib")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
os.makedirs(OUT, exist_ok=True)
DPI = 130
RED = "#b3261e"
BLUE = "#1f4e9c"
GREY = "#555555"
GREEN = "#2e7d32"


# ----------------------------------------------------------------- helpers --
def save(d, name):
    d.save(os.path.join(OUT, name), transparent=False, dpi=DPI)
    print("wrote", name)


def wire(d, *pts, color=None):
    """Orthogonal polyline through the given points."""
    for a, b in zip(pts[:-1], pts[1:]):
        ln = elm.Line().at(a).to(b)
        if color:
            ln.color(color)
        d.add(ln)


def dot(d, xy):
    d.add(elm.Dot().at(xy))


def text(d, xy, s, size=10, color=GREY, halign="center", valign="center"):
    d.add(elm.Label().at(xy).label(s, fontsize=size, color=color,
                                   halign=halign, valign=valign))


def tag(d, xy, s, direction="right", color=BLUE, stub=0.5):
    """Net label: short stub plus text on the given side."""
    dx = stub if direction == "right" else -stub
    end = (xy[0] + dx, xy[1])
    d.add(elm.Line().at(xy).to(end).color(color))
    d.add(elm.Label().at(end).label(
        s, fontsize=10, color=color,
        halign="left" if direction == "right" else "right"))
    return end


def heading(d, xy, s, size=15):
    d.add(elm.Label().at(xy).label(s, fontsize=size, halign="left"))


def gnd(d, xy):
    d.add(elm.Ground().at(xy))


# ================================================ 1. system block diagram ==
def block_diagram():
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=11)
        heading(d, (0, 2.6), "10 kW  12 V DC -> 120 V AC 60 Hz Pure Sine Inverter  -  System Block Diagram")

        def box(xy, w, h, label, fill="#eef3fb"):
            b = flow.Box(w=w, h=h).at(xy).anchor("W").label(label, fontsize=10).fill(fill)
            d.add(b)
            return b

        y = 0
        bat = box((0, y), 2.8, 2.4, "12 V battery\nbank\n>= 1000 Ah\nLiFePO4", "#fff4d6")
        prot = box((3.6, y), 3.0, 2.4, "Battery switch\npre-charge\n4 x 400 A\nMEGA fuse")
        dcdc = box((7.4, y), 3.8, 2.4, "STAGE 1\n4 x 2.5 kW push-pull\nDC-DC (SG3525A)\n12 V -> 200 V DC")
        bus = box((12.0, y), 2.6, 2.4, "200 V DC\nlink\n8 x 1000 uF\n450 V")
        hb = box((15.4, y), 3.2, 2.4, "STAGE 2\nIGBT full bridge\nunipolar SPWM\n10 kHz")
        lc = box((19.4, y), 2.6, 2.4, "LC filter\n2 x 300 uH\n20 uF")
        out = box((22.8, y), 3.2, 2.4, "Output contactor\nMOV + 100 A\nbreaker\n120 V 60 Hz", "#e8f5e9")
        for a, b in [(bat, prot), (prot, dcdc), (dcdc, bus), (bus, hb), (hb, lc), (lc, out)]:
            d.add(elm.Arrow().at(a.E).to(b.W).color(RED).linewidth(2.5))

        cy = -5.6
        drv = box((15.4, cy + 3.0), 3.2, 1.5, "4 x UCC21750\nisolated drivers\nwith DESAT", "#f3e8fd")
        ctl = box((11.2, cy), 4.8, 2.6,
                  "H-Bridge Controller board\n(this Altium project)\nATmega8-16AU SPWM + monitor\n4 x ILD207T opto isolation",
                  "#f3e8fd")
        sense = box((18.0, cy), 4.6, 2.6,
                    "Sensing\nV_out (PT)   I_out (ACS770)\nV_bus, V_batt, I_dc shunt\n4 x NTC heatsink sensors")
        prt = box((4.4, cy), 5.4, 2.6,
                  "Protection\nLM393 short-circuit latch\noverload I^2t (firmware)\nover-temp NTC + 85 C cut-out",
                  "#fdecea")
        d.add(elm.Arrow().at(drv.N).to(hb.S).color(BLUE).linewidth(2))
        wire(d, ctl.N, (ctl.N[0], drv.W[1]))
        d.add(elm.Arrow().at((ctl.N[0], drv.W[1])).to(drv.W).color(BLUE).linewidth(2))
        text(d, (ctl.N[0] + 0.2, drv.W[1] + 0.35), "J3 / J4", 9, BLUE, halign="left")
        d.add(elm.Arrow().at(sense.W).to(ctl.E).color(GREY))
        wire(d, (lc.S[0], lc.S[1]), (lc.S[0], sense.N[1] + 0.0), color=GREY)
        d.add(elm.Arrow().at(prt.E).to(ctl.W).color(GREY).label("FAULT", fontsize=9))
        wire(d, prt.N, (prt.N[0], -1.9), (dcdc.S[0], -1.9), color=RED)
        d.add(elm.Arrow().at((dcdc.S[0], -1.9)).to(dcdc.S).color(RED))
        text(d, (dcdc.S[0] + 0.2, -1.6), "SD (pin 10)", 9, RED, halign="left")
        text(d, (0.0, -7.6), "Red = power path / shutdown.   Blue = gate drive.   Grey = sensing and fault signals.",
             10, halign="left")
        save(d, "01_system_block_diagram.png")


# ============================================= 2. push-pull DC-DC module ===
def pushpull():
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=10)
        heading(d, (-4, 15.0), "Stage 1 - Push-Pull DC-DC Module   (1 of 4 identical modules, 2.5 kW each, 12 V -> 200 V)")

        # input rail, caps, shunt
        tag(d, (0, 0), "+12 V from F1 (400 A)", "left", RED)
        wire(d, (0, 0), (5.5, 0), color=RED)
        dot(d, (1.2, 0))
        d.add(elm.Capacitor(polar=True).at((1.2, 0)).down(2.0))
        gnd(d, (1.2, -2.0))
        text(d, (1.2, -3.3), "C1-C10\n10 x 2200 uF\n25 V low-ESR", 8)
        dot(d, (3.6, 0))
        d.add(elm.Capacitor().at((3.6, 0)).down(2.0))
        gnd(d, (3.6, -2.0))
        text(d, (3.6, -3.3), "C11-C14\n4 x 4.7 uF\n63 V film", 8)
        rs = elm.Rshunt().at((5.5, 0)).right(2.5).color(RED)
        d.add(rs)
        text(d, (6.75, 1.0), "Rs 0.1 mOhm\n-> INA240A1", 8)

        # transformer, rotated: primary at bottom, secondary on top
        ct_x, prim_y = 11.0, 6.0
        T = elm.Transformer(t1=12, t2=16, core=True).theta(90).tap("ct", 6, "primary")
        T.at((ct_x + 2.4, prim_y))
        d.add(T)
        wire(d, rs.end, (ct_x, 0), T.ct, color=RED)
        text(d, (ct_x + 0.25, 4.4), "CT", 9, halign="left")
        text(d, (T.s2[0] + 1.6, prim_y + 0.2),
             "T1: EE65/32/27, N87 ferrite\nPri 2 + 2 T copper foil\nSec 44 T Litz\n40 kHz per phase", 8, halign="left")

        # MOSFET banks
        pA, pB = T.p1, T.p2
        qa = elm.NFet().theta(0).at((pA[0], 3.6)).anchor("drain").flip()
        qb = elm.NFet().theta(0).at((pB[0], 3.6)).anchor("drain")
        d.add(qa)
        d.add(qb)
        wire(d, pA, qa.drain)
        wire(d, pB, qb.drain)
        gnd(d, qa.source)
        gnd(d, qb.source)
        d.add(elm.Resistor().at(qa.gate).left(1.5))
        tag(d, (qa.gate[0] - 1.5, qa.gate[1]), "GA", "left")
        d.add(elm.Resistor().at(qb.gate).right(1.5))
        tag(d, (qb.gate[0] + 1.5, qb.gate[1]), "GB", "right")
        text(d, (qa.source[0], qa.source[1] - 1.4), "QA", 11, "black")
        text(d, (qb.source[0], qb.source[1] - 1.4), "QB", 11, "black")

        # TVS clamps between the drains
        for p, sgn in [(pA, 1), (pB, -1)]:
            x0 = p[0] + sgn * 1.0
            dot(d, (p[0], 4.6))
            wire(d, (p[0], 4.6), (x0, 4.6))
            d.add(elm.DiodeTVS().at((x0, 4.6)).down(1.8).reverse())
            gnd(d, (x0, 2.8))

        # secondary: bridge, choke, bus capacitor.
        # Rectifier rotated 90 deg: AC inputs are W (now bottom) and N (now left),
        # DC+ is E (now top), DC- is S (now right).
        br = elm.Rectifier().theta(90).at((T.s2[0], 8.0))
        d.add(br)
        wire(d, T.s2, br.W)
        wire(d, T.s1, (T.s1[0], br.N[1]), br.N)
        text(d, (br.N[0] - 0.3, br.N[1] + 1.0), "D3-D6\n4 x RHRG3060\n600 V 30 A", 8, halign="right")
        hv = 13.6
        wire(d, br.E, (br.E[0], hv))
        L = elm.Inductor2(loops=3).at((br.E[0], hv)).right(3.0)
        d.add(L)
        text(d, (L.center[0], hv + 0.8), "L1  47 uH / 20 A", 8)
        cx = L.end[0] + 1.3
        nrail = br.S[1]
        wire(d, L.end, (cx + 2.2, hv), color=RED)
        dot(d, (cx, hv))
        d.add(elm.Capacitor(polar=True).at((cx, hv)).down(hv - nrail))
        dot(d, (cx, nrail))
        text(d, (cx + 0.5, (hv + nrail) / 2), "C15\n2 x 470 uF\n450 V", 8, halign="left")
        wire(d, br.S, (cx + 2.2, nrail))
        tag(d, (cx + 2.2, hv), "+BUS 200 V  -> Stage 2", "right", RED)
        tag(d, (cx + 2.2, nrail), "-BUS (isolated from battery)", "right", GREY)

        # parts notes
        text(d, (-4, 11.6),
             "QA, QB  : 4 x IRFP4368PbF in parallel each\n"
             "               (75 V, 1.85 mOhm, TO-247)\n"
             "Gate R   : 4.7 Ohm per MOSFET\n"
             "D1, D2  : 5KP33A TVS, plus RC snubber\n"
             "               10 Ohm 5 W + 22 nF 100 V per half\n"
             "Turns    : 2 : 44  (1 : 22)", 9, halign="left")

        # control section
        sg = elm.Ic(pins=[
            elm.IcPin(name="INV 1", side="left"),
            elm.IcPin(name="NI 2", side="left"),
            elm.IcPin(name="RT 6", side="left"),
            elm.IcPin(name="CT 5", side="left"),
            elm.IcPin(name="SS 8", side="left"),
            elm.IcPin(name="SD 10", side="left"),
            elm.IcPin(name="OUTA 11", side="right"),
            elm.IcPin(name="OUTB 14", side="right"),
            elm.IcPin(name="VCC 15", side="right"),
            elm.IcPin(name="GND 12", side="right"),
        ], edgepadW=0.8, pinspacing=0.8).label("U1  SG3525A", loc="top", fontsize=11)
        sg.at((5.0, -10.4))
        d.add(sg)
        drv = elm.Ic(pins=[
            elm.IcPin(name="INA", side="left"),
            elm.IcPin(name="INB", side="left"),
            elm.IcPin(name="OUTA", side="right"),
            elm.IcPin(name="OUTB", side="right"),
        ], edgepadW=0.6, pinspacing=1.0).label("U2  UCC27524", loc="top", fontsize=11)
        drv.at((12.5, -10.8))
        d.add(drv)
        wire(d, sg["OUTA 11"], (10.6, sg["OUTA 11"][1]), (10.6, drv.INA[1]), drv.INA)
        wire(d, sg["OUTB 14"], (11.2, sg["OUTB 14"][1]), (11.2, drv.INB[1]), drv.INB)
        tag(d, drv.OUTA, "GA", "right")
        tag(d, drv.OUTB, "GB", "right")
        wire(d, sg["VCC 15"], (sg["VCC 15"][0] + 0.8, sg["VCC 15"][1]))
        text(d, (sg["VCC 15"][0] + 0.9, sg["VCC 15"][1]), "+12 V", 9, RED, halign="left")
        wire(d, sg["GND 12"], (sg["GND 12"][0] + 2.0, sg["GND 12"][1]))
        gnd(d, (sg["GND 12"][0] + 2.0, sg["GND 12"][1]))
        for pin, s in [("INV 1", "PC817 + TL431 feedback (bus divider 395 k : 4.99 k)"),
                       ("NI 2", "VREF / 2  (2.55 V)"),
                       ("RT 6", "RT 17.4 k -> GND"),
                       ("CT 5", "CT 1 nF -> GND, RD 100 Ohm (dead time)"),
                       ("SS 8", "C_SS 10 uF (soft start)")]:
            tag(d, sg[pin], s, "left", GREY)
        tag(d, sg["SD 10"], "FAULT  (over-current / over-temp / short-circuit latch)", "left", RED)
        text(d, (5.5, -14.0),
             "Over-current: INA240A1 across Rs -> LM393 (trip 450 A peak) -> SD pin 10, cycle-by-cycle shut-down.\n"
             "Regulation: TL431 + PC817 hold +BUS at 200 V for any battery voltage from 10.5 V to 14.6 V.",
             9)
        save(d, "02_dcdc_pushpull_module.png")


# ================================= 3. IGBT full bridge, LC filter, output ==
def hbridge():
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=10)
        heading(d, (-3, 13.2), "Stage 2 - IGBT Full Bridge, LC Filter and AC Output   (200 V DC -> 120 V AC 60 Hz)")
        top, bot = 10.0, 0.0
        tag(d, (0, top), "+BUS 200 V (from 4 DC-DC modules)", "left", RED)
        tag(d, (0, bot), "-BUS", "left", GREY)

        # DC link capacitors and bleeder
        wire(d, (0, top), (12.6, top), color=RED)
        for x, el, lab in [(1.4, elm.Capacitor(polar=True), "C20-C27\n8 x 1000 uF\n450 V"),
                           (3.4, elm.Resistor(), "R_bleed\n2 x 47 k\n5 W"),
                           (5.2, elm.Capacitor(), "C28-C31\n4 x 2 uF\n630 V film")]:
            dot(d, (x, top))
            d.add(el.at((x, top)).down(top - bot))
            dot(d, (x, bot))
            text(d, (x + 0.35, 6.6), lab, 8, halign="left")
        wire(d, (0, bot), (6.2, bot))
        sh = elm.Rshunt().at((6.2, bot)).right(1.8)
        d.add(sh)
        text(d, (7.1, -0.9), "R_DC 2 mOhm\n-> V_RDC (short-circuit)", 8)
        wire(d, sh.end, (12.6, bot))

        def leg(x, hi, lo, ghi, glo):
            wire(d, (x, top), (x, 8.6))
            q1 = elm.IgbtN().theta(0).at((x, 8.6)).anchor("collector")
            d.add(q1)
            wire(d, q1.emitter, (x, 5.0))
            q2 = elm.IgbtN().theta(0).at((x, 3.6)).anchor("collector")
            d.add(q2)
            wire(d, (x, 5.0), q2.collector)
            wire(d, q2.emitter, (x, bot))
            for q, name, g in [(q1, hi, ghi), (q2, lo, glo)]:
                c, e = q.collector, q.emitter
                yt, yb = c[1] + 0.5, e[1] - 0.5
                dot(d, (x, yt))
                dot(d, (x, yb))
                wire(d, (x, yt), (x + 0.9, yt))
                wire(d, (x, yb), (x + 0.9, yb))
                d.add(elm.Diode().at((x + 0.9, yb)).to((x + 0.9, yt)))
                tag(d, q.base, g, "left", BLUE, stub=0.4)
                text(d, (x + 1.45, q.center[1]), name, 9, "black", halign="left")
            dot(d, (x, 5.0))
            return (x, 5.0)

        a = leg(9.0, "Q1", "Q2", "G1", "G2")
        b = leg(12.6, "Q3", "Q4", "G3", "G4")
        dot(d, (9.0, top))
        dot(d, (9.0, bot))
        wire(d, b, (b[0] + 1.8, 5.0))
        tag(d, (b[0] + 1.8, 5.0), "OUT_B", "right", "black", stub=0.1)
        wire(d, a, (a[0] + 1.6, 5.0))
        tag(d, (a[0] + 1.6, 5.0), "OUT_A", "right", "black", stub=0.1)
        text(d, (9.0, -2.4),
             "Q1-Q4: each = 2 x IKW75N65EH5 (650 V 75 A, co-pack diode) in parallel\n"
             "Gates G1-G4 from UCC21750 isolated drivers (DESAT short-circuit trip), fed by J3 / J4 of the controller",
             9)

        # ---- output section (starts from OUT_A / OUT_B net labels)
        ox, ya, yb2 = 18.0, 8.0, 2.0
        tag(d, (ox, ya), "OUT_A", "left", "black", stub=0.1)
        tag(d, (ox, yb2), "OUT_B", "left", "black", stub=0.1)
        L1 = elm.Inductor2(loops=4).at((ox, ya)).right(2.6)
        L2 = elm.Inductor2(loops=4).at((ox, yb2)).right(2.6)
        d.add(L1)
        d.add(L2)
        text(d, (L1.center[0], ya + 0.9), "L1  300 uH / 130 A pk", 8)
        text(d, (L2.center[0], yb2 - 0.9), "L2  300 uH / 130 A pk", 8)
        x = L1.end[0] + 0.8
        wire(d, L1.end, (x, ya))
        wire(d, L2.end, (x, yb2))
        dot(d, (x, ya))
        dot(d, (x, yb2))
        d.add(elm.Capacitor().at((x, ya)).to((x, yb2)))
        text(d, (x + 0.35, 5.0), "Cf\n2 x 10 uF\n310 VAC\nMKP X2", 8, halign="left")

        # contactor contacts
        x2 = x + 2.2
        wire(d, (x, ya), (x2, ya))
        wire(d, (x, yb2), (x2, yb2))
        k1 = elm.Switch().at((x2, ya)).right(1.8)
        k2 = elm.Switch().at((x2, yb2)).right(1.8)
        d.add(k1)
        d.add(k2)
        text(d, (x2 + 0.9, 5.0), "K1\n2-pole\n150 A\ncontactor", 8)
        # current sensor on L
        cs = elm.MeterA().at(k1.end).right(1.8)
        d.add(cs)
        text(d, (cs.center[0], ya + 1.0), "CS1 ACS770LCB-200B\n-> I_OUT", 8)
        wire(d, k2.end, (cs.end[0], yb2))
        # MOV
        xm = cs.end[0] + 0.8
        wire(d, cs.end, (xm, ya))
        wire(d, (cs.end[0], yb2), (xm, yb2))
        dot(d, (xm, ya))
        dot(d, (xm, yb2))
        d.add(elm.Thermistor().at((xm, ya)).to((xm, yb2)))
        text(d, (xm + 0.35, 5.0), "MOV1\nV150LA20AP", 8, halign="left")
        # voltage sense
        xv = xm + 2.6
        wire(d, (xm, ya), (xv, ya))
        wire(d, (xm, yb2), (xv, yb2))
        dot(d, (xv, ya))
        dot(d, (xv, yb2))
        pt = elm.Transformer(t1=4, t2=4).at((xv, ya - 2.2)).anchor("p1")
        d.add(pt)
        wire(d, (xv, ya), pt.p1)
        wire(d, pt.p2, (xv, yb2))
        tag(d, pt.s1, "V_OUT", "right", GREY, stub=0.3)
        text(d, ((pt.p1[0] + pt.s1[0]) / 2, pt.p2[1] - 0.6), "PT1 120:9 V", 8)
        # breaker
        xb = xv + 3.0
        wire(d, (xv, ya), (xb, ya))
        wire(d, (xv, yb2), (xb + 2.0, yb2))
        cb = elm.Breaker().at((xb, ya)).right(2.0)
        d.add(cb)
        text(d, (cb.center[0], ya + 0.9), "CB1 100 A", 8)
        tag(d, cb.end, "L   120 VAC 60 Hz", "right", GREEN)
        tag(d, (xb + 2.0, yb2), "N", "right", GREEN)
        text(d, (xb + 0.2, 4.9), "to transfer switch /\nsub-panel with GFCI,\nN-G bond at panel", 8, halign="left")
        save(d, "03_hbridge_filter_output.png")


# ======================================================= 4. protection =====
def protection():
    with schemdraw.Drawing(show=False) as d:
        d.config(fontsize=10)
        heading(d, (-3, 6.4), "Protection Circuits  (short circuit, overload, over-temperature)")

        # ---------------- (a) short-circuit latch
        heading(d, (-3, 4.8), "(a) Short circuit: hardware latch, < 2 us", 12)
        tag(d, (0, 1.2), "V_RDC  (2 mOhm DC-link shunt)", "left", GREY)
        r = elm.Resistor().at((0, 1.2)).right(1.8)
        d.add(r)
        text(d, (0.9, 1.9), "100 Ohm", 8)
        dot(d, r.end)
        d.add(elm.Capacitor().at(r.end).down(1.2))
        gnd(d, (r.end[0], 0.0))
        text(d, (r.end[0] + 0.3, 0.5), "1 nF", 8, halign="left")
        op = elm.Opamp(leads=True).theta(0).anchor("in2").at((3.4, 1.2)).flip()
        d.add(op)
        wire(d, r.end, (3.4, 1.2))
        text(d, (op.center[0], op.center[1] + 1.4), "U10A LM393 (4.7 k pull-up)", 9, "black")
        # reference on the inverting input
        other = op.in1 if abs(op.in1[1] - 1.2) > 0.1 else op.in2
        wire(d, other, (other[0] - 0.6, other[1]), (other[0] - 0.6, -1.4))
        text(d, (other[0] - 0.8, -1.9), "V_REF 0.50 V\n(9.1 k / 1 k from 5 V)\n= 250 A trip", 8, halign="right")
        ff = elm.DFlipFlop().theta(0).at((op.out[0] + 1.6, -0.6))
        d.add(ff)
        wire(d, op.out, (op.out[0] + 0.8, op.out[1]), (op.out[0] + 0.8, ff.CLK[1]), ff.CLK)
        tag(d, ff.D, "+5 V", "left", RED, stub=0.4)
        text(d, (ff.center[0], ff.center[1] - 2.0), "U11 74HC74\n(CLR from MCU after\nfault is cleared)", 8, "black")
        wire(d, ff.Q, (ff.Q[0] + 2.0, ff.Q[1]))
        tag(d, (ff.Q[0] + 2.0, ff.Q[1]), "FAULT -> SG3525 SD x4 + ATmega8 INT0", "right", RED)
        g = logic.And().theta(0).at((ff.Qbar[0] + 2.0, ff.Qbar[1])).anchor("in1")
        d.add(g)
        wire(d, ff.Qbar, g.in1)
        wire(d, g.in2, (g.in2[0] - 0.3, g.in2[1]), (g.in2[0] - 0.3, g.in2[1] - 1.0))
        tag(d, (g.in2[0] - 0.3, g.in2[1] - 1.0), "PWM_x (ATmega8)", "right", BLUE, stub=0.3)
        tag(d, g.out, "to ILD207T LED  (x4, 74HC08)", "right", BLUE)

        # ---------------- (b) overload sensing
        y0 = -6.0
        heading(d, (-3, y0 + 2.2), "(b) Overload: output current -> firmware I^2t trip curve", 12)
        tag(d, (0, y0), "I_OUT  (ACS770LCB-200B, 10 mV/A, 2.5 V @ 0 A)", "left", GREY)
        r2 = elm.Resistor().at((0, y0)).right(2.0)
        d.add(r2)
        text(d, (1.0, y0 + 0.7), "1 k", 8)
        dot(d, r2.end)
        d.add(elm.Capacitor().at(r2.end).down(1.4))
        gnd(d, (r2.end[0], y0 - 1.4))
        text(d, (r2.end[0] + 0.3, y0 - 0.7), "10 nF", 8, halign="left")
        wire(d, r2.end, (r2.end[0] + 1.5, y0))
        tag(d, (r2.end[0] + 1.5, y0), "PC1 / ADC1  (ATmega8)", "right", BLUE)
        text(d, (9.5, y0 - 1.1),
             "Firmware samples I_OUT at 10 kHz, computes RMS per half-cycle and integrates I^2t.\n"
             "Trips: 110 % -> 5 min,  125 % -> 60 s,  150 % -> 5 s,  160-170 % -> 200 ms.\n"
             "U10B (2nd half of LM393) also sets the latch at 200 A instantaneous output current.",
             9, halign="left")

        # ---------------- (c) over-temperature
        y1 = -12.0
        heading(d, (-3, y1 + 2.4), "(c) Over-temperature: NTC per heatsink + bimetal back-up + fan control", 12)
        tag(d, (0, y1 + 1.0), "+5 V", "left", RED, stub=0.3)
        rt = elm.Resistor().at((0, y1 + 1.0)).down(1.6)
        d.add(rt)
        text(d, (0.35, y1 + 0.2), "10 k 1 %", 8, halign="left")
        dot(d, rt.end)
        ntc = elm.Thermistor().at(rt.end).down(1.6)
        d.add(ntc)
        gnd(d, ntc.end)
        text(d, (0.35, y1 - 1.4), "NTC 10 k B3977\nNTCLE100E3103JB0", 8, halign="left")
        wire(d, rt.end, (2.8, rt.end[1]))
        tag(d, (2.8, rt.end[1]), "ADC6 / ADC7 / PC2 / PC3 (4 sensors)", "right", BLUE)

        tag(d, (10.5, y1 + 1.0), "+12 V", "left", RED, stub=0.3)
        sw = elm.Switch(nc=True).at((10.5, y1 + 1.0)).right(2.0)
        d.add(sw)
        text(d, (11.5, y1 + 1.9), "TS1-TS4 KSD301 85 C N.C.  (in series)", 8)
        tag(d, sw.end, "DRV_12V (gate-driver supply)", "right", RED)

        fx = 10.5
        tag(d, (fx, y1 - 0.6), "+12 V", "left", RED, stub=0.3)
        m = elm.Motor().at((fx, y1 - 0.6)).down(1.6)
        d.add(m)
        text(d, (fx - 0.9, y1 - 1.4), "4 x 120 mm\n12 V fans", 8, halign="right")
        wire(d, m.start, (fx + 1.2, m.start[1]))
        wire(d, m.end, (fx + 1.2, m.end[1]))
        d.add(elm.Diode().at((fx + 1.2, m.end[1])).to((fx + 1.2, m.start[1])))
        text(d, (fx + 1.5, y1 - 1.4), "1N5819", 8, halign="left")
        q = elm.NFet().theta(0).at(m.end).anchor("drain")
        d.add(q)
        gnd(d, q.source)
        tag(d, q.gate, "FAN_PWM  (IRLZ44N)", "right", BLUE)
        text(d, (-3, y1 - 5.4),
             "Firmware: fans on > 45 C, full speed > 60 C, linear power derating 75-85 C, shut-down at 85 C, restart < 60 C.\n"
             "If firmware fails, the 85 C bimetal switches remove gate-driver power, so every switch turns off.",
             9, halign="left")
        save(d, "04_protection_circuits.png")


# =================================================== 5. SPWM waveforms ====
def spwm_waveforms():
    f0, vbus, m = 60.0, 200.0, 0.90

    # illustrative modulation at a slow carrier so the pulses are visible
    fc_demo = 1500.0
    t = np.linspace(0, 1 / f0, 20000)
    tri = 2 * np.abs(2 * ((t * fc_demo) % 1) - 1) - 1
    ref = m * np.sin(2 * np.pi * f0 * t)
    vab = np.where(ref > tri, vbus, 0) - np.where(-ref > tri, vbus, 0)

    # simulation at the real 10 kHz carrier through the LC filter
    fc, L, C, R = 10000.0, 600e-6, 20e-6, 120.0 ** 2 / 10000.0
    dt = 2e-7
    ts = np.arange(0, 5 / f0, dt)
    tri_s = 2 * np.abs(2 * ((ts * fc) % 1) - 1) - 1
    ref_s = m * np.sin(2 * np.pi * f0 * ts)
    vab_s = (np.where(ref_s > tri_s, vbus, 0) - np.where(-ref_s > tri_s, vbus, 0)).astype(float)
    iL, vc = 0.0, 0.0
    vout = np.empty_like(ts)
    for k, u in enumerate(vab_s):
        iL += dt * (u - vc - 0.03 * iL) / L
        vc += dt * (iL - vc / R) / C
        vout[k] = vc
    n_cyc = int(round(1 / f0 / dt))
    last = vout[-n_cyc:]
    spec = np.abs(np.fft.rfft(last))
    thd = np.sqrt(np.sum(spec[2:400] ** 2)) / spec[1] * 100
    vrms = np.sqrt(np.mean(last ** 2))

    fig, ax = plt.subplots(3, 1, figsize=(12, 9), sharex=True)
    ms = t * 1000
    ax[0].plot(ms, tri, color="#9e9e9e", lw=0.6, label="carrier (triangle)")
    ax[0].plot(ms, ref, color=RED, lw=2, label="reference leg A (+sin)")
    ax[0].plot(ms, -ref, color=BLUE, lw=2, label="reference leg B (-sin)")
    ax[0].set_ylabel("normalised")
    ax[0].set_title("1) Unipolar SPWM generation (carrier drawn at 1.5 kHz for clarity; real carrier = 10 kHz)",
                    fontsize=11, loc="left")
    ax[0].legend(loc="upper right", fontsize=9, ncol=3)

    ax[1].plot(ms, vab, color="#37474f", lw=0.7)
    ax[1].set_ylabel("V_AB  [V]")
    ax[1].set_title("2) Bridge voltage between OUT_A and OUT_B (three levels: +200 / 0 / -200 V)", fontsize=11, loc="left")

    tt = (ts[-n_cyc:] - ts[-n_cyc]) * 1000
    ax[2].plot(tt, last, color=GREEN, lw=2.2)
    ax[2].set_ylabel("V_out  [V]")
    ax[2].set_xlabel("time  [ms]   (one 60 Hz cycle)")
    ax[2].set_title(
        f"3) Simulated output after the LC filter (600 uH, 20 uF, 10 kW resistive load, 10 kHz carrier): "
        f"{vrms:.0f} V RMS, THD {thd:.1f} %",
        fontsize=11, loc="left")
    for a in ax:
        a.grid(alpha=0.3)
        a.axhline(0, color="black", lw=0.5)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "05_spwm_waveforms.png"), dpi=110, facecolor="white")
    plt.close(fig)
    print(f"wrote 05_spwm_waveforms.png  (Vrms={vrms:.1f} V, THD={thd:.2f} %)")


# =============================================== 6. overload trip curve ====
def trip_curve():
    fig, ax = plt.subplots(figsize=(10, 5))
    xs = [110, 125, 150, 160, 170]
    ys = [300, 60, 5, 0.2, 0.2]
    ax.semilogy(xs, ys, "o-", color=RED, lw=2.5, label="firmware I^2t trip (output current)")
    ax.semilogy([170, 300], [2e-6, 2e-6], color="black", lw=3, label="hardware latch: 200 A peak output or 250 A DC link (< 2 us)")
    ax.axvspan(0, 105, color="#e8f5e9")
    ax.text(60, 2e-3, "continuous\n(<= 105 %)", ha="center", fontsize=10)
    ax.axvline(100, color=GREEN, ls="--")
    for x, y, lab in [(110, 300, "110 % -> 5 min"), (125, 60, "125 % -> 60 s"),
                      (150, 5, "150 % -> 5 s (motor start)"), (160, 0.2, "160-170 % -> 200 ms")]:
        ax.annotate(lab, (x, y), textcoords="offset points", xytext=(10, 6), fontsize=9)
    ax.set_xlim(20, 300)
    ax.set_ylim(1e-6, 1e3)
    ax.set_xlabel("output current, % of rated 83 A RMS (10 kW at 120 V)")
    ax.set_ylabel("time to trip  [s]")
    ax.set_title("Overload and short-circuit protection: time to trip", loc="left")
    ax.grid(which="both", alpha=0.3)
    ax.legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "06_overload_trip_curve.png"), dpi=110, facecolor="white")
    plt.close(fig)
    print("wrote 06_overload_trip_curve.png")


if __name__ == "__main__":
    block_diagram()
    pushpull()
    hbridge()
    protection()
    spwm_waveforms()
    trip_curve()
