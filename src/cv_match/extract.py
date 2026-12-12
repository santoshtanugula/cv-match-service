"""Turn an uploaded CV file into plain text.

The file is handled in memory only. The kind of file is worked out from its
content, not from its name or from what the sender says it is.
"""

import io
import zipfile

from docx import Document
from pypdf import PdfReader

from cv_match.models import MAX_CV_CHARS

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_PDF_PAGES = 50
# A Word file is a zip archive. A small archive can unpack to a huge size, so
# the unpacked size is checked before anything is read.
MAX_UNPACKED_BYTES = 20 * 1024 * 1024

_PDF_START = b"%PDF-"
_ZIP_START = b"PK\x03\x04"
_OLD_WORD_START = b"\xd0\xcf\x11\xe0"


class FileRefused(Exception):
    """The file cannot be read as a CV. `status` is the HTTP status to answer with."""

    def __init__(self, status: int, reason: str) -> None:
        super().__init__(reason)
        self.status = status
        self.reason = reason


def extract_text(data: bytes) -> str:
    """Return the text of a PDF, a Word document or a plain text file."""
    if not data.strip():
        raise FileRefused(422, "The file is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise FileRefused(413, "The file is larger than 2 MB.")

    if data.startswith(_PDF_START):
        text = _pdf_text(data)
    elif data.startswith(_ZIP_START):
        text = _word_text(data)
    elif data.startswith(_OLD_WORD_START):
        raise FileRefused(
            415, "Old Word files (.doc) are not supported. Save the CV as .docx or PDF."
        )
    else:
        text = _plain_text(data)

    if not text.strip():
        raise FileRefused(
            422, "No text could be read from the file. It may be a scan or a picture."
        )
    if len(text) > MAX_CV_CHARS:
        raise FileRefused(413, "The file holds more text than the service reads.")
    return text


def _pdf_text(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise FileRefused(422, "The PDF is protected with a password.")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise FileRefused(413, f"The PDF has more than {MAX_PDF_PAGES} pages.")
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except FileRefused:
        raise
    except Exception as error:
        # pypdf raises many kinds of error on damaged files; none of them
        # should take the service down or reach the sender in raw form.
        raise FileRefused(422, "The PDF could not be read. It may be damaged.") from error


def _word_text(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = set(archive.namelist())
            unpacked = sum(entry.file_size for entry in archive.infolist())
    except zipfile.BadZipFile as error:
        raise FileRefused(415, "This kind of file is not supported.") from error
    if "word/document.xml" not in names:
        raise FileRefused(415, "This kind of file is not supported.")
    if unpacked > MAX_UNPACKED_BYTES:
        raise FileRefused(413, "The Word file is too large once unpacked.")

    try:
        document = Document(io.BytesIO(data))
        lines = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                lines.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(lines)
    except Exception as error:
        raise FileRefused(422, "The Word file could not be read. It may be damaged.") from error


def _plain_text(data: bytes) -> str:
    if b"\x00" in data:
        raise FileRefused(415, "This kind of file is not supported.")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise FileRefused(415, "This kind of file is not supported.") from error
