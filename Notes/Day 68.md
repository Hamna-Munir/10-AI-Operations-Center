# Day 68 — Automated Reporting & Notifications

**Project:** 10-AI-Operations-Center · **Week 10, Day 5 of 7** · AI Engineering Roadmap
**Goal for today:** Make the system tell you what happened: a log of every action, real notifications, and reports built from real data.

---

## 1. Theory

### Concept 1: Activity log vs notification
They look similar, but they have different jobs.

| | Activity log | Notification |
|---|---|---|
| Question it answers | "What happened?" | "What needs my attention?" |
| Who sees it | Anyone who wants the full story | The user, as a message |
| Read state | No | Yes: unread or read |
| Amount | Every event | Only important ones |
| Example | "Task #3 moved from Pending to In Progress" | "Approval needed: Send the reply" |

The activity log is an **audit trail**: it lets you reconstruct what the system did and when.

### Concept 2: Logging must never break the work
Writing to the log or creating a notification is a side job. If it fails (for example the disk is full), the real work, like creating a task, must still succeed. So these services catch database errors, write them to the Python log and carry on. A test checks exactly this.

### Concept 3: Notification levels
| Level | Used for |
|---|---|
| info | Normal news: "High-priority email task created" |
| success | Good news: "Report ready" |
| warning | Needs you: "Approval needed", "Task is overdue" |
| error | Something broke: "Workflow failed" |

A `notify` step in a rule now creates a **real notification** (before, it only wrote a line in the run). Delivery outside the app (email, push, chat) is **not built**. A notification is a record you see inside the app.

### Concept 4: Reports from real data
Every number in a report comes from the database. Two kinds of numbers:

| Kind | Example | How it is counted |
|---|---|---|
| **Snapshot** (how things are now) | Tasks by status, approvals waiting, active customers | Current table contents |
| **Period** (what happened in the last N days) | Tasks created, emails sent, meetings scheduled | Counted by the time each thing happened (created, sent, scheduled, decided) |

A "tasks completed this week" number is **not** in the report. The database does not store when a task was completed, so such a number would be a guess. A report that guesses is worse than a report that is missing a line.

### Concept 5: The agent writes the words, not the numbers
The reporting agent receives the finished numbers and writes the summary sentences around them.

| Situation | What happens |
|---|---|
| No LLM configured | A template writes the summary |
| LLM configured | The model writes it, but the answer is **rejected** if it contains a number that is not in the data |
| LLM fails or returns nothing | The template is used and the reason is shown |

This protects the report from invented figures. Rule R5 uses this agent: create a Reporting task and a report is built automatically.

### Concept 6: Exporting safely
- **Markdown** for reading and sharing.
- **CSV** for spreadsheets. If a report title starts with `=`, `+`, `-` or `@`, a spreadsheet may run it as a formula (CSV injection). A leading quote turns it back into plain text.
- A test checks that reports contain **no customer names, emails or phone numbers**.

### Concept 7: Testing time-based code
Two tests failed at first because "now" was captured before the test data was created, and the test machine was slow enough for a second to pass. Lesson: take the current time **after** the data exists, or pass a fixed time into the function.

### Concept 8: Start-up order
The sidebar now shows the unread count, so it reads the database. On a brand new database the tables did not exist yet, and the app crashed. The entry file now creates the tables **before** it draws the sidebar, and recreates them if the database file is deleted while the server is running.

---

## 2. Coding Exercise

Use a `scratch.py` file in the project root and run it with `python scratch.py`.

### Exercise 1: Read the activity log
```python
from src.core.database import init_db
from src.workflows import task_manager as tm
from src.services import activity_service as activity

init_db(seed=False)
task = tm.create_task("Write the weekly report", "Reporting", "Low")
tm.start_task(task.id)
tm.set_priority(task.id, "High")
for e in reversed(activity.recent(10)):
    print(e.event_type, "|", e.summary)
```
**Expected:**
```
task_created | Task #1 created: Write the weekly report
task_status_changed | Task #1 moved from Pending to In Progress
task_priority_changed | Task #1 priority changed from Low to High
```

### Exercise 2: Notifications and read state
```python
from src.core import database as db
from src.services import notification_service as notes

a = notes.notify("Backup finished", "All good", level="success")
b = notes.notify("Disk almost full", level="warning")
print(notes.unread_count())
notes.mark_read(a.id)
print(notes.unread_count(), [n.title for n in db.list_notifications(unread_only=True)])
```
**Expected:**
```
2
1 ['Disk almost full']
```

### Exercise 3: Generate a report
```python
from src.services import report_service as rs

report = rs.generate_report(days=7, title="My first report")
print(report.title, "|", report.generated_by)
print(report.summary)
print(report.data["tasks"]["total"], report.data["tasks"]["by_status"])
```
**Expected:**
```
My first report | template
In the last 7 days, 1 task was created and 0 workflow runs started. 1 of 1 task is open, and 0 are overdue. 0 approvals are waiting for a decision. 0 emails were sent and 0 meetings were scheduled in this period. There are 0 active customers, and 0 follow-ups are due.
1 {'Pending': 0, 'In Progress': 1, 'Completed': 0, 'Overdue': 0}
```

### Exercise 4: The reporting agent through a workflow
```python
from src.workflows import workflow_engine as we

task, runs = we.create_task_and_run("Prepare monthly sales report", "Reporting", "High")
print(runs[0].rule_id, runs[0].status.value, "|", runs[0].steps[0].detail)
```
**Expected:** `R5 Completed | Report #2 generated for the last 7 days. Open it on the Reports page.`

### Exercise 5 (challenge): A new report metric
Add the metric **"Customers without an email address"** to the CRM section of the report.
1. Count them in `build_report_data` (in `report_service.py`), under `"crm"`.
2. Show the number in the Markdown report (`render_markdown` in `reporting_agent.py`). The CSV export picks it up by itself.
3. One existing test (`test_report_numbers_match_the_data`) compares the whole `crm` dictionary. Update its expected dictionary.
4. Add a test for the new number, then run `pytest`.

---

## 3. Mini Project: Reports, Notifications and the Activity Log

### What was built today

| File | Purpose |
|---|---|
| `src/services/activity_service.py` | Record and read events. Never breaks the caller |
| `src/services/notification_service.py` | Create notifications, unread count, mark read |
| `src/services/report_service.py` | Build report numbers, save reports, export CSV |
| `src/agents/reporting_agent.py` | Write the summary (template or LLM, with the number guard) and the Markdown |
| `src/core/schemas.py`, `database/schema.sql`, `src/core/database.py` | `activity_log`, `notifications`, `reports` tables and their functions |
| `src/workflows/workflow_engine.py` | Real notify steps, events for approvals and workflows, the reporting handler for R5 |
| `src/workflows/task_manager.py`, `src/integrations/*` | Events for tasks, emails sent, meetings scheduled, customers added |
| `pages/07_Reports.py` | Generate, view and download reports |
| `pages/08_Notifications.py` | Notifications and the activity log |
| `pages/01_Dashboard.py`, `src/utils/ui.py`, `app.py` | Real activity feed, unread badge in the sidebar, safe start-up |
| `tests/test_reports.py` | 25 new tests (159 in total) |

### Where events come from
Task created, status or priority changed · workflow finished · approval requested, granted or rejected · email drafted and sent · meeting proposed and scheduled · customer added · follow-up created · report generated.

### The pages
- **Reports:** choose a period (24 hours, 7 days, 30 days) and an optional title, then generate. Each saved report shows the summary, tasks by status, workflow runs, activity numbers and customer numbers, with Markdown and CSV downloads.
- **Notifications:** an "All" or "Unread" filter, "Mark read", "Mark all as read", and a second tab with the activity log filtered by event type.
- **Sidebar:** `Notifications (3)` shows how many are unread.
- **Dashboard:** Recent Activity now shows the real log. The Generate Report button opens the Reports page.

### What is real and what is not
- **Real:** the log, the notifications, the numbers in reports, the downloads
- **In-app only:** notifications are not sent by email or push
- **Not built:** PDF export, and any metric that needs data the system does not store (for example the time a task was completed)
- **Mock by default:** email and calendar, as before. The report says which mode is on.
- **LLM summary:** tested only with a fake model

### Run the project
```bash
pytest                      # expect: 159 passed
streamlit run app.py
```

---

## 4. Quiz

**Q1.** What is the difference between the activity log and notifications?
- A) There is no difference
- B) The log records everything that happened; notifications are the important messages a user should read
- C) Notifications are stored in the log
- D) The log is only for errors

**Q2.** Why does `activity_service.record()` catch database errors instead of raising them?
- A) To hide bugs
- B) So a failing log can never stop the real work, such as creating a task
- C) Because SQLite never fails
- D) To make the log faster

**Q3.** Why is "tasks completed this week" not in the report?
- A) It is too slow to calculate
- B) The database does not store when a task was completed, so the number would be a guess
- C) Completed tasks are deleted
- D) The report has no space

**Q4.** What happens if the LLM summary contains a number that is not in the data?
- A) It is used anyway
- B) It is rejected, and the template summary is used instead
- C) The report is deleted
- D) The number is corrected automatically

**Q5.** Why does the CSV export add a quote before a title that starts with `=`?
- A) To make the title bold
- B) To stop a spreadsheet from running it as a formula
- C) To compress the file
- D) Because CSV requires it

**Q6.** Why did the two report tests fail on a slow machine?
- A) The database was locked
- B) They took "now" before creating the data, so a second could pass and change the counts
- C) Pytest was out of date
- D) Reports are random

**Q7.** Why does `app.py` create the database tables before it draws the sidebar?
- A) To make the page prettier
- B) The sidebar reads the unread count from the database, so the tables must exist on a brand new database
- C) Streamlit requires it
- D) It does not matter

**Q8.** What does `Notifications (3)` in the sidebar mean?
- A) Three notifications were sent by email
- B) There are three unread notifications
- C) There are three errors
- D) Three pages are open

<details>
<summary>Answers</summary>

1. **B**
2. **B**
3. **B**
4. **B**
5. **B**
6. **B**
7. **B**
8. **B**
</details>

---

## 5. Common Errors

| Error or message | Cause | Fix |
|---|---|---|
| The app crashes on the first start with `no such table: notifications` | Old `app.py`, which draws the sidebar before the tables exist | Use the new `app.py` (it creates the tables first) |
| `no such table` after deleting `operations.db` while the app is running | An older version cached "the tables exist" | Use the new `ui.py`. It recreates the database if the file is missing. Restarting Streamlit also fixes it |
| Reports page shows "No reports yet" | Nothing has been generated | Click **Generate report**, or create a Reporting task |
| A report says `0` for everything in the period | Sample data is old (April 2025), so nothing happened in the last 7 days | Create tasks, send an email, or choose a longer period |
| "Report ready" appears in notifications every time | Generating a report creates a success notification on purpose | Mark it read, or ignore |
| The summary says "template" | No LLM is configured, or the LLM answer used a number not in the data | Set `LLM_API_KEY` and `LLM_MODEL` in `.env`. The reason is stored with the report |
| Activity log is empty after updating | The log only records events from the moment it was added | Do something (create a task) and it appears |
| Unread badge does not change after "Mark all as read" | The page has not reloaded | Click anywhere or refresh. The page updates on the next run |
| A report CSV shows `'=...` at the start of the title | The title started with `=`. This is the safety quote | Expected |
| `ImportError: cannot import name 'report_service'` | The services files were not all copied | Replace the whole project with the zip |
| Tests fail with timing differences | A test captured the time before it created its data | Take `datetime.now()` after the data exists, or pass a fixed time |
| `StreamlitPageNotFoundError` for `pages/07_Reports.py` or `08_Notifications.py` | The page files are missing or renamed | Check the two file names exactly |

---

## 6. Checklist

- [ ] Can explain the difference between the activity log and notifications
- [ ] Can explain why logging must not break the work
- [ ] Can explain why the report has no "completed this week" number
- [ ] Can explain how the reporting agent protects the report from invented numbers
- [ ] `pytest` shows 159 passed
- [ ] Created a task and saw the event in the Activity log tab
- [ ] Created a High priority Email task and saw the "Approval needed" notification and the unread badge
- [ ] Generated a report, read it, and downloaded the Markdown and the CSV
- [ ] Created a Reporting task and saw rule R5 complete with a report
- [ ] Dashboard Recent Activity shows real events
- [ ] Exercises 1 to 4 completed
- [ ] Exercise 5 (customers without an email) completed with a test
- [ ] Screenshots saved: `assets/screenshots/reports-day68.png` and `notifications-day68.png`
- [ ] `notes/day-68.md` is complete
- [ ] Pushed to GitHub

---

## 7. GitHub Push

### Check before pushing
```bash
git status
```
These must **not** appear: `.env`, `venv/`, `__pycache__/`, `.pytest_cache/`, `database/operations.db` (it now holds your activity log, notifications and reports, which can contain business information).
These **should** appear: `pages/07_Reports.py`, `pages/08_Notifications.py`, `src/services/` (four files), `src/agents/reporting_agent.py`, `tests/test_reports.py`, `app.py`.

Do not commit downloaded report files with real data either.

### Commit and push
```bash
git add .
git commit -m "Day 68: activity log, notifications, reports and the reporting agent"
git push
```
If you upload through the GitHub website, never upload `.env` or the database file.

---

## 8. Skill Learned

- Designing an audit trail (activity log) and an alert system (notifications) as separate things
- Making side effects safe: logging that never breaks the main work
- Building reports from real data, and separating snapshot numbers from period numbers
- Refusing to report numbers that cannot be known
- Guarding AI-written text against invented numbers
- Exporting data safely (CSV formula injection) and keeping personal data out of reports
- Writing time-based tests that do not depend on speed
- Ordering application start-up so that every part finds what it needs

**Tomorrow (Day 69):** Integration & System Assembly: connect all the parts, strengthen error handling, and add approval controls.00
