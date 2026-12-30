"""Botaurus fabrication and placement drawings. Layout adapted from RESOWares Fulmar v0.1."""

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen.canvas import Canvas

NAVY = "#152D40"
TEAL = "#006B65"
GRAY = "#405B6C"
GOLD = "#E7B950"
WHITE = "#FFFFFF"
PALE = "#EDF4F6"
RULE = "#CBDAE0"
X, Y, SCALE = 73, 82, 5.85


def label(c, x, y, text, size=10, colour=NAVY, bold=False, centre=False):
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    c.setFillColor(HexColor(colour))
    (c.drawCentredString if centre else c.drawString)(x, y, text)


def line(c, x, y, x2, y2, colour=RULE, width=0.75):
    c.setStrokeColor(HexColor(colour))
    c.setLineWidth(width)
    c.line(x, y, x2, y2)


def panel(c, x, y, w, h, colour, radius=0):
    c.setFillColor(HexColor(colour))
    c.roundRect(x, y, w, h, radius, fill=1, stroke=0)


def table(c, y, headings, data, widths):
    left = 356
    panel(c, left, y - 6, sum(widths), 22, NAVY)
    for i, row in enumerate([headings] + data):
        x = left
        if i and i % 2:
            panel(c, x, y - 6, sum(widths), 22, PALE)
        for j, (field, width) in enumerate(zip(row, widths)):
            label(c, x + 8, y + 1, field, 9.3, WHITE if not i else NAVY, not i or not j)
            x += width
        y -= 22
    line(c, left, y + 16, left + sum(widths), y + 16)



def board(c, holes, placements, radio_paste):
    """Use the checked drill hits and footprint origins with USB at the top."""
    c.saveState()
    c.translate(X, Y)
    c.scale(SCALE, SCALE)
    panel(c, 0, 0, 40, 69, NAVY, 3.5)
    for x, y, d in holes:
        c.setFillColor(HexColor({.30: "#77D3CE", 1.05: GOLD, 3.20: WHITE}[d]))
        c.circle(x, y, d/2, fill=1, stroke=0)
    if not placements:
        panel(c, 13.5, 9.5, 13, 13, GOLD)
        label(c, 20, 15.5, "GND", 1.45, NAVY, True, True)
    if placements:
        for x, y, w, h, r in radio_paste:
            panel(c, x-w/2, y-h/2, w, h, "#9CE5D7", r)
        label(c, 20, 31.5, "U2   /   PRE-TIN", 1.6, WHITE, True, True)
        label(c, 20, 28.9, "18 edge pads only", 1.3, WHITE, False, True)
        label(c, 20, 26.4, "Leave U2 off", 1.3, WHITE, False, True)
        panel(c, 13.5, 9.5, 13, 13, GOLD)
        label(c, 20, 16.5, "GND", 1.4, NAVY, True, True)
        label(c, 20, 14.1, "NO PASTE", 1.35, NAVY, True, True)
        sizes = {"U3": (3, 3), "C2": (3.2, 2.5), "J5": (4.2, 6)}
        for part in placements:
            ref = part["Ref"]
            x, y = float(part["PosX"]), float(part["PosY"])
            w, h = (1.6, .825) if ref.startswith("R") else sizes.get(ref, (2, 1.25))
            if abs(float(part["Rot"])) == 90 and ref in ("R1", "R2", "R3", "R4", "R5", "C3"):
                w, h = h, w
            panel(c, x-w/2, y-h/2, w, h, TEAL, .2)
            if ref in ("J5", "U3"):
                label(c, x, y-.43, ref, 1.34, WHITE, True, True)
                if ref == "U3":
                    c.setFillColor(HexColor(GOLD))
                    c.circle(x-1.03, y-1.04, .21, fill=1, stroke=0)
            else:
                dx, dy = {"R1": (-2.8, -.43), "C1": (-2.9, -.43),
                          "R4": (2.6, -.43), "R5": (2.6, -.43), "C2": (-3.3, -.43)}.get(ref, (0, 2.0))
                label(c, x+dx, y+dy, ref, 1.20, WHITE, True, True)
        label(c, 20, 58.84, "U1   /   SOCKETS", 1.47, WHITE, True, True)
    else:
        for x, y, ref in [(8.57,46,"J1"),(31.43,46,"J2"),(6.03,36,"J3"),(33.97,36,"J4")]:
            label(c, x, y, ref, 1.4, WHITE, True, True)
        label(c, 20, 58.84, "U1", 1.6, WHITE, True, True)
        label(c, 20, 26, "4 x M3", 1.7, WHITE, True, True)
        label(c, 20, 23, "33 x 62 centres", 1.43, WHITE, True, True)
    c.restoreState()
    right, top = X + SCALE*40, Y + SCALE*69
    for x in (X, right):
        line(c, x, top-2, x, top+21, GRAY)
    for y in (Y, top):
        line(c, X-22, y, X+1, y, GRAY)
    line(c, X, top+15, right, top+15, GRAY)
    line(c, X-16, Y, X-16, top, GRAY)
    label(c, X+20*SCALE, top+19, "40.00", 9, GRAY, True, True)
    c.saveState()
    c.translate(X-21, Y+34.5*SCALE)
    c.rotate(90)
    label(c, 0, 0, "69.00", 9, GRAY, True, True)
    c.restoreState()


def drawings(fab, assy, holes, placements, radio_paste):
    for top in (False, True):
        title = "Top assembly" if top else "Fabrication"
        c = Canvas(str(assy / "Top.pdf" if top else fab / "Fabrication.pdf"),
                   pagesize=landscape(A4), invariant=True)
        c.setTitle("RESOWares Botaurus-XQ v0.1 | " + title)
        c.setAuthor("RESOAuth")
        label(c, 36, 551, "RESOWares  /  Botaurus-XQ", 21, NAVY, True)
        label(c, 356, 551, title, 21, NAVY, True)
        label(c, 671, 553, "v0.1    /    FOR REVIEW", 11, TEAL, True)
        line(c, 36, 529, 806, 529, TEAL, 1.3)
        board(c, holes, placements if top else [], radio_paste)
        label(c, 190, 61, "FRONT   /   USB AT THE TOP", 9, GRAY, True, True)
        if top:
            label(c, 356, 489, "Ten SMT placements", 15, NAVY, True)
            data = [[p["Ref"], p["Val"], *(f"{float(p[k]):.3f}" for k in ("PosX","PosY")),
                     f"{float(p['Rot']):.0f}°"] for p in placements]
            table(c, 455, ["Part", "Value", "X", "Y", "CCW"], data, [52, 166, 79, 79, 74])
            sections = [
                (203, "Top stencil   /   50 openings", [
                    "Print and reflow all 18 U2 edge pads empty for pre-tinning. Do not place U2.",
                    "Use the other 32 apertures for the ten parts above. U3 pin 1 faces lower left.",
                    "Keep the 13 × 13 mm ground square under U2 free of paste and solder."]),
                (123, "Customer assembly after reflow", [
                    "First hand solder U2 with pin 1 at upper left and coax sockets at the bottom.",
                    "Check that the module sits flat. Leave the JP1 copper bridge intact.",
                    "Fit two 1x7 sockets on top and four 1x8 headers on the rear."])]
        else:
            label(c, 356, 489, "Drill schedule", 15, NAVY, True)
            table(c, 455, ["Feature", "Qty", "Diameter", "Treatment"], [
                ["Vias", str(sum(d == .3 for _, _, d in holes)), "0.30", "PTH, tent both sides"],
                ["MCU sockets", "14", "1.05", "PTH, keep open"],
                ["Outer headers", "32", "1.05", "PTH, keep open"],
                ["M3 mounts", "4", "3.20", "NPTH, no plating"]], [123, 52, 85, 190])
            sections = [
                (322, "Construction", [
                    "4 layers, 1.60 mm FR-4, 35 / 18 / 18 / 35 µm, ENIG, black mask, white ink.",
                    "Route the outline on its centreline with R3.50 corners. Use 6/6 mil capability.",
                    "L2 ground, L3 split 3.3 V and RF 5 V. Check the stack before fabrication."]),
                (226, "Rear legend and jumper", [
                    "Keep the 24 x 12 mm factory area below the table clear for production marks.",
                    "Preserve the 0.62 mm JP1 bridge and 0.80 mm solder mask window.",
                    "Retain individual black mask dams at U3. Nominal web 0.128 mm."]),
                (130, "Electrical test and review", [
                    "With JP1 intact, VBUS and RF_5V are connected. Keep antenna pads isolated.",
                    "Expose 13 × 13 mm of GND under U2. Centre X 20, Y 16 mm from lower left.",
                    "Confirm panel rails, fiducials and tab locations before production."])]
        for y, heading, lines in sections:
            label(c, 356, y, heading, 13, TEAL, True)
            for i, message in enumerate(lines):
                label(c, 356, y-19-15*i, message, 10.2, GRAY)
        line(c, 36, 43, 806, 43)
        label(c, 36, 22, "RESOAuth    /    LoRa2021F33-2G4", 9, TEAL, True)
        label(c, 356, 22, "mm    /    Origin at lower left    /    +Y upwards    /    Do not scale drawing",
              9, GRAY, True)
        c.save()
