# Findings and Interpretation

**Course/NetID:** [fill in, e.g. "ACC 625, jsmith22"]

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

[Does the day-of-week pattern make sense? Does the chart make anything easier to see than the numbers alone?]
Yes it makes sense. Weekdays each had about 230k–250k attempts, compared to about 60k on Saturday and about 22k on Sunday. That fits a normal work week schedule and the high volume makes sense since employees re-authenticate every time they leave and come back. Thursday is slightly lower, possibly because of Thanksgiving. 

The chart makes the weekend drop obvious right away, and shows how consistent the work week is, which is a little harder to see when comparing raw numbers.

## Part 3 — The failure-rate list

[What did you notice at the very top of the username failure-rate ranking, and why is it suspicious?]
The top username, Admin, is not an employee, and all 1,277 of its login attempts failed, coming from outside the U.S. This looks like an attack on a default account name. Although none succeeded, the volume suggests there may be no account lockout after multiple failed attempts. 

**Post-termination logins:** [A sentence or two describing what you found.] 
There were 4,595 logins, of which 3,413 were successful, that occurred at least 1 fay after the user's ending date across 5 people. KMathwen54 accounts for 3,255 of these.

**Inactive accounts (30+ days, not terminated):** [A sentence or two describing what you found.]
Two active employees have not successfully logged in for 30 or more days as of 12/1/2022. These were AFilon70 (last login August 16, 107 days) and EJeanneau51 (last login October 17, 45 days).

**Non-employee logins:** [A sentence or two describing what you found.]
1,277 attempts came from usernames not in the employee file which were all from Admin. None of them succeeded and the failures came from more than 40 countries.


## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning: My candidate is ECarluccio12, who was successfully logged in right before 11 different log gaps across 7 days, about 3.7 times more often than their normal activity would explain. 

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

[What did you expect, and what did the bot compute?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 6 — Travel distance

Your threshold and what the bot flagged:

[What threshold or rule did you use, and how many pairs did it flag?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
