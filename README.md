# cv-match-service

A small web service that reads a CV and returns structured data. Later steps match CVs to job descriptions and measure how good the matches are.

## Status

| Part                                         | State   |
| -------------------------------------------- | ------- |
| Service skeleton, health check, tests and CI | Done    |
| Read a CV given as text                      | Planned |
| Read a CV given as a PDF or Word file        | Planned |
| Container image                              | Planned |

## Run it

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run uvicorn cv_match.api:app --reload
```

Then open <http://127.0.0.1:8000/docs> for a page that lists every address and lets you try it.

## Check it

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

The same four checks run on every pull request.

## Layout

| Path               | What it holds                               |
| ------------------ | ------------------------------------------- |
| `src/cv_match/`    | The service                                 |
| `tests/`           | Automatic tests                             |
| `.github/workflows/` | The checks that run on every pull request |

## Privacy

A CV is personal data. The service keeps nothing after it answers: no CV is written to disk, stored in a database or written to a log. Every sample CV in this repository is made up.
