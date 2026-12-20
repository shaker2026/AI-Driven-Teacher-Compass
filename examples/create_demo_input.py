"""Generate an original synthetic fixture, not student data."""
from pathlib import Path
from docx import Document

out = Path("demo_inputs")
out.mkdir(exist_ok=False)
for i in range(1, 51):
    doc = Document()
    doc.add_paragraph("Our school garden helps us learn about plants. "
                      "Each student brings a small watering can. "
                      "We measure the leaves every Friday.")
    doc.add_paragraph("However, the garden need more sunlight. "
                      "The students plans to move the pots next week.")
    doc.core_properties.author = ""
    doc.save(out / f"TC{i:03d}.docx")
print("Created 50 synthetic fixtures; use --limit 1 for the smoke test.")
