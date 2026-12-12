import pytest

from cv_match.extract import (
    MAX_FILE_BYTES,
    MAX_PDF_PAGES,
    MAX_UNPACKED_BYTES,
    FileRefused,
    extract_text,
)
from cv_match.models import MAX_CV_CHARS
from tests.files import blank_pdf, locked_pdf, pdf_of, word_of, zip_of
from tests.samples import MEERA


def refusal(data: bytes) -> tuple[int, str]:
    with pytest.raises(FileRefused) as caught:
        extract_text(data)
    return caught.value.status, caught.value.reason


def test_reads_a_pdf() -> None:
    text = extract_text(pdf_of(MEERA))

    assert "MEERA KAPOOR" in text
    assert "meera.kapoor@example.com" in text
    assert "Mar 2021 - Present" in text


def test_reads_a_word_file_with_a_table() -> None:
    text = extract_text(word_of("Asha Verma\nSkills", table=[["Python", "Docker"]]))

    assert text.split("\n") == ["Asha Verma", "Skills", "Python | Docker"]


def test_reads_plain_text_with_or_without_a_byte_order_mark() -> None:
    assert extract_text("Zoë Ågren".encode()) == "Zoë Ågren"
    assert extract_text(b"\xef\xbb\xbfAsha") == "Asha"


@pytest.mark.parametrize("data", [b"", b"   \n\t "])
def test_an_empty_file_is_refused(data: bytes) -> None:
    assert refusal(data) == (422, "The file is empty.")


def test_a_file_over_the_size_limit_is_refused() -> None:
    assert refusal(b"a" * (MAX_FILE_BYTES + 1)) == (413, "The file is larger than 2 MB.")


def test_a_file_with_too_much_text_is_refused() -> None:
    status, reason = refusal(b"a" * (MAX_CV_CHARS + 1))

    assert status == 413
    assert reason == "The file holds more text than the service reads."


def test_a_pdf_without_text_is_refused() -> None:
    status, reason = refusal(blank_pdf())

    assert status == 422
    assert reason.startswith("No text could be read")


def test_a_pdf_with_too_many_pages_is_refused() -> None:
    assert refusal(blank_pdf(MAX_PDF_PAGES + 1)) == (413, "The PDF has more than 50 pages.")


def test_a_password_protected_pdf_is_refused() -> None:
    assert refusal(locked_pdf(MEERA)) == (422, "The PDF is protected with a password.")


def test_a_damaged_pdf_is_refused() -> None:
    assert refusal(b"%PDF-1.7\nthis is not really a pdf") == (
        422,
        "The PDF could not be read. It may be damaged.",
    )


def test_an_old_word_file_is_refused_with_advice() -> None:
    status, reason = refusal(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 64)

    assert status == 415
    assert "Save the CV as .docx or PDF" in reason


@pytest.mark.parametrize(
    "data",
    [
        zip_of({"notes.txt": b"hello"}),
        b"PK\x03\x04 not a real archive",
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR",
        b"\xff\xfe\xfa bytes that are not text",
    ],
)
def test_other_kinds_of_file_are_refused(data: bytes) -> None:
    assert refusal(data) == (415, "This kind of file is not supported.")


def test_a_word_file_that_unpacks_to_a_huge_size_is_refused() -> None:
    bomb = zip_of(
        {
            "word/document.xml": b"<w:document/>",
            "word/padding.bin": b"\x00" * (MAX_UNPACKED_BYTES + 1),
        }
    )

    assert len(bomb) < MAX_FILE_BYTES
    assert refusal(bomb) == (413, "The Word file is too large once unpacked.")


def test_a_damaged_word_file_is_refused() -> None:
    assert refusal(zip_of({"word/document.xml": b"<broken"})) == (
        422,
        "The Word file could not be read. It may be damaged.",
    )
