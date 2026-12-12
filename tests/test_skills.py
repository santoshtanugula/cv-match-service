import pytest

from cv_match.skills import SKILLS, find_skills


@pytest.mark.parametrize(
    ("text", "skills"),
    [
        ("Python and python3 scripts", ["Python"]),
        ("JavaScript", ["JavaScript"]),
        ("Java, JS", ["Java", "JavaScript"]),
        ("C++ and C#", ["C#", "C++"]),
        ("React.js, NodeJS, Postgres, k8s", ["Kubernetes", "Node.js", "PostgreSQL", "React"]),
        ("ASP.NET and .NET 8", [".NET"]),
        ("Next.js", ["Next.js"]),
        ("Retrieval-augmented generation with LLMs", ["LLMs", "RAG"]),
        ("CI/CD with GitHub Actions", ["CI/CD", "GitHub Actions"]),
    ],
)
def test_finds_skills_in_their_usual_spellings(text: str, skills: list[str]) -> None:
    assert find_skills(text) == skills


@pytest.mark.parametrize(
    "text",
    [
        "I excel at planning and took the rest of the week off.",
        "A swift reply, a spring in my step, no rust on the tools.",
        "Let's go. I like to express ideas clearly.",
        "Grew the team from 3 to 12.",
        "The nodes of the graph.",
        "Reactive and angularity.",
    ],
)
def test_everyday_words_are_not_skills(text: str) -> None:
    assert find_skills(text) == []


def test_capitalised_names_count() -> None:
    assert find_skills("Excel, Swift, Rust, Express") == ["Excel", "Express", "Rust", "Swift"]


def test_very_short_names_count_only_in_the_skills_section() -> None:
    assert find_skills("Go to market plan. R and D.") == []
    assert find_skills("Skills: Go, R", skills_section="Go, R") == ["Go", "R"]
    assert find_skills("Wrote services in Golang") == ["Go"]


def test_skill_names_are_unique() -> None:
    names = [skill.name for skill in SKILLS]

    assert len(names) == len(set(names))
