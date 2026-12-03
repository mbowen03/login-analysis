COURSE = "625"
NETID = "mbowen03"

"""Login analysis audit bot.

Loads the login log and employee data. Each audit question will be added
as its own function, writing its results to FACTS.md.
"""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent / "data"
LOGIN_LOG_PATH = DATA_DIR / "login_log.csv.gz"
EMPLOYEE_PATH = DATA_DIR / "employee_data.csv"


def load_login_log():
    """Load every login attempt, one row per attempt.

    All columns are read as text exactly as they appear in the file, so
    nothing is silently changed. Parsed helper columns are added alongside:
      LogEntryNum  - LogEntry as an integer
      LoginDate    - Date (YYYY-MM-DD) as a date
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


def main():
    log = load_login_log()
    emp = load_employees()
    print(f"Loaded {len(log):,} login attempts and {len(emp):,} employees.")


if __name__ == "__main__":
    main()
