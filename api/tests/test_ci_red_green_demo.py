"""Temporary test to demonstrate a failing GitHub Actions build and its fix."""


def test_ci_intentional_failure() -> None:
    """Fail intentionally to record a red build in GitHub Actions."""
    actual = 2 + 2
    expected = 5
    assert actual == expected
