"""Botaurus v0.1 assembly notes and a printable drill template from KiCad outputs."""
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

INK = "#122F41"
TEAL = "#006B67"
SLATE = "#345469"
RULE = "#B6CACC"
SOFT = "#EAF4F2"
AMBER = "#A94418"


def guide(path, images, pads, drilled):
    c = Canvas(str(path), pagesize=A4)
    c.setTitle("RESOWares Botaurus-XQ v0.1 | Assembly and fit")
    c.setAuthor("RESOWares Botaurus-XQ")
    height = A4[1]

    def text(x, y, string, size=9.5, color=INK, bold=False, align="left"):
        font = "Helvetica-Bold" if bold else "Helvetica"
        c.setFillColor(HexColor(color))
        c.setFont(font, size)
        draw = {"center": c.drawCentredString, "left": c.drawString, "right": c.drawRightString}[align]
        draw(x * mm, height - y * mm, string)

    def line(x, y, x1, y1, color=RULE, weight=.55):
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(weight)
        c.line(x * mm, height - y * mm, x1 * mm, height - y1 * mm)

    def box(x, y, w, h, color, fill=True, r=0):
        c.setFillColor(HexColor(color))
        c.setStrokeColor(HexColor(color))
        c.roundRect(x*mm, height-(y+h)*mm, w*mm, h*mm, r*mm, stroke=not fill, fill=fill)

    def dot(x, y, radius, color, fill=True):
        c.setFillColor(HexColor(color))
        c.setStrokeColor(HexColor(color))
        c.circle(x*mm, height-y*mm, radius*mm, fill=fill, stroke=not fill)

    def page(n, title, subtitle):
        text(15, 15, "RESOWares   /   BOTAURUS-XQ", 10, TEAL, True)
        text(195, 15, "v0.1     /     PROTOTYPE REVIEW", 8.2, SLATE, True, "right")
        line(15, 19, 195, 19, TEAL, 1.3)
        text(15, 32, title, 22, INK, True)
        text(15, 40, subtitle, 10, SLATE)
        line(15, 280, 195, 280)
        text(15, 286, "XIAO or QT Py ESP32-S3   /   NiceRF LoRa2021F33-2G4", 8, SLATE)
        text(195, 286, f"ASSEMBLY     /     {n} OF 3", 8, TEAL, True, "right")

    def note(x, y, title, lines):
        text(x, y, title, 10.5, TEAL, True)
        for i, row in enumerate(lines):
            text(x, y+6.1+4.9*i, row, 9, INK)

    page(1, "Assembly and power", "Keep USB at the top in both views. Flip the board left to right to change sides.")
    for x, img, heading in [(15, "modules", "MODULES   /   F"), (69, "headers", "HEADERS   /   B")]:
        text(x + 25, 52, heading, 8.5, TEAL, True, "center")
        c.drawImage(str(images / (img + ".png")), (x-4)*mm, height-160*mm,
                    61*mm, 61*mm*2048/1436, mask="auto")
    note(126, 53, "1    Surface-mount parts", [
        "Fit U3, R1–R5, C1–C3 and J5 facing left.",
        "Print and reflow the 18 U2 edge pads",
        "empty. Keep the 13 mm ground square",
        "free of paste. Check U2 sits flat before",
        "hand soldering it with VCC at top left."])
    note(126, 86, "2    Check the connections", [
        "J5 uses the main 3.3 V I2C bus.",
        "R1 pulls NSS high at J1 pin 2.",
        "JP1 sits at the USB edge on the rear.",
        "Check continuity from J2 pin 1 to U2 VCC."])
    note(126, 119, "3    Align the headers", [
        "Fit two inner 1x7 female strips on F.",
        "Fit four 1x8 headers on B, long pins down.",
        "Trim other leads. Check for shorts before",
        "plugging U1 into its sockets with USB out."])
    note(126, 152, "4    Connect antennas", [
        "Verify the module uses its coax sockets.",
        "On F, sub-GHz is left and 2.4 GHz right.",
        "Connect the appropriate 50 ohm loads",
        "before enabling any radio transmission."])
    text(15, 60, "XIAO shown. QT Py uses the same sockets.", 8.7, SLATE)
    text(15, 164, "Rear map     -/-   JP1 on 5 V       -R-   R1 pulls NSS high", 9, TEAL, True)
    text(15, 170, "A long dash marks a direct link. See page 3 for U3 and the pull-ups.", 8.5)
    text(15, 179, "Mounting", 10.5, TEAL, True)
    text(38, 179, "Four 3.2 mm holes on 33 × 62 mm centres. Use M3 hardware with heads up to 6 mm.", 9)
    text(15, 192, "One rear jumper controls the 5 V connection", 14, INK, True)
    line(15, 196, 195, 196)
    note(15, 204, "JP1 closed   /   Default", [
        "USB feeds the radio. J2 and J3 pin 1",
        "are live. Do not attach a second supply.",
        "Allow for the full transmit load and check",
        "the voltage at U2 during radio bursts."])
    note(110, 204, "JP1 cut   /   Separate supplies", [
        "Power off. Cut the neck of JP1 towards",
        "the USB edge. Test it open. Use USB",
        "or BAT for U1 and regulated 5 V on J2 or J3",
        "for U2. Pin 1 is positive and pin 2 is ground."])
    box(15, 235, 180, 28, "#FAEFE8", r=1.5)
    text(19, 243, "QT Py ESP32-S3 needs a separate radio supply for full-power transmit.", 11, AMBER, True)
    text(19, 250, "Cut carrier JP1 and verify isolation first. The XIAO battery pads alone cannot supply 5 V to the radio.", 9.3)
    text(19, 256, "Power both modules before driving any logic signals. See Power.pdf for the radio pinout.", 9.3, INK, True)
    text(15, 272, "Module models are approximate. See the assembly notes for part sizes, pin functions and bench checks.", 8, SLATE)
    c.showPage()

    page(2, "Breadboard fit and pinout", "Use the board on standoffs or plug the four header strips into a breadboard with the screws removed.")
    text(15, 53, "01    Header placement", 11.5, TEAL, True)
    text(123, 53, "02    Full-size template", 11.5, TEAL, True)
    # Solderless breadboard. Positions count from the first occupied row.
    pitch, left, top = 3.22, 21.7, 66
    box(16.9, 62, 45.1, 72, SOFT, r=1.5)
    box(left+5*pitch, 62, 2*pitch, 72, "#D3E4E1")
    for i, letter in enumerate("ABCDEFGHIJ"):
        x = left + pitch * (i if i < 5 else i+2)
        text(x, 60, letter, 7.5, SLATE, True, "center")
        for j in range(21):
            y = top + j*pitch
            chosen = (j < 8 and letter in "BI") or (j >= 13 and letter in "AJ")
            dot(x, y, 1.28 if chosen else .53, (TEAL if j<8 else AMBER) if chosen else "#96B3B6")
            if chosen:
                dot(x, y, .49, "#FFFFFF")
    for row in [1,8,14,21]:
        text(64, top+(row-1)*pitch+.9, str(row), 7.5, TEAL if row<10 else AMBER, True)
    text(72, 67, "MCU   /   B and I", 9, TEAL, True)
    text(72, 73, "Positions 1 to 8", 8.5)
    text(72, 79, "Outer holes covered.", 8.5)
    text(72, 89, "Start counting at", 8.5, SLATE)
    text(72, 95, "the first MCU pin.", 8.5, SLATE)
    text(72, 101, "USB faces up.", 8.5, SLATE)
    text(72, 111, "Radio   /   A and J", 9, AMBER, True)
    text(72, 117, "Positions 14 to 21", 8.5)
    text(72, 123, "Use stacking pins", 8.5)
    text(72, 129, "for top access.", 8.5)
    text(15, 145, "J5    GND   /   3V3   /   SDA   /   SCL", 9.5, TEAL, True)
    text(15, 151, "Pin 1 is nearest USB. Qwiic uses the main I2C bus.", 8.6)
    text(15, 157, "Prewire low jumpers before inserting the carrier.", 8.7, SLATE)
    # Actual-size outline, measured from the lower left plot origin.
    x0, y0 = 119.0, 62
    text(x0+20, y0-3.2, "USB", 7.5, SLATE, True, "center")
    c.setLineWidth(.38)
    box(x0, y0, 40, 69, INK, False, 3.5)
    box(x0+13.5, y0+46.5, 13, 13, AMBER, False)
    for x, y, diameter in drilled:
        if diameter > .3:
            dot(x0+x, y0+69-y, diameter/2, AMBER if diameter == 3.2 else INK, False)
    for pin, (_, x, y) in pads.items():
        if pin.startswith("U2."):
            box(x0+x-1.5, y0+69-y-.8, 3, 1.6, "#A5B7BD", False)
    for j, t in enumerate(["40 x 69 mm", "2.54 mm pitch", "", "Row spans", "U1    15.24 mm", "J1/2  22.86 mm", "J3/4  27.94 mm", "", "M3 holes", "3.2 mm drill", "33 x 62 mm", "centre spacing"]):
        text(164, 69+j*5.2, t, 8, AMBER if j >= 8 else SLATE, j in (0,3,8))
    for pin, (_, x, y) in pads.items():
        sizes = {"R1":(1.4,1.025), "R2":(1.4,1.025), "R3":(1.4,1.025),
                 "R4":(1.4,1.025), "R5":(1.4,1.025), "U3":(.27,1.45), "C3":(1.45,1),
                 "C1":(1,1.45),"C2":(1.15,2.7),"J5":(1.55,.60)}
        ref = pin.split(".")[0]
        if ref in sizes:
            w,h = (1.8,1.2) if ".MP" in pin else sizes[ref]
            box(x0+x-w/2, y0+69-y-h/2,w,h, "#A5B7BD",False)
    line(125, 143, 175, 143, INK, .8)
    for x in range(125, 176, 10):
        line(x, 141, x, 144, INK)
    text(125, 150, "50 mm scale check", 9, TEAL, True)
    text(125, 156, "Print A4 at 100%. Disable scaling.", 8.6)
    line(15, 164, 195, 164)
    text(15, 174, "03    MCU headers   /   Pin 1 is nearest USB", 11.5, TEAL, True)
    for x, title, rows in [
        (15, "J1", [("D0 / 1","A0 / 18","IRQ / 18"),("D1 / 2","A1 / 17","NSS / 13"),("D2 / 3","A2 / 9","Free*"),
                    ("D3 / 4","A3 / 8","BUSY / 14"),("D4 / 5","SDA / 7","J5 SDA"),("D5 / 6","SCL / 6","J5 SCL"),("D6 / 43","TX / 5","UART TX"),("P2","P2","U3 pin 3")]),
        (109, "J2", [("5V","5V","Radio VCC"),("GND","GND","Ground"),("3V3","3V3","J5 supply"),
                     ("D10 / 9","MO / 35","MOSI / 15"),("D9 / 8","MI / 37","MISO / 16"),
                     ("D8 / 7","SCK / 36","SCK / 12"),("D7 / 44","RX / 16","UART RX"),("P3","P3","U3 pin 4")])]:
        for dx, header in [(0,title),(10,"XIAO / GPIO"),(34,"QT Py / GPIO"),(60,"USE / U2 PIN")]:
            text(x+dx, 184, header, 7.5, SLATE, True)
        for j, row in enumerate(rows):
            y = 192 + j*7
            line(x, y-5.4, x+86, y-5.4)
            for dx, item in zip([.5,10,34,60], [str(j+1), *row]):
                text(x+dx, y, item, 9, TEAL if dx == .5 else INK, dx == 10)
    text(15, 251, "3.3 V signals only", 10.5, TEAL, True)
    text(15, 258, "* Avoid driving XIAO D2 at reset. Set NSS high before SPI. Both UART pins are free.", 9)
    text(15, 264, "The QT Py onboard STEMMA QT connector uses a separate bus on GPIO41 (SDA) and GPIO40 (SCL).", 9)
    text(15, 270, "P2 and P3 are TCA9537 ports. They share the Qwiic bus at address 0x49.", 9)
    c.showPage()
    page(3, "Expander and pull-ups", "Reflow ten front SMT parts and pre-tin the 18 radio pads. Hand solder U2 later.")
    for x, img, heading in [(15,"bare-modules","Front   /   Solder lands"),(109,"expander","Front   /   MCU removed")]:
        text(x, 57, heading, 12, TEAL, True)
        c.saveState()
        frame = c.beginPath()
        frame.rect(x*mm, height-127*mm, 86*mm, 66*mm)
        c.clipPath(frame, stroke=0, fill=0)
        scale = 86*mm / 1090
        c.drawImage(str(images / (img + ".png")), (x+43)*mm-718*scale,
                    height-95*mm-(2048-528)*scale,1436*scale,2048*scale,mask="auto")
        c.restoreState()
    text(15, 138, "EXP    /    U3 TCA9537DGS     •     0x49 on the 3.3 V Qwiic bus", 11.5, TEAL, True)
    text(15, 146, "The triangle marks pin 1 at the lower left of U3. P0 goes to CE and P1 to RESET. C3 bypasses pin 10.", 9.5)
    text(15, 153, "C1 and C3 both read 0.1uF and use the same 100 nF 0805. C2 (47uF) is 47 µF, 16 V, 1210.", 9.5)
    line(15, 161, 195, 161)
    note(15, 171, "R1 and R5    /    100K    /    100 kOhm, 0805", [
        "R1 biases NSS high. R5 pulls up radio RESET.",
        "Set D1 / A1 high before initiating SPI.",
        "Each resistor draws about 33 microamps",
        "while its line is low. Scope RESET on release."])
    note(109, 171, "R2 to R4    /    4K7    /    4.7 kOhm, 0805", [
        "R2 biases SDA. R3 biases SCL. R4 holds",
        "the expander reset high. Pin 7 is unused.",
        "Start at 100 kHz. Check bus rise times with",
        "your Qwiic cables and accessories attached."])
    box(15, 208, 180, 55, "#EAF4F2", r=1.5)
    text(19, 218, "First power-up", 11, TEAL, True)
    for i,t in enumerate([
        "Keep P0 released to enable the radio. Pull P1 low for at least 100 microseconds, then release it.",
        "Wait for boot calibration and BUSY low before sending SPI commands. Check IRQ on D0 / A0.",
        "Use masked I2C register writes so the radio and spare P2 / P3 ports operate independently.",
        "Follow the shutdown sequence in assembly/README.md. Measure total sleep current on hardware."]):
        text(19, 227+8*i,t,9)
    c.showPage()
    c.save()


def overview(path, images):
    """One-page overview using full-size and detail views of the same KiCad renders."""
    w, h = 940, 694
    c = Canvas(str(path), pagesize=(w, h))
    c.setTitle("RESOWares Botaurus-XQ | Breadboard and power")
    c.setAuthor("RESOWares Botaurus-XQ")

    def label(x, y, txt, size=14, col=INK, bold=False, centre=False):
        c.setFillColor(HexColor(col))
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        (c.drawCentredString if centre else c.drawString)(x, h-y, txt)

    def line(x0, y0, x1, y1, col=RULE, weight=1):
        c.setStrokeColor(HexColor(col))
        c.setLineWidth(weight)
        c.line(x0, h-y0, x1, h-y1)

    def view(name, x, y, scale, cx, cy):
        c.drawImage(str(images / (name + ".png")), x-cx*scale, h-y-(2048-cy)*scale,
                    1436*scale, 2048*scale, mask="auto")

    label(30, 42, "RESOWares Botaurus-XQ", 27, INK, True)
    label(380, 42, "v0.1", 14, TEAL, True)
    label(682, 42, "40 × 69 mm   /   4 layers", 15, SLATE, True)
    line(30, 61, 910, 61, TEAL, 1.4)
    for x, name, heading in [(130, "modules", "Front   /   Modules"), (359, "headers", "Rear   /   Headers")]:
        label(x, 96, heading, 15, TEAL, True, True)
        view(name, x, 317, .19, 681, 1004)
    label(244, 544, "4 × M3   /   33 × 62 mm centres", 15, INK, True, True)
    label(244, 569, "3.2 mm unplated holes, 3.5 mm from the edges", 14, SLATE, False, True)
    label(244, 595, "J5   /   Qwiic   •   3.3 V from U1   •   R2 and R3 fitted", 13, TEAL, True, True)
    line(484, 86, 484, 605)
    label(510, 103, "One breadboard, four rows", 22, INK, True)
    label(510, 129, "Count from the first MCU pin, USB end up.", 14.5, SLATE)
    for x, y, name, pins, color in [(510,163,"MCU","B1-B8   /   I1-I8",TEAL),
                                    (714,163,"Radio","A14-A21   /   J14-J21",AMBER)]:
        label(x,y,name,14,color,True)
        label(x,y+24,pins,15,INK,True)
    label(510, 215, "The board covers A to J. Use stacking headers", 14, SLATE)
    label(510, 235, "for access from above or prewire low jumpers.", 14, SLATE)
    line(510, 253, 910, 253)
    label(510, 282, "Radio headers", 19, INK, True)
    label(510, 305, "Front view   /   Pin 1 nearest USB", 14, SLATE)
    for x, title, data in [(510,"J3   /   LEFT",["VCC (5 V)","GND","GND","GND","CE","GND","GND","GND"]),
                           (714,"J4   /   RIGHT",["IRQ","RESET","MISO","MOSI","BUSY","NSS","SCK","GND"])]:
        label(x, 335, title, 13, TEAL, True)
        label(x+141,335,"U2",12,SLATE,True)
        for i, name in enumerate(data):
            y = 360 + i*24
            line(x, y-17, x+173, y-17)
            label(x,y,str(i+1),13,SLATE)
            label(x+36,y,name,13.5,INK,True)
            label(x+142,y,str(i+1 if x==510 else 18-i),13,SLATE)
    label(510, 562, "EXP P0 controls CE. EXP P1 controls RESET.", 14, SLATE)
    label(510, 583, "Use the two coax sockets for antennas.", 14, SLATE)
    line(30, 618, 910, 618)
    label(30, 646, "JP1 closed", 15, TEAL, True)
    label(146, 646, "USB only within the host current limit. Never add another 5 V source with JP1 closed.", 15)
    label(30, 673, "JP1 cut", 15, AMBER, True)
    label(146, 673, "Use USB at U1 and 5 V at J2 or J3 for the radio. Use this mode for full power on QT Py.", 15)
    c.save()
