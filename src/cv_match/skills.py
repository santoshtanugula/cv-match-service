"""The skills the service recognises, and the spellings it accepts for each."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Skill:
    """One skill and the ways people write it."""

    name: str
    aliases: tuple[str, ...] = ()
    # Names that are also everyday words ("Excel", "Swift") only count when
    # they are written with exactly these capitals.
    exact_case: bool = False
    # Very short names ("Go", "R") only count inside the skills section.
    skills_section_only: bool = False
    # Words that, right after the name, mean it is not the skill ("Go to market").
    not_followed_by: str = ""


SKILLS: tuple[Skill, ...] = (
    Skill("Python"),
    Skill("JavaScript", ("JS",)),
    Skill("TypeScript", ("TS",)),
    Skill("Java"),
    Skill("C#", ("C Sharp",)),
    Skill("C++"),
    Skill(
        "Go",
        ("Golang",),
        exact_case=True,
        skills_section_only=True,
        not_followed_by=r"[ -]to[ -]market",
    ),
    Skill("R", exact_case=True, skills_section_only=True),
    Skill("Rust", exact_case=True),
    Skill("Ruby", exact_case=True),
    Skill("PHP"),
    Skill("Kotlin"),
    Skill("Swift", exact_case=True),
    Skill("SQL"),
    Skill("HTML"),
    Skill("CSS"),
    Skill("React", ("React.js", "ReactJS")),
    Skill("Next.js", ("NextJS",)),
    Skill("Vue", ("Vue.js", "VueJS")),
    Skill("Angular"),
    Skill("Svelte"),
    Skill("Tailwind CSS", ("Tailwind", "TailwindCSS")),
    Skill("Node.js", ("NodeJS",)),
    Skill("Express", ("Express.js",), exact_case=True),
    Skill("FastAPI"),
    Skill("Django"),
    Skill("Flask"),
    Skill("Spring Boot"),
    Skill(".NET", ("dotnet", "ASP.NET")),
    Skill("PostgreSQL", ("Postgres",)),
    Skill("MySQL"),
    Skill("MongoDB", ("Mongo",)),
    Skill("Redis"),
    Skill("Supabase"),
    Skill("Firebase"),
    Skill("GraphQL"),
    Skill("REST APIs", ("REST API", "RESTful APIs", "RESTful API", "REST")),
    Skill("Docker"),
    Skill("Kubernetes", ("K8s",)),
    Skill("AWS", ("Amazon Web Services",)),
    Skill("Azure"),
    Skill("Google Cloud", ("GCP", "Google Cloud Platform")),
    Skill("Terraform"),
    Skill("CI/CD", ("CI / CD", "Continuous Integration")),
    Skill("GitHub Actions"),
    Skill("Git"),
    Skill("Linux"),
    Skill("Machine Learning", ("ML",)),
    Skill("LLMs", ("LLM", "Large Language Models")),
    Skill("RAG", ("Retrieval-Augmented Generation", "Retrieval Augmented Generation")),
    Skill("Prompt Engineering"),
    Skill("PyTorch"),
    Skill("TensorFlow"),
    Skill("pandas"),
    Skill("NumPy"),
    Skill("Power BI", ("PowerBI",)),
    Skill("Tableau"),
    Skill("Excel", exact_case=True),
    Skill("Figma"),
    Skill("Agile", ("Scrum",)),
    Skill("Product Management"),
    Skill("Project Management"),
    Skill("Stakeholder Management"),
)

# A spelling only counts when it stands on its own: "Java" must not match inside
# "JavaScript", and "C" must not match inside "C++" or "C#".
_BEFORE = r"(?<![A-Za-z0-9+#.])"
_AFTER = r"(?![A-Za-z0-9+#])(?!\.[A-Za-z0-9])"


def _is_acronym(spelling: str) -> bool:
    """Short all-capital spellings such as "REST" or "ML" are easy to confuse with words."""
    return len(spelling) <= 4 and spelling.isupper()


def _pattern(spelling: str, *, exact_case: bool, not_followed_by: str = "") -> re.Pattern[str]:
    flags = 0 if exact_case or _is_acronym(spelling) else re.IGNORECASE
    guard = f"(?!(?i:{not_followed_by}))" if not_followed_by else ""
    return re.compile(_BEFORE + re.escape(spelling) + _AFTER + guard, flags)


# "No hands-on experience with Kubernetes", "never used Docker", "not familiar
# with AWS". From the negative word to the end of the clause is dropped. An
# experience word must follow within a few words, so that "without downtime
# using Kubernetes" still counts.
_NEGATED = re.compile(
    r"\b(?:no|not|never|without|lacks?|lacking)\b(?:\s+[\w-]+){0,3}?\s+"
    r"(?:experience|exposure|familiar|familiarity|knowledge|worked|used|skills?)\b[^.;\n]*",
    re.IGNORECASE,
)


def drop_negated(text: str) -> str:
    """Remove the clauses that say a skill is not had."""
    return _NEGATED.sub(" ", text)


_PATTERNS: tuple[tuple[Skill, tuple[re.Pattern[str], ...], tuple[re.Pattern[str], ...]], ...] = (
    tuple(
        (
            skill,
            (
                _pattern(
                    skill.name,
                    exact_case=skill.exact_case,
                    not_followed_by=skill.not_followed_by,
                ),
            ),
            tuple(_pattern(alias, exact_case=False) for alias in skill.aliases),
        )
        for skill in SKILLS
    )
)


def find_skills(text: str, skills_section: str = "") -> list[str]:
    """Return the names of the known skills written in the CV, in A to Z order.

    `text` is the whole CV. `skills_section` is the text of its skills section,
    the only place where very short names such as "Go" count. A clause that
    says a skill is not had, such as "no experience with Kubernetes", is skipped.
    """
    text, skills_section = drop_negated(text), drop_negated(skills_section)
    found: set[str] = set()
    for skill, name_patterns, alias_patterns in _PATTERNS:
        name_text = skills_section if skill.skills_section_only else text
        if any(p.search(name_text) for p in name_patterns) or any(
            p.search(text) for p in alias_patterns
        ):
            found.add(skill.name)
    return sorted(found, key=str.casefold)
