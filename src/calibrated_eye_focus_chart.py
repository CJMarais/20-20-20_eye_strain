from math import pi, sin, cos, tan
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A3
from reportlab.lib.units import mm
from reportlab.lib import colors

# Calibrated assumptions for the user's setup
DISTANCE_M = 6.0  # ~20 ft
PAGE_W, PAGE_H = A3
OUT = Path("charts\calibrated_eye_focus_chart_A3_6m.pdf")

def angle_to_mm(angle_deg: float, distance_m: float = DISTANCE_M) -> float:
    """Convert visual angle in degrees to target size in mm at the given viewing distance."""
    return 1000 * distance_m * tan(pi * angle_deg / 180)

def mm_to_pt(x_mm: float) -> float:
    return x_mm * mm

c = canvas.Canvas(str(OUT), pagesize=A3)

# Background
c.setFillColor(colors.white)
c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

# Title block
left = 20 * mm
top = PAGE_H - 18 * mm
c.setFillColor(colors.black)
c.setFont("Helvetica-Bold", 20)
c.drawString(left, top, "20-20-20 Calibrated Focus Chart")
c.setFont("Helvetica", 10)
c.drawString(left, top - 12, "Calibrated for approximately 6.0 m viewing distance on A3.")
c.drawString(left, top - 25, "Use during the 20-second relief phase: fix centre, relax, then scan outward.")

# Main chart center
cx = PAGE_W / 2
cy = PAGE_H / 2 + 10 * mm

# Angular calibration choices
# 1 degree at 6m ~= 104.7 mm
ring_angles_deg = [5/60, 10/60, 20/60, 40/60, 1.0]  # 5', 10', 20', 40', 1°
ring_radii_mm = [angle_to_mm(a) / 2 for a in ring_angles_deg]

# Outer relaxation and guide rings
outer_radii_mm = [60, 90, 120, 150]

# Draw outer guide rings
c.setStrokeColor(colors.HexColor("#888888"))
for r_mm in outer_radii_mm:
    c.circle(cx, cy, mm_to_pt(r_mm), stroke=1, fill=0)

# Draw calibrated rings with stronger contrast
ring_colors = [
    colors.black,
    colors.HexColor("#444444"),
    colors.black,
    colors.HexColor("#666666"),
    colors.black,
]
for r_mm, col in zip(ring_radii_mm, ring_colors):
    c.setStrokeColor(col)
    c.setLineWidth(1.2)
    c.circle(cx, cy, mm_to_pt(r_mm), stroke=1, fill=0)

# Central fixation dot and bullseye
dot_diameter_mm = angle_to_mm(5/60)  # 5 arcmin dot
dot_radius_pt = mm_to_pt(dot_diameter_mm / 2)
c.setFillColor(colors.black)
c.circle(cx, cy, dot_radius_pt, stroke=0, fill=1)

# Siemens star
star_radius_mm = 55
num_lines = 48
c.setStrokeColor(colors.black)
c.setLineWidth(0.8)
for i in range(num_lines):
    a = 2 * pi * i / num_lines
    x = cx + mm_to_pt(star_radius_mm) * cos(a)
    y = cy + mm_to_pt(star_radius_mm) * sin(a)
    c.line(cx, cy, x, y)

# Astigmatism guide spokes at 45-degree increments, slightly heavier
c.setStrokeColor(colors.HexColor("#222222"))
c.setLineWidth(1.5)
for deg in [0, 45, 90, 135]:
    a = pi * deg / 180
    x1 = cx - mm_to_pt(165) * cos(a)
    y1 = cy - mm_to_pt(165) * sin(a)
    x2 = cx + mm_to_pt(165) * cos(a)
    y2 = cy + mm_to_pt(165) * sin(a)
    c.line(x1, y1, x2, y2)

# Four off-axis micro-targets to encourage soft refocusing
offset_mm = 95
target_radii_mm = [3, 7, 12]
for sx, sy in [(1,1), (-1,1), (1,-1), (-1,-1)]:
    tx = cx + mm_to_pt(sx * offset_mm)
    ty = cy + mm_to_pt(sy * offset_mm)
    c.setStrokeColor(colors.black)
    for rr in target_radii_mm:
        c.circle(tx, ty, mm_to_pt(rr), stroke=1, fill=0)
    c.setFillColor(colors.black)
    c.circle(tx, ty, mm_to_pt(1.2), stroke=0, fill=1)

# Small alignment ticks at cardinal directions
tick_r_mm = 170
tick_len_mm = 8
c.setLineWidth(1.2)
for a in [0, pi/2, pi, 3*pi/2]:
    x = cx + mm_to_pt(tick_r_mm) * cos(a)
    y = cy + mm_to_pt(tick_r_mm) * sin(a)
    dx = mm_to_pt(tick_len_mm) * cos(a)
    dy = mm_to_pt(tick_len_mm) * sin(a)
    c.line(x - dx, y - dy, x + dx, y + dy)

# Footer usage box
box_x = 20 * mm
box_y = 18 * mm
box_w = PAGE_W - 40 * mm
box_h = 32 * mm
c.setStrokeColor(colors.black)
c.setLineWidth(0.8)
c.rect(box_x, box_y, box_w, box_h, stroke=1, fill=0)

c.setFont("Helvetica-Bold", 10)
c.drawString(box_x + 6 * mm, box_y + 22 * mm, "Recommended use")
c.setFont("Helvetica", 9)
lines = [
    "1. Mount at eye level on the plain wall, approximately 6.0 m from your screen.",
    "2. During the 20-second break, focus on the centre dot for 2-3 s, then soften focus and scan outward.",
    "3. If one spoke direction looks consistently darker or sharper than the others, rotate your attention gently rather than straining.",
]
for i, line in enumerate(lines):
    c.drawString(box_x + 6 * mm, box_y + (15 - i * 6) * mm / 2, line)

# Calibration note on right
c.setFont("Helvetica", 8)
c.drawRightString(PAGE_W - 20 * mm, 18 * mm,
                  f"Calibration basis: 1° at 6.0 m ≈ {angle_to_mm(1.0):.1f} mm on target")

c.showPage()
c.save()

print(str(OUT))
