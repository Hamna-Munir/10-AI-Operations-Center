-- AI Operations Center: database schema
-- Day 64: tasks table. More tables (customers, activity_log, ...) arrive on later days.

CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL CHECK (length(title) BETWEEN 3 AND 200),
    category    TEXT NOT NULL CHECK (category IN ('Reporting', 'CRM', 'Email', 'Scheduling', 'Analysis')),
    priority    TEXT NOT NULL DEFAULT 'Medium' CHECK (priority IN ('Low', 'Medium', 'High')),
    status      TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending', 'In Progress', 'Completed', 'Overdue')),
    created_at  TEXT NOT NULL  -- ISO 8601, UTC
);

CREATE INDEX IF NOT EXISTS idx_tasks_status   ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority);
