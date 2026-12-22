"""Read the text of a CV and pick out the parts a matcher needs.

Everything here works by fixed rules, so the same CV always gives the same
answer. When a part cannot be found it is left empty and a warning says so;
nothing is guessed.
"""

import re
from datetime import date

from cv_match.models import Links, ParsedCV, Role, Section
from cv_match.skills import find_skills

SECTION_TITLES: dict[str, tuple[str, ...]] = {
    "summary": (
        "summary",
        "professional summary",
        "profile",
        "professional profile",
        "about",
        "about me",
        "objective",
        "career objective",
        "personal statement",
    ),
    "experience": (
        "experience",
        "work experience",
        "professional experience",
        "relevant experience",
        "employment",
        "employment history",
        "work history",
        "career history",
    ),
    "education": ("education", "education and training", "academic background", "qualifications"),
    "skills": (
        "skills",
        "technical skills",
        "key skills",
        "core skills",
        "skills and tools",
        "tools and technologies",
        "technologies",
        "core competencies",
    ),
    "projects": ("projects", "personal projects", "selected projects", "side projects"),
    "certifications": (
        "certifications",
        "certificates",
        "licenses and certifications",
        "courses",
        "training",
    ),
    "languages": ("languages",),
    "other": ("awards", "publications", "interests", "hobbies", "volunteering", "references"),
}

_KIND_BY_TITLE = {title: kind for kind, titles in SECTION_TITLES.items() for title in titles}
_MAX_HEADING_CHARS = 40
_NOT_A_NAME = {"curriculum vitae", "resume", "résumé", "cv"}
_NAME_PARTICLES = {"de", "da", "di", "del", "van", "von", "der", "den", "bin", "al", "la", "le"}

# The lengths are capped, and a match may only start at the beginning of a run
# of address characters, so that a very long CV is still read quickly.
_EMAIL = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63})+"
)
_PHONE = re.compile(r"(?<![\w/])\+?\d[\d\s().-]{7,20}\d(?!\w)")
_LINKEDIN = re.compile(
    r"(?:https?://)?(?:[a-z]{2,3}\.)?linkedin\.com/in/[A-Za-z0-9_%-]+", re.IGNORECASE
)
_GITHUB = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9-]+(?:/[A-Za-z0-9._-]+)?", re.IGNORECASE
)
_URL = re.compile(r"(?:https?://|www\.)[^\s,;|()<>]+", re.IGNORECASE)
_NAME_WORD = re.compile(r"[^\W\d_][^\W\d_.'\u2019-]*\.?(?:['\u2019-][^\W\d_]+)*\.?")

_MONTHS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}
_MONTH_WORD = (
    r"Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?"
    r"|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?"
)


def _date_pattern(tag: str) -> str:
    """A month and year written in one of four ways, or a year on its own."""
    return (
        rf"(?:(?P<{tag}_word>{_MONTH_WORD})\.?,?\s+(?P<{tag}_word_year>\d{{4}})"
        rf"|(?P<{tag}_num>0?[1-9]|1[0-2])/(?P<{tag}_num_year>\d{{4}})"
        rf"|(?P<{tag}_iso_year>\d{{4}})-(?P<{tag}_iso>0[1-9]|1[0-2])(?!\d)"
        rf"|(?P<{tag}_year>\d{{4}}))"
    )


_DATE_RANGE = re.compile(
    rf"(?<![\w/-]){_date_pattern('start')}"
    r"\s*(?:-|\u2013|\u2014|\bto\b|\buntil\b)\s*"
    rf"(?:{_date_pattern('end')}|(?P<ongoing>present|current|now|today|ongoing|date))(?![\w/])",
    re.IGNORECASE,
)

_EARLIEST_YEAR = 1950
_NOT_WORK_TITLES = {"interests", "hobbies"}


def clean_text(text: str) -> str:
    """Tidy the spacing so that the rules below see plain lines of text."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u00a0", " ").replace("\t", " ").replace("\u200b", "")
    lines = [line.rstrip() for line in text.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def heading_kind(line: str) -> str | None:
    """Say which kind of section a line starts, or nothing if it is not a heading."""
    if len(line) > _MAX_HEADING_CHARS:
        return None
    title = line.strip().strip("#*_=-: ").casefold().replace("&", "and")
    title = re.sub(r"\s+", " ", title)
    return _KIND_BY_TITLE.get(title)


def split_sections(text: str) -> tuple[str, list[Section]]:
    """Split a CV into the lines above its first heading and its titled sections."""
    top: list[str] = []
    sections: list[tuple[str, str, list[str]]] = []
    for line in text.split("\n"):
        kind = heading_kind(line)
        if kind is not None:
            sections.append((kind, line.strip().strip("#*_=-: "), []))
        elif sections:
            sections[-1][2].append(line)
        else:
            top.append(line)
    return (
        "\n".join(top).strip(),
        [
            Section(kind=kind, title=title, text="\n".join(lines).strip())
            for kind, title, lines in sections
        ],
    )


def find_email(text: str) -> str | None:
    match = _EMAIL.search(text)
    return match.group(0).rstrip(".").lower() if match else None


def find_phone(top: str) -> str | None:
    """Find a phone number in the lines at the top of the CV.

    Only the top is searched. Lower down, runs of digits are usually dates.
    """
    for match in _PHONE.finditer(top):
        digits = re.sub(r"\D", "", match.group(0))
        if 10 <= len(digits) <= 15:
            return ("+" if match.group(0).startswith("+") else "") + digits
    return None


def _as_address(found: str) -> str:
    found = found.rstrip(".,/")
    return found if re.match(r"https?://", found, re.IGNORECASE) else "https://" + found


def find_links(text: str) -> Links:
    linkedin = _LINKEDIN.search(text)
    github = _GITHUB.search(text)
    other: list[str] = []
    for match in _URL.finditer(text):
        address = _as_address(match.group(0))
        if re.search(r"linkedin\.com|github\.com", address, re.IGNORECASE):
            continue
        if address not in other:
            other.append(address)
    return Links(
        linkedin=_as_address(linkedin.group(0)) if linkedin else None,
        github=_as_address(github.group(0)) if github else None,
        other=other,
    )


def _is_name_word(word: str) -> bool:
    """A word made of letters that starts with a capital, or a small joining word."""
    if _NAME_WORD.fullmatch(word) is None:
        return False
    return word[0].isupper() or word in _NAME_PARTICLES


def find_name(top: str) -> str | None:
    """Find the person's name in the first few lines of the CV."""
    lines = [line.strip() for line in top.split("\n") if line.strip()]
    for line in lines[:5]:
        if "@" in line or re.search(r"\d|https?:|www\.", line, re.IGNORECASE):
            continue
        if line.casefold() in _NOT_A_NAME:
            continue
        words = line.split()
        if 2 <= len(words) <= 5 and all(_is_name_word(word) for word in words):
            return line.title() if line.isupper() else line
    return None


def _month_index(year: int, month: int) -> int:
    """Count months from year 0, so that two dates can be subtracted."""
    return year * 12 + (month - 1)


def _read_date(match: re.Match[str], tag: str) -> tuple[int, int | None]:
    """Return the year and, when the CV gives one, the month."""
    if match.group(f"{tag}_word"):
        month = _MONTHS[match.group(f"{tag}_word")[:3].lower()]
        return int(match.group(f"{tag}_word_year")), month
    if match.group(f"{tag}_num"):
        return int(match.group(f"{tag}_num_year")), int(match.group(f"{tag}_num"))
    if match.group(f"{tag}_iso"):
        return int(match.group(f"{tag}_iso_year")), int(match.group(f"{tag}_iso"))
    return int(match.group(f"{tag}_year")), None


def _as_text(index: int) -> str:
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def find_roles(experience: str, today: date) -> tuple[list[Role], float | None]:
    """Find the dated periods in the work experience text and add them up.

    Months that two roles share are counted once. When a CV gives only years,
    the last year is left out, so the total is never higher than the CV supports.
    """
    this_month = _month_index(today.year, today.month)
    roles: list[Role] = []
    worked: set[int] = set()
    for match in _DATE_RANGE.finditer(experience):
        start_year, start_month = _read_date(match, "start")
        if not _EARLIEST_YEAR <= start_year <= today.year:
            continue
        first = _month_index(start_year, start_month or 1)
        if first > this_month:
            continue
        if match.group("ongoing"):
            after_last = this_month + 1
            end_text = None
        else:
            end_year, end_month = _read_date(match, "end")
            if not _EARLIEST_YEAR <= end_year <= today.year + 1:
                continue
            if end_month is None:
                after_last = max(_month_index(end_year, 1), first + 1)
            else:
                after_last = _month_index(end_year, end_month) + 1
            after_last = min(after_last, this_month + 1)
            if after_last <= first:
                continue
            end_text = _as_text(after_last - 1)
        roles.append(Role(start=_as_text(first), end=end_text, months=after_last - first))
        worked.update(range(first, after_last))
    return roles, (round(len(worked) / 12, 1) if roles else None)


def parse_cv(text: str, today: date | None = None) -> ParsedCV:
    """Read a CV given as text. `today` is only set by tests, to keep them steady."""
    today = today or date.today()
    text = clean_text(text)
    top, sections = split_sections(text)
    warnings: list[str] = []

    def section_text(kind: str) -> str:
        return "\n".join(section.text for section in sections if section.kind == kind)

    name = find_name(top)
    if name is None:
        warnings.append("No name was found at the top of the CV.")
    email = find_email(text)
    if email is None:
        warnings.append("No email address was found.")
    phone = find_phone(top)
    if phone is None:
        warnings.append("No phone number was found at the top of the CV.")

    roles: list[Role] = []
    years: float | None = None
    if not any(section.kind == "experience" for section in sections):
        warnings.append(
            "No work experience section was found, so years of experience were not counted."
        )
    else:
        roles, years = find_roles(section_text("experience"), today)
        if not roles:
            warnings.append("No dated roles were found in the work experience section.")

    # Interests and hobbies say what someone likes, not what they have worked with.
    worked_text = "\n".join(
        [top]
        + [
            f"{section.title}\n{section.text}"
            for section in sections
            if section.title.casefold() not in _NOT_WORK_TITLES
        ]
    )
    skills = find_skills(worked_text, section_text("skills"))
    if not skills:
        warnings.append("None of the skills this service knows were found.")

    summary = re.sub(r"\s+", " ", section_text("summary")).strip() or None

    return ParsedCV(
        name=name,
        email=email,
        phone=phone,
        links=find_links(text),
        summary=summary,
        skills=skills,
        sections=sections,
        roles=roles,
        years_of_experience=years,
        warnings=warnings,
    )
