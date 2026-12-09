import sqlite3
from pathlib import Path

class MemoryStore:
    def __init__(self, path="data/agent_memory.db"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS memories "
                "(id INTEGER PRIMARY KEY, content TEXT NOT NULL, created_at "
                "TEXT DEFAULT CURRENT_TIMESTAMP)"
            )

    def remember(self, content):
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT INTO memories(content) VALUES (?)", (content,))

    def recall(self, limit=50):
        with sqlite3.connect(self.path) as db:
            return db.execute(
                "SELECT id, content, created_at FROM memories "
                "ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
