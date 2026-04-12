# Create an A3 printable PDF focus chart using reportlab

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.pagesizes import A3
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet

# File path
file_path = "charts/basic_eye_focus_chart_A3.pdf"

# Document
doc = SimpleDocTemplate(file_path, pagesize=A3)
styles = getSampleStyleSheet()

elements = []

# Title
elements.append(Paragraph("20-20-20 Focus Chart", styles['Title']))
elements.append(Spacer(1, 20))

# Instructions
elements.append(Paragraph(
    "Place this chart approximately 6 metres away. Focus on the centre target during your 20-second break.",
    styles['Normal']
))
elements.append(Spacer(1, 40))

# Create a high-contrast grid target
size = 15
data = [[""] * size for _ in range(size)]

table = Table(data, colWidths=35, rowHeights=35)

style = TableStyle([])

center = size // 2

for i in range(size):
    for j in range(size):
        dist = (i - center)**2 + (j - center)**2
        
        if i == center and j == center:
            style.add('BACKGROUND', (j, i), (j, i), colors.black)
        elif dist < 10:
            style.add('BACKGROUND', (j, i), (j, i), colors.darkgrey)
        elif dist < 30:
            style.add('BACKGROUND', (j, i), (j, i), colors.lightgrey)
        else:
            style.add('BACKGROUND', (j, i), (j, i), colors.white)

style.add('GRID', (0, 0), (-1, -1), 0.3, colors.black)

table.setStyle(style)

elements.append(table)

# Build PDF
doc.build(elements)

file_path