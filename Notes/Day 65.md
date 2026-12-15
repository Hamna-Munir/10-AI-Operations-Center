# Day 65 — Task & Workflow Engine

**Project:** 10-AI-Operations-Center · **Week 10, Day 2 of 7** · AI Engineering Roadmap
**Goal for today:** Make tasks manageable and automatic: due dates, a task lifecycle with rules, a workflow engine that records every run, and the Tasks and Workflows pages.

---

## 1. Theory

### Concept 1: The task lifecycle is a state machine
A task can only move between certain statuses. The allowed moves are defined once, in one place, and every part of the app uses them.

```
Pending ──> In Progress ──> Completed (final)
   │             │
   └──> Overdue <┘ ──> In Progress / Completed
```

| From | Allowed next |
|---|---|
| Pending | In Progress, Overdue |
| In Progress | Completed, Overdue |
| Overdue | In Progress, Completed |
| Completed | none (final) |

**Why it matters:** without rules, bad data creeps in (for example a task that goes from Pending straight to Completed, or a finished task that reopens). The UI never even offers an invalid move, and the code rejects it too.

### Concept 2: Rules as data
A rule is described, not coded:

```
Rule R2: when status becomes Overdue
         -> raise priority to High
         -> notify the team
```

In the code a rule is a small data object: an ID, a trigger, conditions (`{"category": "Email", "priority": "High"}`) and a list of steps. The engine reads the rules and runs them. **Adding a rule does not change the engine.**

| Rule | Trigger | Condition | Steps |
|---|---|---|---|
| R1 | Task created | Email + High | Notify, then draft a reply (needs approval) |
| R2 | Status changed | Status = Overdue | Raise priority to High, notify |
| R3 | planned (Day 67) | needs the CRM module | — |
| R4 | Task created | Scheduling | Propose a meeting time (needs approval) |
| R5 | Task created | Reporting | Hand to the reporting agent |

### Concept 3: Workflow runs
Every time a rule fires for a task, the engine creates a **run** and stores it: the rule, the task, a status and every step with its outcome.

| Run status | Meaning |
|---|---|
| Running | In progress |
| Completed | Every step finished |
| Waiting | Stopped at a step that needs human approval, or a handler that is not built yet |
| Failed | A step raised an error. The error text is saved |

| Step status | Meaning |
|---|---|
| done | Finished |
| waiting | Needs approval or a missing handler |
| failed | Error (recorded, never hidden) |
| skipped | Nothing to do (for example priority is already High) |
| pending | Not reached because an earlier step stopped the run |

### Concept 4: Waiting is not done (honesty rule, continued)
If a step needs approval, or the module that should handle it does not exist yet, the engine marks it **waiting**. It is never shown as done. Real handlers are plugged in later with `register_route_handler(...)`.

### Concept 5: Safe engineering habits used today
- **Idempotency:** a rule that is already waiting for a task is not started a second time.
- **Fail visibly:** if a step crashes, the run is marked Failed with the exact error, and later steps stay pending.
- **Database migration:** the new `due_at` column is added to existing databases with `ALTER TABLE`, so no data is lost.
- **UTC storage:** all times are stored in UTC and shown in Pakistan time (UTC+5).
- **One place for shared UI:** styling, icons and the sidebar now live in `src/utils/ui.py`, so every page looks the same.

---

## 2. Coding Exercise

Use a `scratch.py` file in the project root and run it with `python scratch.py`.

### Exercise 1: Task lifecycle
```python
from src.core.database import init_db
from src.workflows import task_manager as tm

init_db()
task = tm.create_task("Prepare invoice", "Email", "Medium")
tm.start_task(task.id)
tm.complete_task(task.id)

try:
    tm.change_status(task.id, "Pending")        # not allowed
except tm.InvalidTransition as error:
    print(error)
```
**Expected:** `Cannot move a task from 'Completed' to 'Pending'. Allowed: none (final state).`

### Exercise 2: Run a workflow
```python
from src.workflows import workflow_engine as we

task, runs = we.create_task_and_run("Reply to ABC Corp", "Email", "High")
for run in runs:
    print(run.rule_id, run.status.value)
    for step in run.steps:
        print("  -", step.name, "->", step.status.value)
```
**Expected:** rule `R1` with status `Waiting`; the first step is `done`, the second (the reply) is `waiting` for approval.

### Exercise 3: Overdue check
```python
from datetime import datetime, timedelta, timezone
from src.workflows import task_manager as tm, workflow_engine as we

tm.create_task("Late report", "Analysis", "Low",
               due_at=datetime.now(timezone.utc) - timedelta(days=1))

for task, runs in we.refresh_overdue_and_run():
    print(task.title, task.status.value, task.priority.value, [r.status.value for r in runs])
```
**Expected:** `Late report Overdue High ['Completed']`

### Exercise 4 (challenge): Add a rule yourself
In `src/workflows/workflow_engine.py`, add a rule **R6** to the `RULES` tuple: when an **Analysis** task with **High** priority is created, notify the team.

```python
Rule(
    id="R6",
    name="High-priority analysis",
    description="A High priority Analysis task is created: notify the team.",
    trigger=WorkflowTrigger.TASK_CREATED,
    when={"category": "Analysis", "priority": "High"},
    steps=(
        StepSpec("notify", "Notify the team", {"message": "High-priority analysis task created: {title}"}),
    ),
),
```
Then:
1. Create an Analysis task with High priority and check that run R6 is `Completed`.
2. Run `pytest`. One existing test (`test_rules_are_plain_data`) will fail because it expects only four rules. Update its expected list to include `"R6"`.
3. Write a new test for R6 in `tests/test_workflows.py`.

---

## 3. Mini Project: Task & Workflow Engine

### What was built today

| File | Purpose |
|---|---|
| `src/workflows/task_manager.py` | Create tasks, enforce the lifecycle, set priority, mark overdue |
| `src/workflows/workflow_engine.py` | Rules, actions, running rules, recording runs |
| `src/core/schemas.py` | Added `due_at`, `is_overdue()` and the workflow models |
| `src/core/database.py` | `get_task`, filters, `update_task_priority`, workflow run storage, automatic migration |
| `database/schema.sql` | `due_at` column and the `workflow_runs` table |
| `src/utils/ui.py` | Shared styling, icons, sidebar navigation and run display |
| `pages/02_Tasks.py` | Tasks page |
| `pages/03_Workflows.py` | Workflows page |
| `pages/01_Dashboard.py` | Redirect to the dashboard |
| `app.py` | Rebuilt on `ui.py`; New Task now starts workflows |
| `tests/test_tasks.py`, `tests/test_workflows.py`, `pytest.ini` | 35 automated tests |
| `docs/architecture.md`, `docs/workflow_design.md` | Updated with what is built |

### Tasks page
- Summary cards: total, in progress, overdue, workflows waiting
- Filters: search, status, category, priority
- New task form with an optional due date and time
- Check overdue button
- Task table with a Workflow column
- Manage Task panel: only valid status moves are offered, priority can be changed, and every workflow run for the task is shown with its steps

### Workflows page
- Summary of runs (total, completed, waiting, failed)
- Every rule shown with its trigger, conditions and steps, including approval tags and handlers that are not built yet
- Run log with filters; each run opens to show its steps
- Run overdue check button

### What is real and what is waiting
- **Real today:** lifecycle rules, due dates, overdue detection, priority escalation (R2), run logging
- **Waiting by design:** the reply to an email (R1), scheduling (R4) and reporting (R5). They show as Waiting until the approval manager (Day 66) and the agents (Day 66 to 68) exist
- **Notifications:** the notify step only records its message in the run. Real notifications arrive on Day 68

### Run the project
```bash
pip install -r requirements.txt
pytest                      # expect: 35 passed
streamlit run app.py
```

---

## 4. Quiz

**Q1.** Why does the task manager reject a move from Pending straight to Completed?
- A) Python does not allow it
- B) The lifecycle says a task must be started first
- C) The database is read-only
- D) Streamlit blocks it

**Q2.** What is the benefit of defining rules as data?
- A) Rules run faster
- B) New rules can be added without changing the engine
- C) Rules do not need testing
- D) The database stores them

**Q3.** A step that needs approval is shown as:
- A) done
- B) failed
- C) waiting
- D) skipped

**Q4.** What happens to the remaining steps when one step fails?
- A) They all run anyway
- B) They are deleted
- C) They stay pending and the run is marked Failed with the error saved
- D) The app crashes

**Q5.** Why is a rule that is already waiting for a task not started a second time?
- A) To save disk space
- B) To avoid duplicate runs and duplicate side effects (idempotency)
- C) Because SQLite forbids it
- D) Because Python caches it

**Q6.** Why are times stored in UTC and converted only for display?
- A) UTC is faster
- B) Comparisons stay reliable and the same data works in any time zone
- C) Streamlit requires it
- D) SQLite cannot store local times

**Q7.** Why does `init_db()` run `ALTER TABLE ... ADD COLUMN due_at`?
- A) To delete old tasks
- B) To upgrade databases created on Day 64 without losing data
- C) To make the table faster
- D) To rename the table

**Q8.** Why does each test use its own temporary database?
- A) To make tests slower
- B) So tests do not affect each other or the real data
- C) Because pytest requires it
- D) To avoid writing assertions

<details>
<summary>Answers</summary>

1. **B**
2. **B**
3. **C**
4. **C**
5. **B**
6. **B**
7. **B**
8. **B**
</details>

---

## 5. Common Errors

| Error | Cause | Fix |
|---|---|---|
| `pytest.` is not recognized | A dot was typed after the command | Type `pytest` with no dot |
| `ModuleNotFoundError: No module named 'src'` when running pytest | `pytest.ini` is missing or in the wrong folder | Put `pytest.ini` in the **project root** (next to `app.py`), not in `tests/`. The output should show `configfile: pytest.ini` |
| `fatal: not a git repository` | `git init` was never run | Run `git init`, then add the remote (see section 7) |
| `Author identity unknown` on commit | Git has no name or email | `git config --global user.name "Your Name"` and `git config --global user.email "you@example.com"` |
| `InvalidTransition: Cannot move a task from ...` | The requested status change is not allowed | Use `allowed_next(status)` to see valid moves. In the UI only valid buttons appear |
| `TaskNotFound` | The task ID does not exist | Check the ID, or reload the task list |
| `StreamlitAPIException: set_page_config() ... must be the first Streamlit command` | Another `st.` call ran before `ui.page_setup(...)` | Call `ui.page_setup(...)` first on every page |
| `StreamlitPageNotFoundError` in the sidebar | A page file listed in `NAV_ITEMS` does not exist | Check that `pages/02_Tasks.py` and `pages/03_Workflows.py` exist with those exact names |
| `ImportError: cannot import name ... from 'src.utils.ui'` | An old `ui.py`, or a file that was not updated | Replace `ui.py`, `app.py` and the pages together |
| `sqlite3.OperationalError: no such column: due_at` | Old database and old `database.py` | Update `database.py` and `schema.sql`, then run the app once so the migration runs |
| A test fails after adding a rule | A test expects the old list of rules | Update the expected list in `test_rules_are_plain_data` |
| New workflow run does not appear | The rule did not match (for example an Email task with Medium priority) | Check the rule's conditions on the Workflows page |

---

## 6. Checklist

- [ ] Can explain the task lifecycle and why invalid moves are rejected
- [ ] Understand rules as data and how the engine runs them
- [ ] Understand the difference between done and waiting
- [ ] `pytest` shows 35 passed
- [ ] Dashboard, Tasks page and Workflows page all open without errors
- [ ] Created an Email task with High priority and saw run R1 as Waiting
- [ ] Created a task with a past due date, clicked Check overdue, and saw R2 complete
- [ ] Exercises 1 to 3 completed
- [ ] Exercise 4 (rule R6 and its test) completed
- [ ] Screenshots saved: `assets/screenshots/tasks-day65.png` and `assets/screenshots/workflows-day65.png`
- [ ] `notes/day-65.md` is complete
- [ ] Pushed to GitHub

---

## 7. GitHub Push

### If the folder is not a Git repository yet
```bash
git init
git branch -M main
git remote add origin https://github.com/Hamna-Munir/10-AI-Operations-Center.git
```
If you prefer to upload files through the GitHub website, upload everything except the items listed below.

### Check before pushing
```bash
git status
```
These must **not** appear: `.env`, `venv/`, `__pycache__/`, `.pytest_cache/`, `database/operations.db`.
These **should** appear: `pytest.ini`, `src/utils/ui.py`, `pages/02_Tasks.py`, `pages/03_Workflows.py`, `tests/test_tasks.py`, `tests/test_workflows.py`.

### Commit and push
```bash
git add .
git commit -m "Day 65: task lifecycle, workflow engine, workflow run log, Tasks and Workflows pages"
git push -u origin main
```

---

## 8. Skill Learned

- Modelling a lifecycle as a state machine with enforced transitions
- Designing rules as data and a small engine that runs them
- Recording every workflow run and step for auditability
- Handling "waiting" states honestly instead of faking completion
- Idempotent workflows and visible failure handling
- Safe database migrations (`ALTER TABLE` on an existing database)
- Writing automated tests with pytest (fixtures, temporary databases, parametrized cases)
- Structuring a multi-page Streamlit app with shared UI code

**Tomorrow (Day 66):** Email & Scheduling Automation: the approval manager, an email drafting agent, and the scheduling workflow, with human approval before anything is sent.
