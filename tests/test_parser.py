"""Unit tests for multi-format resume document extraction."""

import io
import zipfile
import zlib

import pytest

from analyzer.parser import ResumeParseError, extract_resume_text


def _build_minimal_docx(paragraphs: list[str]) -> bytes:
    body = "".join(
        f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("word/document.xml", xml)
    return buf.getvalue()


def _build_minimal_pdf(text_lines: list[str], compressed: bool = True) -> bytes:
    ops = ["BT", "/F1 12 Tf", "72 720 Td"]
    for idx, line in enumerate(text_lines):
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        if idx > 0:
            ops.append("0 -16 Td")
        ops.append(f"({escaped}) Tj")
    ops.append("ET")
    stream_bytes = "\n".join(ops).encode("latin-1")
    if compressed:
        payload = zlib.compress(stream_bytes)
        dict_str = f"<< /Length {len(payload)} /Filter /FlateDecode >>"
    else:
        payload = stream_bytes
        dict_str = f"<< /Length {len(payload)} >>"

    return (
        b"%PDF-1.4\n"
        b"1 0 obj\n" + dict_str.encode("ascii") + b"\nstream\n"
        + payload
        + b"\nendstream\nendobj\n%%EOF"
    )


def test_extract_txt_and_markdown():
    doc = extract_resume_text("resume.txt", b"Jane Doe\n- Built Python APIs\n")
    assert doc.word_count == 6
    assert "Jane Doe" in doc.text
    assert doc.method == "plain-text"


def test_extract_docx():
    data = _build_minimal_docx(["ALEX RIVERA", "Senior Software Engineer", "Built FastAPI services"])
    doc = extract_resume_text("cv.docx", data)
    assert doc.extension == ".docx"
    assert doc.method == "docx-xml"
    assert "ALEX RIVERA" in doc.text
    assert "Built FastAPI services" in doc.text


def test_extract_pdf_flate_and_uncompressed():
    lines = ["PRIYA NAIR", "Applied AI Engineer - Python PyTorch RAG"]
    compressed_pdf = _build_minimal_pdf(lines, compressed=True)
    doc = extract_resume_text("resume.pdf", compressed_pdf)
    assert "PRIYA NAIR" in doc.text
    assert "PyTorch" in doc.text

    raw_pdf = _build_minimal_pdf(lines, compressed=False)
    doc2 = extract_resume_text("resume.pdf", raw_pdf)
    assert "Applied AI Engineer" in doc2.text


def test_reject_unsupported_or_empty():
    with pytest.raises(ResumeParseError):
        extract_resume_text("resume.exe", b"binary")
    with pytest.raises(ResumeParseError):
        extract_resume_text("empty.txt", b"")
