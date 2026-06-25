import sqlite3
from datetime import date, datetime, timedelta

from .constants import DATE_FMT
from .theme import THEMES


def today_text():
    return date.today().strftime(DATE_FMT)


def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def parse_date(value):
    value = (value or "").strip()
    if not value:
        return ""
    datetime.strptime(value, DATE_FMT)
    return value


class Store:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.init_db()

    def init_db(self):
        self.conn.executescript(
            """
            PRAGMA foreign_keys = ON;

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT DEFAULT '',
                priority TEXT DEFAULT '中',
                status TEXT DEFAULT '待办',
                due_date TEXT DEFAULT '',
                reminder TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                event_date TEXT NOT NULL,
                start_time TEXT DEFAULT '',
                end_time TEXT DEFAULT '',
                repeat_rule TEXT DEFAULT '不重复',
                reminder TEXT DEFAULT '',
                location TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT DEFAULT '',
                format TEXT DEFAULT '富文本',
                content TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT DEFAULT '',
                email TEXT DEFAULT '',
                company TEXT DEFAULT '',
                relation_group TEXT DEFAULT '',
                address TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS custom_tools (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                command TEXT NOT NULL,
                args TEXT DEFAULT '',
                category TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        defaults = {
            "theme": "清爽",
            "font_size": "18",
            "break_enabled": "1",
            "break_minutes": "20",
            "break_seconds": "20",
            "focus_topmost": "0",
        }
        for key, value in defaults.items():
            self.conn.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value))
        theme = self.setting("theme", "清爽")
        if theme not in THEMES:
            self.set_setting("theme", "清爽")
        self.conn.commit()

    def setting(self, key, default=""):
        row = self.conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key, value):
        self.conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )
        self.conn.commit()

    def list_rows(self, table, where="", params=()):
        order_by = {
            "tasks": "CASE priority WHEN '高' THEN 0 WHEN '中' THEN 1 ELSE 2 END, due_date = '', due_date, id DESC",
            "events": "event_date, start_time, id DESC",
            "notes": "updated_at DESC, id DESC",
            "contacts": "name COLLATE NOCASE, id DESC",
            "custom_tools": "category COLLATE NOCASE, name COLLATE NOCASE, id DESC",
        }[table]
        return self.conn.execute(f"SELECT * FROM {table} {where} ORDER BY {order_by}", params).fetchall()

    def get(self, table, item_id):
        return self.conn.execute(f"SELECT * FROM {table} WHERE id = ?", (item_id,)).fetchone()

    def save(self, table, values, item_id=None):
        stamp = now_text()
        values = dict(values)
        values["updated_at"] = stamp
        if item_id:
            cols = ", ".join(f"{key} = ?" for key in values)
            self.conn.execute(f"UPDATE {table} SET {cols} WHERE id = ?", (*values.values(), item_id))
        else:
            values["created_at"] = stamp
            cols = ", ".join(values)
            marks = ", ".join("?" for _ in values)
            self.conn.execute(f"INSERT INTO {table} ({cols}) VALUES ({marks})", tuple(values.values()))
        self.conn.commit()

    def delete(self, table, item_id):
        self.conn.execute(f"DELETE FROM {table} WHERE id = ?", (item_id,))
        self.conn.commit()

    def dashboard(self):
        today = today_text()
        week_end = (date.today() + timedelta(days=7)).strftime(DATE_FMT)
        return {
            "tasks_total": self.conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0],
            "tasks_open": self.conn.execute("SELECT COUNT(*) FROM tasks WHERE status != '已完成'").fetchone()[0],
            "tasks_due": self.conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE status != '已完成' AND due_date != '' AND due_date <= ?",
                (today,),
            ).fetchone()[0],
            "events_total": self.conn.execute("SELECT COUNT(*) FROM events").fetchone()[0],
            "events_today": self.conn.execute("SELECT COUNT(*) FROM events WHERE event_date = ?", (today,)).fetchone()[0],
            "events_week": self.conn.execute(
                "SELECT COUNT(*) FROM events WHERE event_date BETWEEN ? AND ?", (today, week_end)
            ).fetchone()[0],
            "notes_total": self.conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0],
            "contacts_total": self.conn.execute("SELECT COUNT(*) FROM contacts").fetchone()[0],
            "tools_total": self.conn.execute("SELECT COUNT(*) FROM custom_tools").fetchone()[0],
        }
