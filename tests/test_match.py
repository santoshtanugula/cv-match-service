from datetime import date

import pytest

from cv_match.match import JobNeeds, match_cv_to_job, match_parsed, read_job
from cv_match.parse import parse_cv
from tests.samples import DATA_JOB, FULL_STACK_JOB, MEERA, NO_HEADINGS

TODAY = date(2026, 12, 12)


def test_a_strong_fit_scores_high_and_says_why() -> None:
    result = match_cv_to_job(MEERA, FULL_STACK_JOB, today=TODAY)

    assert result.required_skills.matched == [
        "Docker",
        "Go",
        "PostgreSQL",
        "Python",
        "React",
        "REST APIs",
        "TypeScript",
    ]
    assert result.required_skills.missing == []
    assert result.nice_to_have_skills.missing == ["Kubernetes", "Terraform"]
    assert result.experience.required_years == 5
    assert result.experience.cv_years == 8.6
    assert result.experience.met is True
    # 70 for all required skills, 0 of 10 for nice-to-haves, 20 for experience.
    assert result.score == 90
    assert result.verdict == "strong"
    assert result.reasons == [
        "Shows 7 of 7 required skills.",
        "Shows 0 of 2 nice-to-have skills. Missing: Kubernetes, Terraform.",
        "Has 8.6 years of experience. The job asks for 5 years.",
    ]
    assert result.warnings == []


def test_a_poor_fit_scores_low_and_names_the_gaps() -> None:
    result = match_cv_to_job(MEERA, DATA_JOB, today=TODAY)

    assert result.required_skills.matched == ["Python", "SQL"]
    assert result.required_skills.missing == ["Machine Learning", "pandas", "Power BI"]
    assert result.nice_to_have_skills.missing == ["Tableau"]
    assert result.experience.met is False
    # 70 x 2/5 = 28, nice-to-haves 0, experience 20 x 8.6/10 = 17.2.
    assert result.score == 45
    assert result.verdict == "weak"
    assert "short of the 10 years the job asks for" in result.reasons[-1]


def test_company_and_benefits_text_is_not_read_as_a_requirement() -> None:
    job = read_job(FULL_STACK_JOB)

    assert "AWS" not in job.required_skills + job.nice_to_have_skills
    assert job.required_years == 5  # not the company's age


def test_a_skill_called_a_plus_is_optional() -> None:
    job = read_job("Requirements\nPython\nDocker is a plus\nKnowing AWS would be an advantage")

    assert job.required_skills == ["Python"]
    assert job.nice_to_have_skills == ["AWS", "Docker"]


def test_a_skill_named_as_both_counts_as_required() -> None:
    job = read_job("Requirements\nPython, Docker\n\nNice to have\nDocker, Terraform")

    assert job.required_skills == ["Docker", "Python"]
    assert job.nice_to_have_skills == ["Terraform"]


def test_go_only_counts_when_listed_under_a_heading() -> None:
    assert read_job("Go-getters wanted. We use Python.").required_skills == ["Python"]
    assert read_job("Skills\nGo, Python").required_skills == ["Go", "Python"]


@pytest.mark.parametrize(
    ("text", "years"),
    [
        ("5+ years of experience", 5),
        ("3-5 years in a similar role", 3),
        ("3 – 5 yrs", 3),
        ("at least 4 years with Python", 4),
        ("7 or more years", 7),
        ("8 years total, including 2 years leading a team", 8),
        ("Our founders are 40 years old", None),
        ("No years named here", None),
        ("Nice to have\n10 years in logistics", None),
    ],
)
def test_reads_the_years_a_job_asks_for(text: str, years: int | None) -> None:
    assert read_job(text).required_years == years


def test_parts_the_job_does_not_ask_about_are_left_out_of_the_score() -> None:
    cv = parse_cv("Skills\nPython", today=TODAY)
    result = match_parsed(cv, JobNeeds(required_skills=["Docker", "Python"]))

    assert result.score == 50
    assert result.verdict == "partial"
    assert result.experience.met is None


def test_unknown_years_score_nothing_and_are_flagged() -> None:
    result = match_cv_to_job(NO_HEADINGS, "Requirements\nJava\n3+ years", today=TODAY)

    assert result.experience.cv_years is None
    assert result.experience.met is False
    # Java is shown (70 of 70); the years cannot be counted (0 of 20).
    assert result.score == 78
    assert "Years of experience could not be counted from the CV." in result.warnings


def test_a_job_with_nothing_to_check_gets_no_score() -> None:
    result = match_cv_to_job(MEERA, "A great opportunity at a growing company.", today=TODAY)

    assert result.score is None
    assert result.verdict is None
    assert "Nothing in the job description could be checked, so no score." in result.warnings


def test_the_same_inputs_always_give_the_same_answer() -> None:
    first = match_cv_to_job(MEERA, FULL_STACK_JOB, today=TODAY)
    assert all(match_cv_to_job(MEERA, FULL_STACK_JOB, today=TODAY) == first for _ in range(5))


def test_curly_quotes_in_headings_are_understood() -> None:
    job = read_job("What you’ll need\nGo\n\nBenefits\nAWS credits")

    assert job.required_skills == ["Go"]


def test_headings_common_in_indian_job_posts_are_understood() -> None:
    job = read_job(
        "Exp: 4-6 Yrs\n\nMust Have Skills:\n• Java, Spring Boot\n• MySQL\n\n"
        "Good to have skills:\n• Kubernetes, AWS\n\nSecondary skills: Redis"
    )

    assert job.required_skills == ["Java", "MySQL", "Spring Boot"]
    assert job.nice_to_have_skills == ["AWS", "Kubernetes", "Redis"]
    assert job.required_years == 4


def test_a_heading_and_its_list_can_share_a_line() -> None:
    job = read_job("Mandatory skills: Go, Python\nPreferred skills: Docker")

    assert job.required_skills == ["Go", "Python"]
    assert job.nice_to_have_skills == ["Docker"]


def test_a_cv_short_of_the_years_is_never_called_strong() -> None:
    cv = parse_cv("Work Experience\nDeveloper\nJan 2025 - Dec 2026\n\nSkills\nPython", today=TODAY)
    result = match_parsed(cv, JobNeeds(required_skills=["Python"], required_years=3))

    assert result.score == 93  # (70 for skills + 20 x 2/3 for years) out of 90
    assert result.verdict == "partial"
    assert result.reasons[-1] == (
        "Not called strong, because the years the job asks for are not met."
    )
