# Day 67 — CRM & Business Data

**Project:** 10-AI-Operations-Center · **Week 10, Day 4 of 7** · AI Engineering Roadmap
**Goal for today:** Add customers to the system, and let it notice when a customer needs a follow-up, prepare the task and the email, and wait for a person to approve.

---

## 1. Theory

### Concept 1: What a CRM is
CRM means Customer Relationship Management: one place that remembers **who your customers are, how you last talked to them, and when to talk to them next.**

| Customer field | Why it matters |
|---|---|
| `status`: Lead, Active, Inactive | A lead is a possible customer, active is a current one, inactive is paused. The dashboard counts Active customers |
| `last_contacted_at` | When we last reached out |
| `next_follow_up_at` | When to contact them next. Empty means nothing is planned |
| `email`, `phone`, `notes` | How to reach them, and context |

### Concept 2: Linking data (a foreign key)
A task can now be **about a customer**. The `tasks` table has a `customer_id` column that points to the `customers` table.

```
customers ◄─── tasks.customer_id
   id              id, title, category, customer_id ...
```

Why this matters: the system can find a customer's open follow-up, show the customer on the task, and use the customer's email address when it writes a draft.

### Concept 3: A new kind of trigger
Until now workflows started when a task was created or changed status. A follow-up starts from a **customer event**, so there is a third trigger:

| Trigger | Starts when |
|---|---|
| `task_created` | A task is created |
| `status_changed` | A task changes status |
| `customer_followup` | A customer needs a follow-up |

### Concept 4: Rule R3, the follow-up workflow
```
Customer due ──> CRM task created ──> notify ──> draft email to the customer ──> [approval] ──> send
```

1. **A follow-up is created** (by a button, or automatically for every customer whose follow-up date has arrived).
2. The system creates a **CRM task** linked to the customer, due in 2 days.
3. Rule R3 runs: it notifies the team and drafts an email **already addressed to the customer**.
4. A person reviews the draft, edits it and approves. Only then is it sent (mock mode records it, nothing is delivered).
5. After sending, the customer's **last contacted** date is updated.

### Concept 5: Do not create duplicates (idempotency)
If a customer already has an **open** follow-up task, a second one is not created. The existing task is returned instead. Once that task is Completed, a new follow-up is allowed.

### Concept 6: Mock CRM
`CRM_MODE=mock` (default) means customers live in this app's own database. `CRM_MODE=live` would mean syncing with an external CRM such as HubSpot. That is **not built**, so live mode raises a clear error instead of pretending.

### Concept 7: Safe database upgrades, again
Rule R3 needs a new trigger value, and the database has a `CHECK` constraint on that column. SQLite cannot change a constraint, so the `workflow_runs` table must be rebuilt.

| Approach | Result |
|---|---|
| Rename the old table first, then create a new one (Day 66 way) | **Breaks**: `approvals`, `emails` and `meetings` point at `workflow_runs`, and SQLite rewrites those links to the renamed table |
| Create a new table, copy rows, drop the old one, then rename the new one (today's way) | Safe: the links keep pointing at the name `workflow_runs` |

A test builds a Day 66 database with a pending approval and an email, upgrades it, and checks that nothing was lost and the links still work.

### Concept 8: Personal data
Customer data is personal data. Rules used in this project:
- The sample customers are **fictional** and use the reserved `.example` domain, so no real address can receive mail.
- Real customer data stays in the local database, which is **not pushed to GitHub**.
- Emails only go out after a person approves.

---

## 2. Coding Exercise

Use a `scratch.py` file in the project root and run it with `python scratch.py`.

### Exercise 1: Add a customer and meet the validation
```python
from src.core.database import init_db
from src.integrations import crm_service as crm

init_db(seed=False)
c = crm.add_customer("Sara Khan", "Northwind", "sara@northwind.example", status="Lead")
print(c.id, c.name, c.status.value)

try:
    crm.add_customer("Another", email="SARA@northwind.example")
except crm.CRMError as error:
    print(error)
```
**Expected:**
```
1 Sara Khan Lead
Sara Khan already uses this email address.
```

### Exercise 2: Create a follow-up, twice
```python
from src.workflows import workflow_engine as we

task, runs, created = we.create_followup_and_run(c.id)
print(created, task.title, task.category.value)
print(runs[0].rule_id, runs[0].status.value, [s.status.value for s in runs[0].steps])

task2, runs2, created2 = we.create_followup_and_run(c.id)
print(created2, task2.id == task.id)
```
**Expected:**
```
True Follow up with Sara Khan (Northwind) CRM
R3 Waiting ['done', 'done', 'waiting']
False True
```

### Exercise 3: Approve the email
```python
from src.core import database as db
from src.workflows import approval_manager as am

approval = am.pending()[0]
email = db.get_email(approval.payload["email_id"])
print(email.to_address, "|", email.subject)

db.update_email(email.id, email.to_address, email.subject,
                email.body.replace("[Add your message here]", "Do you have time this week?"))
run = we.approve_request(approval.id)
print(run.status.value, db.get_customer(c.id).last_contacted_at is not None)
```
**Expected:**
```
sara@northwind.example | Following up: Northwind
Completed True
```

### Exercise 4: Due follow-ups and the recommended action
```python
from datetime import datetime, timedelta, timezone
from src.services import analytics_service as insights

crm.add_customer("Usman Tariq", "Bluewave", "usman@bluewave.example",
                 next_follow_up_at=datetime.now(timezone.utc) - timedelta(days=1))
for item in insights.compute_insights():
    print(item.key, item.count)
print(insights.apply_action("create_followups"))
```
**Expected:**
```
followups_due 1
1 follow-up created. Review the draft emails on the Workflows page.
```

### Exercise 5 (challenge): Faster follow-ups for leads
In `create_followup_and_run` (in `workflow_engine.py`), make the task due in **1 day** for a customer whose status is **Lead**, and in 2 days for everyone else.
1. Change the due date logic.
2. Write a test in `tests/test_crm.py` that checks both cases.
3. Run `pytest`.

---

## 3. Mini Project: CRM and Follow-up Workflow

### What was built today

| File | Purpose |
|---|---|
| `src/core/schemas.py` | `Customer`, `CustomerStatus`, the new trigger, `customer_id` on tasks |
| `database/schema.sql` | `customers` table, `customer_id` on `tasks`, new trigger allowed |
| `src/core/database.py` | Customer functions, the safe `workflow_runs` rebuild, sample data loader |
| `data/sample_customers.csv` | 10 fictional customers (6 Active, 3 Leads, 1 Inactive) |
| `src/integrations/crm_service.py` | Add and edit customers with validation (mock mode) |
| `src/agents/email_agent.py` | Follow-up drafts that greet the customer by name |
| `src/workflows/workflow_engine.py` | Rule R3, `create_followup_and_run`, `run_due_followups` |
| `src/services/analytics_service.py` | New recommendation: "customers due for a follow-up" |
| `pages/06_CRM.py` | The CRM page |
| `tests/test_crm.py` | 24 new tests (134 in total) |

### The CRM page
- Summary: active customers, leads, follow-ups due, open follow-ups
- Search and status filter, **Add customer** form, **Create due follow-ups** button
- Customer table with last contacted, next follow-up (marked "due"), and the open follow-up task
- **Manage Customer** panel: details, **Create follow-up now**, edit form, recent tasks
- If you type something wrong in the Add customer form, what you typed is kept. It is cleared only after a successful save.

### The dashboard now
- **Active Customers** is a real number, with "N leads · N follow-ups due" underneath
- **Recommended actions** can create all due follow-ups in one click
- **Add Customer** in Quick Actions opens the CRM page

### Other improvements made between Day 66 and Day 67
- **Number motion:** counts on the cards and the donut count up from 0 (pure CSS)
- **Recommended actions:** things that need attention, each with an Apply and a Dismiss button
- **Today's timeline:** meetings and tasks due today on a 08:00 to 20:00 line with a "now" marker
- **Auto-check overdue:** a switch that checks every minute while the dashboard is open
- **No sidebar flicker:** `app.py` is now the one entry point (`st.navigation`). It draws the styling and the sidebar once, and then runs the chosen page.
- **Sidebar spacing fixes:** the menu no longer overlaps and text sits level with its icon

### What is real and what is not
- **Real:** customers, follow-up tasks, draft emails addressed to the customer, approvals, last-contacted dates
- **Mock by default:** email delivery
- **Not built:** syncing with an external CRM
- **Tested with fakes only:** the LLM and SMTP paths (as before)

### Run the project
```bash
pytest                      # expect: 134 passed
streamlit run app.py
```

---

## 4. Quiz

**Q1.** What does `tasks.customer_id` do?
- A) Stores the customer's phone number
- B) Links a task to the customer it is about
- C) Counts the customer's tasks
- D) Makes the task urgent

**Q2.** Why does rule R3 use a new trigger, `customer_followup`?
- A) Because customers are special in SQLite
- B) Because the workflow starts from a customer event, not from a task event
- C) Because the old triggers are broken
- D) To make the email faster

**Q3.** A customer already has an open follow-up task. What happens when you ask for another follow-up?
- A) A second task is created
- B) The old task is deleted
- C) The existing task is returned and nothing new is created
- D) An error crashes the app

**Q4.** Why is the follow-up email already addressed to the customer?
- A) The email agent guesses the address
- B) The draft step looks up the customer linked to the task and uses their email
- C) The user must always type it
- D) Gmail fills it in

**Q5.** Why was the old way of upgrading `workflow_runs` (rename first) unsafe on a Day 66 database?
- A) It was too slow
- B) Other tables point at `workflow_runs`, and SQLite rewrites those links to the renamed table
- C) SQLite forbids renaming
- D) It deleted all tasks

**Q6.** What happens to the form fields if you submit the Add customer form with an invalid email?
- A) Everything is cleared
- B) What you typed stays, and an error is shown
- C) The customer is saved anyway
- D) The page reloads empty

**Q7.** When is a customer's `last_contacted_at` updated?
- A) When the draft is written
- B) When the follow-up task is created
- C) When the follow-up email is actually sent (after approval)
- D) Every hour

**Q8.** Why are the sample customers' emails on the `.example` domain?
- A) It is shorter
- B) It is reserved for examples, so no real person can receive mail
- C) Python requires it
- D) It is faster

<details>
<summary>Answers</summary>

1. **B**
2. **B**
3. **C**
4. **B**
5. **B**
6. **B**
7. **C**
8. **B**
</details>

---

## 5. Common Errors

| Error or message | Cause | Fix |
|---|---|---|
| "Enter the customer's name." | The Name field is empty | Type a name |
| "The email address is not valid." | Missing `@` or a domain | Use a format like `name@company.com` |
| "... already uses this email address." | Another customer has the same email (upper or lower case) | Open that customer instead, or use a different address |
| "The phone number may only contain digits, spaces and + - ( )." | Letters in the phone field | Remove the letters |
| `CRM_MODE=live` message: "Live CRM sync is not available yet" | `.env` has `CRM_MODE=live` | Set `CRM_MODE=mock` |
| "Create due follow-ups" button is greyed out | No customer is due, or each due customer already has an open follow-up | Plan a follow-up date for a customer, or complete the open follow-up task |
| No new follow-up is created | The customer already has an open CRM task | Complete or finish that task first |
| The follow-up email has no recipient | The customer has no email address | Add the email in **Edit customer**, or type it in the approval card |
| `sqlite3.OperationalError: no such column: customer_id` | Old `database.py` with a new database, or the reverse | Replace `database.py` and `schema.sql` together and start the app once |
| `no such table: main.workflow_runs_legacy` | A database upgraded by the old rename-based method | Use the new `database.py`. If it still appears, restore a backup of `operations.db` or delete it so it is recreated from the sample data |
| `StreamlitPageNotFoundError` for `pages/06_CRM.py` | The file is missing or has another name | Check that `pages/06_CRM.py` exists with exactly that name |
| `set_page_config() can only be called once` | A page file still calls `st.set_page_config` or `ui.page_setup` | Only `app.py` should call them. Replace the page file with the new version |
| The sidebar flickers or vanishes when you change page | An old per-page version of `app.py` or the pages is still in use | Replace `app.py`, `ui.py` and all `pages/` files together (use the zip) |
| Counting numbers show `0` | A very old browser that cannot animate CSS numbers | Update the browser |

---

## 6. Checklist

- [ ] Can explain what a foreign key is, and what `tasks.customer_id` links
- [ ] Can explain why the follow-up uses a separate trigger and why duplicates are prevented
- [ ] Can explain why the table rebuild uses create, copy, drop, rename
- [ ] `pytest` shows 134 passed
- [ ] The CRM page opens and shows 10 customers
- [ ] Added a customer with a wrong email and saw that the typed text stayed in the form
- [ ] Clicked **Create due follow-ups** and saw CRM tasks appear on the Tasks page
- [ ] Approved a follow-up email on the Workflows page and saw the customer's last contacted date change
- [ ] Dashboard shows a real Active Customers number
- [ ] Exercises 1 to 4 completed
- [ ] Exercise 5 (leads due in 1 day) completed with a test
- [ ] Screenshots saved: `assets/screenshots/crm-day67.png` and `dashboard-day67.png`
- [ ] `notes/day-67.md` is complete
- [ ] Pushed to GitHub

---

## 7. GitHub Push

### Check before pushing
```bash
git status
```
These must **not** appear: `.env`, `venv/`, `__pycache__/`, `.pytest_cache/`, `database/operations.db` (it may contain customer data).
These **should** appear: `pages/06_CRM.py`, `src/integrations/crm_service.py`, `data/sample_customers.csv`, `tests/test_crm.py`, `app.py`, `pages/01_Dashboard.py`.

### Commit and push
```bash
git add .
git commit -m "Day 67: customers, CRM page, follow-up workflow (R3), safe workflow_runs upgrade"
git push
```
If you upload through the GitHub website, never upload `.env` or the database file.

---

## 8. Skill Learned

- Modelling customers and linking records with a foreign key
- Adding a new workflow trigger driven by a business event
- Building a follow-up automation: task, personalised draft, approval, then send
- Preventing duplicate work (idempotent follow-ups)
- Rebuilding a table safely in SQLite without breaking the tables that point to it
- Validating user input and keeping form data when it is rejected
- Handling personal data responsibly (fictional samples, nothing sensitive on GitHub)
- Structuring a multi-page Streamlit app with one entry point (`st.navigation`)

**Tomorrow (Day 68):** Automated Reporting & Notifications: metrics, reports, an activity log, and real notifications for workflow alerts.
