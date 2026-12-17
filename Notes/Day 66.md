# Day 66 — Email & Scheduling Automation with Human Approval

**Project:** 10-AI-Operations-Center · **Week 10, Day 3 of 7** · AI Engineering Roadmap
**Goal for today:** Let the system prepare emails and meetings automatically, but never send or schedule anything until a person approves it.

---

## 1. Theory

### Concept 1: Human-in-the-loop
An automated system should **propose**, and a person should **decide** for anything that has side effects (sending an email, creating a meeting). Today's rule:

> Automation prepares. A human approves. Only then does it run.

```
Task created ──> Rule fires ──> Agent drafts / proposes ──> Approval request
                                                              │
                                   ┌──────────────────────────┴───────────────┐
                                Approve                                    Reject
                         step runs, workflow continues            run is Cancelled, nothing runs
```

### Concept 2: The approval manager
Each approval is a record: which run, which step, what is being approved (a JSON payload), its status (Pending, Approved or Rejected), who decided, and when.

Important rules:
- A request can be decided **only once** (approving twice raises an error).
- Asking for the same step twice returns the **same** request, so no duplicates.
- Approving **resumes** the run from the approved step. Rejecting **cancels** it and marks later steps as skipped.
- If a rule changed after a run started, the run is **not** resumed. It fails with an explanation.

### Concept 3: Agents are proposal makers
The email agent writes a draft. A draft is only a proposal.

| Situation | What the agent does |
|---|---|
| No LLM configured | Writes a plain template with a placeholder: `[Add your message here]` |
| LLM configured | Asks the model; if the answer is unusable or the call fails, it falls back to the template and says why |

Safety habits:
- The task title is untrusted text. It is passed to the model as **data**, never as instructions.
- The placeholder blocks sending, so an unfinished draft can never go out by accident.

### Concept 4: Integrations with a mock mode
| Setting | Meaning |
|---|---|
| `EMAIL_MODE=mock` (default) | The email is recorded as sent. **Nothing leaves the system** |
| `EMAIL_MODE=live` | Sent through SMTP (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM`) |
| `CALENDAR_MODE=mock` (default) | The meeting is recorded inside this app. **No real calendar is changed** |
| `CALENDAR_MODE=live` | Not built (it needs OAuth). It raises a clear "not available yet" error |

Because live calendar sync is not built, every scheduled meeting can be exported as an **.ics file** and imported into Google Calendar, Outlook or Apple Calendar.

### Concept 5: The scheduler
The scheduler suggests the first free slot using simple, changeable rules:
- the next working day (Monday to Friday)
- between 10:00 and 17:00 Pakistan time, on a 30 minute grid
- skipping any slot that overlaps a scheduled meeting

Two meetings that only touch (one ends exactly when the next starts) do **not** overlap.

### Concept 6: The two workflows
| Rule | Steps |
|---|---|
| **R1** High-priority email | 1. Notify the team, 2. Draft a reply, 3. **Send the reply (needs approval)** |
| **R4** Scheduling request | 1. Propose a meeting time, 2. **Create the calendar event (needs approval)** |

### Concept 7: Safe database upgrades
`workflow_runs` had a `CHECK` constraint with four statuses. Adding `Cancelled` needs a new constraint, and SQLite cannot change one in place. The upgrade renames the old table, creates the new one, copies the rows back, and drops the old one. Running it twice is harmless, and a test covers it.

---

## 2. Coding Exercise

Use a `scratch.py` file in the project root and run it with `python scratch.py`.

### Exercise 1: Approve an email
```python
from src.core import database as db
from src.core.database import init_db
from src.workflows import workflow_engine as we, approval_manager as am

init_db()
task, runs = we.create_task_and_run("Reply to ABC Corp", "Email", "High")
approval = am.pending()[0]
print(approval.title, approval.status.value)

email = db.get_email(approval.payload["email_id"])
db.update_email(email.id, "client@example.com", email.subject,
                email.body.replace("[Add your message here]", "Thanks, we will reply today."))

run = we.approve_request(approval.id, note="Looks good")
print(run.status.value, "|", run.steps[2].detail)
```
**Expected:**
```
Send the reply Pending
Completed | Approved by user. Note: Looks good. Mock mode: the email to client@example.com was recorded as sent. Nothing left the system.
```

### Exercise 2: Reject a meeting
```python
task, runs = we.create_task_and_run("Schedule team meeting", "Scheduling")
approval = am.pending()[0]
run = we.reject_request(approval.id, note="Not needed")
print(run.status.value, [s.status.value for s in run.steps])
```
**Expected:** `Cancelled ['done', 'rejected']`

### Exercise 3: The email agent with a fake LLM
```python
from src.agents import email_agent
from src.core.schemas import Task

t = Task(title="Reply to ABC Corp", category="Email", priority="High")
print(email_agent.draft_reply(t).generated_by)           # no LLM configured

fake_llm = lambda prompt: "SUBJECT: Re: ABC Corp\nBODY:\nHello,\n\nThanks.\n\nBest regards,\nTeam"
print(email_agent.draft_reply(t, llm=fake_llm).generated_by)
```
**Expected:** `template`, then `llm`

### Exercise 4: Propose a slot
```python
from src.workflows import scheduler
from src.utils.helpers import format_local

print(format_local(scheduler.propose_slot()))
```
**Expected:** a working day at 10:00 AM after today, for example `Fri Dec 18, 10:00 AM`.

### Exercise 5 (challenge): Longer meetings for urgent tasks
In `workflow_engine.py`, change `_propose_meeting` so a **High** priority task gets a **45 minute** meeting instead of 30.
1. Use the task's priority to choose the duration, and pass it to `scheduler.propose_slot(...)` and to `Meeting(...)`.
2. Write a test in `tests/test_scheduling.py` that creates a Scheduling task with High priority and checks that the proposed meeting lasts 45 minutes.
3. Run `pytest`.

---

## 3. Mini Project: Email & Scheduling with Approvals

### What was built today

| File | Purpose |
|---|---|
| `src/workflows/approval_manager.py` | Request, decide and list approvals |
| `src/workflows/workflow_engine.py` | Approval steps, `approve_request`, `reject_request`, new actions, rules R1 and R4 |
| `src/agents/email_agent.py` | Draft replies (template or LLM) |
| `src/integrations/email_service.py` | Send emails: mock by default, SMTP optional |
| `src/integrations/calendar_service.py` | Schedule meetings (mock), conflict checks, `.ics` export |
| `src/workflows/scheduler.py` | Suggest a free meeting slot |
| `pages/04_Email_Assistant.py` | Drafts, sent emails, "Draft with assistant" |
| `pages/05_Scheduling.py` | Proposals, scheduling, upcoming meetings, `.ics` downloads |
| `src/utils/ui.py` | Approval card with editable email and meeting fields |
| `src/core/*`, `database/schema.sql` | `approvals`, `emails`, `meetings` tables, SMTP settings, upgrade logic |
| `tests/*` | 99 automated tests (was 35 yesterday) |

### How it feels to use
1. Create an **Email** task with **High** priority. R1 notifies, writes a draft, and stops.
2. On the **Workflows** page, the approval card shows the draft. Edit the recipient and message, then **Approve** or **Reject**.
3. Create a **Scheduling** task. R4 proposes a time. Edit the time, attendees or length, then approve it.
4. If the time is in the past or overlaps another meeting, approving is blocked with a clear message.
5. On the dashboard, **Emails Sent** and **Meetings Scheduled** show real numbers, labelled "Mock mode: not delivered" or "Mock calendar: not synced".

### What is real and what is not
- **Real:** approvals, drafts, edits, conflict detection, the scheduler, `.ics` files, and SMTP sending (code is written, see below)
- **Mock by default:** email delivery and the calendar
- **Not built:** live calendar sync (OAuth)
- **Tested with fakes only:** the LLM call and the SMTP server. They were tested with a fake model and a fake mail server, not against real ones. Try live mode with a throwaway address first

### Run the project
```bash
pytest                      # expect: 99 passed
streamlit run app.py
```

---

## 4. Quiz

**Q1.** Why does an approval step exist in R1?
- A) To make the workflow faster
- B) Because sending an email has side effects that a person should control
- C) Because SMTP requires it
- D) To save database space

**Q2.** What happens when you reject an approval?
- A) The step runs anyway
- B) The run is Cancelled and nothing after the step runs
- C) The task is deleted
- D) The approval is repeated

**Q3.** What does `EMAIL_MODE=mock` do?
- A) Sends real emails more slowly
- B) Records the email as sent, but nothing leaves the system
- C) Disables the Email Assistant
- D) Sends emails to a test inbox

**Q4.** Why does the draft template contain `[Add your message here]`?
- A) It looks professional
- B) It blocks sending until a person writes the real message
- C) The LLM needs it
- D) SMTP requires a body marker

**Q5.** Why is the task title passed to the LLM as "data, not instructions"?
- A) To save tokens
- B) To reduce the risk of prompt injection from untrusted text
- C) Because the model cannot read titles
- D) To change the language

**Q6.** What happens if an LLM call fails?
- A) The workflow crashes
- B) The agent falls back to the template and says why
- C) The task is marked Overdue
- D) The email is sent without a body

**Q7.** Two meetings, one 10:00 to 10:30 and one 10:30 to 11:00. Do they conflict?
- A) Yes, always
- B) No, they only touch
- C) Only on Fridays
- D) Only in live mode

**Q8.** Why can't `CALENDAR_MODE=live` be used yet?
- A) Calendars are not supported by Python
- B) Live sync needs OAuth with Google or Microsoft, which is not built
- C) It is disabled for security
- D) The database blocks it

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
| "Enter a valid recipient address before approving." | The **To** field is empty or not an email address | Type a valid address in the approval card |
| "Replace the placeholder text [Add your message here]..." | The draft still has the placeholder | Write your real message in the Message box |
| "The meeting time is in the past." | The date or time chosen is earlier than now | Pick a later date or time |
| "This time overlaps with '...'" | Another scheduled meeting uses that time | Choose another time, or cancel the other meeting |
| `ApprovalAlreadyDecided` | The same approval was approved or rejected twice | Refresh the page; each approval can be decided once |
| Run status **Failed**: "The rule changed after this run started..." | A rule was edited while a run was waiting | Create the task again so a new run starts with the current rule |
| Run stays **Waiting** after Approve | A route step has no handler yet | Expected for steps whose module is not built. Check the step detail text |
| `EmailError: EMAIL_MODE is live, but SMTP_HOST and EMAIL_FROM ... are not set` | Live mode without SMTP settings | Fill `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD` (and `EMAIL_FROM`) in `.env`, or use `EMAIL_MODE=mock` |
| `The mail server could not send the email (SMTPAuthenticationError)` | Wrong SMTP username or password | Check the credentials. Gmail needs an app password |
| `Live calendar sync is not available yet` | `CALENDAR_MODE=live` | Set `CALENDAR_MODE=mock` and use the .ics download |
| `sqlite3.IntegrityError: CHECK constraint failed` on `workflow_runs` | Old database and old `database.py` | Update `database.py` and `schema.sql`; the upgrade runs automatically at start |
| `anthropic` not installed, LLM draft never used | The optional package is missing | `pip install anthropic`, and set `LLM_API_KEY`, `LLM_MODEL` in `.env` |
| Tests fail after changing a rule's steps | Tests count steps or step positions | Update the expected step list in the tests |

---

## 6. Checklist

- [ ] Can explain human-in-the-loop and why approvals exist
- [ ] Understand mock vs live for email and calendar
- [ ] `pytest` shows 99 passed
- [ ] Created an Email task with High priority, edited the draft, approved it, and saw the email under **Sent** with the MOCK label
- [ ] Rejected an approval and saw the run become Cancelled
- [ ] Created a Scheduling task, changed the time, and approved it
- [ ] Tried a past time and an overlapping time and saw them blocked
- [ ] Downloaded an `.ics` file and imported it into a calendar
- [ ] Dashboard shows real numbers for Emails Sent and Meetings Scheduled
- [ ] Exercises 1 to 4 completed
- [ ] Exercise 5 (45 minute meetings) completed with a test
- [ ] Screenshots saved: `assets/screenshots/approval-day66.png`, `email-day66.png`, `scheduling-day66.png`
- [ ] `notes/day-66.md` is complete
- [ ] Pushed to GitHub

---

## 7. GitHub Push

### Check before pushing
```bash
git status
```
These must **not** appear: `.env` (it may now contain SMTP passwords), `venv/`, `__pycache__/`, `.pytest_cache/`, `database/operations.db`.
These **should** appear: `.env.example`, `pages/04_Email_Assistant.py`, `pages/05_Scheduling.py`, `src/agents/email_agent.py`, `src/integrations/`, `src/workflows/approval_manager.py`, `src/workflows/scheduler.py`, `tests/test_scheduling.py`.

### Commit and push
```bash
git add .
git commit -m "Day 66: approval manager, email agent and service, scheduling with mock calendar and .ics export"
git push
```
If you upload through the GitHub website instead, upload the same files and never upload `.env`.

---

## 8. Skill Learned

- Human-in-the-loop design: propose, approve, then execute
- Building an approval manager that can resume or cancel a workflow
- Designing an AI agent with a safe fallback and untrusted-input handling
- Keeping integrations honest with mock and live modes
- Conflict detection and a simple scheduling algorithm
- Exporting calendar data in the standard `.ics` format
- Preventing header injection and secret leaks when sending email
- Upgrading a database whose constraints must change (rebuild and copy)
- Testing external services with fakes (fake LLM, fake SMTP server)

**Tomorrow (Day 67):** CRM & Business Data: customer records, follow-ups, rule R3, and the Active Customers number on the dashboard.
