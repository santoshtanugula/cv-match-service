"""Guard the match quality: a change that makes the service agree less often fails."""

from evals.run import run

# The scorecard on 22 Dec 2026. Raise these when the service gets better.
LEAST_AGREEMENT = 18


def test_agreement_with_the_recruiter_does_not_drop() -> None:
    outcomes = run()

    assert sum(o.agrees for o in outcomes) >= LEAST_AGREEMENT


def test_strong_and_weak_are_never_swapped() -> None:
    assert [o.case.id for o in run() if o.big_miss] == []
