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
