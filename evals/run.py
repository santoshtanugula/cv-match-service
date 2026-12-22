"""Run every made-up case and report how often the service agrees with a recruiter.

Usage: uv run python -m evals.run
"""

from collections import Counter
from dataclasses import dataclass
from datetime import date

from cv_match.match import match_cv_to_job
from evals.cases import CASES, Case

# Fixed so that years of experience, and so the scores, never drift.
TODAY = date(2026, 12, 22)
VERDICTS = ("strong", "partial", "weak", None)


@dataclass(frozen=True)
class Outcome:
    case: Case
    score: int | None
    got: str | None

    @property
    def agrees(self) -> bool:
        return self.got == self.case.expected

    @property
    def big_miss(self) -> bool:
        """Strong called weak, or weak called strong."""
        return {self.got, self.case.expected} == {"strong", "weak"}


def run() -> list[Outcome]:
    outcomes = []
    for case in CASES:
        result = match_cv_to_job(case.cv, case.job, today=TODAY)
        outcomes.append(Outcome(case, result.score, result.verdict))
    return outcomes


def main() -> None:
    outcomes = run()
    agree = sum(o.agrees for o in outcomes)
    print(f"Agrees with the recruiter on {agree} of {len(outcomes)} cases.")
    print(f"Big misses (strong and weak swapped): {sum(o.big_miss for o in outcomes)}")
    print()
    for o in outcomes:
        mark = "ok  " if o.agrees else ("BIG " if o.big_miss else "off ")
        print(f"{mark} {o.case.id:24} expected {o.case.expected!s:8} got {o.got!s:8} {o.score}")
    print()
    pairs = Counter((o.case.expected, o.got) for o in outcomes)
    print("expected \\ got  " + "".join(f"{v!s:>9}" for v in VERDICTS))
    for e in VERDICTS:
        print(f"{e!s:15}" + "".join(f"{pairs[(e, g)]:>9}" for g in VERDICTS))


if __name__ == "__main__":
    main()
