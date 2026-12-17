# Code review with Band

On 16 December 2026 we used **Band Desktop** to review this project. Two agents worked in
one room, both running on Claude Code:

1. **Express Reviewer** read the code and listed the five biggest risks.
2. **Express Lead** checked each one, and ran examples where it could.

They were told not to change any files, and Git showed that none had changed. We then
checked each finding again before fixing it.

![Express Lead confirms the five findings in a Band room](images/band-review.png)

| What they found | What could have gone wrong | What we changed |
|---|---|---|
| One slightly better reading hid a long climb | A rising creatinine could be missed | A small step back no longer ends a drift, unless it is a real recovery |
| Causes of three letters or fewer were ignored | A past reaction to "ACE" or "dye" would never match | Short names are matched as whole words |
| A doctor's later note could be taken as the source of an event | The event could get the wrong date and the wrong proof | Only hospital records can support an event |
| A vague date such as "March 2024" sorted as the newest | An old event could be shown instead of a recent one | Vague dates count as the oldest |
| Two problems on the same day could be mixed up | A kidney injury could get the name of a bleed | Events are only joined when the day has one body system |

Each fix has its own test in `backend/tests/test_app.py`. We also compared the old and new
drift rules on 200,000 random series: the new rule found 2,747 more climbs and lost none.
