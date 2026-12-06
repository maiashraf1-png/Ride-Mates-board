# User Feedback

We tested the live site (https://malakelmligy.pythonanywhere.com/) with
3 real users who are not part of the team. They are friends of a team member
(Menna). Each one opened the site without any explanation and tried to book
a ride.

## Questions asked

1. Did you understand what to do without an explanation?
2. What confused you the most?
3. What is missing?

## Results

| Question | What the 3 testers said |
|----------|-------------------------|
| Could they book a ride? | Yes, all of them booked a ride successfully. |
| What confused them? | Nothing confused them. |
| What is missing? | A more attractive design and more animations. |

## Changes made because of the feedback

**Change 1 (code):** the testers asked for a nicer look and more animations.
We added smooth hover and entrance animations to ride cards, tabs and
buttons in `static/index.html` (CSS only, no logic changed). Animations are
turned off for users who prefer reduced motion.

**Change 2 (backlog):** new user story "As a user, I want a more polished
interface with subtle animations so that using the site feels pleasant".

## Our own observation (not from the testers)

A team member noticed that passwords do not need a special character. We
added a backlog story for stronger password rules.