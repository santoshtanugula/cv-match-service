"""Match a CV against a job description and explain the score.

Like the CV reader, this works by fixed rules: the same CV and job always give
the same score, and every point of it can be traced to a reason in the answer.
When something cannot be checked it is named in the warnings; nothing is guessed.
"""

import re
from dataclasses import dataclass, field
from datetime import date

from cv_match.models import ExperienceMatch, MatchResult, ParsedCV, SkillMatch
from cv_match.parse import clean_text, parse_cv
from cv_match.skills import find_skills

# How much each part counts. A part the job does not ask about is left out and
# the others are scaled up to fill 100.
WEIGHT_REQUIRED = 70
WEIGHT_NICE = 10
WEIGHT_EXPERIENCE = 20

STRONG_FROM = 75
PARTIAL_FROM = 50

JOB_SECTION_TITLES: dict[str, tuple[str, ...]] = {
    "required": (
        "requirements",
        "required",
        "required skills",
        "must have",
        "must haves",
        "must have skills",
        "mandatory skills",
        "primary skills",
        "key requirements",
        "technical skills",
        "skills",
        "key skills",
        "skills required",
        "qualifications",
        "minimum qualifications",
        "basic qualifications",
        "what you'll need",
        "what you need",
        "what we're looking for",
        "what we are looking for",
        "who you are",
        "about you",
        "you have",
        "tech stack",
        "our stack",
        "responsibilities",
        "key responsibilities",
        "what you'll do",
        "the role",
        "role",
    ),
    "nice": (
        "nice to have",
        "nice to haves",
        "good to have",
        "good to have skills",
        "nice to have skills",
        "secondary skills",
        "desired skills",
        "preferred",
        "preferred skills",
        "preferred qualifications",
        "bonus",
        "bonus points",
        "desirable",
        "pluses",
    ),
    # Text about the company or the benefits says nothing about the candidate.
    "ignore": (
        "about us",
        "about the company",
        "who we are",
        "benefits",
        "perks",
        "perks and benefits",
        "what we offer",
        "compensation",
        "how to apply",
        "equal opportunity",
    ),
}

_KIND_BY_TITLE = {title: kind for kind, titles in JOB_SECTION_TITLES.items() for title in titles}
_MAX_HEADING_CHARS = 50

# A line that says its skills are optional, such as "Kubernetes is a plus".
_NICE_LINE = re.compile(
    r"nice[- ]to[- ]have|good[- ]to[- ]have|\bpreferred\b|\ba plus\b|\bbonus\b"
    r"|\bdesirable\b|\badvantage\b|\bideally\b",
    re.IGNORECASE,
)

# "5+ years", "3-5 years", "at least 4 yrs", "7 or more years". The lower number counts.
_YEARS = re.compile(
    r"(?<![\d.])(?P<low>\d{1,2})\s*\+?\s*(?:(?:-|\u2013|to|or)\s*(?:\d{1,2}|more)\s*)?\+?\s*"
    r"(?:years?|yrs?)\b(?!\s+old)",
    re.IGNORECASE,
)
_MOST_YEARS = 30


@dataclass
class JobNeeds:
    """What a job description asks for, as far as fixed rules can tell."""

    required_skills: list[str] = field(default_factory=list)
    nice_to_have_skills: list[str] = field(default_factory=list)
    required_years: int | None = None


def job_heading_kind(line: str) -> str | None:
    """Say which kind of job section a line starts, or nothing if it is not a heading."""
    if len(line) > _MAX_HEADING_CHARS:
        return None
    title = line.strip().strip("#*_=-: ").casefold().replace("&", "and").replace("\u2019", "'")
    title = re.sub(r"[\s-]+", " ", title)
    return _KIND_BY_TITLE.get(title)


def _sort(skills: set[str]) -> list[str]:
    return sorted(skills, key=str.casefold)


def read_job(text: str) -> JobNeeds:
    """Pick out the skills and years a job description asks for.

    Skills under a "nice to have" heading, or on a line that calls them a plus,
    are optional. A skill named as both counts as required. Very short skill
    names such as "Go" only count under a heading, where they are listed as skills.
    """
    text = clean_text(text)
    kind = "required"
    under_heading = False
    required_lines: list[str] = []
    nice_lines: list[str] = []
    listed: list[str] = []
    for line in text.split("\n"):
        heading = job_heading_kind(line)
        if heading is not None:
            kind, under_heading = heading, True
            continue
        # "Must have skills: Java, SQL" is a heading and its list on one line.
        before, colon, after = line.partition(":")
        inline = job_heading_kind(before) if colon else None
        if inline is not None:
            kind, under_heading, line = inline, True, after
        if kind == "ignore":
            continue
        if kind == "nice" or _NICE_LINE.search(line):
            nice_lines.append(line)
        else:
            required_lines.append(line)
        if under_heading:
            listed.append(line)

    listed_text = "\n".join(listed)
    required_text = "\n".join(required_lines)
    required = set(find_skills(required_text, _only(listed_text, required_lines)))
    nice = set(find_skills("\n".join(nice_lines), _only(listed_text, nice_lines))) - required

    years = [int(m.group("low")) for m in _YEARS.finditer(required_text)]
    years = [y for y in years if 0 < y <= _MOST_YEARS]
    return JobNeeds(
        required_skills=_sort(required),
        nice_to_have_skills=_sort(nice),
        required_years=max(years) if years else None,
    )


def _only(listed_text: str, lines: list[str]) -> str:
    """The lines from `lines` that sit under a heading."""
    listed = set(listed_text.split("\n"))
    return "\n".join(line for line in lines if line in listed)


def _skill_match(asked: list[str], shown: set[str]) -> SkillMatch:
    return SkillMatch(
        matched=[s for s in asked if s in shown], missing=[s for s in asked if s not in shown]
    )


def _list(names: list[str]) -> str:
    return ", ".join(names)


def _years(value: float) -> str:
    return f"{value:g} year" + ("" if value == 1 else "s")


def match_parsed(cv: ParsedCV, job: JobNeeds) -> MatchResult:
    """Score an already-read CV against what a job asks for."""
    shown = set(cv.skills)
    required = _skill_match(job.required_skills, shown)
    nice = _skill_match(job.nice_to_have_skills, shown)
    parts: list[tuple[int, float]] = []
    reasons: list[str] = []
    warnings: list[str] = []

    if job.required_skills:
        parts.append((WEIGHT_REQUIRED, len(required.matched) / len(job.required_skills)))
        line = f"Shows {len(required.matched)} of {len(job.required_skills)} required skills."
        if required.missing:
            line += f" Missing: {_list(required.missing)}."
        reasons.append(line)
    else:
        warnings.append("The job description names none of the skills this service knows.")

    if job.nice_to_have_skills:
        parts.append((WEIGHT_NICE, len(nice.matched) / len(job.nice_to_have_skills)))
        line = f"Shows {len(nice.matched)} of {len(job.nice_to_have_skills)} nice-to-have skills."
        if nice.missing:
            line += f" Missing: {_list(nice.missing)}."
        reasons.append(line)

    experience = ExperienceMatch(required_years=job.required_years, cv_years=cv.years_of_experience)
    if job.required_years is not None:
        if cv.years_of_experience is None:
            parts.append((WEIGHT_EXPERIENCE, 0.0))
            experience.met = False
            reasons.append(
                f"The job asks for {_years(job.required_years)} of experience, but no dated "
                "roles were found in the CV, so this part scores nothing."
            )
            warnings.append("Years of experience could not be counted from the CV.")
        else:
            have = cv.years_of_experience
            experience.met = have >= job.required_years
            parts.append((WEIGHT_EXPERIENCE, min(1.0, have / job.required_years)))
            if experience.met:
                reasons.append(
                    f"Has {_years(have)} of experience. The job asks for "
                    f"{_years(job.required_years)}."
                )
            else:
                reasons.append(
                    f"Has {_years(have)} of experience, short of the "
                    f"{_years(job.required_years)} the job asks for."
                )

    if not parts:
        return MatchResult(
            required_skills=required,
            nice_to_have_skills=nice,
            experience=experience,
            reasons=reasons,
            warnings=[*warnings, "Nothing in the job description could be checked, so no score."],
        )

    total_weight = sum(weight for weight, _ in parts)
    score = round(100 * sum(weight * share for weight, share in parts) / total_weight)
    verdict = "strong" if score >= STRONG_FROM else "partial" if score >= PARTIAL_FROM else "weak"
    if verdict == "strong" and experience.met is False:
        # A recruiter does not call a CV a strong fit when it is short of the
        # years the job asks for, however many skills it shows.
        verdict = "partial"
        reasons.append("Not called strong, because the years the job asks for are not met.")
    return MatchResult(
        score=score,
        verdict=verdict,
        required_skills=required,
        nice_to_have_skills=nice,
        experience=experience,
        reasons=reasons,
        warnings=warnings,
    )


def match_cv_to_job(cv_text: str, job_text: str, today: date | None = None) -> MatchResult:
    """Read a CV and a job description, both as text, and score how well they fit."""
    return match_parsed(parse_cv(cv_text, today=today), read_job(job_text))
