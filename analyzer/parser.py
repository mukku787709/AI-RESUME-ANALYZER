"""Multi-format resume text extraction (PDF, DOCX, TXT, MD, RTF)."""

from __future__ import annotations

import io
import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
import zlib
from dataclasses import dataclass
from typing import Optional


class ResumeParseError(Exception):
    """Raised when a resume file cannot be parsed or contains no extractable text."""


@dataclass
class ExtractedDocument:
    """Extracted text and metadata from an uploaded resume file."""

    text: str
    filename: str
    extension: str
    method: str
    char_count: int
    word_count: int


SUPPORTED_EXTENSIONS = {".txt", ".md", ".markdown", ".docx", ".pdf", ".rtf"}


def normalize_extracted_text(text: str) -> str:
    """Normalize line endings and excessive blank lines while keeping bullet structure."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\x00", "")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    cleaned_lines: list[str] = []
    blank_streak = 0
    for line in lines:
        if not line:
            blank_streak += 1
            if blank_streak <= 1:
                cleaned_lines.append("")
        else:
            blank_streak = 0
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


def _extract_txt(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _extract_docx_xml_paragraphs(xml_bytes: bytes) -> list[str]:
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    root = ET.fromstring(xml_bytes)
    paragraphs: list[str] = []
    for p in root.findall(".//w:p", ns):
        parts: list[str] = []
        for elem in p.iter():
            tag = elem.tag.split("}")[-1]
            if tag == "t" and elem.text:
                parts.append(elem.text)
            elif tag == "tab":
                parts.append(" ")
            elif tag in ("br", "cr"):
                parts.append("\n")
        line = "".join(parts).strip()
        if line:
            paragraphs.append(line)
    return paragraphs


def _extract_docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = zf.namelist()
            if "word/document.xml" not in names:
                raise ResumeParseError("Invalid DOCX file: missing word/document.xml.")

            blocks: list[str] = []
            header_names = sorted(n for n in names if re.match(r"word/header\d*\.xml$", n))
            for h in header_names:
                blocks.extend(_extract_docx_xml_paragraphs(zf.read(h)))

            blocks.extend(_extract_docx_xml_paragraphs(zf.read("word/document.xml")))

            footer_names = sorted(n for n in names if re.match(r"word/footer\d*\.xml$", n))
            for f in footer_names:
                blocks.extend(_extract_docx_xml_paragraphs(zf.read(f)))

            return "\n".join(blocks)
    except zipfile.BadZipFile as exc:
        raise ResumeParseError("The uploaded .docx file appears corrupted.") from exc


def _decode_pdf_literal_string(raw: bytes) -> str:
    out = bytearray()
    i = 0
    n = len(raw)
    escapes = {
        ord("n"): ord("\n"),
        ord("r"): ord("\r"),
        ord("t"): ord("\t"),
        ord("b"): ord("\b"),
        ord("f"): ord("\f"),
        ord("("): ord("("),
        ord(")"): ord(")"),
        ord("\\"): ord("\\"),
    }
    while i < n:
        ch = raw[i]
        if ch == ord("\\") and i + 1 < n:
            nxt = raw[i + 1]
            if nxt in escapes:
                out.append(escapes[nxt])
                i += 2
                continue
            if nxt in (ord("\n"), ord("\r")):
                i += 2
                if nxt == ord("\r") and i < n and raw[i] == ord("\n"):
                    i += 1
                continue
            if ord("0") <= nxt <= ord("7"):
                oct_digits = bytes([nxt])
                j = i + 2
                while j < n and len(oct_digits) < 3 and ord("0") <= raw[j] <= ord("7"):
                    oct_digits += bytes([raw[j]])
                    j += 1
                out.append(int(oct_digits, 8) & 0xFF)
                i = j
                continue
        out.append(ch)
        i += 1
    if out.startswith(b"\xfe\xff"):
        return out[2:].decode("utf-16-be", errors="ignore")
    return out.decode("latin-1", errors="ignore")


def _decode_pdf_hex_string(hex_bytes: bytes) -> str:
    cleaned = re.sub(rb"\s+", b"", hex_bytes)
    if len(cleaned) % 2 == 1:
        cleaned += b"0"
    try:
        raw = bytes.fromhex(cleaned.decode("ascii"))
    except ValueError:
        return ""
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be", errors="ignore")
    # Heuristic for UTF-16BE without BOM (common in PDF CID fonts)
    if len(raw) >= 2 and raw[0] == 0 and any(raw[1::2]):
        return raw.decode("utf-16-be", errors="ignore")
    return raw.decode("latin-1", errors="ignore")


def _extract_text_from_pdf_content_stream(stream: bytes) -> list[str]:
    lines: list[str] = []
    # Match BT ... ET text blocks
    for bt_match in re.finditer(rb"BT\b(.*?)\bET", stream, flags=re.DOTALL):
        block = bt_match.group(1)
        block_tokens: list[str] = []
        i = 0
        n = len(block)
        while i < n:
            ch = block[i]
            if ch == ord("("):
                depth = 1
                j = i + 1
                while j < n and depth > 0:
                    if block[j] == ord("\\"):
                        j += 2
                        continue
                    if block[j] == ord("("):
                        depth += 1
                    elif block[j] == ord(")"):
                        depth -= 1
                    j += 1
                literal = block[i + 1 : j - 1]
                block_tokens.append(_decode_pdf_literal_string(literal))
                i = j
                continue
            if ch == ord("<") and i + 1 < n and block[i + 1] != ord("<"):
                j = block.find(b">", i + 1)
                if j != -1:
                    block_tokens.append(_decode_pdf_hex_string(block[i + 1 : j]))
                    i = j + 1
                    continue
            # Line break operators in PDF content streams
            if block[i : i + 2] in (b"T*", b"Td", b"TD"):
                if block_tokens:
                    text_line = "".join(block_tokens).strip()
                    if text_line:
                        lines.append(text_line)
                    block_tokens.clear()
                i += 2
                continue
            i += 1
        if block_tokens:
            text_line = "".join(block_tokens).strip()
            if text_line:
                lines.append(text_line)
    return lines


def _extract_pdf_pure_python(data: bytes) -> str:
    all_lines: list[str] = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\n?endstream", data, flags=re.DOTALL):
        raw_stream = match.group(1)
        header_start = max(0, match.start() - 256)
        dict_slice = data[header_start : match.start()]
        content = raw_stream
        if b"/FlateDecode" in dict_slice:
            try:
                content = zlib.decompress(raw_stream)
            except zlib.error:
                continue
        if b"BT" in content and b"ET" in content:
            all_lines.extend(_extract_text_from_pdf_content_stream(content))
    return "\n".join(all_lines)


def _extract_pdf_with_pdfkit_swift(data: bytes) -> Optional[str]:
    if not shutil.which("swift"):
        return None
    swift_code = (
        "import Foundation\n"
        "import PDFKit\n"
        "let args = CommandLine.arguments\n"
        "guard args.count > 1 else { exit(1) }\n"
        "let url = URL(fileURLWithPath: args[1])\n"
        "guard let doc = PDFDocument(url: url) else { exit(2) }\n"
        "var out = \"\"\n"
        "for i in 0..<doc.pageCount {\n"
        "  if let s = doc.page(at: i)?.string { out += s + \"\\n\" }\n"
        "}\n"
        "print(out)\n"
    )
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tf:
            tf.write(data)
            tmp_path = tf.name
        proc = subprocess.run(
            ["swift", "-", tmp_path],
            input=swift_code,
            text=True,
            capture_output=True,
            timeout=15,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout
    except Exception:
        return None
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)
    return None


def _extract_pdf(data: bytes) -> tuple[str, str]:
    # 1. Prefer pypdf if installed
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(io.BytesIO(data))
        pages = [page.extract_text() or "" for page in reader.pages]
        joined = "\n".join(pages).strip()
        if joined:
            return joined, "pypdf"
    except ImportError:
        pass
    except Exception:
        pass

    # 2. Pure-Python content stream fallback
    pure_text = _extract_pdf_pure_python(data).strip()
    if len(pure_text) >= 20:
        return pure_text, "python-pdf-stream"

    # 3. macOS PDFKit fallback via swift if available
    swift_text = _extract_pdf_with_pdfkit_swift(data)
    if swift_text and swift_text.strip():
        return swift_text, "macos-pdfkit"

    if pure_text:
        return pure_text, "python-pdf-stream"

    raise ResumeParseError(
        "Could not extract text from this PDF. It may be a scanned image PDF or use "
        "custom font encoding. Install 'pypdf' (pip install pypdf) or paste the resume text directly."
    )


def _extract_rtf(data: bytes) -> tuple[str, str]:
    if shutil.which("textutil"):
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".rtf", delete=False) as tf:
                tf.write(data)
                tmp_path = tf.name
            proc = subprocess.run(
                ["textutil", "-convert", "txt", "-stdout", tmp_path],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return proc.stdout, "macos-textutil"
        except Exception:
            pass
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)

    # Simple RTF fallback stripping control words
    raw = _extract_txt(data)
    text = re.sub(r"\\[a-zA-Z]+-?\d* ?", "", raw)
    text = re.sub(r"[{}]", "", text)
    return text, "rtf-regex"


def extract_resume_text(filename: str, data: bytes) -> ExtractedDocument:
    """Extract normalized plain text from resume bytes based on filename extension."""
    if not data:
        raise ResumeParseError("Uploaded file is empty.")

    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ResumeParseError(f"Unsupported file format '{ext or 'unknown'}'. Supported formats: {supported}.")

    if ext in {".txt", ".md", ".markdown"}:
        raw_text = _extract_txt(data)
        method = "plain-text"
    elif ext == ".docx":
        raw_text = _extract_docx(data)
        method = "docx-xml"
    elif ext == ".pdf":
        raw_text, method = _extract_pdf(data)
    elif ext == ".rtf":
        raw_text, method = _extract_rtf(data)
    else:
        raise ResumeParseError(f"Unsupported file extension: {ext}")

    normalized = normalize_extracted_text(raw_text)
    if not normalized:
        raise ResumeParseError("No readable text was found in the uploaded document.")

    words = re.findall(r"\S+", normalized)
    return ExtractedDocument(
        text=normalized,
        filename=filename or f"resume{ext}",
        extension=ext,
        method=method,
        char_count=len(normalized),
        word_count=len(words),
    )
