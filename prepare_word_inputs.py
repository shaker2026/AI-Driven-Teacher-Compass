"""Optional local helper: convert exact text samples into Word input files.

Requires python-docx in the prototype's environment.
Run from the extracted folder:
    python prepare_word_inputs.py
Outputs student_essays/TC001.docx through TC050.docx.
Does not run the diagnostic prototype or fabricate reading answers.
"""
from pathlib import Path
import re
from docx import Document

root = Path(__file__).resolve().parent
src = root / "blinded_essays"
dst = root / "student_essays"
if dst.exists() and any(dst.iterdir()):
    raise SystemExit("student_essays already contains files. Move them aside rather than overwriting.")
files = sorted(src.glob("TC*.txt"))
if len(files) != 50:
    raise SystemExit(f"Expected 50 essays, received {len(files)}.")
dst.mkdir(exist_ok=True)
for p in files:
    doc = Document()
    text = p.read_bytes().decode("utf-8")
    # Each source blank-line-delimited block becomes a Word paragraph.
    for block in re.split(r"(?:\r?\n[ \t]*){2,}", text):
        if block.strip():
            doc.add_paragraph(block)
    doc.core_properties.author = ""
    doc.core_properties.title = ""
    doc.core_properties.subject = ""
    doc.save(dst / (p.stem + ".docx"))
print(f"Prepared {len(files)} Word essay inputs in {dst}.")
