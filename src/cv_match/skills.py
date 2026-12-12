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


SKILLS: tuple[Skill, ...] = (
    Skill("Python"),
    Skill("JavaScript", ("JS",)),
    Skill("TypeScript", ("TS",)),
    Skill("Java"),
    Skill("C#", ("C Sharp",)),
    Skill("C++"),
    Skill("Go", ("Golang",), exact_case=True, skills_section_only=True),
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


def _pattern(spelling: str, *, exact_case: bool) -> re.Pattern[str]:
    flags = 0 if exact_case or _is_acronym(spelling) else re.IGNORECASE
    return re.compile(_BEFORE + re.escape(spelling) + _AFTER, flags)


_PATTERNS: tuple[tuple[Skill, tuple[re.Pattern[str], ...], tuple[re.Pattern[str], ...]], ...] = (
    tuple(
        (
            skill,
            (_pattern(skill.name, exact_case=skill.exact_case),),
            tuple(_pattern(alias, exact_case=False) for alias in skill.aliases),
        )
        for skill in SKILLS
    )
)


def find_skills(text: str, skills_section: str = "") -> list[str]:
    """Return the names of the known skills written in the CV, in A to Z order.

    `text` is the whole CV. `skills_section` is the text of its skills section,
    the only place where very short names such as "Go" count.
    """
    found: set[str] = set()
    for skill, name_patterns, alias_patterns in _PATTERNS:
        name_text = skills_section if skill.skills_section_only else text
        if any(p.search(name_text) for p in name_patterns) or any(
            p.search(text) for p in alias_patterns
        ):
            found.add(skill.name)
    return sorted(found, key=str.casefold)
