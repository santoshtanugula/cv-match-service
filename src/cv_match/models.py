"""The shapes of the data the service takes in and gives back."""

from pydantic import BaseModel, Field

MAX_CV_CHARS = 100_000


class ParseRequest(BaseModel):
    """A CV sent as plain text."""

    text: str = Field(min_length=1, max_length=MAX_CV_CHARS, description="The text of the CV.")


class Links(BaseModel):
    """Web addresses found in the CV."""

    linkedin: str | None = None
    github: str | None = None
    other: list[str] = Field(default_factory=list)


class Section(BaseModel):
    """One titled part of the CV, such as work experience or education."""

    kind: str = Field(description="What the section is about, e.g. 'experience'.")
    title: str = Field(description="The heading as it is written in the CV.")
    text: str


class Role(BaseModel):
    """One dated period in the work experience section."""

    start: str = Field(description="First month, as YYYY-MM.")
    end: str | None = Field(description="Last month, as YYYY-MM. Empty when it is ongoing.")
    months: int


class ParsedCV(BaseModel):
    """Everything the service could read from a CV."""

    name: str | None = None
    email: str | None = None
    phone: str | None = None
    links: Links = Field(default_factory=Links)
    summary: str | None = None
    skills: list[str] = Field(default_factory=list)
    sections: list[Section] = Field(default_factory=list)
    roles: list[Role] = Field(default_factory=list)
    years_of_experience: float | None = None
    warnings: list[str] = Field(
        default_factory=list,
        description="What could not be found. Nothing is guessed to fill a gap.",
    )


MAX_JOB_CHARS = 30_000


class MatchRequest(BaseModel):
    """A CV and a job description, both sent as plain text."""

    cv_text: str = Field(min_length=1, max_length=MAX_CV_CHARS, description="The text of the CV.")
    job_text: str = Field(
        min_length=1, max_length=MAX_JOB_CHARS, description="The text of the job description."
    )


class SkillMatch(BaseModel):
    """Which of the skills a job asks for the CV shows, and which it does not."""

    matched: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)


class ExperienceMatch(BaseModel):
    """The years of experience a job asks for, against the years the CV shows."""

    required_years: int | None = Field(
        default=None, description="The fewest years the job asks for. Empty when it names none."
    )
    cv_years: float | None = Field(
        default=None, description="Years counted from the CV's dated roles. Empty if none."
    )
    met: bool | None = Field(
        default=None, description="Whether the CV shows enough years. Empty when not asked."
    )


class MatchResult(BaseModel):
    """How well a CV fits a job, and why."""

    score: int | None = Field(
        default=None,
        description="0 to 100. Empty when the job names nothing this service can check.",
    )
    verdict: str | None = Field(
        default=None, description="'strong' (75 and up), 'partial' (50 to 74) or 'weak'."
    )
    required_skills: SkillMatch = Field(default_factory=SkillMatch)
    nice_to_have_skills: SkillMatch = Field(default_factory=SkillMatch)
    experience: ExperienceMatch = Field(default_factory=ExperienceMatch)
    reasons: list[str] = Field(
        default_factory=list, description="Plain sentences that explain the score."
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="What could not be checked. Nothing is guessed to fill a gap.",
    )
