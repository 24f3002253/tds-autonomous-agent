
import sqlite3
from datetime import datetime, timezone
import secrets

from zoneinfo import ZoneInfo
import re


DATABASE_NAME = "tasks.db"


from contextlib import contextmanager
from datetime import datetime, timezone, timedelta


@contextmanager
def get_connection():

    connection = sqlite3.connect(DATABASE_NAME)

    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS tasks (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                task_id TEXT NOT NULL,

                chat_id INTEGER NOT NULL,

                message_id INTEGER NOT NULL,

                title TEXT,

                instructions TEXT,

                submission_command TEXT,

                answer_format TEXT,

                deadline TEXT,

                requires_reply INTEGER DEFAULT 0,

                category TEXT,

                task_type TEXT,

                status TEXT DEFAULT 'detected',

                answer TEXT,

                created_at TEXT,

                updated_at TEXT,

                UNIQUE(chat_id, message_id, task_id)
            )

            
        """)

        connection.execute("""
                CREATE TABLE IF NOT EXISTS sync_state (

                    chat_id INTEGER PRIMARY KEY,

                    last_message_id INTEGER DEFAULT 0,

                    updated_at TEXT
                )
            """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS processed_messages (

                chat_id INTEGER NOT NULL,

                message_id INTEGER NOT NULL,

                message_text TEXT NOT NULL,

                updated_at TEXT,

                PRIMARY KEY (chat_id, message_id)
            )
        """)


        # Migrate existing databases safely.

        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(tasks)"
            ).fetchall()
        }

        if "category" not in columns:

            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN category TEXT
            """)

        if "task_type" not in columns:

            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN task_type TEXT
            """)
        if "validation_status" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN validation_status TEXT DEFAULT 'not_checked'
            """)

        if "validation_evidence" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN validation_evidence TEXT
            """)

        if "submission_ready" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN submission_ready INTEGER DEFAULT 0
            """)

        if "validation_checked_at" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN validation_checked_at TEXT
            """)
        if "execution_lease_until" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN execution_lease_until TEXT
            """)
        if "claim_token" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN claim_token TEXT
            """)







        if "submission_status" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN submission_status TEXT DEFAULT 'not_submitted'
            """)

        if "submission_message_id" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN submission_message_id INTEGER
            """)

        if "submission_response" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN submission_response TEXT
            """)

        if "submission_attempted_at" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN submission_attempted_at TEXT
            """)

        if "submitted_at" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN submitted_at TEXT
            """)

    print("[DATABASE] Task database initialized.")


def save_task(task, chat_id, message_id):

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        cursor = connection.execute("""
            INSERT OR IGNORE INTO tasks (
                task_id,
                chat_id,
                message_id,
                title,
                instructions,
                submission_command,
                answer_format,
                deadline,
                requires_reply,
                category,
                task_type,
                status,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (

            task["task_id"],
            chat_id,
            message_id,
            task.get("title"),
            task.get("original_message"),
            task.get("submission_command"),
            task.get("answer_format"),
            task.get("deadline"),
            int(task.get("requires_reply", False)),
            task.get("category"),
            task.get("task_type"),
            "detected",
            now,
            now

        ))

        return cursor.rowcount == 1



def update_task_status(
    task_id,
    chat_id,
    message_id,
    status,
    answer=None,
    claim_token=None
):

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE tasks

            SET status = ?,
                answer = COALESCE(?, answer),
                updated_at = ?

            WHERE task_id = ?
              AND chat_id = ?
              AND message_id = ?
              AND (
                    (
                        ? IS NOT NULL
                        AND claim_token = ?
                        AND status = 'planning'
                        AND execution_lease_until > ?
                    )
                    OR
                    (
                        ? IS NULL
                        AND status != 'planning'
                        AND claim_token IS NULL
                    )
              )
        """, (
            status,
            answer,
            now,
            task_id,
            chat_id,
            message_id,
            claim_token,
            claim_token,
            now,
            claim_token
        ))

        return cursor.rowcount == 1







def claim_task_execution(task_id, chat_id, message_id):

    now = datetime.now(timezone.utc)
    now_text = now.isoformat()

    lease_until = (
        now + timedelta(minutes=30)
    ).isoformat()

    claim_token = secrets.token_hex(16)

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE tasks
            SET status = 'planning',
                updated_at = ?,
                execution_lease_until = ?,
                claim_token = ?
            WHERE task_id = ?
              AND chat_id = ?
              AND message_id = ?
              AND (
                    status IN ('detected', 'understood')
                    OR (
                        status = 'planning'
                        AND execution_lease_until IS NOT NULL
                        AND execution_lease_until <= ?
                    )
              )
        """, (
            now_text,
            lease_until,
            claim_token,
            task_id,
            chat_id,
            message_id,
            now_text
        ))

        if cursor.rowcount == 1:
            return claim_token

        return None







def renew_task_execution_lease(task_id, chat_id, message_id, claim_token):

    now = datetime.now(timezone.utc)
    now_text = now.isoformat()

    lease_until = (
        now + timedelta(minutes=30)
    ).isoformat()

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE tasks
            SET execution_lease_until = ?,
                updated_at = ?
            WHERE task_id = ?
              AND chat_id = ?
              AND message_id = ?
              AND status = 'planning'
              AND claim_token = ?
              AND execution_lease_until > ?
        """, (
            lease_until,
            now_text,
            task_id,
            chat_id,
            message_id,
            claim_token,
            now_text
        ))

        return cursor.rowcount == 1








def get_all_tasks():

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT *
            FROM tasks
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_task_count():

    with get_connection() as connection:

        result = connection.execute("""
            SELECT COUNT(*) AS total
            FROM tasks
        """).fetchone()

        return result["total"]


def get_last_scanned_message_id(chat_id):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT last_message_id
            FROM sync_state
            WHERE chat_id = ?
        """, (chat_id,)).fetchone()

        return row["last_message_id"] if row else 0


def update_last_scanned_message_id(chat_id, message_id):

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO sync_state (
                chat_id,
                last_message_id,
                updated_at
            )
            VALUES (?, ?, ?)

            ON CONFLICT(chat_id)
            DO UPDATE SET
                last_message_id = MAX(
                    last_message_id,
                    excluded.last_message_id
                ),
                updated_at = excluded.updated_at
        """, (
            chat_id,
            message_id,
            now
        ))

def get_processed_message(chat_id, message_id):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT message_text
            FROM processed_messages
            WHERE chat_id = ?
              AND message_id = ?
        """, (
            chat_id,
            message_id
        )).fetchone()

        return row["message_text"] if row else None


def save_processed_message(chat_id, message_id, message_text):

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO processed_messages (
                chat_id,
                message_id,
                message_text,
                updated_at
            )
            VALUES (?, ?, ?, ?)

            ON CONFLICT(chat_id, message_id)
            DO UPDATE SET
                message_text = excluded.message_text,
                updated_at = excluded.updated_at
        """, (
            chat_id,
            message_id,
            message_text,
            now
        ))


def update_task_validation(
    task_id,
    chat_id,
    message_id,
    validation_status,
    evidence=None,
    submission_ready=False,
    claim_token=None
):

    allowed_statuses = {
        "not_checked",
        "validated",
        "failed",
        "review_required"
    }

    if validation_status not in allowed_statuses:
        raise ValueError("Invalid validation status.")

    if submission_ready and validation_status != "validated":
        raise ValueError(
            "Only validated tasks can be submission-ready."
        )

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE tasks

            SET validation_status = ?,
                validation_evidence = ?,
                submission_ready = ?,
                validation_checked_at = ?,
                updated_at = ?

            WHERE task_id = ?
              AND chat_id = ?
              AND message_id = ?
              AND (
                    (
                        ? IS NOT NULL
                        AND claim_token = ?
                        AND status = 'planning'
                        AND execution_lease_until > ?
                    )
                    OR
                    (
                        ? IS NULL
                        AND status != 'planning'
                        AND claim_token IS NULL
                    )
              )
        """, (
            validation_status,
            evidence,
            int(submission_ready),
            now,
            now,
            task_id,
            chat_id,
            message_id,
            claim_token,
            claim_token,
            now,
            claim_token
        ))

        return cursor.rowcount == 1



def finalize_task_execution(
    task_id,
    chat_id,
    message_id,
    claim_token,
    status,
    answer,
    validation_status,
    evidence=None,
    submission_ready=False
):

    allowed_statuses = {
        "executed",
        "execution_failed",
        "review_required"
    }

    allowed_validation_statuses = {
        "validated",
        "failed",
        "review_required"
    }

    if status not in allowed_statuses:
        raise ValueError("Invalid final task status.")

    if validation_status not in allowed_validation_statuses:
        raise ValueError("Invalid validation status.")

    if submission_ready and validation_status != "validated":
        raise ValueError(
            "Only validated tasks can be submission-ready."
        )

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE tasks

            SET status = ?,
                answer = ?,
                validation_status = ?,
                validation_evidence = ?,
                submission_ready = ?,
                validation_checked_at = ?,
                execution_lease_until = NULL,
                claim_token = NULL,
                updated_at = ?

            WHERE task_id = ?
              AND chat_id = ?
              AND message_id = ?
              AND status = 'planning'
              AND claim_token = ?
              AND execution_lease_until > ?
        """, (
            status,
            answer,
            validation_status,
            evidence,
            int(submission_ready),
            now,
            now,
            task_id,
            chat_id,
            message_id,
            claim_token,
            now
        ))

        return cursor.rowcount == 1

def begin_task_submission(task_id, chat_id, message_id):

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE tasks
            SET submission_status = 'submitting',
                submission_attempted_at = ?,
                updated_at = ?
            WHERE task_id = ?
              AND chat_id = ?
              AND message_id = ?
              AND submission_ready = 1
              AND validation_status = 'validated'
              AND submission_status = 'not_submitted'
        """, (
            now,
            now,
            task_id,
            chat_id,
            message_id
        ))

        return cursor.rowcount == 1


def finish_task_submission(
    task_id,
    chat_id,
    message_id,
    status,
    telegram_message_id=None,
    response=None
):

    allowed = {
        "sent",
        "submission_unknown",
        "review_required"
    }

    if status not in allowed:
        raise ValueError("Invalid submission status.")

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE tasks
            SET submission_status = ?,
                submission_message_id = ?,
                submission_response = ?,
                submitted_at = CASE
                    WHEN ? = 'sent' THEN ?
                    ELSE submitted_at
                END,
                updated_at = ?
            WHERE task_id = ?
              AND chat_id = ?
              AND message_id = ?
              AND submission_status = 'submitting'
        """, (
            status,
            telegram_message_id,
            response,
            status,
            now,
            now,
            task_id,
            chat_id,
            message_id
        ))

        return cursor.rowcount == 1


def recover_uncertain_submissions():

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE tasks
            SET submission_status = 'submission_unknown',
                submission_response = ?,
                updated_at = ?
            WHERE submission_status = 'submitting'
        """, (
            "Agent restarted during submission. Check Telegram before retrying.",
            now
        ))

        return cursor.rowcount



def get_deadline_state(deadline_text):

    if not deadline_text:
        return "unknown"

    text = str(deadline_text).strip()
    text = re.sub(r"\s*IST$", "", text, flags=re.IGNORECASE)

    formats = [
        "%d %b, %I:%M %p",
        "%d %b %Y, %I:%M %p",
        "%d %B, %I:%M %p",
        "%d %B %Y, %I:%M %p"
    ]

    now = datetime.now(ZoneInfo("Asia/Kolkata"))

    for date_format in formats:
        try:
            deadline = datetime.strptime(text, date_format)

            if "%Y" not in date_format:
                deadline = deadline.replace(year=now.year)

            deadline = deadline.replace(
                tzinfo=ZoneInfo("Asia/Kolkata")
            )

            return "expired" if now >= deadline else "future"

        except ValueError:
            continue

    return "unknown"

