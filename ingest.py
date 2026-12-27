"""PDFs -> cleaned, section-aware, deduplicated chunks (chunks.jsonl).
Run from backend/:  python ingest.py data chunks.jsonl
"""
import json, re, sys
from pathlib import Path
import pymupdf

SECTION = re.compile(r"^Section ([\w.-]+):\s*(.*)")
FAQ = re.compile(r"^Q(\d{3}):")
MAX_CHARS = 900

def clean(s):
    s = s.replace("■", "₹").replace("**", "").replace("`", "")
    s = re.sub(r"\bI(?=\d)", "₹", s)         # PyMuPDF reads the rupee glyph as "I"
    return re.sub(r"[ \t]+", " ", s).strip()

DATA_CELL = re.compile(r"^(₹|[A-Z]+(-[A-Z]+)+-\d)")

def page_lines(page, headers):
    """Text lines and table rows of one page, in reading order."""
    items, boxes = [], []
    for table in page.find_tables().tables:
        rows = [[clean((c or "").replace("\n", " ")) for c in r] for r in table.extract()]
        box = pymupdf.Rect(table.bbox)
        boxes.append(box)
        # A table continued from the previous page has no header row of its own.
        if any(DATA_CELL.match(c) for c in rows[0]) and len(rows[0]) in headers:
            head, body = headers[len(rows[0])], rows
        else:
            head, body = rows[0], rows[1:]
            headers[len(head)] = head
        for i, row in enumerate(body):
            text = "; ".join(f"{h}: {v}" for h, v in zip(head, row))
            items.append((box.y0, i, text))
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            r = pymupdf.Rect(line["bbox"])
            if any(b.contains((r.tl + r.br) / 2) for b in boxes):
                continue
            text = clean("".join(s["text"] for s in line["spans"]))
            if text:
                items.append((r.y0, 0, text))
    return [t for _, _, t in sorted(items, key=lambda x: (x[0], x[1]))]

def blocks(path):
    """Yield one block per section or FAQ entry."""
    cur, headers = None, {}
    with pymupdf.open(path) as doc:
        for number, page in enumerate(doc, start=1):
            for line in page_lines(page, headers):
                sec, faq = SECTION.match(line), FAQ.match(line)
                if sec or faq:
                    if cur:
                        yield cur
                    if sec:
                        section = f"Section {sec[1]}: {sec[2]}"
                    cur = {"source": path.name, "page": number, "section": section,
                           "type": "faq" if faq else "section", "lines": [line]}
                elif cur:
                    cur["lines"].append(line)
    if cur:
        yield cur

def faq_text(lines):
    text = " ".join(lines)
    clause = re.search(r"Clause ([A-Z-]+\d+)", text)
    text = text.split("[Reference")[0]          # drops clause tag and boilerplate bullets
    text = re.sub(r"^Q\d{3}:\s*|\([^()]*(case|query|inquiry) \d+\)", "", text)
    return " ".join(text.split()), clause[1] if clause else None

def dedupe_key(text):
    """Ignore only running IDs, never amounts or rates."""
    text = re.sub(r"\b(Section|Standards?|Guideline|Rule|Protocol|Clause) \d+(\.\d+)?:?", r"\1", text)
    text = re.sub(r"\b([A-Z]{2,}(?:-[A-Z]+)+)-\d+\b", r"\1", text)
    return " ".join(text.lower().split())

def split(lines):
    """Split a long section on line boundaries, repeating its heading."""
    part = [lines[0]]
    for line in lines[1:]:
        if len("\n".join(part)) + len(line) > MAX_CHARS and len(part) > 1:
            yield "\n".join(part)
            part = [lines[0]]
        part.append(line)
    yield "\n".join(part)

def build(folder):
    chunks, seen = [], {}
    for path in sorted(Path(folder).glob("*.pdf")):
        for b in blocks(path):
            lines, clause = b.pop("lines"), None
            if b["type"] == "faq":
                text, clause = faq_text(lines)
                texts = [text]
            else:
                texts = split(lines)
            for text in texts:
                key = (path.name, dedupe_key(text))
                if key in seen:
                    seen[key]["copies"] += 1
                    continue
                seen[key] = chunk = {**b, "clause": clause, "copies": 1, "text": text}
                chunks.append(chunk)
    return chunks

if __name__ == "__main__":
    folder, out = (sys.argv[1:] + ["data", "chunks.jsonl"][len(sys.argv[1:]):])[:2]
    chunks = build(folder)
    with open(out, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(len(chunks), "unique chunks written to", out)
