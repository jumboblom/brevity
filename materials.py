import json
import os
import re
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

TEXT_TYPES = {".txt", ".md", ".csv", ".tsv", ".json", ".log", ".xml", ".html"}


def library(data, course_id):
    if not re.fullmatch(r"[0-9a-f-]{1,40}", str(course_id)):
        raise ValueError("Invalid course ID.")
    return Path(data) / "materials" / str(course_id)


def extract_docx(source):
    paragraphs = []
    try:
        with ZipFile(source) as archive, archive.open("word/document.xml") as body:
            for _, paragraph in ElementTree.iterparse(body, events=("end",)):
                if paragraph.tag == WORD_NS + "p":
                    text = "".join(node.text or "" for node in paragraph.iter(WORD_NS + "t"))
                    if text:
                        paragraphs.append(text)
                    paragraph.clear()
    except (BadZipFile, KeyError, ElementTree.ParseError) as error:
        raise ValueError("Could not read the Word document.") from error
    return "\n".join(paragraphs)


def extract(source, suffix):
    if suffix in TEXT_TYPES:
        return source.read_text(encoding="utf-8-sig")
    if suffix == ".docx" and not shutil.which("textutil"):
        return extract_docx(source)
    if suffix == ".rtf" and not shutil.which("textutil"):
        raise ValueError("Save the RTF as plain text (.txt) first on this platform.")
    if suffix == ".pdf" and not shutil.which("pdftotext"):
        raise ValueError("Install Poppler (pdftotext) for PDF uploads, or upload the extracted text.")
    command = {
        ".pdf": ["pdftotext", "-layout", str(source), "-"],
        ".docx": ["textutil", "-convert", "txt", "-stdout", str(source)],
        ".rtf": ["textutil", "-convert", "txt", "-stdout", str(source)],
    }.get(suffix)
    if command is None:
        raise ValueError("Choose a PDF, Word (.docx), RTF, or text file.")
    try:
        result = subprocess.run(command, capture_output=True, timeout=180, check=True)
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError("Could not extract text from this file.") from error
    return result.stdout.decode("utf-8", errors="replace")


def add(folder, name, stream, remaining):
    name = Path(name).name
    suffix = Path(name).suffix.lower()
    folder.mkdir(parents=True, exist_ok=True)
    pending = Path(tempfile.mkdtemp(prefix=".upload-", dir=folder))
    try:
        source = pending / ("original" + suffix)
        with source.open("wb") as output:
            while remaining:
                chunk = stream.read(min(remaining, 1024 * 1024))
                if not chunk:
                    raise ValueError("Upload ended early.")
                output.write(chunk)
                remaining -= len(chunk)
        content = extract(source, suffix).strip()
        if not content:
            raise ValueError("No selectable text found. For a scanned PDF, upload a copy with OCR.")
        (pending / "text.txt").write_text(content, encoding="utf-8")
        identifier = uuid.uuid4().hex
        item = {"id": identifier, "name": name}
        (pending / "info.json").write_text(json.dumps(item), encoding="utf-8")
        os.rename(pending, folder / identifier)
        return item
    finally:
        if pending.exists():
            shutil.rmtree(pending)


def items(folder):
    return [json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(folder.glob("[0-9a-f]*/info.json"))]


def excerpts(folder, batch):
    # Rotate through all excerpts across question batches, keeping prompts bounded.
    sections = []
    for item in items(folder):
        path = folder / item["id"] / "text.txt"
        size = path.stat().st_size
        sections.append((item, path, (size + 8999) // 9000))
    total = sum(count for _, _, count in sections)
    if not total:
        return ""
    result = []
    for index in range(batch * 3, min(batch * 3 + 3, total)):
        for item, path, count in sections:
            if index < count:
                with path.open("rb") as source:
                    source.seek(index * 9000)
                    content = source.read(9000).decode("utf-8", errors="ignore")
                result.append(f"Source: {item['name']}\n{content}")
                break
            index -= count
    return "\n\n".join(result)


def batch_count(folder):
    chunks = sum(((folder / item["id"] / "text.txt").stat().st_size + 8999) // 9000
                 for item in items(folder))
    return max(1, (chunks + 2) // 3)
