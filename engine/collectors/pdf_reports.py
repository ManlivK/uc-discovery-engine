"""Company-lens documents (shareholder letters, annual reports, earnings-call transcripts) from PDFs the
owner downloads from UC's investor relations page. Chunked by section; always source_type='company_report'.

Section detection: a line is a heading if its font size is clearly larger than the document's body text
(>= 1.15 x median) and it is short. Documents without detectable headings fall back to one chunk per page.
Long sections are split into ~3,000-character chunks on paragraph boundaries.
"""

from __future__ import annotations

import re
import statistics
from collections import Counter
from datetime import datetime
from pathlib import Path

import duckdb

from engine.collectors.base import CollectResult, Item, save, stable_id, utcnow, window_start
from engine.config import AppConfig

SOURCE = "company_report"
MAX_CHUNK_CHARS = 3000

# UC's investor PDFs (Inter font) draw some punctuation with private-use glyphs, which text extraction otherwise
# drops or keeps as unreadable characters: "₹(144) Cr" (a loss) became "₹144 Cr", "9–10%" became "910%".
# Mapping inferred from context across the Q2 FY27 letter and transcript (2026-12-03); unknown private-use
# characters are counted and reported in the import details so a new mapping can be added.
PUA_MAP = {
    "": "(", "": ")",   # accounting negatives: ₹(144) Cr
    "": "~",                  # ~40%
    "": ":",                  # CIN: / 50:50
    "": "+",                  # +190 bps / Q2+Q3 / 90%+
    "": "-",                  # 9-10% / 6-10x / 50-55%
    "": "–",             # Oct 2017–Sep 2018 / ₹7,000–12,000 Cr
}
_PUA = re.compile(r"[-]")


def fix_glyphs(text: str, unknown: Counter | None = None) -> str:
    text = text.translate(str.maketrans(PUA_MAP))
    if unknown is not None:
        unknown.update(_PUA.findall(text))
    return text


def extract_lines(pdf_path: Path, unknown: Counter | None = None) -> list[tuple[int, str, float]]:
    """(page_number, text, font_size) per line, with private-use glyphs translated (see PUA_MAP)."""
    import pdfplumber

    lines: list[tuple[int, str, float]] = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for pno, page in enumerate(pdf.pages, start=1):
            for ln in page.extract_text_lines(return_chars=True) or []:
                text = fix_glyphs(ln.get("text") or "", unknown).strip()  # line text keeps the glyphs
                if not text:
                    continue
                sizes = [c.get("size", 0) for c in ln.get("chars", []) if c.get("size")]
                lines.append((pno, text, max(sizes) if sizes else 0.0))
    return lines


def chunk_sections(lines: list[tuple[int, str, float]]) -> list[dict]:
    if not lines:
        return []
    body = statistics.median(sz for _, _, sz in lines if sz) if any(sz for _, _, sz in lines) else 0
    is_heading = lambda t, sz: body and sz >= body * 1.15 and len(t) <= 100  # noqa: E731

    sections: list[dict] = []
    if any(is_heading(t, sz) for _, t, sz in lines):
        cur = {"title": "Preamble", "page_start": lines[0][0], "text": []}
        for pno, t, sz in lines:
            if is_heading(t, sz):
                if cur["text"]:
                    sections.append(cur)
                cur = {"title": t, "page_start": pno, "text": []}
            else:
                cur["text"].append(t)
        if cur["text"]:
            sections.append(cur)
    else:  # fallback: one section per page
        pages: dict[int, list[str]] = {}
        for pno, t, _ in lines:
            pages.setdefault(pno, []).append(t)
        sections = [{"title": f"Page {p}", "page_start": p, "text": ts} for p, ts in pages.items()]

    chunks = []
    for s in sections:
        buf: list[str] = []
        part = 1
        for t in s["text"]:
            if buf and sum(len(x) + 1 for x in buf) + len(t) > MAX_CHUNK_CHARS:
                chunks.append({"title": s["title"], "part": part, "page_start": s["page_start"], "text": "\n".join(buf)})
                buf, part = [], part + 1
            buf.append(t)
        if buf:
            chunks.append({"title": s["title"], "part": part, "page_start": s["page_start"], "text": "\n".join(buf)})
    return chunks


def import_pdf(
    con: duckdb.DuckDBPyConnection, cfg: AppConfig, pdf_path: Path | str, *, doc_date: datetime | None = None,
    lines: list[tuple[int, str, float]] | None = None,
) -> CollectResult:
    p = Path(pdf_path)
    unknown: Counter = Counter()
    chunks = chunk_sections(lines if lines is not None else extract_lines(p, unknown))
    # re-importing a file replaces its earlier chunks (chunking or glyph fixes may have changed)
    replaced = con.execute("SELECT COUNT(*) FROM items WHERE source = ? AND site = ?", [SOURCE, p.name]).fetchone()[0]
    con.execute("DELETE FROM items WHERE source = ? AND site = ?", [SOURCE, p.name])
    period = "current"
    if doc_date is not None and doc_date < window_start(cfg, "company_reports"):
        period = "historical"
    collected_at = utcnow()
    items = [
        Item(
            item_id=stable_id(SOURCE, f"{p.name}#{i}"), source=SOURCE, source_type="company_report",
            collected_at=collected_at, created_at=doc_date, text_raw=c["text"],
            title=f"{p.stem} | {c['title']}" + (f" (part {c['part']})" if c["part"] > 1 else ""),
            site=p.name, period=period, brand_mentioned=True, is_short=False, label_eligible=False, sample_method="all_sections",
        )
        for i, c in enumerate(chunks)
    ]
    result = CollectResult(
        source=SOURCE, method=f"pdf upload ({p.name})", fetched=len(chunks), items=items,
        details={"file": p.name, "doc_date": doc_date.date().isoformat() if doc_date else None,
                 "sections": len({c['title'] for c in chunks}), "chunks": len(chunks),
                 "note": "company-reported; analysed separately from customer voice",
                 "replaced_previous_chunks": replaced,
                 "unknown_private_glyphs": {hex(ord(k)): v for k, v in unknown.items()}},
    )
    return save(con, result, cfg)
