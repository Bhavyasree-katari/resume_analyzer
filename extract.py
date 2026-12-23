import pdfplumber
from docx import Document

def extract_text(path):
    name = path.lower()

    if name.endswith(".pdf"):
        with pdfplumber.open(path) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
        return "\n".join(pages)

    if name.endswith(".docx"):
        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs)

    raise ValueError("PDF or DOCX file matrame upload cheyandi")

if __name__ == "__main__":
    print(extract_text("resume.pdf"))