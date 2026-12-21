
"""
FOCUSLY AI - SQLite Database Manager
"""

import sqlite3
from pathlib import Path
from contextlib import contextmanager
from datetime import date, datetime, timedelta


BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATABASE_DIR / "focusly.db"


def get_connection():
    """Create and return a SQLite connection."""

    conn = sqlite3.connect(
        str(DB_PATH),
        timeout=30,
        check_same_thread=False
    )

    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")

    return conn


@contextmanager
def connection():
    """Provide a connection with automatic commit and rollback."""

    conn = get_connection()

    try:
        yield conn
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def table_columns(table_name):
    """Return column names for an existing table."""

    with connection() as conn:
        rows = conn.execute(
            f"PRAGMA table_info({table_name})"
        ).fetchall()

    return [row["name"] for row in rows]


def add_column_if_missing(table, column, definition):
    """Add a column when it does not already exist."""

    if column not in table_columns(table):
        with connection() as conn:
            conn.execute(
                f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
            )


def init_db():
    """Create all application database tables."""

    with connection() as conn:

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                display_name TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                color TEXT DEFAULT '#B98275',
                target_hours REAL DEFAULT 5,
                exam_date TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
                    ON DELETE CASCADE,
                UNIQUE(user_id, name)
            );

            CREATE TABLE IF NOT EXISTS study_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                subject_id INTEGER,
                started_at TEXT NOT NULL,
                duration REAL NOT NULL DEFAULT 0,
                focus_rating INTEGER DEFAULT 4,
                notes TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
                    ON DELETE CASCADE,
                FOREIGN KEY(subject_id) REFERENCES subjects(id)
                    ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS distractions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                label TEXT NOT NULL,
                minutes REAL NOT NULL DEFAULT 0,
                reason_category TEXT DEFAULT 'Other',
                intensity INTEGER DEFAULT 3,
                notes TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                subject_id INTEGER,
                title TEXT NOT NULL,
                due_date TEXT,
                priority TEXT DEFAULT 'Medium',
                completed INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
                    ON DELETE CASCADE,
                FOREIGN KEY(subject_id) REFERENCES subjects(id)
                    ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                day TEXT NOT NULL,
                completed INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
                    ON DELETE CASCADE,
                UNIQUE(user_id, day)
            );

            CREATE TABLE IF NOT EXISTS exam_topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                subject_id INTEGER,
                topic TEXT NOT NULL,
                status TEXT DEFAULT 'Not Started',
                confidence INTEGER DEFAULT 3,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
                    ON DELETE CASCADE,
                FOREIGN KEY(subject_id) REFERENCES subjects(id)
                    ON DELETE CASCADE
            );
            """
        )


# --------------------------------------------------
# USER MANAGEMENT
# --------------------------------------------------

def create_user(username, password_hash, display_name):
    with connection() as conn:

        cursor = conn.execute(
            """
            INSERT INTO users (username, password_hash, display_name)
            VALUES (?, ?, ?)
            """,
            (username.strip(), password_hash, display_name.strip())
        )

        return cursor.lastrowid


def get_user(username):
    with connection() as conn:

        return conn.execute(
            "SELECT * FROM users WHERE username = ?",
            (username.strip(),)
        ).fetchone()


# --------------------------------------------------
# SUBJECT MANAGEMENT
# --------------------------------------------------

def add_subject(
    user_id,
    name,
    color="#B98275",
    target_hours=5,
    exam_date=None
):
    with connection() as conn:

        cursor = conn.execute(
            """
            INSERT INTO subjects
            (user_id, name, color, target_hours, exam_date)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                name.strip(),
                color,
                target_hours,
                str(exam_date) if exam_date else None
            )
        )

        return cursor.lastrowid


def subjects(user_id):
    with connection() as conn:

        return conn.execute(
            """
            SELECT *
            FROM subjects
            WHERE user_id = ?
            ORDER BY name
            """,
            (user_id,)
        ).fetchall()


def delete_subject(user_id, subject_id):
    with connection() as conn:

        conn.execute(
            """
            DELETE FROM subjects
            WHERE user_id = ? AND id = ?
            """,
            (user_id, subject_id)
        )


# --------------------------------------------------
# STUDY SESSION MANAGEMENT
# --------------------------------------------------

def save_session(
    user_id,
    subject_id,
    started_at,
    duration,
    focus_rating=4,
    notes=""
):
    with connection() as conn:

        cursor = conn.execute(
            """
            INSERT INTO study_sessions
            (
                user_id,
                subject_id,
                started_at,
                duration,
                focus_rating,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                subject_id,
                str(started_at),
                float(duration),
                int(focus_rating),
                notes
            )
        )

        return cursor.lastrowid


def sessions(user_id, days=30):
    cutoff = (
        datetime.now() - timedelta(days=days)
    ).strftime("%Y-%m-%d %H:%M:%S")

    with connection() as conn:

        return conn.execute(
            """
            SELECT *
            FROM study_sessions
            WHERE user_id = ?
            AND started_at >= ?
            ORDER BY started_at DESC
            """,
            (user_id, cutoff)
        ).fetchall()


# --------------------------------------------------
# DISTRACTION MANAGEMENT
# --------------------------------------------------

def add_distraction(
    user_id,
    label,
    minutes,
    reason_category="Other",
    intensity=3,
    notes=""
):
    with connection() as conn:

        cursor = conn.execute(
            """
            INSERT INTO distractions
            (
                user_id,
                label,
                minutes,
                reason_category,
                intensity,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                label.strip(),
                float(minutes),
                reason_category,
                int(intensity),
                notes
            )
        )

        return cursor.lastrowid


def distractions(user_id, days=30):
    cutoff = (
        datetime.now() - timedelta(days=days)
    ).strftime("%Y-%m-%d %H:%M:%S")

    with connection() as conn:

        return conn.execute(
            """
            SELECT *
            FROM distractions
            WHERE user_id = ?
            AND created_at >= ?
            ORDER BY created_at DESC
            """,
            (user_id, cutoff)
        ).fetchall()


# --------------------------------------------------
# TASK MANAGEMENT
# --------------------------------------------------

def add_task(
    user_id,
    subject_id,
    title,
    due_date=None,
    priority="Medium"
):
    with connection() as conn:

        cursor = conn.execute(
            """
            INSERT INTO tasks
            (user_id, subject_id, title, due_date, priority)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                subject_id,
                title.strip(),
                str(due_date) if due_date else None,
                priority
            )
        )

        return cursor.lastrowid


def tasks(user_id):
    with connection() as conn:

        return conn.execute(
            """
            SELECT *
            FROM tasks
            WHERE user_id = ?
            ORDER BY
                completed ASC,
                due_date ASC,
                created_at DESC
            """,
            (user_id,)
        ).fetchall()


def set_task_done(user_id, task_id, done):
    with connection() as conn:

        conn.execute(
            """
            UPDATE tasks
            SET completed = ?
            WHERE user_id = ? AND id = ?
            """,
            (int(bool(done)), user_id, task_id)
        )


# --------------------------------------------------
# HABIT TRACKING
# --------------------------------------------------

def upsert_habit(user_id, day, completed):
    with connection() as conn:

        conn.execute(
            """
            INSERT INTO habits (user_id, day, completed)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, day)
            DO UPDATE SET completed = excluded.completed
            """,
            (
                user_id,
                str(day),
                int(bool(completed))
            )
        )


def habit_rows(user_id, days=60):
    cutoff = (
        date.today() - timedelta(days=days)
    ).isoformat()

    with connection() as conn:

        return conn.execute(
            """
            SELECT *
            FROM habits
            WHERE user_id = ?
            AND day >= ?
            ORDER BY day DESC
            """,
            (user_id, cutoff)
        ).fetchall()


# --------------------------------------------------
# EXAM TOPIC MANAGEMENT
# --------------------------------------------------

def add_exam_topic(
    user_id,
    subject_id,
    topic,
    status="Not Started",
    confidence=3
):
    with connection() as conn:

        cursor = conn.execute(
            """
            INSERT INTO exam_topics
            (user_id, subject_id, topic, status, confidence)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                subject_id,
                topic.strip(),
                status,
                int(confidence)
            )
        )

        return cursor.lastrowid


def exam_topics(user_id):
    with connection() as conn:

        return conn.execute(
            """
            SELECT *
            FROM exam_topics
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            (user_id,)
        ).fetchall()


def update_topic(topic_id, status, confidence):
    with connection() as conn:

        conn.execute(
            """
            UPDATE exam_topics
            SET status = ?, confidence = ?
            WHERE id = ?
            """,
            (status, int(confidence), topic_id)
        )
