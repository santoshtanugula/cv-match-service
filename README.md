<div align="center">

# cv-match-service

**Send a CV and a job description. Get a fit score, and the reasons for it.**<br>
A small, fixed-rule web service: reads CVs as text, PDF or Word, never guesses, and is measured against a scorecard of made-up cases.

<a href="https://github.com/santoshtanugula/cv-match-service/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/santoshtanugula/cv-match-service?style=for-the-badge&logo=github&label=Stars&color=e3a008"></a>
&nbsp;
<img alt="Python and FastAPI" src="https://img.shields.io/badge/Python-FastAPI-555?style=for-the-badge&logo=python">

<br><br>

<img src="docs/demo.gif" alt="Demo: a made-up CV and job sent to /match, and the answer: score 90, strong, with matched and missing skills and the reasons" width="760">

<sub>Real output from the service for a made-up CV and job, shown in a terminal.</sub>

**If this helps you, a ⭐ helps others find it.**

</div>

---

## Status

| Part                                         | State   |
| -------------------------------------------- | ------- |
| Service skeleton, health check, tests and CI | Done    |
| Read a CV given as text                      | Done    |
| Read a CV given as a PDF or Word file        | Done    |
| Container image                              | Done    |
| Match a CV to a job description              | Done    |
| Measure how good the matches are             | Done    |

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

It sends a made-up CV as text, as a PDF and as a Word file, matches it to a made-up job, and checks each answer.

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

## Match a CV to a job

Send the text of a CV and of a job description to `/match`:

```bash
curl -X POST http://127.0.0.1:8000/match \
  -H "content-type: application/json" \
  -d '{"cv_text": "...", "job_text": "..."}'
```

The answer holds:

| Field                 | What it is                                                            |
| --------------------- | --------------------------------------------------------------------- |
| `score`               | 0 to 100. Empty when the job names nothing the service can check      |
| `verdict`             | `strong` (75 and up), `partial` (50 to 74) or `weak`                  |
| `required_skills`     | The skills the job needs, split into `matched` and `missing`          |
| `nice_to_have_skills` | The optional skills, split the same way                               |
| `experience`          | The years the job asks for, the years the CV shows, and whether that is enough |
| `reasons`             | Plain sentences that explain the score                                |
| `warnings`            | What could not be checked                                             |

How the score is made:

- **Required skills count for 70, nice-to-have skills for 10, years of experience for 20.** A part the job does not mention is left out, and the others are scaled up to 100. A job that asks for 2 skills and nothing else gives 50 to a CV that shows one of them.
- **Each part scores the share it meets.** 5 of 7 required skills gives 50 of 70. 4 years against 8 asked for gives 10 of 20. More years than asked for give no extra points.
- **Optional skills** are those under a heading such as "Nice to have", "Good to have skills" or "Preferred", or on a line that calls them "a plus" or "an advantage". A skill named as both required and optional counts as required.
- **Text about the company or the benefits is skipped,** so "a learning budget for AWS certifications" does not make AWS a requirement.
- **Years.** The job's years are read from phrases such as "5+ years", "3-5 years" or "Exp: 4-6 Yrs", taking the lower number. When it names several, the largest counts. If the CV has no dated roles, the experience part scores nothing and a warning says so.
- **Years short means not strong.** If the CV shows fewer years than the job asks for, the verdict is at most partial, whatever the score.
- **Skills a CV says it lacks do not count,** such as "no experience with Kubernetes". Skills named only under Interests or Hobbies do not count either.
- **Fixed rules, no AI model yet.** The same CV and job always give the same score.
- **Limits.** A job description may be up to 30,000 characters. Nothing is stored after the answer is sent.

## How good are the matches?

`evals/cases.py` holds 22 made-up CV and job pairs. For each one, the verdict a careful recruiter would give was written down before the service was run on it. To see the scorecard:

```bash
uv run python -m evals.run
```

On 22 Dec 2026 the service agrees on **18 of 22** and never swaps strong and weak. The first run agreed on 14; the fixes it led to:

- Skills listed only under Interests or Hobbies no longer count.
- A clause such as "no hands-on experience with Kubernetes" no longer counts as Kubernetes.
- "Go to market" is not the Go language, even under a skills heading.
- A CV short of the years a job asks for is never called strong.

Still wrong: three cases where a CV shows 2 of 5 or 6 required skills. The recruiter calls some of these partial and some weak depending on whether the main skill is there, and the service cannot yet tell which skills matter most. One case (5 of 6 skills, the missing one said plainly) is a close call.

A test fails if a change makes the service agree on fewer cases or swap strong and weak.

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
| `src/cv_match/match.py`   | The rules that read a job and score a CV against it    |
| `src/cv_match/skills.py`  | The known skills and their spellings                   |
| `tests/`                  | Automatic tests, with made-up sample CVs               |
| `evals/`                  | Made-up CV and job pairs, and the scorecard            |
| `scripts/smoke_test.py`   | Checks a running copy of the service from the outside  |
| `Dockerfile`              | The recipe for the container image                     |
| `.github/workflows/`      | The checks that run on every pull request              |

## Privacy

A CV is personal data. The service keeps nothing after it answers: no CV is written to disk, stored in a database or written to a log. Every sample CV and job description in this repository is made up.
