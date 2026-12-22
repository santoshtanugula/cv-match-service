import time
from datetime import date

import pytest

from cv_match.models import MAX_CV_CHARS
from cv_match.parse import (
    clean_text,
    find_email,
    find_links,
    find_name,
    find_phone,
    find_roles,
    heading_kind,
    parse_cv,
    split_sections,
)
from tests.samples import MEERA, NO_HEADINGS

TODAY = date(2026, 12, 12)


def test_reads_every_part_of_a_complete_cv() -> None:
    cv = parse_cv(MEERA, today=TODAY)

    assert cv.name == "Meera Kapoor"
    assert cv.email == "meera.kapoor@example.com"
    assert cv.phone == "+919820012345"
    assert cv.links.linkedin == "https://linkedin.com/in/meera-kapoor-example"
    assert cv.links.github == "https://github.com/meerak-example"
    assert cv.links.other == ["https://meera.example.com"]
    assert cv.summary == "Full-stack engineer who builds internal tools for operations teams."
    assert [section.kind for section in cv.sections] == [
        "summary",
        "experience",
        "education",
        "skills",
    ]
    assert cv.warnings == []


def test_counts_only_the_dated_roles_in_the_experience_section() -> None:
    cv = parse_cv(MEERA, today=TODAY)

    assert [(role.start, role.end, role.months) for role in cv.roles] == [
        ("2021-03", None, 70),
        ("2018-06", "2021-02", 33),
    ]
    # The four years of education are not work experience.
    assert cv.years_of_experience == 8.6


def test_finds_skills_wherever_they_are_written() -> None:
    cv = parse_cv(MEERA, today=TODAY)

    assert cv.skills == [
        "AWS",
        "Docker",
        "FastAPI",
        "GitHub Actions",
        "Go",
        "Node.js",
        "PostgreSQL",
        "Python",
        "React",
        "REST APIs",
        "SQL",
        "TypeScript",
    ]


def test_a_cv_without_headings_gets_warnings_instead_of_guesses() -> None:
    cv = parse_cv(NO_HEADINGS, today=TODAY)

    assert cv.name == "Arjun Rao"
    assert cv.email == "arjun.rao@example.org"
    assert cv.phone is None
    assert cv.roles == []
    assert cv.years_of_experience is None
    assert cv.skills == ["Java", "Spring Boot"]
    assert cv.warnings == [
        "No phone number was found at the top of the CV.",
        "No work experience section was found, so years of experience were not counted.",
    ]


def test_dates_lower_down_are_not_taken_for_a_phone_number() -> None:
    cv = parse_cv("Asha Verma\n\nExperience\nEngineer\n2019-03 - 2022-01", today=TODAY)

    assert cv.phone is None
    assert [role.months for role in cv.roles] == [35]


def test_an_empty_looking_cv_warns_about_everything() -> None:
    cv = parse_cv("nothing useful here", today=TODAY)

    assert cv.name is None
    assert len(cv.warnings) == 5


def test_clean_text_tidies_spacing() -> None:
    assert clean_text("a\r\nb c\t d  \n\n\n\ne\n") == "a\nb c  d\n\ne"


@pytest.mark.parametrize(
    ("line", "kind"),
    [
        ("Experience", "experience"),
        ("WORK EXPERIENCE:", "experience"),
        ("## Technical Skills", "skills"),
        ("Education & Training", "education"),
        ("  Profile  ", "summary"),
        ("Experienced engineer", None),
        ("I have experience with many tools and I list them all on this long line", None),
    ],
)
def test_heading_kind(line: str, kind: str | None) -> None:
    assert heading_kind(line) == kind


def test_split_sections_keeps_the_top_and_each_section_apart() -> None:
    top, sections = split_sections("Name\nmail\n\nSkills\nPython\n\nEducation\nB.Sc")

    assert top == "Name\nmail"
    assert [(s.kind, s.title, s.text) for s in sections] == [
        ("skills", "Skills", "Python"),
        ("education", "Education", "B.Sc"),
    ]


@pytest.mark.parametrize(
    ("text", "email"),
    [
        ("Write to Asha.Verma+jobs@Example.co.in.", "asha.verma+jobs@example.co.in"),
        ("no address here", None),
        ("not@valid", None),
    ],
)
def test_find_email(text: str, email: str | None) -> None:
    assert find_email(text) == email


@pytest.mark.parametrize(
    ("top", "phone"),
    [
        ("+91 98200 12345", "+919820012345"),
        ("(415) 555-0132", "4155550132"),
        ("Phone: 020 7946 0958.", "02079460958"),
        ("Born 1990, moved 2015", None),
        ("2019 - 2022", None),
        ("12345", None),
    ],
)
def test_find_phone(top: str, phone: str | None) -> None:
    assert find_phone(top) == phone


def test_find_links_adds_https_and_drops_repeats() -> None:
    links = find_links(
        "www.linkedin.com/in/asha-v, GitHub: https://github.com/asha-v/notes. "
        "Site: www.asha.example.com and https://www.asha.example.com/"
    )

    assert links.linkedin == "https://www.linkedin.com/in/asha-v"
    assert links.github == "https://github.com/asha-v/notes"
    assert links.other == ["https://www.asha.example.com"]


@pytest.mark.parametrize(
    ("top", "name"),
    [
        ("Asha Verma\nasha@example.com", "Asha Verma"),
        ("Curriculum Vitae\nJEAN-LUC O'NEIL", "Jean-Luc O'Neil"),
        ("Dr. Zoë M. Ågren", "Dr. Zoë M. Ågren"),
        ("asha@example.com\n+91 98200 12345", None),
        ("Senior engineer with 10 years of experience in retail", None),
        ("Asha", None),
        ("Maria de la Cruz", "Maria de la Cruz"),
        ("Siobh\u00e1n O\u2019Brien", "Siobh\u00e1n O\u2019Brien"),
        ("open to new roles", None),
    ],
)
def test_find_name(top: str, name: str | None) -> None:
    assert find_name(top) == name


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Jan 2019 - Mar 2019", [("2019-01", "2019-03", 3)]),
        ("January 2019 – March 2019", [("2019-01", "2019-03", 3)]),
        ("Sept. 2020 to Dec 2020", [("2020-09", "2020-12", 4)]),
        ("03/2019 — 05/2019", [("2019-03", "2019-05", 3)]),
        ("2019-03 - 2019-05", [("2019-03", "2019-05", 3)]),
        # Years only: the last year is left out.
        ("2019 - 2022", [("2019-01", "2021-12", 36)]),
        ("2019-2022", [("2019-01", "2021-12", 36)]),
        ("2020 - 2020", [("2020-01", "2020-01", 1)]),
        ("Nov 2026 - Present", [("2026-11", None, 2)]),
        ("2025 until now", [("2025-01", None, 24)]),
        # An end date in the future is counted up to this month only.
        ("Jan 2026 - Jun 2027", [("2026-01", "2026-12", 12)]),
        # Not a period of work.
        ("Mar 2022 - Jan 2021", []),
        ("Jan 2031 - Present", []),
        ("1800 - 1805", []),
        ("Call 2019 2022", []),
        ("Version 2019/2022", []),
    ],
)
def test_find_roles(text: str, expected: list[tuple[str, str | None, int]]) -> None:
    roles, _ = find_roles(text, TODAY)

    assert [(role.start, role.end, role.months) for role in roles] == expected


def test_months_shared_by_two_roles_are_counted_once() -> None:
    roles, years = find_roles("Jan 2020 - Dec 2020\nJul 2020 - Jun 2021", TODAY)

    assert [role.months for role in roles] == [12, 12]
    assert years == 1.5


def test_no_roles_means_no_total() -> None:
    assert find_roles("Looked after the servers.", TODAY) == ([], None)


@pytest.mark.parametrize(
    "piece",
    ["a", "1-", "a.", "a@", "1 ", "word ", "Jan 2019 -\n", "www.", "+1 (", "C++ "],
)
def test_a_very_long_awkward_cv_is_still_read_quickly(piece: str) -> None:
    text = piece * (MAX_CV_CHARS // len(piece))

    started = time.perf_counter()
    parse_cv(text, today=TODAY)

    assert time.perf_counter() - started < 2


def test_skills_named_only_under_interests_are_not_counted() -> None:
    cv = parse_cv("Skills\nLinux\n\nInterests\nLearning Python and Docker", today=TODAY)

    assert cv.skills == ["Linux"]
