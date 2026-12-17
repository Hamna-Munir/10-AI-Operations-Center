# Architecture

> **Status:** Day 64 foundation. Items marked ✅ exist today; items marked 🔜 are planned for the day shown.

## 1. Goal

AI Operations Center is a single dashboard that manages business tasks, runs automation workflows, and shows the status and result of every action. Routine work follows **rules**; ambiguous work (reading, summarizing, drafting) is delegated to an **AI agent**; sensitive actions require **human approval**.

## 2. Layers

```mermaid
flowchart TB
    UI["1. Dashboard (Streamlit)<br/>app.py, pages/"]
    WF["2. Workflow Engine<br/>src/workflows"]
    AI["3. AI Agents<br/>src/agents"]
    INT["3. Integrations<br/>src/integrations"]
    SVC["Services<br/>src/services"]
    CORE["Core<br/>src/core: config, schemas, database"]
    DB[("SQLite<br/>database/operations.db")]
    EXT["External services<br/>email, calendar, CRM (mock or live)"]

    UI --> WF
    UI --> SVC
    WF --> AI
    WF --> INT
    WF --> SVC
    AI --> INT
    INT --> EXT
    WF --> CORE
    SVC --> CORE
    CORE --> DB
```

| Layer | Responsibility | Folder | Status |
|---|---|---|---|
| Dashboard | Show tasks, KPIs, activity; collect user input and approvals | `app.py`, `pages/` | ✅ initial dashboard · 🔜 pages Day 65–68 |
| Workflow Engine | Apply rules, set priorities, route tasks, track execution | `src/workflows/` | ✅ task manager + engine (Day 65), approvals + scheduler (Day 66) |
| AI Agents | Understand requests, summarize, draft (email, reports) | `src/agents/` | ✅ email agent (Day 66) · 🔜 reporting agent (Day 68) |
| Integrations | Talk to email, calendar and CRM through one interface | `src/integrations/` | ✅ email (mock + SMTP) and calendar (mock) (Day 66) · 🔜 CRM (Day 67) |
| Services | Analytics, reports, notifications, activity log | `src/services/` | 🔜 Day 68 |
| Core | Settings, data models, database access | `src/core/` | ✅ config, schemas, database |
| Utils | Shared helpers (e.g. 3D donut chart) | `src/utils/` | ✅ helpers |

## 3. Data flow (one request)

```mermaid
flowchart LR
    T["Trigger<br/>new request or event"] --> A["AI Agent<br/>analyze and decide"]
    A --> E["Execute<br/>run automation"]
    E --> N["Notify<br/>update and inform"]
    E --> L[("Activity log")]
```

1. **Trigger:** a user creates a task, or an event arrives (for example a customer email).
2. **AI Agent:** only used when understanding is needed. Simple cases skip this step and go straight to rules.
3. **Execute:** the workflow runs its steps. Steps with side effects wait for human approval.
4. **Notify:** the user is informed and the result is written to the activity log.

## 4. Data model

### Implemented (Day 64) ✅

`tasks`

| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER PK | Auto-increment |
| `title` | TEXT | 3–200 characters |
| `category` | TEXT | Reporting, CRM, Email, Scheduling, Analysis |
| `priority` | TEXT | Low, Medium, High |
| `status` | TEXT | Pending, In Progress, Completed, Overdue |
| `created_at` | TEXT | ISO 8601, UTC |

`due_at` (optional, UTC) was added on Day 65. The same rules are enforced twice: by Pydantic models (`src/core/schemas.py`) and by `CHECK` constraints in `database/schema.sql`.

### Planned 🔜

| Table | Purpose | Day |
|---|---|---|
| ~~`workflow_runs`~~ | ✅ Built on Day 65: one row per rule execution, steps stored as JSON | 65 |
| `customers` | CRM-style customer records | 67 |
| ~~`emails`~~ | ✅ Built on Day 66: drafts and sent emails (mock or live) | 66 |
| ~~`meetings`~~ | ✅ Built on Day 66: proposed, scheduled and cancelled meetings | 66 |
| ~~`approvals`~~ | ✅ Built on Day 66: a person approves or rejects workflow steps | 66 |
| `activity_log` | Every action, who/what did it, outcome | 68 |
| `notifications` | Alerts shown to the user | 68 |

### Time handling

All timestamps are stored in **UTC** and converted to **Pakistan Standard Time (UTC+5)** only for display.

## 5. Mock vs live integrations

Every integration has a mode set in `.env`:

| Setting | Values | Meaning |
|---|---|---|
| `EMAIL_MODE` | `mock` / `live` | Simulated or real email |
| `CALENDAR_MODE` | `mock` / `live` | Simulated or real calendar |
| `CRM_MODE` | `mock` / `live` | Sample data or real CRM |

Rules:
- The default is `mock`.
- The UI always shows the current mode (System Status card).
- A mock action is never described as a real one in the UI, logs or README.
- In `mock` mode nothing leaves the system.

## 6. Technology choices

| Choice | Reason |
|---|---|
| Python | Main language of the AI Engineering roadmap |
| Streamlit | Fast to build, easy to deploy for a portfolio project |
| SQLite | No server needed, works on Streamlit deployment, enough for this scale |
| Pydantic | Validates input before it reaches the database |
| python-dotenv | Keeps secrets out of the code |
| pytest | Tests for workflows, tasks, integrations and reports (Day 70) |

## 7. Security basics

- Secrets live in `.env` (ignored by git). Only `.env.example` is committed.
- User-provided text is escaped before it is rendered as HTML.
- External actions require approval (see `workflow_design.md`).
- The local database file is git-ignored; only `schema.sql` is tracked.

## 8. Folder map

```
10-AI-Operations-Center/
├── app.py                 # dashboard entry point
├── pages/                 # one Streamlit page per module
├── src/
│   ├── core/              # config, schemas, database, security
│   ├── agents/            # operations, email, reporting agents
│   ├── workflows/         # engine, task manager, scheduler, approvals
│   ├── integrations/      # email, calendar, CRM services
│   ├── services/          # analytics, notifications, reports, activity
│   └── utils/             # helpers, validators
├── database/              # schema.sql, operations.db (git-ignored)
├── data/                  # sample tasks, customers, emails
├── tests/ docs/ evaluation/ notes/ assets/
```
