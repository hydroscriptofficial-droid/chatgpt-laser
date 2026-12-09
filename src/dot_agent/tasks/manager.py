import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

class TaskManager:
    def __init__(self):
        self.directory = Path("data/tasks")
        self.directory.mkdir(parents=True, exist_ok=True)

    def create(self, goal, steps):
        task = {
            "id": str(uuid4()),
            "goal": goal,
            "state": "QUEUED",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "steps": steps,
        }
        path = self.directory / f"{task['id']}.json"
        path.write_text(json.dumps(task, indent=2), encoding="utf-8")
        return task
