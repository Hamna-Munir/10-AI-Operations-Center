# Workflow Design

> **Status:** Design for Day 65–69. Nothing on this page is implemented yet except the task fields and statuses (Day 64). Treat it as the plan the code will follow.

## 1. Principles

1. **Rules first, AI second.** Use a rule when the outcome is predictable. Use an AI agent only when language understanding or judgment is needed.
2. **Human approval for side effects.** Anything that leaves the system (send email, create calendar event, update a customer) waits for approval.
3. **Everything is logged.** Every state change and workflow step is written to the activity log.
4. **Fail visibly.** Errors are recorded and shown, never swallowed.
5. **Mock is labelled.** Mock results are marked as mock everywhere.

## 2. Task lifecycle

```mermaid
stateDiagram-v2
    state "In Progress" as InProgress
    [*] --> Pending
    Pending --> InProgress: start
    InProgress --> Completed: finish
    Pending --> Overdue: deadline passed
    InProgress --> Overdue: deadline passed
    Overdue --> InProgress: resume
    Overdue --> Completed: finish
    Completed --> [*]
```

| From | To | Trigger |
|---|---|---|
| Pending | In Progress | User or workflow starts the task |
| In Progress | Completed | User or workflow finishes it |
| Pending / In Progress | Overdue | Deadline passes (needs a due date field, planned for Day 65) |
| Overdue | In Progress / Completed | User resumes or finishes it |
| Completed | none | Final state |

Invalid transitions (for example Completed → Pending) are rejected by the task manager.

## 3. Priorities

| Priority | Meaning | Default handling |
|---|---|---|
| High | Time-sensitive or high impact | Notify immediately, shown first |
| Medium | Normal work | Standard queue |
| Low | Can wait | Batched |

## 4. Example rules (proposed)

| ID | Condition | Action | Approval |
|---|---|---|---|
| R1 | Category is Email and priority is High | Route to Email Assistant to draft a reply | Yes, before sending |
| R2 | Status becomes Overdue | Raise priority to High and notify | No |
| R3 | New customer follow-up is needed | Create a CRM task (Medium) | No |
| R4 | Category is Scheduling | Route to Scheduling workflow to propose a time | Yes, before creating the event |
| R5 | Category is Reporting | Route to Reporting agent to build a summary | No (internal only) |

Rules are plain data (condition → action), so new rules can be added without changing the engine.

## 5. When the AI agent is used

| Use the agent for | Use rules for |
|---|---|
| Reading a customer email and summarizing it | Setting priority from a category |
| Drafting an email reply | Moving a task to Overdue |
| Turning raw metrics into a readable report | Sending a notification for a High priority task |
| Deciding which category an unclear request belongs to | Validating required fields |

Agent output is always treated as a **proposal**. It is shown to the user and does not execute side effects by itself.

## 6. Approval flow

```mermaid
sequenceDiagram
    participant U as User
    participant W as Workflow Engine
    participant A as Agent
    participant I as Integration
    participant L as Activity Log

    U->>W: Create task (Email, High)
    W->>L: Task created
    W->>A: Draft reply
    A-->>W: Draft (proposal)
    W->>U: Request approval
    alt Approved
        U->>W: Approve
        W->>I: Send email (mock or live)
        I-->>W: Result
        W->>L: Sent (mode shown)
    else Rejected
        U->>W: Reject
        W->>L: Rejected, nothing sent
    end
```

Approval states: `Pending approval → Approved / Rejected`. Rejected work is never executed.

## 7. Workflow run

Each execution is recorded as a run:

| Field | Description |
|---|---|
| `run_id` | Unique ID |
| `task_id` | Task being processed |
| `steps` | Ordered steps with status (pending, running, done, failed, skipped) |
| `mode` | `mock` or `live` for each integration step |
| `started_at` / `finished_at` | Timing |
| `result` | Summary or error message |

## 8. Error handling

| Situation | Behavior |
|---|---|
| Validation error | Reject input and show a clear message |
| Integration unavailable | Mark the step failed, keep the task open, log the error |
| AI agent fails or returns unusable output | Fall back to manual handling and notify the user |
| Unexpected exception | Roll back the database change, log it, show a safe message |

Retries are limited and never repeat a side effect that already succeeded.

## 9. Activity log events (planned)

`task_created` · `task_status_changed` · `workflow_started` · `workflow_step_completed` · `workflow_failed` · `approval_requested` · `approval_granted` · `approval_rejected` · `email_drafted` · `email_sent` · `meeting_scheduled` · `customer_added` · `report_generated`

Each event stores: time, event type, related task/customer, summary, and whether the integration was `mock` or `live`.

## 10. Build order

| Day | Deliverable |
|---|---|
| 65 | Task manager, state transitions, workflow engine, `workflow_runs` |
| 66 | Email agent, scheduling workflow, approval manager |
| 67 | CRM service and customer workflows |
| 68 | Activity log, analytics, reports, notifications |
| 69 | Wire everything together, error handling, approval controls |
| 70 | Tests, evaluation, deployment, demo |
