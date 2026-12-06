# Retro 3 - Sprint 3

## Continue
- Using the CI checks and the approving-review rule on every pull request.
- Writing tests for notifications and cancellations together with the code.

## Start
- Running `flake8 src tests features` and `pytest` locally before every
  push. CI failed 4 times on the notification tests because of lint errors.

## Stop
- Merging a pull request before its review (PR #11 was merged before the
  review).
- Hardcoding booking ids and phone numbers in tests.

## Action items
1. Nobody merges before an approving review is posted.
2. Run flake8 and pytest locally before pushing.
3. Tests use ids returned by the API or fixtures instead of fixed numbers.

> Written retroactively from the project record (Jira, Git history and
> pull request reviews).
