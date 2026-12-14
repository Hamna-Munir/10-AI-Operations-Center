# Day 64 — Business Automation Fundamentals

**Project:** 10-AI-Operations-Center · **Week 10, Day 1 of 7** · AI Engineering Roadmap
**Goal for today:** Build the project foundation: repository, environment, Task model, database and an initial dashboard.

---

## 1. Theory

### Concept 1: What is business automation?
Business automation means performing repetitive business tasks automatically using **predefined rules and software**.

**Example:** A customer request arrives → the system creates a task → assigns a priority → notifies the responsible person.

Benefits: saves time, reduces human error, and keeps a record of every action.

### Concept 2: Automation vs AI Agent

| Automation | AI Agent |
|---|---|
| Follows predefined rules | Decides based on context |
| `If X, then Y` | Understands the request and chooses a suitable action |
| Best for predictable workflows | Best for ambiguous tasks and flexible decisions |
| Example: "If a high-priority task arrives, notify the team" | Example: "Read the customer's email, summarize it, draft a reply" |

**The Operations Center uses both.** Rules handle routine actions. The AI agent helps where language understanding, summarization or decision-making is needed.

### Concept 3: Operations Center architecture

```
┌───────────────────────────────────────────────────┐
│ 1. Central Dashboard      → tasks, customers,     │
│                             reports, activity     │
├───────────────────────────────────────────────────┤
│ 2. Workflow Engine        → rules, priorities,    │
│                             task routing          │
├───────────────────────────────────────────────────┤
│ 3. AI + Tools             → email, scheduling,    │
│                             CRM, reporting        │
├───────────────────────────────────────────────────┤
│ 4. Execution & Monitoring → approval, result,     │
│                             status, activity log  │
└───────────────────────────────────────────────────┘
```

**Workflow flow:** `Trigger → AI Agent → Execute → Notify`

### Concept 4: Task states
Every task has a status. Today's states:

`Pending → In Progress → Completed` (and `Overdue` when a deadline is missed)

### Concept 5: Mock vs Live integrations (honesty rule)
- **mock** = sample data or a simulated action. The UI clearly shows "MOCK".
- **live** = a real external service (with credentials).
- In this project, mock functionality is **never** presented as a real integration. The `EMAIL_MODE`, `CALENDAR_MODE` and `CRM_MODE` settings in `.env` exist for exactly this reason.

---

## 2. Coding Exercise

Create a `scratch.py` file in the project root and run each exercise with `python scratch.py`.

### Exercise 1: Create a task
```python
from src.core.schemas import Task, TaskCategory, TaskPriority

task = Task(
    title="Prepare monthly sales report",
    category=TaskCategory.REPORTING,
    priority=TaskPriority.HIGH,
)
print(task)
print("Open task?", task.is_open)
```
**Expected:** `status` defaults to `Pending` and `created_at` holds the current time (UTC).

### Exercise 2: Test validation
```python
from pydantic import ValidationError
from src.core.schemas import TaskCreate

try:
    TaskCreate(title="hi", category="Email")               # title too short
except ValidationError as e:
    print("Rejected:", e.errors()[0]["msg"])

try:
    TaskCreate(title="Send update", category="Invalid")    # invalid category
except ValidationError as e:
    print("Rejected:", e.errors()[0]["msg"])
```

### Exercise 3: Use the database
```python
from src.core.database import init_db, add_task, list_tasks, status_counts, update_task_status
from src.core.schemas import TaskCreate, TaskStatus

init_db()                                   # creates tables + loads 12 sample tasks
print(status_counts())

new = add_task(TaskCreate(title="Call vendor", category="CRM", priority="High"))
print("Created ID:", new.id)

update_task_status(new.id, TaskStatus.IN_PROGRESS)
for t in list_tasks(limit=3):
    print(t.id, t.title, t.status.value)
```

### Exercise 4 (challenge): Write it yourself
Add this function to `src/core/database.py`:

```python
def high_priority_open_tasks() -> list[Task]:
    """Return all High priority tasks that are not Completed."""
```
**Hint:** use `list_tasks()` and filter the result, or write SQL with `WHERE priority = 'High' AND status != 'Completed'`.

---

## 3. Mini Project: Operations Center Foundation

### What was built today

| File | Purpose |
|---|---|
| `README.md` + `assets/banner.svg` | Professional project page |
| `requirements.txt`, `.env.example`, `.gitignore` | Dependencies, config template, secrets protection |
| `.streamlit/config.toml` | Light theme and clean toolbar |
| `src/core/config.py` | Loads settings from `.env` and validates mock/live modes |
| `src/core/schemas.py` | Task model (Pydantic): ID, title, category, priority, status, created time |
| `src/core/database.py` | SQLite helpers: init, add, list, update, status counts |
| `database/schema.sql` | `tasks` table with CHECK constraints |
| `data/sample_tasks.csv` | 12 sample tasks |
| `src/utils/helpers.py` | 3D donut chart (pure SVG) |
| `app.py` | Initial dashboard |

### What the dashboard includes
- Sidebar navigation (other pages are tagged "Day 65, 66...")
- 4 KPI cards (only **Total Tasks** is real; the others show "Available Day 66/67")
- Recent Tasks table, 3D Task Overview donut, Workflow Overview, System Status
- A **New Task** form that saves to the real database
- Draggable cards (the layout is saved in the browser)

### Task model (today's core)

| Field | Type | Detail |
|---|---|---|
| `id` | int | Assigned by the database |
| `title` | str | 3 to 200 characters |
| `category` | enum | Reporting, CRM, Email, Scheduling, Analysis |
| `priority` | enum | Low, Medium, High |
| `status` | enum | Pending, In Progress, Completed, Overdue |
| `created_at` | datetime | Stored in UTC, displayed in Pakistan time |

### How to run
```bash
python -m venv venv
venv\Scripts\activate            # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

---

## 4. Quiz

**Q1.** What does business automation mean?
- A) Letting AI do every task
- B) Performing repetitive tasks automatically with rules and software
- C) Only sending emails
- D) Building a database

**Q2.** "If a high-priority task arrives, notify the team" is an example of:
- A) An AI agent
- B) Rule-based automation
- C) An LLM prompt
- D) A database query

**Q3.** When is an AI agent more useful than rules?
- A) When every step is fixed
- B) When you only need `if X then Y`
- C) When the request is ambiguous and needs language understanding
- D) When you want to delete a database

**Q4.** Why should the `.env` file not be pushed to GitHub?
- A) It is too large
- B) It contains API keys and secrets
- C) Python cannot read it
- D) Streamlit ignores it

**Q5.** What is the main benefit of a Pydantic model?
- A) Drawing charts
- B) Validating data and rejecting bad input
- C) Increasing internet speed
- D) Writing CSS

**Q6.** What does `EMAIL_MODE=mock` mean?
- A) Real emails are being sent
- B) Email is simulated and the UI shows a mock label
- C) Email is turned off
- D) Gmail is connected

**Q7.** Why does calling `init_db()` twice not duplicate the sample tasks?
- A) The database deletes them itself
- B) `seed_sample_tasks()` only loads data when the tasks table is empty
- C) The CSV file gets locked
- D) Streamlit caches the data

**Q8.** What is the correct order of the Operations Center workflow?
- A) Notify → Execute → Trigger → AI Agent
- B) Execute → Trigger → Notify → AI Agent
- C) Trigger → AI Agent → Execute → Notify
- D) AI Agent → Notify → Trigger → Execute

<details>
<summary>Answers</summary>

1. **B**
2. **B**
3. **C**
4. **B**
5. **B**
6. **B**
7. **B**
8. **C**
</details>

---

## 5. Common Errors

| Error | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'src'` | Script was not run from the project root | Keep the terminal in the project root and run `streamlit run app.py` from there. Every `src/` subfolder needs an `__init__.py` |
| `ModuleNotFoundError: pydantic` / `streamlit` | Virtual environment not activated, or packages not installed | Run `venv\Scripts\activate`, then `pip install -r requirements.txt` |
| `'streamlit' is not recognized` | Venv is not active | Activate the venv, or use `python -m streamlit run app.py` |
| `ValidationError` (pydantic) | Title shorter than 3 characters, or invalid category | Check the input. This error is expected; the UI should show a friendly message |
| `sqlite3.IntegrityError: CHECK constraint failed` | Category or status is not one of the allowed values | Use only enum values (`Reporting`, `In Progress`, ...) |
| `ValueError: EMAIL_MODE must be one of ('mock', 'live')` | Typo in the mode value in `.env` | Use `mock` or `live` (lowercase) |
| `.env` settings are not loading | The file is still named `.env.example` | Copy `.env.example` and name the copy `.env` |
| Dashboard shows an old theme or style | Browser or Streamlit cache | Restart the server and press `Ctrl + Shift + R` |
| Drag & drop does not work | No internet (SortableJS loads from a CDN) or an old Streamlit version | Check your connection and run `pip install -U streamlit` |
| `database is locked` | Two processes are using the same `.db` file | Close extra Streamlit servers |

---

## 6. Checklist

- [ ] Understand business automation and the difference between automation and an AI agent
- [ ] Can explain the 4-layer Operations Center architecture
- [ ] Understand the mock vs live rule
- [ ] GitHub repository `10-AI-Operations-Center` created
- [ ] Virtual environment created and `requirements.txt` installed
- [ ] `.env` created from `.env.example` (and not tracked by git)
- [ ] Task model and validation tested (Exercises 1 and 2)
- [ ] Database exercise completed (Exercise 3)
- [ ] Dashboard opens with `streamlit run app.py`
- [ ] Created a task with the New Task form and saw it in the table
- [ ] Dashboard screenshot saved as `assets/screenshots/dashboard-day64.png`
- [ ] `notes/day-64.md` is complete
- [ ] Pushed to GitHub

---

## 7. GitHub Push

### First time (initialize the repo)
```bash
git init
git branch -M main
git remote add origin https://github.com/Hamna-Munir/10-AI-Operations-Center.git
```

### Check before pushing
```bash
git status
```
These must **not** appear: `.env`, `venv/`, `__pycache__/`, `database/operations.db`.
These **should** appear: `.env.example`, `.streamlit/config.toml`, `database/schema.sql`, `data/sample_tasks.csv`.

### Commit and push
```bash
git add .
git commit -m "Day 64: project foundation, task model, SQLite database and initial dashboard"
git push -u origin main
```

### Repository settings (on GitHub)
- Paste the description into the **About** section
- Add topics: `ai-agents` `business-automation` `workflow-automation` `streamlit` `python` `ai-engineering` `operations-dashboard` `crm` `task-management` `human-in-the-loop` `llm` `portfolio-project`

---

## 8. Skill Learned

- The difference between business automation and AI agents
- Multi-layer architecture design (dashboard, workflow engine, AI + tools, monitoring)
- Data validation with Pydantic and the use of enums
- SQLite database design (CHECK constraints, indexes, seeding)
- Configuration management (`.env`, mock/live modes)
- Building a Streamlit dashboard (custom CSS, SVG icons, 3D chart, drag & drop)
- Honest engineering: clearly marking anything that is not a real feature in the UI

**Tomorrow (Day 65):** Task & Workflow Engine: creating and updating tasks, priorities, status transitions and workflow execution.
