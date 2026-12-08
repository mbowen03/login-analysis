COURSE = "625"
NETID = "mbowen03"

"""Login analysis audit bot.

Loads the login log and employee data, answers each audit question with its
own function, and regenerates FACTS.md from scratch on every run. Never
hand-edit FACTS.md.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write image files; no display needed
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LOGIN_LOG_PATH = DATA_DIR / "login_log.csv.gz"
EMPLOYEE_PATH = DATA_DIR / "employee_data.csv"
FACTS_PATH = BASE_DIR / "FACTS.md"

DAY_ORDER = [
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
]

# Chart styling: one series, so one hue and no legend; text in neutral inks.
CHART_BAR = "#257de0"
CHART_HIGHLIGHT = "#f47230"
CHART_EXPECTED = "#b5b5b5"
CHART_TEXT = "#191919"
CHART_TEXT_MUTED = "#666666"
CHART_GRID = "#e5e5e5"


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_login_log():
    """Load every login attempt, one row per attempt.

    All columns are read as text exactly as they appear in the file, so
    nothing is silently changed. Parsed helper columns are added alongside:
      LogEntryNum   - LogEntry as an integer
      LoginDate     - Date (YYYY-MM-DD) as a date
      LoginDateTime - Date + LoginTime (HH:MM:SS) as a timestamp
    """
    log = pd.read_csv(LOGIN_LOG_PATH, dtype=str, keep_default_na=False)
    log["LogEntryNum"] = log["LogEntry"].astype(int)
    log["LoginDate"] = pd.to_datetime(log["Date"], format="%Y-%m-%d")
    log["LoginDateTime"] = pd.to_datetime(
        log["Date"] + " " + log["LoginTime"], format="%Y-%m-%d %H:%M:%S"
    )
    return log


def load_employees():
    """Load every employee, one row per employee.

    The HR data is not altered: columns are kept as text exactly as in the
    file, and a blank EndDate stays blank. Parsed helper columns are added
    alongside (blank or missing dates become NaT):
      StartDateParsed - StartDate (M/D/YYYY) as a date
      EndDateParsed   - EndDate (M/D/YYYY) as a date; NaT means no end date
    """
    emp = pd.read_csv(EMPLOYEE_PATH, dtype=str, keep_default_na=False)
    emp["StartDateParsed"] = pd.to_datetime(
        emp["StartDate"], format="%m/%d/%Y", errors="coerce"
    )
    emp["EndDateParsed"] = pd.to_datetime(
        emp["EndDate"], format="%m/%d/%Y", errors="coerce"
    )
    return emp


# ---------------------------------------------------------------------------
# Part 2 - Login volume
# ---------------------------------------------------------------------------

def total_login_attempts(log):
    """Part 2a: total number of login attempts in the data set."""
    total = len(log)
    return (
        "### a. Total login attempts\n\n"
        f"**{total:,}** login attempts.\n"
    )


def failure_rate(log):
    """Part 2b: percentage of all login attempts that failed."""
    failures = int((log["LoginSuccess"] == "Failure").sum())
    pct = round(failures / len(log) * 100, 2)
    return (
        "### b. Percentage of logins that failed\n\n"
        f"**{pct:.2f}%** of all login attempts failed "
        f"({failures:,} of {len(log):,}).\n"
    )


def logins_by_day_of_week(log):
    """Part 2c: login attempts by day of week, with a bar chart."""
    day_names = log["LoginDate"].dt.day_name()
    counts = day_names.value_counts().reindex(DAY_ORDER, fill_value=0)
    # How many of each weekday fall in the date range, so totals are comparable.
    calendar_days = (
        log.drop_duplicates("Date")["LoginDate"].dt.day_name()
        .value_counts().reindex(DAY_ORDER, fill_value=0)
    )

    chart_name = "chart_logins_by_day_of_week.png"
    _bar_chart(
        labels=[d[:3] for d in DAY_ORDER],
        values=counts.tolist(),
        title="Login attempts by day of week",
        subtitle=(
            f"{log['Date'].min()} to {log['Date'].max()} · "
            f"{len(log):,} attempts"
        ),
        path=BASE_DIR / chart_name,
    )

    rows = "\n".join(
        f"| {day} | {counts[day]:,} | {calendar_days[day]} |"
        for day in DAY_ORDER
    )
    return (
        "### c. Login attempts by day of week\n\n"
        f"![Login attempts by day of week]({chart_name})\n\n"
        "| Day | Login attempts | Days of this weekday in the range |\n"
        "|---|---:|---:|\n"
        f"{rows}\n"
    )


def avg_attempts_per_active_day(log, emp):
    """Part 2d: average login attempts per employee per active day."""
    employee_log = log[log["UserName"].isin(emp["UserName"])]
    per_user_day = employee_log.groupby(["UserName", "Date"]).size()
    avg = round(per_user_day.mean(), 2)
    excluded = len(log) - len(employee_log)
    return (
        "### d. Average login attempts per employee per active day\n\n"
        f"**{avg:.2f}** login attempts per employee per active day.\n\n"
        "Definition used:\n"
        "- **Employee:** a username that appears in `employee_data.csv`. "
        f"Attempts by usernames not in that file are excluded "
        f"({excluded:,} attempts).\n"
        "- **Active day:** a date on which that employee made at least one "
        "login attempt, successful or failed.\n"
        "- **Calculation:** total employee login attempts "
        f"({len(employee_log):,}) ÷ number of (employee, active day) pairs "
        f"({len(per_user_day):,}).\n"
    )


# ---------------------------------------------------------------------------
# Logins per employee
# ---------------------------------------------------------------------------

def employee_login_counts(log, emp):
    """Successful and failed login totals for every employee.

    Left join: employees -> per-user login counts, so every employee is kept,
    including those who never logged in. Only the two count columns are set
    to 0 when an employee has no matching logins (a count of zero attempts is
    a real 0). No other field is filled in: missing values stay null.
    Usernames in the log with no employee record are not employees, so they
    are not in this list.
    """
    counts = (
        log.groupby(["UserName", "LoginSuccess"]).size()
        .unstack(fill_value=0)
        .reindex(columns=["Success", "Failure"], fill_value=0)
        .rename(columns={"Success": "SuccessfulLogins",
                         "Failure": "FailedLogins"})
        .reset_index()
    )

    result = emp[["UserName", "FirstName", "LastName"]].merge(
        counts, on="UserName", how="left", validate="one_to_one"
    )
    result["EmployeeName"] = (
        result["FirstName"] + " " + result["LastName"]
    ).str.strip()
    for col in ("SuccessfulLogins", "FailedLogins"):
        result[col] = result[col].fillna(0).astype(int)

    result = result[
        ["UserName", "EmployeeName", "SuccessfulLogins", "FailedLogins"]
    ].sort_values(
        ["SuccessfulLogins", "UserName"], ascending=[False, True],
        kind="mergesort",
    )

    out_name = "employee_logins.csv"
    result.to_csv(BASE_DIR / out_name, index=False)

    never = int(((result["SuccessfulLogins"] == 0)
                 & (result["FailedLogins"] == 0)).sum())
    return (
        "### Successful and failed logins per employee\n\n"
        f"Saved to `{out_name}`: **{len(result):,} rows**, one per employee "
        f"in `employee_data.csv` ({never:,} of them have no login attempts, "
        "so both counts are 0).\n\n"
        "Columns: UserName, EmployeeName, SuccessfulLogins, FailedLogins. "
        "Sorted by SuccessfulLogins, highest first; ties are ordered by "
        "UserName.\n"
    )


# ---------------------------------------------------------------------------
# Failure rate by username
# ---------------------------------------------------------------------------

HIGHLIGHT_USERS = ["Admin", "EJeanneau51"]


def username_failure_rates(log, emp, top_n=15):
    """Failure rate (failed / total attempts) for every username in the log.

    Includes usernames with no employee record (IsEmployee = False). Every
    username here has at least one attempt, so no rate divides by zero.
    """
    rates = (
        log.groupby("UserName")["LoginSuccess"]
        .agg(TotalAttempts="size",
             FailedAttempts=lambda s: int((s == "Failure").sum()))
        .reset_index()
    )
    rates["IsEmployee"] = rates["UserName"].isin(emp["UserName"])
    rates["FailureRate"] = (
        rates["FailedAttempts"] / rates["TotalAttempts"] * 100
    )
    rates = rates.sort_values(
        ["FailureRate", "TotalAttempts", "UserName"],
        ascending=[False, False, True], kind="mergesort",
    )
    median = rates["FailureRate"].median()

    out_name = "username_failure_rates.csv"
    rates.assign(FailureRate=rates["FailureRate"].round(2))[
        ["UserName", "IsEmployee", "TotalAttempts", "FailedAttempts",
         "FailureRate"]
    ].to_csv(BASE_DIR / out_name, index=False)

    top = rates.head(top_n)
    chart_name = "chart_top_failure_rates.png"
    _failure_rate_chart(top, median, BASE_DIR / chart_name)

    rows = "\n".join(
        f"| {i} | {r.UserName} | {'Yes' if r.IsEmployee else 'No'} | "
        f"{r.TotalAttempts:,} | {r.FailedAttempts:,} | {r.FailureRate:.2f}% |"
        for i, r in enumerate(top.itertuples(index=False), start=1)
    )
    return (
        f"### Failure rate by username (top {top_n})\n\n"
        "Failure rate = failed attempts ÷ total attempts, for every username "
        f"that appears in the log ({len(rates):,} usernames), whether or not "
        "it matches an employee. Sorted by failure rate, highest first; ties "
        "go to the username with more attempts, then by UserName. Full list: "
        f"`{out_name}`.\n\n"
        f"Median failure rate across all usernames: **{median:.2f}%**.\n\n"
        f"![Top {top_n} usernames by failure rate]({chart_name})\n\n"
        "| # | UserName | Employee? | Total attempts | Failed | Failure rate |\n"
        "|---:|---|---|---:|---:|---:|\n"
        f"{rows}\n"
    )


# ---------------------------------------------------------------------------
# Post-termination, inactive and non-employee logins
# ---------------------------------------------------------------------------

INACTIVE_AS_OF = pd.Timestamp("2022-12-01")
INACTIVE_DAYS = 30


def post_termination_logins(log, emp):
    """Every login dated one day or more after the employee's EndDate.

    Rule: LoginDate > EndDate. Employees with a blank EndDate have no end
    date (null), so they are never compared. HR data is used as-is.
    """
    joined = log.merge(
        emp[["UserName", "FirstName", "LastName", "EndDate", "EndDateParsed"]],
        on="UserName", how="inner",
    )
    hits = joined[
        joined["EndDateParsed"].notna()
        & (joined["LoginDate"] > joined["EndDateParsed"])
    ].sort_values("LogEntryNum")
    hits = hits.assign(
        EmployeeName=(hits["FirstName"] + " " + hits["LastName"]).str.strip(),
        LoginDate=hits["Date"],
    )

    out_name = "post_termination_logins.csv"
    hits[["LogEntry", "EmployeeName", "EndDate", "LoginDate",
          "LoginSuccess"]].to_csv(BASE_DIR / out_name, index=False)

    by_user = (
        hits.groupby(["UserName", "EmployeeName", "EndDate"])
        .agg(Logins=("LogEntry", "size"),
             Successful=("LoginSuccess", lambda s: int((s == "Success").sum())),
             Failed=("LoginSuccess", lambda s: int((s == "Failure").sum())),
             FirstAfter=("Date", "min"), LastAfter=("Date", "max"))
        .reset_index()
        .sort_values(["Logins", "UserName"], ascending=[False, True])
    )
    rows = "\n".join(
        f"| {r.UserName} | {r.EmployeeName} | {r.EndDate} | {r.Logins:,} | "
        f"{r.Successful:,} | {r.Failed:,} | {r.FirstAfter} | {r.LastAfter} |"
        for r in by_user.itertuples(index=False)
    )
    successes = int((hits["LoginSuccess"] == "Success").sum())
    return (
        "### Logins after termination\n\n"
        "Every login whose Date is one day or more after the employee's "
        "EndDate (LoginDate > EndDate). Employees with a blank EndDate are "
        "never compared. EndDate is shown as it appears in "
        "`employee_data.csv` (M/D/YYYY); LoginDate as it appears in the log "
        f"(YYYY-MM-DD). Full list, sorted by LogEntry: `{out_name}`.\n\n"
        f"**{len(hits):,} logins** by **{len(by_user)} employees**: "
        f"{successes:,} successful, {len(hits) - successes:,} failed.\n\n"
        "| UserName | EmployeeName | EndDate | Logins after | Successful | "
        "Failed | First after | Last after |\n"
        "|---|---|---|---:|---:|---:|---|---|\n"
        f"{rows}\n"
    )


def inactive_accounts(log, emp):
    """Not-terminated employees with no successful login in 30+ days.

    Not terminated: blank EndDate. Last login: the employee's most recent
    successful login. TimeToLogin: days from that date to INACTIVE_AS_OF.
    """
    active_emp = emp[emp["EndDate"].str.strip() == ""]
    active_log = log[log["UserName"].isin(active_emp["UserName"])]
    last_success = (
        active_log[active_log["LoginSuccess"] == "Success"]
        .groupby("UserName")["LoginDate"].max()
    )
    no_success = sorted(
        set(active_log["UserName"]) - set(last_success.index)
    )

    result = pd.DataFrame({
        "UserName": last_success.index,
        "LastLoginDate": last_success.dt.strftime("%Y-%m-%d").values,
        "TimeToLogin": (INACTIVE_AS_OF - last_success).dt.days.values,
    })
    result = result[result["TimeToLogin"] >= INACTIVE_DAYS].sort_values(
        ["TimeToLogin", "UserName"], ascending=[False, True]
    )

    out_name = "inactive_accounts.csv"
    result.to_csv(BASE_DIR / out_name, index=False)

    rows = "\n".join(
        f"| {r.UserName} | {r.LastLoginDate} | {r.TimeToLogin} |"
        for r in result.itertuples(index=False)
    )
    no_success_note = (
        ", ".join(no_success) if no_success else "none"
    )
    return (
        f"### Inactive accounts ({INACTIVE_DAYS}+ days, not terminated)\n\n"
        "Employees with a blank EndDate and at least one successful login, "
        "whose most recent successful login is "
        f"{INACTIVE_DAYS} or more days before "
        f"{INACTIVE_AS_OF:%Y-%m-%d}. TimeToLogin = "
        f"{INACTIVE_AS_OF:%Y-%m-%d} − LastLoginDate, in days. "
        f"Saved to `{out_name}`.\n\n"
        f"Not-terminated employees: {len(active_emp):,}; with at least one "
        f"login attempt: {active_log['UserName'].nunique():,}; with at least "
        f"one successful login: {len(last_success):,}. Attempts but no "
        f"successful login (no last-login date, so not ranked): "
        f"{no_success_note}.\n\n"
        f"**{len(result)} accounts** with {INACTIVE_DAYS}+ days since their "
        "last successful login.\n\n"
        "| UserName | LastLoginDate | TimeToLogin |\n"
        "|---|---|---:|\n"
        f"{rows}\n"
    )


def non_employee_logins(log, emp):
    """Login attempts whose username is not in the employee file."""
    unmatched = log[~log["UserName"].isin(emp["UserName"])]
    successes = int((unmatched["LoginSuccess"] == "Success").sum())
    failures = unmatched[unmatched["LoginSuccess"] == "Failure"]

    by_country = (
        failures["Country"].value_counts()
        .rename_axis("Country").reset_index(name="FailedAttempts")
        .sort_values(["FailedAttempts", "Country"], ascending=[False, True])
    )
    out_name = "non_employee_failures_by_country.csv"
    by_country.to_csv(BASE_DIR / out_name, index=False)

    hk_sar = int((failures["Country"] == "Hong Kong S.A.R.").sum())
    hk_china = int(((failures["Country"] == "China")
                    & (failures["State"] == "Hong Kong Island")).sum())

    users = unmatched["UserName"].value_counts()
    user_list = ", ".join(f"`{u}` ({n:,})" for u, n in users.items())
    rows = "\n".join(
        f"| {r.Country} | {r.FailedAttempts:,} |"
        for r in by_country.itertuples(index=False)
    )
    return (
        "### Login attempts that match no employee\n\n"
        f"**{len(unmatched):,} attempts** use a username not found in "
        f"`employee_data.csv`: {user_list}.\n\n"
        f"- Succeeded: **{successes:,}**\n"
        f"- Failed: **{len(failures):,}**\n\n"
        f"Failures by country ({len(by_country)} countries), as recorded in "
        f"the log. Saved to `{out_name}`.\n\n"
        "Note on Hong Kong: the log names it two ways. Some rows have "
        "Country `Hong Kong S.A.R.`; others have Country `China` with State "
        "`Hong Kong Island`. Countries are reported exactly as the log "
        "records them, so those rows are not merged. Among these failures: "
        f"{hk_sar:,} rows say `Hong Kong S.A.R.`, and {hk_china:,} of the "
        "`China` rows have State `Hong Kong Island`.\n\n"
        "| Country | Failed attempts |\n"
        "|---|---:|\n"
        f"{rows}\n"
    )


# ---------------------------------------------------------------------------
# Log integrity
# ---------------------------------------------------------------------------

def missing_log_entries(log):
    """Every LogEntry number missing between the first and last entry.

    LogEntry should rise by exactly 1 per attempt. Numbers before the first
    or after the last entry in the file cannot be detected, so the check
    covers the range min(LogEntry) .. max(LogEntry).
    """
    present = pd.Index(log["LogEntryNum"].unique())
    first, last = int(present.min()), int(present.max())
    full = pd.RangeIndex(first, last + 1)
    missing = full.difference(present)

    out_name = "missing_log_entries.csv"
    pd.DataFrame({"MissingLogEntry": missing}).to_csv(
        BASE_DIR / out_name, index=False
    )

    # A gap is a run of consecutive missing numbers.
    gaps = int((pd.Series(missing).diff() != 1).sum()) if len(missing) else 0
    duplicates = int(log["LogEntryNum"].duplicated().sum())
    return (
        "### Missing LogEntry numbers\n\n"
        "LogEntry should increase by exactly 1 for every attempt, with no "
        f"gaps. Checked range: {first:,} to {last:,} "
        f"({len(full):,} numbers expected, {len(present):,} present; "
        f"{duplicates:,} duplicate LogEntry values). Full list, sorted "
        f"ascending: `{out_name}`.\n\n"
        f"**{len(missing):,} LogEntry numbers are missing**, in "
        f"{gaps:,} separate gaps.\n"
    )


def gap_neighbours(log, top_n=10):
    """The login just before and just after every LogEntry gap.

    Saves one row per gap, then compares how often each username sits next
    to a gap with how often it would by chance, given its login volume:
      - overall:   share of all logins x number of neighbour rows
      - same hour: for each neighbour row, the username's share of logins in
                   that row's date-and-hour, summed over all neighbour rows.
    Also counts gaps and missing numbers per day.
    """
    ordered = log.sort_values("LogEntryNum").reset_index(drop=True)
    step = ordered["LogEntryNum"].diff()
    after = ordered[step > 1]
    before = ordered.loc[after.index - 1]

    def side(rows, prefix):
        return pd.DataFrame({
            f"{prefix}LogEntry": rows["LogEntryNum"].values,
            f"{prefix}UserName": rows["UserName"].values,
            f"{prefix}Date": rows["Date"].values,
            f"{prefix}LoginTime": rows["LoginTime"].values,
            f"{prefix}LoginSuccess": rows["LoginSuccess"].values,
        })

    gaps = pd.concat([side(before, "Before"), side(after, "After")], axis=1)
    gaps.insert(0, "MissingFrom", gaps["BeforeLogEntry"] + 1)
    gaps.insert(1, "MissingTo", gaps["AfterLogEntry"] - 1)
    gaps.insert(2, "MissingCount", gaps["MissingTo"] - gaps["MissingFrom"] + 1)
    gaps.insert(0, "Gap", range(1, len(gaps) + 1))

    out_name = "gap_neighbours.csv"
    gaps.to_csv(BASE_DIR / out_name, index=False)

    # --- Username comparison -------------------------------------------------
    neighbours = pd.concat([
        before.assign(Side="Before"), after.assign(Side="After"),
    ])
    neighbours = neighbours.assign(
        Gap=list(range(1, len(gaps) + 1)) * 2,
        Hour=neighbours["Date"] + " " + neighbours["LoginTime"].str[:2],
    )
    n_rows = len(neighbours)

    overall_share = log["UserName"].value_counts() / len(log)
    log_hour = log["Date"] + " " + log["LoginTime"].str[:2]
    hour_share = (
        log.groupby([log_hour, "UserName"]).size()
        / log.groupby(log_hour).size()
    )
    hours_with_neighbours = neighbours["Hour"].value_counts()

    def expected_same_hour(user):
        return sum(
            n * hour_share.get((hour, user), 0.0)
            for hour, n in hours_with_neighbours.items()
        )

    per_user = (
        neighbours.groupby("UserName")
        .agg(Appearances=("Gap", "size"), Gaps=("Gap", "nunique"))
        .reset_index()
        .sort_values(["Appearances", "Gaps", "UserName"],
                     ascending=[False, False, True])
        .head(top_n)
    )
    table_rows = []
    for r in per_user.itertuples(index=False):
        mine = neighbours[neighbours["UserName"] == r.UserName]
        b = mine[mine["Side"] == "Before"]
        a = mine[mine["Side"] == "After"]
        exp_all = n_rows * overall_share[r.UserName]
        exp_hour = expected_same_hour(r.UserName)
        dates = ", ".join(sorted(mine["Date"].unique()))
        table_rows.append(
            f"| {r.UserName} | {r.Appearances} | {r.Gaps} | "
            f"{exp_all:.2f} | {exp_hour:.2f} | "
            f"{r.Appearances / exp_hour:.2f}× | "
            f"{(b['LoginSuccess'] == 'Success').sum()} of {len(b)} | "
            f"{(a['LoginSuccess'] == 'Success').sum()} of {len(a)} | "
            f"{dates} |"
        )

    # --- Per-day counts ------------------------------------------------------
    spans_days = int((gaps["BeforeDate"] != gaps["AfterDate"]).sum())
    per_day = (
        gaps.groupby("AfterDate")
        .agg(Gaps=("Gap", "size"), MissingEntries=("MissingCount", "sum"))
        .reset_index().sort_values("AfterDate")
    )
    day_rows = "\n".join(
        f"| {r.AfterDate} | {pd.Timestamp(r.AfterDate):%A} | {r.Gaps} | "
        f"{r.MissingEntries} |"
        for r in per_day.itertuples(index=False)
    )

    return (
        "### Logins next to LogEntry gaps\n\n"
        f"For each of the {len(gaps):,} gaps, the login immediately before "
        "and immediately after it "
        f"({n_rows:,} neighbour rows, {neighbours['UserName'].nunique():,} "
        f"usernames). One row per gap: `{out_name}`.\n\n"
        f"#### Usernames next to gaps most often (top {top_n})\n\n"
        "- **Appearances:** neighbour rows with this username (a username "
        "on both sides of one gap counts twice). **Gaps:** distinct gaps "
        "it is next to.\n"
        "- **Expected, overall:** the username's share of all logins × "
        f"{n_rows:,}.\n"
        "- **Expected, same hour:** for each neighbour row, the username's "
        "share of all logins in that row's date and hour, summed over all "
        "neighbour rows. This allows for gaps falling at busy times.\n"
        "- **Ratio:** Appearances ÷ Expected, same hour.\n\n"
        "| UserName | Appearances | Gaps | Expected, overall | "
        "Expected, same hour | Ratio | Before gap: successful | "
        "After gap: successful | Dates |\n"
        "|---|---:|---:|---:|---:|---:|---|---|---|\n"
        + "\n".join(table_rows) + "\n\n"
        "#### Gaps per day\n\n"
        "Dated by the login immediately after the gap. "
        f"Gaps whose before and after logins fall on different dates: "
        f"{spans_days}.\n\n"
        "| Date | Day | Gaps | Missing LogEntry numbers |\n"
        "|---|---|---:|---:|\n"
        f"{day_rows}\n"
    )


# ---------------------------------------------------------------------------
# Holidays
# ---------------------------------------------------------------------------

HOLIDAYS = {
    "2022-05-30": "Memorial Day",
    "2022-07-04": "Independence Day",
    "2022-09-05": "Labor Day",
    "2022-11-24": "Thanksgiving",
}


def holiday_logins(log):
    """Logins on each company holiday against a same-weekday baseline.

    Expected logins: the mean daily login attempts on the same weekday,
    over every non-holiday date in the log. Saturday and Sunday means (also
    excluding holidays) are given as a second comparison.
    """
    is_success = log["LoginSuccess"] == "Success"
    is_us = log["Country"] == "United States"
    daily = (
        log.assign(Success=is_success, US=is_us)
        .groupby("Date")
        .agg(LoginAttempts=("LogEntry", "size"),
             Successful=("Success", "sum"),
             DistinctUsers=("UserName", "nunique"),
             LoginAttemptsUSOnly=("US", "sum"))
    )
    daily["Weekday"] = pd.to_datetime(daily.index).day_name()
    normal = daily[~daily.index.isin(HOLIDAYS)]
    avg_sat = normal.loc[normal["Weekday"] == "Saturday",
                         "LoginAttempts"].mean()
    avg_sun = normal.loc[normal["Weekday"] == "Sunday",
                         "LoginAttempts"].mean()

    rows = []
    for date, name in HOLIDAYS.items():
        day = daily.loc[date]
        same = normal.loc[normal["Weekday"] == day["Weekday"], "LoginAttempts"]
        expected = same.mean()
        rows.append({
            "Holiday": name,
            "Date": date,
            "Weekday": day["Weekday"],
            "LoginAttempts": int(day["LoginAttempts"]),
            "Successful": int(day["Successful"]),
            "Failed": int(day["LoginAttempts"] - day["Successful"]),
            "DistinctUsers": int(day["DistinctUsers"]),
            "LoginAttemptsUSOnly": int(day["LoginAttemptsUSOnly"]),
            "AttemptsOutsideUS": int(day["LoginAttempts"]
                                     - day["LoginAttemptsUSOnly"]),
            "BaselineWeekday": day["Weekday"],
            "BaselineDays": len(same),
            "ExpectedLogins": round(expected, 2),
            "BaselineMin": int(same.min()),
            "BaselineMax": int(same.max()),
            "PctOfExpected": round(day["LoginAttempts"] / expected * 100, 2),
            "PctOfExpectedUSOnly": round(
                day["LoginAttemptsUSOnly"] / expected * 100, 2),
            "AvgSaturday": round(avg_sat, 2),
            "AvgSunday": round(avg_sun, 2),
        })
    summary = pd.DataFrame(rows)

    out_name = "holiday_summary.csv"
    summary.to_csv(BASE_DIR / out_name, index=False)

    chart_name = "chart_holiday_logins.png"
    _holiday_chart(summary, BASE_DIR / chart_name)

    table = "\n".join(
        f"| {r.Holiday} | {r.Date} | {r.Weekday} | {r.LoginAttempts:,} | "
        f"{r.LoginAttemptsUSOnly:,} | {r.AttemptsOutsideUS:,} | "
        f"{r.ExpectedLogins:,.0f} | {r.BaselineMin:,} – {r.BaselineMax:,} | "
        f"{r.PctOfExpected:.2f}% | {r.PctOfExpectedUSOnly:.2f}% | "
        f"{r.Successful:,} | {r.Failed:,} | {r.DistinctUsers:,} |"
        for r in summary.itertuples(index=False)
    )
    return (
        "## Holidays\n\n"
        "### Logins on company holidays\n\n"
        "Baseline definition: **expected logins** for a holiday is the mean "
        "number of daily login attempts on the same weekday, across every "
        "non-holiday date in the log "
        f"({summary.loc[0, 'BaselineDays']} {summary.loc[0, 'Weekday']}s for "
        "the Monday holidays; "
        f"{summary.loc[3, 'BaselineDays']} {summary.loc[3, 'Weekday']}s for "
        "Thanksgiving). The normal range is the lowest and highest day in "
        "that baseline. US-only counts attempts whose Country is "
        "`United States`. For comparison, the average non-holiday Saturday "
        f"has {avg_sat:,.0f} attempts and the average Sunday "
        f"{avg_sun:,.0f}. Saved to `{out_name}`.\n\n"
        "![Holiday logins compared with a normal day]"
        f"({chart_name})\n\n"
        "| Holiday | Date | Weekday | Login attempts | US only | "
        "Outside US | Expected | Normal range | % of expected | "
        "% of expected, US only | Successful | Failed | Distinct users |\n"
        "|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|\n"
        f"{table}\n"
    )


# ---------------------------------------------------------------------------
# Travel distance between consecutive logins
# ---------------------------------------------------------------------------

CHART_MIN_MILES = 0.1      # chart only: shorter moves are rounding noise
TRAVEL_MIN_MILES = 100     # below this, treat movement as geolocation noise
TRAVEL_MAX_MPH = 60        # faster than this would need a flight
PLANE_MPH = 500            # faster than this is impossible even by plane
EARTH_RADIUS_MILES = 3958.8


def _haversine_miles(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = (np.radians(v) for v in (lat1, lon1, lat2, lon2))
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_MILES * np.arcsin(np.sqrt(a))


def travel_distance_flags(log):
    """Flag consecutive US logins by one user that are too far apart, too fast.

    Each US login is paired with the same username's previous US login
    (ordered by date and time, then LogEntry). A pair is flagged when the
    distance is at least TRAVEL_MIN_MILES and the implied speed
    (miles / hours) is above TRAVEL_MAX_MPH.
    """
    us = log[log["Country"] == "United States"].sort_values(
        ["UserName", "LoginDateTime", "LogEntryNum"]
    )
    cols = ["LogEntry", "Date", "LoginTime", "LoginDateTime", "IPAddress",
            "State", "Latitude", "Longitude", "LoginSuccess"]
    prev = us.groupby("UserName")[cols].shift()
    pairs = pd.concat(
        [us[["UserName"]],
         prev.add_prefix("Prev"),
         us[cols].add_prefix("Next")],
        axis=1,
    )
    pairs = pairs[pairs["PrevLogEntry"].notna()].copy()

    pairs["DistanceMiles"] = _haversine_miles(
        pairs["PrevLatitude"].astype(float), pairs["PrevLongitude"].astype(float),
        pairs["NextLatitude"].astype(float), pairs["NextLongitude"].astype(float),
    )
    pairs["HoursBetween"] = (
        (pairs["NextLoginDateTime"] - pairs["PrevLoginDateTime"])
        .dt.total_seconds() / 3600
    )
    # Speed is undefined (null) when no time passed; never treated as 0.
    pairs["ImpliedMph"] = (
        pairs["DistanceMiles"]
        / pairs["HoursBetween"].where(pairs["HoursBetween"] > 0)
    )
    pairs["SameDay"] = pairs["PrevDate"] == pairs["NextDate"]
    zero_time_moves = int(
        ((pairs["HoursBetween"] <= 0) & (pairs["DistanceMiles"] > 0)).sum()
    )

    flagged_mask = (
        (pairs["DistanceMiles"] >= TRAVEL_MIN_MILES)
        & ((pairs["ImpliedMph"] > TRAVEL_MAX_MPH)
           | ((pairs["HoursBetween"] <= 0) & (pairs["DistanceMiles"] > 0)))
    )
    flagged = pairs[flagged_mask].sort_values(
        ["UserName", "PrevLoginDateTime"]
    )

    out_cols = (
        ["UserName"]
        + [f"Prev{c}" for c in cols if c != "LoginDateTime"]
        + [f"Next{c}" for c in cols if c != "LoginDateTime"]
        + ["DistanceMiles", "HoursBetween", "ImpliedMph", "SameDay"]
    )
    out = flagged[out_cols].copy()
    out["PrevLogEntry"] = out["PrevLogEntry"].astype(int)
    for c in ("DistanceMiles", "HoursBetween", "ImpliedMph"):
        out[c] = out[c].round(2)
    out_name = "distance_flags.csv"
    out.to_csv(BASE_DIR / out_name, index=False)

    chart_name = "chart_travel_distance.png"
    _travel_chart(pairs, flagged_mask, BASE_DIR / chart_name)

    max_mph = pairs["ImpliedMph"].max()
    over_plane = int((pairs["ImpliedMph"] > PLANE_MPH).sum())
    same_day = int(flagged["SameDay"].sum())
    by_user = (
        flagged.assign(Route=flagged["PrevState"] + " → " + flagged["NextState"])
        .groupby("UserName")
        .agg(Pairs=("UserName", "size"),
             Routes=("Route", lambda s: ", ".join(
                 f"{r} ({n})" for r, n in s.value_counts().items())),
             MedianMiles=("DistanceMiles", "median"),
             MinHours=("HoursBetween", "min"),
             MaxMph=("ImpliedMph", "max"))
        .reset_index().sort_values(["Pairs", "UserName"],
                                   ascending=[False, True])
    )
    user_rows = "\n".join(
        f"| {r.UserName} | {r.Pairs} | {r.Routes} | {r.MedianMiles:,.0f} | "
        f"{r.MinHours:.1f} | {r.MaxMph:.1f} |"
        for r in by_user.itertuples(index=False)
    )
    return (
        "## Travel distance\n\n"
        "### Consecutive US logins that are too far apart, too fast\n\n"
        "Each US login is paired with the same username's previous US "
        "login, ordered by date and time. Distance is the straight-line "
        "(great-circle) distance between the two latitude/longitude points; "
        "implied speed = distance ÷ hours between the logins.\n\n"
        f"Rule: a pair is flagged when the distance is **at least "
        f"{TRAVEL_MIN_MILES} miles** (smaller moves are treated as "
        "geolocation noise, since latitude/longitude are approximate) **and "
        f"the implied speed is above {TRAVEL_MAX_MPH} mph** (faster than "
        "anyone could average by car, so the trip would need a flight). "
        "A pair with no time between logins but a change of location would "
        f"also be flagged; there are {zero_time_moves} such pairs.\n\n"
        f"- Pairs checked: {len(pairs):,} "
        f"({pairs['UserName'].nunique():,} usernames)\n"
        f"- **Pairs flagged: {len(flagged):,}** "
        f"({flagged['UserName'].nunique()} usernames)\n"
        f"- **Flagged pairs on the same day: {same_day:,}**\n"
        f"- Highest implied speed of any pair: {max_mph:,.1f} mph; pairs "
        f"faster than a commercial flight ({PLANE_MPH} mph): {over_plane}\n\n"
        f"Flagged pairs saved to `{out_name}`.\n\n"
        "| UserName | Flagged pairs | Routes (previous → next state) | "
        "Median miles | Shortest hours | Highest mph |\n"
        "|---|---:|---|---:|---:|---:|\n"
        f"{user_rows}\n\n"
        f"![Distance vs hours between consecutive US logins]({chart_name})\n\n"
        "The chart shows the "
        f"{int((pairs['DistanceMiles'] >= CHART_MIN_MILES).sum()):,} pairs "
        f"at least {CHART_MIN_MILES} miles apart. The other "
        f"{int((pairs['DistanceMiles'] < CHART_MIN_MILES).sum()):,} pairs "
        "(the same or almost the same coordinates) are left out because a "
        "log scale cannot show 0 miles. None of them can be flagged.\n\n"
        + _kansas_coordinates_note(log)
    )


def _kansas_coordinates_note(log):
    """Describe how rows labelled State = Kansas are geolocated."""
    kansas = log[(log["Country"] == "United States")
                 & (log["State"] == "Kansas")]
    lat = kansas["Latitude"].astype(float)
    lon = kansas["Longitude"].astype(float)
    centroid = int(((lat == 38) & (lon == -97)).sum())
    # Kansas's eastern border is at about 94.6 degrees west.
    east = kansas[lon > -94.6]
    east_points = ", ".join(
        f"{la}, {lo} ({n:,})"
        for (la, lo), n in east.groupby(["Latitude", "Longitude"]).size()
        .sort_values(ascending=False).items()
    )
    return (
        "**Note on Kansas coordinates.** Of the "
        f"{len(kansas):,} US rows with State `Kansas`, {centroid:,} sit at "
        "exactly latitude 38, longitude −97, a generic central-US point that "
        "IP geolocation services commonly return when they cannot locate an "
        f"address more precisely. Another {len(east):,} have coordinates east "
        "of Kansas's eastern border (about 94.6° W): "
        f"{east_points}, which is in Champaign, Illinois. Distances "
        "involving these rows reflect where the geolocation service placed "
        "the IP address, not necessarily where the user was. The DGrose49 "
        "flagged pair goes from a Champaign point to the 38, −97 point.\n"
    )


# ---------------------------------------------------------------------------
# Failure streaks
# ---------------------------------------------------------------------------

STREAK_MIN_FAILURES = 5


def failure_streaks(log):
    """Runs of consecutive failed logins per user, and those ending in success.

    Each user's attempts are ordered by date and time, then LogEntry. A
    failure streak is an unbroken run of failed attempts by one user. A case
    is a streak of STREAK_MIN_FAILURES or more failures whose next attempt by
    the same user succeeded.
    """
    ordered = log.sort_values(
        ["UserName", "LoginDateTime", "LogEntryNum"]
    ).reset_index(drop=True)
    is_fail = ordered["LoginSuccess"] == "Failure"
    run_id = (
        (ordered["UserName"] != ordered["UserName"].shift())
        | (is_fail != is_fail.shift())
    ).cumsum()
    fails = ordered[is_fail].assign(Run=run_id[is_fail])

    streaks = fails.groupby("Run").agg(
        UserName=("UserName", "first"),
        FailedInRow=("LogEntry", "size"),
        FirstFailureLogEntry=("LogEntryNum", "first"),
        FirstFailureDateTime=("LoginDateTime", "first"),
        LastFailureLogEntry=("LogEntryNum", "last"),
        LastFailureDateTime=("LoginDateTime", "last"),
        FailureIPCount=("IPAddress", "nunique"),
        FailureIPs=("IPAddress", lambda s: set(s)),
        FailureStates=("State", lambda s: set(s)),
        FailureCountries=("Country", lambda s: set(s)),
    )
    streaks["NextRow"] = fails.reset_index().groupby("Run")["index"].max() + 1

    # The row after a failure run is a success only if it is the same user.
    has_next = streaks["NextRow"] < len(ordered)
    nxt = ordered.reindex(streaks["NextRow"].where(has_next).fillna(-1)
                          .astype(int))
    nxt.index = streaks.index
    streaks["EndsInSuccess"] = (
        has_next & (nxt["UserName"] == streaks["UserName"])
    )

    cases = streaks[
        (streaks["FailedInRow"] >= STREAK_MIN_FAILURES)
        & streaks["EndsInSuccess"]
    ].copy()
    s = nxt.loc[cases.index]
    cases["SuccessLogEntry"] = s["LogEntryNum"].astype(int)
    cases["SuccessDateTime"] = s["LoginDateTime"]
    cases["SuccessIPAddress"] = s["IPAddress"]
    cases["SuccessState"] = s["State"]
    cases["SuccessCountry"] = s["Country"]
    cases["SuccessIPInFailureIPs"] = [
        ip in ips for ip, ips in zip(cases["SuccessIPAddress"],
                                     cases["FailureIPs"])
    ]
    cases["SameIPThroughout"] = (
        (cases["FailureIPCount"] == 1) & cases["SuccessIPInFailureIPs"]
    )
    cases["SuccessStateInFailureStates"] = [
        st in sts for st, sts in zip(cases["SuccessState"],
                                     cases["FailureStates"])
    ]
    cases["SecondsLastFailureToSuccess"] = (
        (cases["SuccessDateTime"] - cases["LastFailureDateTime"])
        .dt.total_seconds().astype(int)
    )
    cases["MinutesFirstFailureToSuccess"] = (
        (cases["SuccessDateTime"] - cases["FirstFailureDateTime"])
        .dt.total_seconds() / 60
    ).round(2)
    for c in ("FailureStates", "FailureCountries"):
        cases[c] = cases[c].map(lambda v: "; ".join(sorted(v)))
    cases = cases.sort_values(["UserName", "FirstFailureDateTime"])

    out_name = "failure_streaks_then_success.csv"
    out = cases[[
        "UserName", "FailedInRow",
        "FirstFailureLogEntry", "FirstFailureDateTime",
        "LastFailureLogEntry", "LastFailureDateTime",
        "FailureIPCount", "FailureStates", "FailureCountries",
        "SuccessLogEntry", "SuccessDateTime", "SuccessIPAddress",
        "SuccessState", "SuccessCountry",
        "SuccessIPInFailureIPs", "SameIPThroughout",
        "SuccessStateInFailureStates",
        "SecondsLastFailureToSuccess", "MinutesFirstFailureToSuccess",
    ]].copy()
    for c in ("FirstFailureDateTime", "LastFailureDateTime",
              "SuccessDateTime"):
        out[c] = out[c].dt.strftime("%Y-%m-%d %H:%M:%S")
    out.to_csv(BASE_DIR / out_name, index=False)

    # --- Streak-length distribution (all failure streaks) -------------------
    lengths = streaks["FailedInRow"]
    dist = lengths.value_counts().sort_index()
    shown = [n for n in dist.index if n < STREAK_MIN_FAILURES]
    dist_rows = [
        f"| {n} | {dist[n]:,} | {dist[n] / len(lengths) * 100:.2f}% |"
        for n in shown
    ]
    big = int((lengths >= STREAK_MIN_FAILURES).sum())
    dist_rows.append(
        f"| {STREAK_MIN_FAILURES}+ | {big:,} | "
        f"{big / len(lengths) * 100:.2f}% |"
    )
    longest = (
        streaks.sort_values("FailedInRow", ascending=False)
        .head(3)[["UserName", "FailedInRow"]]
    )
    longest_text = ", ".join(
        f"{r.UserName} ({r.FailedInRow:,})"
        for r in longest.itertuples(index=False)
    )

    # --- Case summaries -----------------------------------------------------
    n = len(cases)
    pct = (lambda k: f"{k:,} ({k / n * 100:.1f}%)") if n else str
    case_len = cases["FailedInRow"].value_counts().sort_index()
    case_len_text = ", ".join(f"{k}: {v:,}" for k, v in case_len.items())
    top_users = cases["UserName"].value_counts().head(10)
    top_text = ", ".join(f"{u} ({c})" for u, c in top_users.items())
    elapsed = cases["MinutesFirstFailureToSuccess"]
    other_state = cases[~cases["SuccessStateInFailureStates"]]
    other_rows = "\n".join(
        f"| {r.UserName} | {r.FailedInRow:,} | {r.FailureCountries} | "
        f"{r.FailureStates} | {r.SuccessCountry} | {r.SuccessState} | "
        f"{r.SecondsLastFailureToSuccess:,} |"
        for r in other_state.itertuples(index=False)
    ) or "| (none) | | | | | | |"

    return (
        "## Failure streaks\n\n"
        "### Consecutive failed logins, and runs that end in a success\n\n"
        "Each user's attempts are ordered by date and time, then LogEntry. "
        "A failure streak is an unbroken run of failed attempts by one "
        f"user. A case is a streak of **{STREAK_MIN_FAILURES} or more "
        "failures** immediately followed by a **successful** attempt by the "
        f"same user. Cases saved to `{out_name}`.\n\n"
        "#### How long is a normal failure streak?\n\n"
        f"All {len(lengths):,} failure streaks: mean "
        f"{lengths.mean():.2f}, median {lengths.median():.0f}, 95th "
        f"percentile {lengths.quantile(0.95):.0f}, 99th percentile "
        f"{lengths.quantile(0.99):.0f}. Longest: {longest_text}.\n\n"
        "| Failures in a row | Streaks | Share |\n"
        "|---:|---:|---:|\n"
        + "\n".join(dist_rows) + "\n\n"
        f"#### {STREAK_MIN_FAILURES}+ failures followed by a success\n\n"
        f"- **Cases: {n:,}**, by **{cases['UserName'].nunique():,} "
        "users**\n"
        f"- Failures in the streak: {case_len_text}\n"
        f"- Most cases: {top_text}\n"
        f"- Success within 10 minutes of the first failure: "
        f"{pct(int((elapsed <= 10).sum()))}; within 60 minutes: "
        f"{pct(int((elapsed <= 60).sum()))}; median seconds from last "
        "failure to success: "
        f"{cases['SecondsLastFailureToSuccess'].median():,.0f}\n\n"
        "Did the success come from the same place as the failures?\n\n"
        "| Check | Cases |\n"
        "|---|---:|\n"
        "| Success from a state that appears among the failures | "
        f"{pct(int(cases['SuccessStateInFailureStates'].sum()))} |\n"
        "| Success from an IP address that appears among the failures | "
        f"{pct(int(cases['SuccessIPInFailureIPs'].sum()))} |\n"
        "| All failures and the success from one IP address | "
        f"{pct(int(cases['SameIPThroughout'].sum()))} |\n\n"
        "Cases where the success came from a state not seen in the "
        "failures:\n\n"
        "| UserName | Failures | Failure countries | Failure states | "
        "Success country | Success state | Seconds, last failure to "
        "success |\n"
        "|---|---:|---|---|---|---|---:|\n"
        f"{other_rows}\n"
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _bar_chart(labels, values, title, subtitle, path):
    """Save a single-series vertical bar chart as a PNG."""
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    bars = ax.bar(labels, values, color=CHART_BAR, width=0.6, zorder=2)
    ax.bar_label(
        bars, labels=[f"{v:,}" for v in values], padding=3,
        fontsize=9, color=CHART_TEXT,
    )
    ax.set_title(title, loc="left", fontsize=13, color=CHART_TEXT, pad=22)
    ax.text(
        0, 1.02, subtitle, transform=ax.transAxes,
        fontsize=9, color=CHART_TEXT_MUTED,
    )
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")
    )
    ax.grid(axis="y", color=CHART_GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(CHART_TEXT_MUTED)
    ax.tick_params(colors=CHART_TEXT_MUTED, length=0)
    ax.set_ylim(0, max(values) * 1.12)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def _failure_rate_chart(top, median, path):
    """Horizontal bars of failure rate, highlighted users in a second hue."""
    top = top.iloc[::-1]  # highest rate at the top of the chart
    colors = [
        CHART_HIGHLIGHT if u in HIGHLIGHT_USERS else CHART_BAR
        for u in top["UserName"]
    ]
    fig, ax = plt.subplots(figsize=(8, 6.5), dpi=150)
    bars = ax.barh(top["UserName"], top["FailureRate"], color=colors,
                   height=0.65, zorder=2)
    ax.bar_label(bars, labels=[f"{v:.2f}%" for v in top["FailureRate"]],
                 padding=3, fontsize=8.5, color=CHART_TEXT)

    ax.axvline(median, color=CHART_TEXT_MUTED, linestyle="--",
               linewidth=1.2, zorder=3)
    ax.text(median, len(top) - 0.35, f" Median, all usernames: {median:.2f}%",
            fontsize=8.5, color=CHART_TEXT_MUTED, va="bottom", ha="left")

    ax.set_title(f"Top {len(top)} usernames by login failure rate",
                 loc="left", fontsize=13, color=CHART_TEXT, pad=22)
    ax.text(0, 1.02, "Failed attempts ÷ total attempts, May–Nov 2022",
            transform=ax.transAxes, fontsize=9, color=CHART_TEXT_MUTED)
    ax.legend(
        handles=[
            matplotlib.patches.Patch(color=CHART_HIGHLIGHT,
                                     label="Admin, EJeanneau51"),
            matplotlib.patches.Patch(color=CHART_BAR,
                                     label="Other usernames"),
        ],
        loc="lower right", frameon=False, fontsize=8.5,
        labelcolor=CHART_TEXT,
    )
    ax.xaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%")
    )
    ax.set_xlim(0, 112)
    ax.set_ylim(-0.6, len(top) + 0.4)
    ax.grid(axis="x", color=CHART_GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(CHART_TEXT_MUTED)
    ax.tick_params(colors=CHART_TEXT_MUTED, length=0, labelsize=9)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def _holiday_chart(summary, path):
    """Expected vs actual logins per holiday; actual split US / outside US."""
    x = range(len(summary))
    width = 0.36
    exp_x = [i - width / 2 - 0.02 for i in x]
    act_x = [i + width / 2 + 0.02 for i in x]

    fig, ax = plt.subplots(figsize=(9, 5), dpi=150)
    ax.bar(exp_x, summary["ExpectedLogins"], width, color=CHART_EXPECTED,
           zorder=2, label="Expected (same-weekday average)")
    ax.bar(act_x, summary["LoginAttemptsUSOnly"], width, color=CHART_BAR,
           zorder=2, label="Actual, from the US")
    ax.bar(act_x, summary["AttemptsOutsideUS"], width,
           bottom=summary["LoginAttemptsUSOnly"], color=CHART_HIGHLIGHT,
           zorder=2, label="Actual, from outside the US")

    for xe, xa, r in zip(exp_x, act_x, summary.itertuples(index=False)):
        ax.text(xe, r.ExpectedLogins + 120, f"{r.ExpectedLogins:,.0f}",
                ha="center", fontsize=8.5, color=CHART_TEXT)
        label = f"{r.LoginAttempts:,}"
        if r.AttemptsOutsideUS:
            label += f"\n({r.LoginAttemptsUSOnly:,} from US)"
        ax.text(xa, r.LoginAttempts + 120, label, ha="center",
                fontsize=8.5, color=CHART_TEXT)

    ax.set_xticks(list(x))
    ax.set_xticklabels(
        [f"{h}\n{pd.Timestamp(d):%a %b} {pd.Timestamp(d).day}"
         for h, d in zip(summary["Holiday"], summary["Date"])]
    )
    ax.set_title("Holiday logins compared with a normal day", loc="left",
                 fontsize=13, color=CHART_TEXT, pad=22)
    ax.text(0, 1.02, "Login attempts per day, 2022", transform=ax.transAxes,
            fontsize=9, color=CHART_TEXT_MUTED)
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")
    )
    top = max(summary["LoginAttempts"].max(), summary["ExpectedLogins"].max())
    ax.set_ylim(0, top * 1.28)
    ax.grid(axis="y", color=CHART_GRID, linewidth=0.8, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(CHART_TEXT_MUTED)
    ax.tick_params(colors=CHART_TEXT_MUTED, length=0, labelsize=9)
    ax.legend(loc="upper right", frameon=False, fontsize=8.5, ncol=3,
              labelcolor=CHART_TEXT, bbox_to_anchor=(1, 1.0))
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def _travel_chart(pairs, flagged_mask, path):
    """Scatter of hours vs miles for pairs that moved, with the threshold."""
    moved = ((pairs["DistanceMiles"] >= CHART_MIN_MILES)
             & (pairs["HoursBetween"] > 0))
    normal = pairs[moved & ~flagged_mask]
    flagged = pairs[moved & flagged_mask]

    fig, ax = plt.subplots(figsize=(9, 5.5), dpi=150)
    ax.scatter(normal["HoursBetween"], normal["DistanceMiles"], s=6,
               color=CHART_BAR, alpha=0.25, linewidths=0, rasterized=True,
               label=f"Not flagged ({len(normal):,})", zorder=2)
    ax.scatter(flagged["HoursBetween"], flagged["DistanceMiles"], s=28,
               color=CHART_HIGHLIGHT, edgecolors="white", linewidths=0.8,
               label=f"Flagged ({len(flagged):,})", zorder=4)

    ax.set_xscale("log")
    ax.set_yscale("log")
    x_lo = pairs.loc[moved, "HoursBetween"].min() * 0.7
    x_hi = pairs.loc[moved, "HoursBetween"].max() * 1.5
    hours = np.logspace(np.log10(x_lo), np.log10(x_hi), 400)
    threshold = np.maximum(TRAVEL_MIN_MILES, TRAVEL_MAX_MPH * hours)
    ax.plot(hours, threshold, color=CHART_TEXT, linestyle="--",
            linewidth=1.2, zorder=3,
            label=f"Threshold: ≥{TRAVEL_MIN_MILES} mi and >{TRAVEL_MAX_MPH} mph")
    ax.fill_between(hours, threshold, 1e5, color=CHART_HIGHLIGHT,
                    alpha=0.06, zorder=1, linewidth=0)

    ax.set_xlim(x_lo, x_hi)
    ax.set_ylim(CHART_MIN_MILES * 0.7, pairs["DistanceMiles"].max() * 4)
    ax.set_xlabel("Hours between consecutive logins (log scale)",
                  color=CHART_TEXT_MUTED, fontsize=9)
    ax.set_ylabel("Distance in miles (log scale)",
                  color=CHART_TEXT_MUTED, fontsize=9)
    ax.xaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}")
    )
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}" if v >= 1
                                        else f"{v:g}")
    )
    ax.set_title("Distance vs time between consecutive US logins",
                 loc="left", fontsize=13, color=CHART_TEXT, pad=22)
    ax.text(0, 1.02, f"Pairs at least {CHART_MIN_MILES} miles apart; shaded area is "
            "flagged", transform=ax.transAxes, fontsize=9,
            color=CHART_TEXT_MUTED)
    ax.grid(color=CHART_GRID, linewidth=0.6, zorder=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(CHART_TEXT_MUTED)
    ax.tick_params(colors=CHART_TEXT_MUTED, labelsize=9)
    ax.legend(loc="lower right", frameon=True, facecolor="white",
              edgecolor="white", framealpha=0.9, fontsize=8.5,
              labelcolor=CHART_TEXT, markerscale=1.5)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def write_facts(sections):
    """Write FACTS.md from scratch."""
    header = (
        "# FACTS\n\n"
        f"Course {COURSE} · {NETID}\n\n"
        "Generated by `bot.py`. Do not edit by hand; rerun `python bot.py`.\n"
    )
    FACTS_PATH.write_text(header + "\n" + "\n".join(sections), encoding="utf-8")


def main():
    log = load_login_log()
    emp = load_employees()

    sections = [
        "## Part 2 — Login volume\n",
        total_login_attempts(log),
        failure_rate(log),
        logins_by_day_of_week(log),
        avg_attempts_per_active_day(log, emp),
        "## Logins per employee\n",
        employee_login_counts(log, emp),
        username_failure_rates(log, emp),
        post_termination_logins(log, emp),
        inactive_accounts(log, emp),
        non_employee_logins(log, emp),
        "## Log integrity\n",
        missing_log_entries(log),
        gap_neighbours(log),
        holiday_logins(log),
        travel_distance_flags(log),
        failure_streaks(log),
    ]
    write_facts(sections)
    print(f"Wrote {FACTS_PATH.name}")


if __name__ == "__main__":
    main()
