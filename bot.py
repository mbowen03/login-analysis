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
    ]
    write_facts(sections)
    print(f"Wrote {FACTS_PATH.name}")


if __name__ == "__main__":
    main()
