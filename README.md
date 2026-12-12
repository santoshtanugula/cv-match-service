# cv-match-service

A small web service that reads a CV and returns structured data. Later steps match CVs to job descriptions and measure how good the matches are.

## Status

| Part                                         | State   |
| -------------------------------------------- | ------- |
| Service skeleton, health check, tests and CI | Done    |
| Read a CV given as text                      | Done    |
| Read a CV given as a PDF or Word file        | Done    |
| Container image                              | Done    |

## Run it

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run uvicorn cv_match.api:app --reload
```

Then open <http://127.0.0.1:8000/docs> for a page that lists every address and lets you try it.

## Run it in a container

```bash
docker build -t cv-match-service .
docker run --rm -p 8000:8000 --read-only --cap-drop ALL cv-match-service
```

The image runs as a user without admin rights. `--read-only` gives it a disk it cannot write to, which the service does not need: CVs are only ever held in memory.

To check a running copy from the outside:

```bash
uv run python -m scripts.smoke_test http://127.0.0.1:8000
```

It sends a made-up CV as text, as a PDF and as a Word file, and checks each answer.

## Read a CV

Send the text of a CV to `/cv/parse`:

```bash
curl -X POST http://127.0.0.1:8000/cv/parse \
  -H "content-type: application/json" \
  -d '{"text": "Meera Kapoor\nmeera.kapoor@example.com\n\nSkills\nPython, Docker"}'
```

The answer holds:

| Field                 | What it is                                                              |
| --------------------- | ----------------------------------------------------------------------- |
| `name`                | The name at the top of the CV                                           |
| `email`, `phone`      | Contact details. The phone number is only looked for at the top         |
| `links`               | LinkedIn, GitHub and any other web addresses                            |
| `summary`             | The text of the summary or profile section                              |
| `skills`              | Known skills written anywhere in the CV, A to Z                         |
| `sections`            | Each titled part of the CV, with its kind, heading and text             |
| `roles`               | Each dated period in the work experience section, with its length       |
| `years_of_experience` | The months those periods cover, with shared months counted once         |
| `warnings`            | What could not be found                                                 |

How it decides:

- **Fixed rules, no AI model yet.** The same CV always gives the same answer.
- **Nothing is guessed.** A part that cannot be found is left empty and named in `warnings`.
- **Years are never overstated.** When a CV gives only years, such as `2019 - 2022`, the last year is left out, so that range counts as 36 months. Dates in the education section are not counted as work.
- **Everyday words are not skills.** "I excel at planning" does not count as Excel. Very short names such as Go and R count only inside the skills section.
- **Limits.** A CV may be up to 100,000 characters. A request that is refused is never sent back in the answer.

The list of known skills is in `src/cv_match/skills.py`.

## Read a CV file

Send the file itself as the body of the request to `/cv/parse-file`. The answer has the same fields as above.

```bash
curl -X POST http://127.0.0.1:8000/cv/parse-file \
  -H "content-type: application/pdf" \
  --data-binary @cv.pdf
```

| File                      | Read? | Notes                                                    |
| ------------------------- | ----- | -------------------------------------------------------- |
| PDF                       | Yes   | Up to 50 pages. Scans and password-protected files are refused |
| Word document (`.docx`)   | Yes   | Paragraphs and tables                                    |
| Plain text                | Yes   | UTF-8                                                    |
| Old Word document (`.doc`) | No   | Refused with advice to save it as `.docx` or PDF         |
| Anything else             | No    | Refused                                                  |

- **The content decides the kind of file**, not its name or the stated type.
- **Limits.** 2 MB per file. Reading stops as soon as the limit is passed, so an oversized upload is never held in full.
- **Never on disk.** The file is read from the request in memory.

## Check it

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

The same four checks run on every pull request. A second job builds the container image, starts it with a read-only disk, and runs the outside check against it.

## Layout

| Path                      | What it holds                                          |
| ------------------------- | ------------------------------------------------------ |
| `src/cv_match/api.py`     | The web addresses and what each one answers            |
| `src/cv_match/extract.py` | Turns a PDF, Word or text file into plain text         |
| `src/cv_match/models.py`  | The shapes of the data that goes in and comes out      |
| `src/cv_match/parse.py`   | The rules that read a CV                               |
| `src/cv_match/skills.py`  | The known skills and their spellings                   |
| `tests/`                  | Automatic tests, with made-up sample CVs               |
| `scripts/smoke_test.py`   | Checks a running copy of the service from the outside  |
| `Dockerfile`              | The recipe for the container image                     |
| `.github/workflows/`      | The checks that run on every pull request              |

## Privacy

A CV is personal data. The service keeps nothing after it answers: no CV is written to disk, stored in a database or written to a log. Every sample CV in this repository is made up.
