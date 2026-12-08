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

Your candidate and one-sentence reasoning: ECarluccio12 appeared next to 11 gaps on 7 different days which is about 3.7 times what their normal activity at those hours would predict, and 10 of those 11 logins were successful, which makes them my most likely candidate.

The agent's take:
- Agent's answer:
ECarluccio12 appears next to 11 separate LogEntry gaps across 7 of the 13 days on which gaps occurred, compared with about 3 expected from their share of logins in those same hours (3.68×), the highest ratio of any username in the top 10. Even after controlling for the gaps clustering in busy afternoon hours, ECarluccio12 is the only user whose proximity to deleted records stands out clearly, although being next to a gap shows only that they were active then, not that they deleted anything.

- Do you agree? [yes/no, and why or why not]
I agree because it sticks to what the data shows and admits that being next to a gap only proves that ECarluccio12 was active, not that they deleted anything. With 340 users compared this could happen by luck. This shows that this is a lead worth following up by running the opportunity test and confirming whether this account could delete login records. 

## Part 5 — Holidays

Your baseline/expectation and what the bot found: I expected holidays to ave far fewer logins than a normal weekday. Memorial Day, Labor Day, and Thanksgiving each had under 200 which is about 2% of normal. July 4th had 8,533 but 8,444 were failed attempts from North Korea. 

[What did you expect, and what did the bot compute?]

The agent's take:
- Agent's answer:
I committed and pushed the holiday work as a02e70d; the GitHub branch matches.

No table came through in your message, so this answer uses the holiday table in FACTS.md.

Which holiday doesn't match: Independence Day (Mon, July 4)

Three holidays look like a closed office. Memorial Day had 164 logins, Labor Day 169 and Thanksgiving 180, about 2% of a normal day's 8,004–8,095. July 4 had 8,533 attempts, 105% of a normal Monday. That's higher than the expected 8,095 and within the normal range.

The total hides what happened:

8,444 of those attempts came from North Korea, all aimed at one account, EJeanneau51, and every one failed.
They came from 100 different IP addresses between 04:11 and 06:31, about 60 a minute.
Without them, July 4 had 89 US logins (1.1% of expected). That's the quietest of the four holidays, so the real workforce did behave as expected.

What doesn't match the expectation is an automated password-guessing attack, apparently timed for a holiday at 4 a.m. when nobody would be watching.

What I'd investigate
Was EJeanneau51's account broken into? All 8,444 attempts failed. But EJeanneau51 then logged in successfully from the US 1,233 times and stopped completely on Oct 17. That makes them one of only two not-terminated employees inactive for 30+ days.
Check whether the password was reset after July 4.
Check whether any US logins after July 4 came from unusual IP addresses.
Check whether the Oct 17 stop links to an account lockout, a leave, or something else.
Why didn't account lockout stop it? 8,444 failures against one account in about 2.5 hours suggests there's no lockout or rate limit, or that it didn't work. For a SOC 2 audit that's a gap in a key control, whatever happened to the account.
Was the attack noticed? Look for security alerts, incident tickets or a response between July 4 and July 5. If no one noticed 8,000+ failures from a sanctioned country, that's a monitoring failure, separate from the lockout question.
Why EJeanneau51? Ask whether the username or password had been exposed, for example through phishing or a breach elsewhere. Also ask whether this person has access that's worth more to an attacker than most.
The 100 IP addresses. Check whether they appear anywhere else in the log, on other days or against other accounts. Also check whether they overlap with the IP addresses behind the Admin attempts, which also came from abroad and also all failed. If they overlap, both could be one attacker.
Why the log is out of order. The 88 rows that break time order are all part of this attack. Ask IT whether the attack rows were written late in a batch, or whether they carry the attacker's own clock. Either way, it's worth knowing whether the logging system records attack traffic accurately.

A caution for the write-up: "105% of expected" on its own would suggest July 4 was a normal working day. The US-only column is what shows it wasn't.
- Do you agree? [yes/no, and why or why not]
I agree. July 4th was the only holiday that doesn't match because of the attack on EJeanneau51. Biggest concern is that large number of failed attempts never triggered a lockout. 


## Part 6 — Travel distance

Your threshold and what the bot flagged:

[What threshold or rule did you use, and how many pairs did it flag?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
