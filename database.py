import sqlite3
import os

class Database:
    def __init__(self, db_name="tasks.db"):
        self.db_name = db_name
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_name)

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    project TEXT,
                    priority TEXT,
                    due TEXT,
                    assignee TEXT,
                    done INTEGER DEFAULT 0,
                    tag TEXT
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS assignees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL
                )
            ''')
            # Seed initial if empty
            cursor.execute("SELECT COUNT(*) FROM assignees")
            if cursor.fetchone()[0] == 0:
                for name in ["AM", "JK", "RS", "TL"]:
                    cursor.execute("INSERT OR IGNORE INTO assignees (name) VALUES (?)", (name,))
            conn.commit()

    def get_assignees(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM assignees ORDER BY name ASC")
            return [row[0] for row in cursor.fetchall()]

    def add_assignee(self, name):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT OR IGNORE INTO assignees (name) VALUES (?)", (name,))
                conn.commit()
        except: pass

    def delete_assignee(self, name):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM assignees WHERE name = ?", (name,))
            conn.commit()

    def get_tasks(self):
        with self.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM tasks ORDER BY id DESC")
            return [dict(row) for row in cursor.fetchall()]

    def add_task(self, task):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO tasks (title, project, priority, due, assignee, done, tag)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (task['title'], task['project'], task['priority'], task['due'], task['assignee'], 0, task['tag']))
            conn.commit()
            return cursor.lastrowid

    def toggle_task(self, task_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE tasks SET done = 1 - done WHERE id = ?", (task_id,))
            conn.commit()

    def delete_task(self, task_id):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            conn.commit()

    def update_task(self, task_id, task):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE tasks 
                SET title=?, project=?, priority=?, due=?, assignee=?, tag=?
                WHERE id=?
            ''', (task['title'], task['project'], task['priority'], task['due'], task['assignee'], task['tag'], task_id))
            conn.commit()
