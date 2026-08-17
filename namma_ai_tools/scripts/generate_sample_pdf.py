from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import os

def make_sample(path):
    c = canvas.Canvas(path, pagesize=letter)
    width, height = letter
    text = c.beginText(40, height - 40)
    sample_lines = [
        "Chapter 1: Photosynthesis",
        "Photosynthesis is the process by which green plants use sunlight to synthesize foods from carbon dioxide and water.",
        "It generally involves the green pigment chlorophyll and generates oxygen as a byproduct.",
        "Key steps include light absorption, electron transport, and carbon fixation.",
        "Plants have adaptations like stomata to exchange gases and chloroplasts to house the reactions.",
    ]
    for line in sample_lines:
        text.textLine(line)
    c.drawText(text)
    c.showPage()
    c.save()

if __name__ == '__main__':
    here = os.path.dirname(os.path.dirname(__file__))
    out = os.path.join(here, 'sample.pdf')
    make_sample(out)
    print(f"Wrote sample PDF to: {out}")
