# AI Usage Log

An honest record of where AI (Claude) was used in RideMates, how its output
was checked, and what the team changed by hand.

## 1. Notification tests (Menna) - `tests/test_notifications.py`

**What the AI wrote:** the first version of the 9 notification tests
(US-16 / US-17): driver notified on booking request, passenger notified on
confirm and reject, driver notified when a passenger cancels, all passengers
notified when a ride is cancelled, each user sees only their own
notifications, login required, and `/api/notifications/read`.

**How it was checked:** the AI ran the tests against the backend code
before handing them over (9 passed). We then ran them again on our own
machine inside the real repository.

**What we fixed by hand:**
- The file was saved with the wrong name (`tests_notifications.py`), so pytest
  collected 0 tests. We renamed it to `test_notifications.py`.
- The CI failed 4 times on flake8: a line over 79 characters (E501), a
  broken docstring line after editing (E999), no newline at end of file
  (W292) and trailing whitespace (W293). We read the CI log each time and
  fixed the cause.
- We now run `flake8 src tests features` locally before every push.

**Final result:** the CI passed on the fifth commit and the pull request was
approved and merged (PR #8).

## 2. Project docs (Menna) - `docs/project/`

**What the AI wrote:** the first draft of `vision.md` and
`definition-of-done.md`.

**What we did by hand:** created the files in the right folder (they were
first created in `docs/docs/` by mistake), committed, pushed and merged
them (PR #9).

## 3. Core backend and frontend

TODO (team): state honestly who wrote the base code (`src/`, `static/`) and
whether AI helped, how it was reviewed, and what was changed by hand.

## 4. Other tests and Gherkin scenarios

**Jana (booking tests and Gherkin):** the Gherkin scenarios and behave step
definitions were written with AI assistance, then run and pushed from
Codespaces (stated in the description of PR #11).

**Review of this work (Menna):** we reviewed PR #10 and PR #11 after they
were merged and left review comments. The review found that the Gherkin
scenarios miss several stories that the pytest tests do cover, and it listed
extra test cases to add. PR #11 was merged before the review, which goes
against our Definition of Done, so we agreed to wait for the review next time.

TODO (team): Mai (ride/search/booking tests, CI pipeline) should add whether
she used AI, and what she corrected.

## 5. Sprint reviews, retros and feedback (Menna)

The sprint reviews, the retros and `feedback.md` were drafted with AI
assistance from data given by the team: the Jira stories and points, the Git
history, pull request reviews and the testers' answers. The team checks and
edits them.

## Rules we follow

- AI output is never merged without running the tests and passing CI.
- Every pull request needs one approving review from a teammate.
- We do not accept AI-written text about things that did not happen.