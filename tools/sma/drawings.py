"""Assembly and fabrication sheets for XQ. Use the saved board profile and drill centres."""

from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.lib.utils import simpleSplit
import csv, sys
import sexpdata as sx
from gallery import ROOT, SOURCES, picture
from boardio import kids, g, v

sys.path.insert(0, str(ROOT / "panel/sma"))
from audit import solid, pads

F = SOURCES["XQ"]
XQ = F.parents[1]
board = sx.loads(F.read_text())
ox, oy = g(g(board, "setup"), "aux_axis_origin")[1:]
shape = solid(board, (ox + 20, oy - 87))
holes = [(x, y, v(p, "drill")) for _, p, x, y, _ in pads(board) if v(p, "drill")]
holes.extend((*g(t, "at")[1:3], v(t, "drill")) for t in kids(board, "via"))
assert len(holes) == 124  # 67 footprint drills and 57 vias
INK = "#142f3b"
TEAL = "#006d66"
MUTED = "#415968"
LIGHT = "#c4d4d8"


def txt(x, y, label, pt=10, col=INK, bold=False):
    c.setFillColor(HexColor(col))
    c.setFont("Helvetica-Bold" if bold else "Helvetica", pt)
    c.drawString(x * mm, (297 - y) * mm, label)


def line(x, y, w, col=LIGHT):
    c.setStrokeColor(HexColor(col))
    c.setLineWidth(0.18 * mm)
    c.line(x * mm, (297 - y) * mm, (x + w) * mm, (297 - y) * mm)


def heading(title, page):
    txt(16, 17, "RESOWares Botaurus-XQ", 13, TEAL, True)
    txt(154, 17, "v0.1    /    Prototype review", 9, MUTED)
    line(16, 22, 178)
    txt(16, 36, title, 21, INK, True)
    line(16, 277, 178)
    txt(16, 284, "Dimensions in mm    /    USB at top    /    SMA breakaway attached", 9, MUTED)
    txt(181, 284, page, 9, TEAL, True)


def note(x, y, w, title, body):
    txt(x, y, title, 11, TEAL, True)
    for j, s in enumerate(simpleSplit(body, "Helvetica", 10, w * mm)):
        txt(x, y + 7 + 5 * j, s, 10)


def image(name, x, y, w):
    im = picture(name)
    h = im.height * w / im.width
    c.drawImage(ImageReader(im), mm * x, mm * (297 - y - h), mm * w, mm * h, mask="auto")


def template(x, y, scale):
    def pt(u, z):
        return ((x + scale * (u - ox)) * mm, (297 - y + scale * (oy - z - 88.5)) * mm)

    c.setStrokeColor(HexColor(INK))
    c.setLineWidth(0.13 * mm)
    for ring in [shape.exterior, *shape.interiors]:
        q = c.beginPath()
        q.moveTo(*pt(*ring.coords[0]))
        for a in ring.coords[1:]:
            q.lineTo(*pt(*a))
        q.close()
        c.drawPath(q)
    for a, b, d in holes:
        c.circle(*pt(a, b), d * mm * scale / 2)


def start(path):
    global c
    c = Canvas(str(path), pagesize=A4, invariant=1)
    c.setTitle("RESOWares Botaurus-XQ v0.1 - " + path.stem)
    c.setAuthor("RESOAuth")


def table(x, y):
    txt(x, y, "Front placements", 11, TEAL, True)
    for i, row in enumerate(csv.DictReader((XQ / "assembly/native/Placement.csv").open())):
        t = y + 10 + i * 9
        txt(x, t, row["Designator"], 10, INK, True)
        txt(x + 14, t, row["Value"], 10)
        txt(x + 58, t, str(int(float(row["Rotation (deg CCW)"]))) + "°", 10, MUTED)
        line(x, t + 3, 72)


def top():
    image("XQ-bare", 16, 48, 78)
    table(111, 51)
    note(
        111,
        166,
        78,
        "Orientation",
        "J5 opens to the left. Align U3 pin 1 with the white triangle. The angles above are anticlockwise from KiCad zero.",
    )
    note(
        111,
        207,
        78,
        "Radio lands",
        "Pre-tin all 18 edge lands. Leave the 15 x 15 ground square free of paste and solder. Hand solder U2 after inspection.",
    )
    note(
        16,
        247,
        170,
        "Breakaway",
        "Leave both tabs intact during fabrication and assembly. The two white lines at each tab identify the user separation area. Preserve the ground connections on all four layers.",
    )


def draw():
    dest = XQ / "assembly/native"
    start(dest / "Assembly.pdf")
    heading("Assembly order", "1 / 3")
    image("XQ", 16, 48, 80)
    for i, (title, body) in enumerate(
        [
            ("01    Reflow", "Fit the ten front parts. Leave C1 and C2 empty. Check J5, U3 pin 1 and all 18 U2 lands."),
            (
                "02    Hand solder U2",
                "Orient pin 1 at the upper left and the coax sockets towards the breakaway. Check clearance under the module.",
            ),
            (
                "03    Fit the headers",
                "Fit the sockets for U1 on the front. Mount J1 to J4 underneath with the long pins down. Check that the four rows sit level.",
            ),
            (
                "04    Fit the host",
                "Use one XIAO or QT Py. Keep USB at the top. Check for shorts and verify the JP1 power configuration before use.",
            ),
            (
                "05    Connect the antennas",
                "Use separate coax leads to the module. The strip carries ground only. Support the antenna loads independently.",
            ),
        ]
    ):
        note(109, 54 + 41 * i, 82, title, body)
    c.showPage()
    heading("Fit template", "2 / 3")
    txt(16, 48, "Print on A4 at 100%. Check the bar before using this template.", 11)
    template(35, 68, 1)
    image("XQ-bare", 123, 68, 40)
    txt(35, 165, "Drill centres and profile", 9, TEAL, True)
    txt(123, 165, "Front reference", 9, TEAL, True)
    line(16, 187, 50, INK)
    for x in [16, 66]:
        c.line(x * mm, 108 * mm, x * mm, 112 * mm)
    txt(73, 188, "50 mm scale check", 10)
    note(
        16,
        210,
        82,
        "Mounting",
        "Four 3.30 mm holes on 33 x 58.3 centres. Each is 3.5 from its side. The lower pair sits 8.2 from the dressed carrier edge.",
    )
    note(
        110,
        210,
        82,
        "Separation",
        "The outline includes the 2 mm routed gap. Keep both tabs and the eight small unplated holes when panel routing.",
    )
    txt(16, 262, "Use the Gerbers and drill data for fabrication.", 10, MUTED)
    c.showPage()
    heading("Surface mounting", "3 / 3")
    top()
    c.save()
    start(dest / "Top.pdf")
    heading("Front assembly", "1 / 1")
    top()
    c.save()
    start(dest / "Power.pdf")
    heading("Power and breadboard connections", "1 / 1")
    image("XQ", 16, 49, 66)
    image("XQ-bare-rear", 120, 49, 66)
    note(
        16,
        207,
        82,
        "JP1 closed, JP2 open",
        "Use one 5 V source. Keep the total load within the limits of the host and supply.",
    )
    note(
        110,
        207,
        82,
        "JP1 open",
        "Disconnect power, cut JP1 and check isolation. Use J3.1 for external VCC with JP2 open, or bridge JP2 for MCU 3.3 V.",
    )
    note(
        16,
        247,
        175,
        "Breadboard rows",
        "Fit J1 and J2 at B1-B8 and I1-I8. Fit J3 and J4 at A14-A21 and J14-J21. The eight SMA mounting contacts on the two PCB sections are ground only.",
    )
    c.save()
    start(XQ / "manufacturing/native/Fabrication.pdf")
    heading("Fabrication drawing", "1 / 1")
    template(16, 50, 2)
    txt(16, 235, "Front    /    2:1 on A4", 10, TEAL, True)
    for j, (a, z) in enumerate(
        [
            (
                "40 x 88.50 overall",
                "Four-layer FR-4, 1.6 thick. ENIG finish, black mask and white silk. Use 1 oz copper on all four layers (35 µm nominal).",
            ),
            ("Plated drills", f"{len(kids(board, 'via'))} vias at 0.30 and 54 holes at 1.05, including eight ground contacts."),
            (
                "Unplated drills",
                "Five at 3.30 for M3, including the strip, and eight at 0.55 for separation.",
            ),
            (
                "Antenna bracket",
                "40 x 16.50 with two D cuts on 27 centres. Diameter 6.50, depth to flat 6.00. Leave the exposed rings clear of paste.",
            ),
            (
                "Factory routing",
                "Supply the full outline. Retain both tabs with ground intact on all four layers. Keep factory tabs off the strip.",
            ),
        ]
    ):
        note(110, 53 + 39 * j, 81, a, z)
    note(
        16,
        252,
        174,
        "Plot datum",
        "Lower left of the complete front outline. Use the Gerber profile and both Excellon files for manufacture. Verify the stack, solder mask and tab treatment before release.",
    )
    c.save()


if __name__ == "__main__":
    draw()
